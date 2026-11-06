"""Минимальный neuronir-мок для E2E-теста 1С-расширения (задача 14).

Реальный neuronir на 8004 отвечает на POST /api/v1/documents (без слэша) HTTP 307
(редирект на /api/v1/documents/), а модуль расширения ОчиститьФайл ждёт ровно 202.
Поэтому здесь поднят детерминированный мок с ровно теми тремя эндпоинтами,
которые вызывает ОчиститьФайл (см. src/cfe/.../НейроРезюмеСервер/Ext/Module.bsl):
  POST /api/v1/documents        -> 202 {"id": "<job>"}   (multipart, поле file)
  GET  /api/v1/documents/{id}   -> {"status": "completed"}
  GET  /api/v1/documents/{id}/download -> текст в markdown (200)
Слушает на 127.0.0.1:8004.

Дополнительно (R5.3, finding #29) пишет тела запросов в
logs/mock_neuronir_bodies.log (см. BODY_LOG/log_body) — ответы мока не меняются.
"""
import os
import re
import sys
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 8004

# Per-request лог в отдельный файл (открывается/закрывается на каждую запись).
# Нужен серверному коду 1С (тест 07-dedup): stderr-лог мока открыт
# start_mocks.py на запись, и 1С получает «Ошибка совместного доступа» при чтении.
REQ_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "logs", "mock_neuronir_requests.log")

# R5.3 (finding #29): per-request лог ТЕЛ запросов (отдельный файл, append).
# Блок на запрос: строка-разделитель "=== BODY <момент> <path> ===" + тело
# (utf-8, errors=replace), до 4000 символов на запись. Нужен серверному коду
# 1С (тест 11-pii-chain): проверка, что исходный PII уходит в neuronir.
BODY_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "logs", "mock_neuronir_bodies.log")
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

# Текст, который мок «очищенной» версии отдаёт 1С; из него расширение
# сформирует резюме через OpenAI-мок (11434).
CLEANED_MD = "# Договор (очищено от PII)\n\nСумма и условия обновлены.\n<PRIVATE_1>\n"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        line = "[mock-neuronir] %s" % (fmt % args)
        sys.stderr.write(line + "\n")
        try:
            with open(REQ_LOG, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def _send(self, code, obj):
        body = obj.encode("utf-8") if isinstance(obj, str) else obj
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8"
                         if body[:1] == b"{" else "text/markdown; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)  # multipart тело: логируем, ответу не мешает
        log_body(self.path, raw)
        if self.path.rstrip("/") == "/api/v1/documents":
            job = "nrnr-mock-" + str(uuid.uuid4())
            self._send(202, '{"id": "%s"}' % job)
        else:
            self._send(404, '{"detail": "Not Found"}')

    def do_GET(self):
        m = re.match(r"^/api/v1/documents/([^/]+)/download$", self.path)
        if m:
            self._send(200, CLEANED_MD)
            return
        m = re.match(r"^/api/v1/documents/([^/]+)$", self.path)
        if m:
            self._send(200, '{"status": "completed"}')
            return
        if self.path == "/api/v1/health":
            self._send(200, '{"status": "ok"}')
            return
        self._send(404, '{"detail": "Not Found"}')


if __name__ == "__main__":
    try:
        with open(REQ_LOG, "a", encoding="utf-8") as f:
            f.write("=== mock-neuronir started ===\n")
    except OSError:
        pass
    server = HTTPServer((HOST, PORT), Handler)
    print("Mock neuronir on http://%s:%d" % (HOST, PORT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
