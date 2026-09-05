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
import re
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORT = 8004

# Текст, который мок «очищенной» версии отдаёт 1С; из него расширение
# сформирует резюме через OpenAI-мок (11434).
CLEANED_MD = "# Договор (очищено от PII)\n\nСумма и условия обновлены.\n<PRIVATE_1>\n"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write("[mock-neuronir] %s\n" % (fmt % args))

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
    server = HTTPServer((HOST, PORT), Handler)
    print("Mock neuronir on http://%s:%d" % (HOST, PORT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
