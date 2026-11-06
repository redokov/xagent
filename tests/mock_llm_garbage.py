# -*- coding: utf-8 -*-
"""Garbage LLM mock: HTTP 200 с НЕВАЛИДНЫМ ответом OpenAI-совместимого API.

Используется AC-пробой task-04 (R2.4): валидация ответа LLM должна провалиться
и уйти в retry (transient), НЕ сохранить мусор в резюме.

Режим выбирается MOCK_GARBAGE_MODE:
  content-null (default) — choices[0].message.content = null
  content-nonstring      — content = 12345 (число вместо строки)
  no-choices             — ответ без поля choices
  no-message             — choices[0] без message
  ctrl-chars             — content с C0-символами (валидатор должен очистить)
  long-content           — content 12000 символов (валидатор должен обрезать до 8000)

Запуск: MOCK_GARBAGE_PORT=11488 python tests/mock_llm_garbage.py
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = int(os.environ.get("MOCK_GARBAGE_PORT", "11488"))
MODE = os.environ.get("MOCK_GARBAGE_MODE", "content-null")


def garbage_response():
    if MODE == "content-nonstring":
        return {"id": "g", "object": "chat.completion", "created": 0,
                "model": "mock", "choices": [{"message": {"content": 12345}}]}
    if MODE == "no-choices":
        return {"id": "g", "object": "chat.completion", "created": 0, "model": "mock"}
    if MODE == "no-message":
        return {"id": "g", "object": "chat.completion", "created": 0, "model": "mock",
                "choices": [{"finish_reason": "stop"}]}
    if MODE == "ctrl-chars":
        return {"id": "g", "object": "chat.completion", "created": 0, "model": "mock",
                "choices": [{"message": {"content": "ok\x01\x02резюме\x03"}}]}
    if MODE == "long-content":
        return {"id": "g", "object": "chat.completion", "created": 0, "model": "mock",
                "choices": [{"message": {"content": "x" * 12000}}]}
    return {"id": "g", "object": "chat.completion", "created": 0, "model": "mock",
            "choices": [{"message": {"content": None}}]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[mock-garbage] %s\n" % (fmt % args))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        body = json.dumps(garbage_response()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True


if __name__ == "__main__":
    sys.stderr.write("Garbage LLM mock on http://127.0.0.1:%d mode=%s\n" % (PORT, MODE))
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
