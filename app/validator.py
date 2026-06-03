import subprocess
import tempfile
import os
from pathlib import Path
import yaml

# Загружаем конфиг (используем путь относительно этого файла)
config_path = Path(__file__).parent.parent / "config.yaml"
with open(config_path) as f:
    config = yaml.safe_load(f)

TOOLS = config.get("tools", {})
VALIDATION_TIMEOUT = TOOLS.get("validation_timeout", 30)

def _get_cmd(tool_name: str, *args: str) -> list[str]:
    """Возвращает список для subprocess с учётом настройки инструмента."""
    tool = TOOLS.get(tool_name, tool_name)
    if tool_name == "plantuml_jar":
        # Для plantuml особый случай: java -jar путь
        java = TOOLS.get("java", "java")
        return [java, "-jar", tool] + list(args)
    return [tool] + list(args)

def validate_python(code: str) -> tuple[bool, str]:
    """Проверяет Python-код через ruff. Возвращает (успех, ошибка)."""
    cmd = _get_cmd("ruff", "check", "--quiet", "--stdin-filename", "temp.py", "-")
    try:
        result = subprocess.run(
            cmd,
            input=code,
            capture_output=True,
            text=True,
            timeout=VALIDATION_TIMEOUT
        )
        if result.returncode == 0 and not result.stderr:
            return True, ""
        if result.stderr.strip():
            return False, result.stderr.strip()
        return True, ""
    except FileNotFoundError:
        return True, f"{cmd[0]} not installed, skipping"
    except Exception as e:
        return False, str(e)

def validate_plantuml(code: str) -> tuple[bool, str]:
    """Проверяет PlantUML-диаграмму через plantuml.jar -tsyntax."""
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
    """Проверяет Gherkin через gherkin-lint."""
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.feature', delete=False) as f:
            f.write(code)
            temp_path = f.name
        cmd = _get_cmd("gherkin_lint", temp_path)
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

VALIDATORS = {
    "md": validate_markdown,
    "puml": validate_plantuml,
    "feature": validate_gherkin,
    "py": validate_python,
    "python": validate_python,
    "1c": None,
}
