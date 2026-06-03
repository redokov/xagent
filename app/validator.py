import subprocess
import tempfile
import os
import re
import ast
from pathlib import Path
import yaml

# Загружаем конфиг
config_path = Path(__file__).parent.parent / "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

TOOLS = config.get("tools", {})
VALIDATION_TIMEOUT = TOOLS.get("validation_timeout", 30)


def _get_cmd(tool_name: str, *args: str) -> list[str]:
    """Возвращает список для subprocess с учётом настройки инструмента."""
    tool = TOOLS.get(tool_name, tool_name)
    if tool_name == "plantuml_jar":
        java = TOOLS.get("java", "java")
        return [java, "-jar", tool] + list(args)
    return [tool] + list(args)


def _extract_code(text: str, artifact_type: str) -> str:
    """
    Извлекает чистый код из текста модели (снимает markdown-блоки и лишние обёртки).
    """
    t = artifact_type
    # Python
    if t in ("py", "python"):
        match = re.search(r"```(?:python)?\s*\n(.*?)\n\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        # Если блок не найден, возвращаем текст без строк, начинающихся с ```
        lines = text.strip().splitlines()
        code_lines = [l for l in lines if not l.startswith("```")]
        return "\n".join(code_lines).strip()

    # PlantUML
    if t == "puml":
        # Ищем @startuml ... @enduml
        match = re.search(r"@startuml\s*\n(.*?)\n\s*@enduml", text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(0).strip()
        # Или ```plantuml ... ```
        match = re.search(r"```(?:plantuml)?\s*\n(.*?)\n\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text.strip()

    # Gherkin/Feature
    if t in ("feature", "gherkin"):
        match = re.search(r"```(?:gherkin|feature)?\s*\n(.*?)\n\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return text.strip()

    # Markdown, 1C и всё остальное — возвращаем как есть
    return text.strip()


# ----------------- Валидаторы -----------------

def validate_python(code: str) -> tuple[bool, str]:
    """Проверяет Python-код: сначала синтаксис (ast.parse), затем ruff (стиль)."""
    code = _extract_code(code, "py")

    # 1. Синтаксическая проверка
    try:
        ast.parse(code)
    except SyntaxError as e:
        return False, f"SyntaxError: {e.msg} (line {e.lineno})"

    # 2. ruff
    cmd = _get_cmd("ruff", "check", "--quiet", "--stdin-filename", "temp.py", "-")
    try:
        result = subprocess.run(
            cmd,
            input=code,
            capture_output=True,
            text=True,
            timeout=VALIDATION_TIMEOUT
        )
        if result.returncode != 0 or result.stderr.strip():
            return False, result.stderr.strip() or result.stdout.strip()
    except FileNotFoundError:
        pass  # ruff отсутствует – не критично
    except Exception as e:
        return False, f"Ruff error: {e}"

    return True, ""


def validate_plantuml(code: str) -> tuple[bool, str]:
    """Проверяет PlantUML-диаграмму через plantuml.jar -tsyntax."""
    code = _extract_code(code, "puml")
    plantuml_jar = TOOLS.get("plantuml_jar")
    if not plantuml_jar or not Path(plantuml_jar).exists():
        return True, "plantuml.jar not found, skipping"

    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.puml', delete=False) as f:
            f.write(code)
            temp_path = f.name
        cmd = _get_cmd("plantuml_jar", "-tsyntax", temp_path)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=VALIDATION_TIMEOUT
        )
        os.unlink(temp_path)
        if result.returncode == 0:
            return True, ""
        else:
            return False, result.stderr.strip() or result.stdout.strip()
    except FileNotFoundError:
        return True, "java not installed, skipping"
    except Exception as e:
        return False, str(e)


def validate_gherkin(code: str) -> tuple[bool, str]:
    """Проверяет Gherkin через gherkin-lint + проверка наличия Scenario."""
    code = _extract_code(code, "feature")

    # Проверка на наличие хотя бы одного сценария
    if not re.search(r'Scenario\s*:', code, re.IGNORECASE):
        return False, "Отсутствует ключевое слово Scenario. Добавьте хотя бы один Scenario."

    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.feature', delete=False) as f:
            f.write(code)
            temp_path = f.name
        config_file = str(Path(__file__).parent.parent / ".gherkin-lintrc")
        cmd = _get_cmd("gherkin_lint", "-c", config_file, temp_path)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=VALIDATION_TIMEOUT
        )
        os.unlink(temp_path)
        if result.returncode == 0:
            return True, ""
        else:
            return False, result.stdout.strip() or result.stderr.strip()
    except FileNotFoundError:
        return True, "gherkin-lint not installed, skipping"
    except Exception as e:
        return False, str(e)


def validate_markdown(code: str) -> tuple[bool, str]:
    """Markdown: проверяем только на непустоту."""
    if not code.strip():
        return False, "Empty markdown content"
    return True, ""


# Словарь валидаторов
VALIDATORS = {
    "md": validate_markdown,
    "puml": validate_plantuml,
    "feature": validate_gherkin,
    "py": validate_python,
    "python": validate_python,
    "1c": None,
}
