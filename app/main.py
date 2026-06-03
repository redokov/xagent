import os
import sys
import uuid
import traceback
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict
from dotenv import load_dotenv

from .router import classify, resolve_model
from .executor import generate_and_refine, config as executor_config

load_dotenv("/srv/agent/.env")

app = FastAPI(title="Agent Forge")

# --------------- Модели данных ---------------

class TaskRequest(BaseModel):
    prompt: str
    artifact_type: Optional[str] = "auto"   # py, puml, feature, md, 1c, eepc
    force_cloud: bool = False
    context: Optional[Dict[str, str]] = None  # например, {"style": "eepc"}

class TaskResponse(BaseModel):
    status: str
    content: str
    model_used: str

# --------------- Хранилище асинхронных задач (в памяти) ---------------

tasks: Dict[str, dict] = {}

# --------------- Вспомогательные функции ---------------

def _build_prompt(req: TaskRequest) -> str:
    """Формирует окончательный промпт с учётом контекста."""
    prompt = req.prompt
    if req.context and req.context.get("style") == "eepc":
        eepc_rules = (
            "Строго соблюдай нотацию eEPC (extended Event-Driven Process Chain):\n"
            "- Функции обозначаются прямоугольниками со скруглёнными углами, события — шестиугольниками, "
            "логические операторы — кругами (AND, OR, XOR).\n"
            "- Каждая функция должна иметь минимум одно входящее и одно исходящее событие.\n"
            "- Не используй другие типы диаграмм PlantUML (например, class, sequence) для процесса.\n"
            "- Диаграмма должна начинаться с @startuml и заканчиваться @enduml, используй синтаксис PlantUML для активности (activity diagram), "
            "но с элементами в стиле eEPC.\n"
        )
        prompt = f"{eepc_rules}\n\nЗадача: {prompt}"
    return prompt

async def _execute_and_store(task_id: str, model_key: str, artifact_key: str, messages: list):
    """Фоновая задача для асинхронного выполнения."""
    try:
        content, used_model = await generate_and_refine(
            model_key=model_key,
            artifact_type=artifact_key,
            messages=messages,
            config=executor_config
        )
        tasks[task_id] = {"status": "completed", "content": content, "model_used": used_model}
    except Exception as e:
        tasks[task_id] = {"status": "failed", "error": str(e), "traceback": traceback.format_exc()}

