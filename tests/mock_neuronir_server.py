"""Минимальный neuronir-мок для E2E-теста 1С-расширения (задача 14).

Реальный neuronir на 8004 отвечает на POST /api/v1/documents (без слэша) HTTP 307
(редирект на /api/v1/documents/), а модуль расширения ОчиститьФайл ждёт ровно 202.
Поэтому здесь поднят детерминированный мок с ровно теми тремя эндпоинтами,
которые вызывает ОчиститьФайл (см. src/cfe/.../НейроРезюмеСервер/Ext/Module.bsl):
  POST /api/v1/documents        -> 202 {"id": "<job>"}   (multipart, поле file)
  GET  /api/v1/documents/{id}   -> {"status": "completed"}
  GET  /api/v1/documents/{id}/download -> текст в markdown (200)
Слушает на 127.0.0.1:8004.
"""
import os
import re
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 8004

# Per-request лог в отдельный файл (открывается/закрывается на каждую запись).
# Нужен серверному коду 1С (тест 07-dedup): stderr-лог мока открыт
# start_mocks.py на запись, и 1С получает «Ошибка совместного доступа» при чтении.
REQ_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "logs", "mock_neuronir_requests.log")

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
        self.rfile.read(length)  # multipart тело нам не нужно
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
