import sys
import traceback
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv
from .executor import generate_and_refine, config as executor_config

from .router import classify, resolve_model
from .executor import call_model

load_dotenv("/srv/agent/.env")

app = FastAPI(title="Agent Forge")

class TaskRequest(BaseModel):
    prompt: str
    artifact_type: Optional[str] = "auto"
    force_cloud: bool = False

class TaskResponse(BaseModel):
    status: str
    content: str
    model_used: str

@app.post("/task", response_model=TaskResponse)
async def create_task(req: TaskRequest):
    artifact, complexity = classify(req.prompt, req.artifact_type)
    artifact_key = req.artifact_type or artifact.value

    if req.force_cloud:
        model_key = executor_config["roles"]["cloud"]["cheap"]
    else:
        model_key = resolve_model(artifact, complexity)

    messages = [{"role": "user", "content": req.prompt}]

    try:
        content, used_model = await generate_and_refine(
	    model_key=model_key,
	    artifact_type=artifact_key,   # <-- artifact_key должно быть определено
	    messages=messages,
	    config=executor_config
	)
    except Exception as e:
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)  # чтобы и в терминале было видно
        raise HTTPException(status_code=500, detail=f"Agent failed: {traceback.format_exc()}")

    return TaskResponse(
        status="ok",
        content=content,
        model_used=model_key,
    )

@app.get("/health")
async def health():
    return {"status": "ok"}
