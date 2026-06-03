import sys
import traceback
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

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
    
    if req.force_cloud:
        model_key = "bothub/gpt-4.1-mini"
    else:
        model_key = resolve_model(artifact, complexity)

    messages = [{"role": "user", "content": req.prompt}]

    try:
        content = await call_model(model_key, messages)
    except Exception as e:
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)  # чтобы и в терминале было видно
        raise HTTPException(status_code=500, detail=f"LLM call failed: {tb}")

    return TaskResponse(
        status="ok",
        content=content,
        model_used=model_key,
    )

@app.get("/health")
async def health():
    return {"status": "ok"}