# --------------- Эндпоинты ---------------

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/task", response_model=TaskResponse)
async def create_task(req: TaskRequest):
    # Классификация запроса
    artifact, complexity = classify(req.prompt, req.artifact_type)
    artifact_key = req.artifact_type or artifact.value

    # Выбор модели
    if req.force_cloud:
        model_key = executor_config["roles"]["cloud"]["cheap"]
    else:
        model_key = resolve_model(artifact, complexity)

    # Сборка сообщений с учётом eEPC и другого контекста
    final_prompt = _build_prompt(req)
    messages = [{"role": "user", "content": final_prompt}]

    # Выполнение с циклом автоисправления
    try:
        content, used_model = await generate_and_refine(
            model_key=model_key,
            artifact_type=artifact_key,
            messages=messages,
            config=executor_config
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent failed: {traceback.format_exc()}")

    return TaskResponse(
        status="ok",
        content=content,
        model_used=used_model,
    )

@app.post("/task/async")
async def create_task_async(req: TaskRequest, background_tasks: BackgroundTasks):
    # Аналогичная классификация и выбор модели
    artifact, complexity = classify(req.prompt, req.artifact_type)
    artifact_key = req.artifact_type or artifact.value

    if req.force_cloud:
        model_key = executor_config["roles"]["cloud"]["cheap"]
    else:
        model_key = resolve_model(artifact, complexity)

    final_prompt = _build_prompt(req)
    messages = [{"role": "user", "content": final_prompt}]

    task_id = str(uuid.uuid4())
    tasks[task_id] = {"status": "running"}

    background_tasks.add_task(_execute_and_store, task_id, model_key, artifact_key, messages)
    return {"task_id": task_id, "status": "running"}

@app.get("/task/{task_id}")
async def get_task_result(task_id: str):
    task = tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
import os
import sys
import uuid
import traceback
from pathlib import Path
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict
from dotenv import load_dotenv

from .router import classify, resolve_model
from .executor import generate_and_refine, config as executor_config

load_dotenv("/srv/agent/.env")

# --------------- Загрузка системного промта eEPC ---------------
EEPROM_SYSTEM_PROMPT = ""
eepc_prompt_path = Path(__file__).parent.parent / "prompts" / "eepc_system_prompt.md"
if eepc_prompt_path.exists():
    with open(eepc_prompt_path, "r", encoding="utf-8") as f:
        EEPROM_SYSTEM_PROMPT = f.read()
else:
    print(f"WARNING: eEPC system prompt file not found at {eepc_prompt_path}", file=sys.stderr)

app = FastAPI(title="Agent Forge")

# --------------- Модели данных ---------------

class TaskRequest(BaseModel):
    prompt: str
    artifact_type: Optional[str] = "auto"   # py, puml, feature, md, 1c, eepc (как отдельный тип не используется, но контекст eepc через puml)
    force_cloud: bool = False
    context: Optional[Dict[str, str]] = None  # например, {"style": "eepc"}

class TaskResponse(BaseModel):
    status: str
    content: str
    model_used: str

# --------------- Хранилище асинхронных задач (в памяти) ---------------

tasks: Dict[str, dict] = {}

# --------------- Вспомогательные функции ---------------

def _prepare_messages(req: TaskRequest) -> list[dict]:
    """Формирует список сообщений для LLM с учётом контекста."""
    messages = []
    if req.context and req.context.get("style") == "eepc":
        if EEPROM_SYSTEM_PROMPT:
            messages.append({"role": "system", "content": EEPROM_SYSTEM_PROMPT})
        else:
            # fallback на упрощённые правила, если файл не загружен
            messages.append({"role": "system", "content": "Следуй нотации eEPC с PlantUML."})
    messages.append({"role": "user", "content": req.prompt})
    return messages

async def _execute_and_store(task_id: str, model_key: str, artifact_key: str, messages: list):
    """Фоновая задача для асинхронного выполнения."""
    try:
        content, used_model = await generate_and_refine(
            model_key=model_key,
            artifact_type=artifact_key,
            messages=messages,
            config=executor_config
        )
        tasks[task_id] = {"status": "completed", "content": content, "model_used": used_model}
    except Exception as e:
        tasks[task_id] = {"status": "failed", "error": str(e), "traceback": traceback.format_exc()}

# --------------- Эндпоинты ---------------

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/task", response_model=TaskResponse)
async def create_task(req: TaskRequest):
    # Классификация запроса
    artifact, complexity = classify(req.prompt, req.artifact_type)
    artifact_key = req.artifact_type or artifact.value

    # Выбор модели
    if req.force_cloud:
        model_key = executor_config["roles"]["cloud"]["cheap"]
    else:
        model_key = resolve_model(artifact, complexity)

    # Сборка сообщений (с учётом eEPC)
    messages = _prepare_messages(req)

    # Выполнение с циклом автоисправления
    try:
        content, used_model = await generate_and_refine(
            model_key=model_key,
            artifact_type=artifact_key,
            messages=messages,
            config=executor_config
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent failed: {traceback.format_exc()}")

    return TaskResponse(
        status="ok",
        content=content,
        model_used=used_model,
    )

@app.post("/task/async")
async def create_task_async(req: TaskRequest, background_tasks: BackgroundTasks):
    # Аналогичная классификация и выбор модели
    artifact, complexity = classify(req.prompt, req.artifact_type)
    artifact_key = req.artifact_type or artifact.value

    if req.force_cloud:
        model_key = executor_config["roles"]["cloud"]["cheap"]
    else:
        model_key = resolve_model(artifact, complexity)

    messages = _prepare_messages(req)

    task_id = str(uuid.uuid4())
    tasks[task_id] = {"status": "running"}

    background_tasks.add_task(_execute_and_store, task_id, model_key, artifact_key, messages)
    return {"task_id": task_id, "status": "running"}

@app.get("/task/{task_id}")
async def get_task_result(task_id: str):
    task = tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
