"""Минимальный OpenAI-совместимый мок-сервер для тестов 1С-расширения.

Эмулирует POST /v1/chat/completions — возвращает резюме вида
"протокол изменений <дата-время ISO с секундами>" (текущее время на каждый запрос).
Слушает на 127.0.0.1:11434.

Дополнительно (R5.3, finding #29) пишет тела запросов в
logs/mock_llm_bodies.log (см. BODY_LOG/log_body) — ответы мока не меняются.
"""
import json
import os
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
# MOCK_LLM_PORT — порт экземпляра (по умолчанию 11434; второй экземпляр для
# теста ошибки LLM можно поднять на 11499, не трогая здоровый мок).
# MOCK_LLM_FAIL=1 — режим ошибки: POST /v1/chat/completions отвечает HTTP 500.
# MOCK_LLM_REQUIRE_AUTH=1 — требовать заголовок "Authorization: Bearer ..." на POST:
# без него отвечать HTTP 401 (тест неверного/пустого ключа).
PORT = int(os.environ.get("MOCK_LLM_PORT", "11434"))
FAIL_MODE = os.environ.get("MOCK_LLM_FAIL", "") == "1"
REQUIRE_AUTH = os.environ.get("MOCK_LLM_REQUIRE_AUTH", "") == "1"
# MOCK_LLM_TOKEN — валидный токен при REQUIRE_AUTH=1: значение ПОСЛЕ "Bearer "
# должно совпадать, иначе HTTP 401 (edge-таблица дизайна: ключ пустой/неверный -> 401).
MOCK_LLM_TOKEN = os.environ.get("MOCK_LLM_TOKEN", "valid-token")

# Per-request лог в отдельный файл (открывается/закрывается на каждую запись):
# stderr-лог мока открыт start_mocks.py на запись, и серверный код 1С при чтении
# получает «Ошибка совместного доступа» (тест 07-dedup меряет размер лога).
REQ_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "logs", "mock_llm_requests.log")

# R5.3 (finding #29): per-request лог ТЕЛ запросов (отдельный файл, append).
# Блок на запрос: строка-разделитель "=== BODY <момент> <path> ===" + тело
# (utf-8, errors=replace), до 4000 символов на запись. Нужен серверному коду
# 1С (тест 11-pii-chain): проверка, что в LLM уходит ОЧИЩЕННЫЙ от PII текст.
BODY_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "logs", "mock_llm_bodies.log")
BODY_LOG_LIMIT = 4000


def log_body(path, raw):
    """Append request body block to BODY_LOG (per-request, open/close per write)."""
    stamp = datetime.now().isoformat(timespec="seconds")
    text = raw.decode("utf-8", errors="replace")[:BODY_LOG_LIMIT]
    try:
        with open(BODY_LOG, "a", encoding="utf-8") as f:
            f.write("=== BODY %s %s ===\n" % (stamp, path))
            f.write(text.rstrip("\n"))
            f.write("\n")
    except OSError:
        pass


def summary():
    # "API разработанного сервиса": детерминированный префикс + текущая дата-время.
    return "протокол изменений " + datetime.now().isoformat(timespec="seconds")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        line = f"[mock-llm] {fmt % args}"
        sys.stderr.write(line + "\n")
        try:
            with open(REQ_LOG, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def do_GET(self):
        if self.path == "/api/tags":
            body = json.dumps({"models": [{"name": "mock-model"}]}).encode()
        else:
            body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if REQUIRE_AUTH:
            auth = self.headers.get("Authorization", "")
            token = auth[len("Bearer "):] if auth.startswith("Bearer ") else ""
            if not auth.startswith("Bearer ") or token != MOCK_LLM_TOKEN:
                body = json.dumps(
                    {"error": {"message": "mock LLM: missing/invalid bearer token",
                               "type": "invalid_request_error"}}
                ).encode("utf-8")
                self.send_response(401)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True
                return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        log_body(self.path, raw)
        try:
            req = json.loads(raw)
        except Exception:
            req = {}
        model = req.get("model", "mock-model")

        if FAIL_MODE:
            response = {"error": {"message": "mock LLM forced failure (MOCK_LLM_FAIL=1)",
                                  "type": "server_error"}}
            code = 500
        elif self.path == "/v1/chat/completions":
            response = {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "created": 1720000000,
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": summary()},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 60, "total_tokens": 160},
            }
            code = 200
        else:
            response = {"error": {"message": "Not found", "type": "invalid_request_error"}}
            code = 404

        body = json.dumps(response, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True


if __name__ == "__main__":
    try:
        with open(REQ_LOG, "a", encoding="utf-8") as f:
            f.write("=== mock-llm started ===\n")
    except OSError:
        pass
    server = HTTPServer((HOST, PORT), Handler)
    print(f"Mock OpenAI-compatible API on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()