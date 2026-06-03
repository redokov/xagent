from enum import Enum

class ArtifactType(Enum):
    MARKDOWN = "md"
    PLANTUML = "puml"
    GHERKIN = "feature"
    PYTHON = "py"
    CODE_1C = "1c"
    REVIEW = "review"

class Complexity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

COMPLEX_KEYWORDS = [
    "архитектура", "интеграция", "сложн", "рефакторинг",
    "оптимиз", "ванесса", "1с", "1c", "большой",
]

def classify(prompt: str, artifact_hint: str = None) -> tuple[ArtifactType, Complexity]:
    prompt_lower = prompt.lower()

    if artifact_hint:
        try:
            artifact = ArtifactType(artifact_hint)
        except ValueError:
            artifact = ArtifactType.MARKDOWN
    else:
        if any(kw in prompt_lower for kw in ["1с", "1c", "предприятие", "bsl"]):
            artifact = ArtifactType.CODE_1C
        elif any(kw in prompt_lower for kw in ["plantuml", "puml", "eepc", "диаграм"]):
            artifact = ArtifactType.PLANTUML
        elif any(kw in prompt_lower for kw in ["gherkin", "feature", "сценарий", "приёмк"]):
            artifact = ArtifactType.GHERKIN
        elif any(kw in prompt_lower for kw in ["python", "скрипт", "код"]):
            artifact = ArtifactType.PYTHON
        else:
            artifact = ArtifactType.MARKDOWN

    if any(kw in prompt_lower for kw in COMPLEX_KEYWORDS) or len(prompt) > 4000:
        complexity = Complexity.HIGH
    elif len(prompt) > 1000:
        complexity = Complexity.MEDIUM
    else:
        complexity = Complexity.LOW

    return artifact, complexity

def resolve_model(artifact: ArtifactType, complexity: Complexity) -> str:
    import yaml
    from pathlib import Path
    config_path = Path(__file__).parent.parent / "config.yaml"
    with open(config_path) as f:
        config = yaml.safe_load(f)

    artifact_key = artifact.value
    if artifact_key in config["routing"]["always_cloud_for"]:
        role = config["routing"]["rules"][artifact_key][complexity.value]
    else:
        rules = config["routing"]["rules"].get(artifact_key, {})
        role = rules.get(complexity.value, "local.general")

    parts = role.split(".")
    return config["roles"][parts[0]][parts[1]]
