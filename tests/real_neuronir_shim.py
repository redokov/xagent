#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""real_neuronir_shim.py - shim on 8004 -> real neuronir on 8000 (night run).

Why it exists (night run 2026-10-02 setup). The 1C extension module
(NeuroResumeServer.ClearFile) talks to the neuronir API like this:

  POST /api/v1/documents        (NO trailing slash) -> expects 202 + {"id"}
  GET  /api/v1/documents/{id}   -> {"status": "completed"} (polls 120 times)
  GET  /api/v1/documents/{id}/download -> cleaned TEXT (module reads
                                          GetBodyAsString)

The real neuronir (C:/MyProjects/neurodoc, port 8000) differs in three ways
that would break the extension without any code change on the 1C side:

  1. POST /api/v1/documents (no slash) answers 307 redirect; the extension
     waits for exactly 202. The shim forwards to the slash URL upstream.
  2. Real PII cleanup (opf model, CPU) takes ~25 s per file (measured
     2026-10-02, contract_v1.docx). The extension polls status 120 times
     with NO sleep between polls (T3 removed Pause(); it relies on network
     latency of the mock, ~10-50 ms -> only ~5-10 s of budget). The shim
     sleeps STATUS_POLL_DELAY_S on every status poll, stretching the
     budget to 120 * 1.5 s = 180 s.
  3. For a .docx source the real neuronir returns a cleaned .docx (binary);
     the extension needs text. The shim injects the multipart field
     output_format=md on upload (documented neuronir API), so the download
     returns cleaned markdown text.

Endpoints (127.0.0.1:8004):
  POST /api/v1/documents[/]      -> upstream /api/v1/documents/ (+output_format=md)
  GET  /api/v1/documents/{id}    -> upstream same path, after STATUS_POLL_DELAY_S
  GET  /api/v1/documents/{id}/download -> upstream same path, no delay
  GET  /api/v1/health            -> upstream /api/v1/health

Usage:
  python tests/real_neuronir_shim.py           # upstream 127.0.0.1:8000
  NEURONIR_UPSTREAM=127.0.0.1:8010 python tests/real_neuronir_shim.py

Request log: tests/logs/night_shim.log (one line per request, upstream ms).
The real neuronir itself is expected to be started separately by the night
session (see RUN.md of C:/MyProjects/neurodoc).

PII hygiene (R4.1): the raw upload multipart may contain PII (.docx text),
so it is NEVER written to disk in the normal mode. A debug dump is available
only behind NEURONIR_DUMP=1, goes to a private temp file and is deleted in a
finally block of the request handler - no PII is left on disk.
"""
import http.client
import os
import re
import sys
import tempfile
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 8004
UPSTREAM_HOST, UPSTREAM_PORT = os.environ.get(
    "NEURONIR_UPSTREAM", "127.0.0.1:8000").rsplit(":", 1)
UPSTREAM_PORT = int(UPSTREAM_PORT)

STATUS_POLL_DELAY_S = 1.5   # 120 polls * 1.5 s = 180 s budget > ~30 s cleanup
FORWARD_TIMEOUT_S = 130

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIM_LOG = os.path.join(ROOT, "tests", "logs", "night_shim.log")

_re_doc = re.compile(r"^/api/v1/documents/([^/]+)$")
_re_dl = re.compile(r"^/api/v1/documents/([^/]+)/download$")
_re_post = re.compile(r"^/api/v1/documents/?$")


def shim_log(line):
    try:
        os.makedirs(os.path.dirname(SHIM_LOG), exist_ok=True)
        with open(SHIM_LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), line))
    except OSError:
        pass


def maybe_dump_multipart(body):
    """Debug dump of the raw multipart body (may contain PII!).

    R4.1: only when NEURONIR_DUMP=1; written to a private temp file
    (tempfile.mkstemp, owner-only permissions where supported). The CALLER
    MUST delete the returned path in a finally block. Returns path or None.
    """
    if os.environ.get("NEURONIR_DUMP") != "1":
        return None
    path = None
    try:
        fd, path = tempfile.mkstemp(prefix="night_shim_post_", suffix=".bin")
        with os.fdopen(fd, "wb") as f:
            f.write(body)
        try:
            os.chmod(path, 0o600)  # best effort, owner-only
        except OSError:
            pass
        shim_log("POST /api/v1/documents: PII dump %d bytes -> %s "
                 "(deleted after request)" % (len(body), path))
        return path
    except OSError as err:
        shim_log("POST /api/v1/documents: dump failed (%r)" % err)
        if path is not None:
            try:
                os.remove(path)
            except OSError:
                pass
        return None


def rebuild_multipart(body, content_type):
    """Rebuild the multipart body with proper CRLF separators (1C uses bare LF,
    which python_multipart on the real neuronir rejects with HTTP 400 - the
    mock never noticed because it discarded the body) and append an
    output_format=md part.

    body: raw bytes from the 1C extension; content_type: the header value
    with the boundary. Returns the rebuilt body bytes (CRLF multipart).
    """
    m = re.search(r'boundary="?([^";]+)"?', content_type or "")
    if not m:
        return body
    boundary = m.group(1).encode("ascii", "replace")
    b = b"--" + boundary
    part_sep = b"\n" + b + b"\n"          # 1C-style part separator (LF only)
    final_sep = b"\n" + b + b"--"          # 1C-style final boundary

    # Strip the leading delimiter: body starts with "--B\n"
    if not body.startswith(b + b"\n"):
        return body  # unexpected shape - pass through untouched
    rest = body[len(b) + 1:]

    fidx = rest.rfind(final_sep)
    if fidx < 0:
        return body  # no final boundary - pass through
    middle = rest[:fidx]

    # chunks are "headers\n\ncontent", separated by part_sep
    chunks = middle.split(part_sep)
    out = bytearray()
    for chunk in chunks:
        if not chunk:
            continue
        hdr_end = chunk.find(b"\n\n")
        if hdr_end < 0:
            return body  # malformed - pass through untouched
        headers = chunk[:hdr_end].replace(b"\n", b"\r\n")
        content = chunk[hdr_end + 2:]
        out += b + b"\r\n" + headers + b"\r\n\r\n" + content + b"\r\n"
    # append output_format=md so a .docx upload returns cleaned markdown text
    out += (b + b"\r\nContent-Disposition: form-data; name=\"output_format\"\r\n\r\nmd\r\n")
    out += b + b"--"
    return bytes(out)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # we do our own logging

    def _reply(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _forward(self, method, path, body=None, ctype=None, delay=0.0,
                 accept="application/json"):
        if delay:
            time.sleep(delay)
        t0 = time.monotonic()
        conn = http.client.HTTPConnection(UPSTREAM_HOST, UPSTREAM_PORT,
                                          timeout=FORWARD_TIMEOUT_S)
        headers = {}
        if accept:
            headers["Accept"] = accept
        if ctype:
            headers["Content-Type"] = ctype
        try:
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            rctype = resp.getheader("Content-Type", "application/octet-stream")
            self._reply(resp.status, data, rctype)
            shim_log("%s %s -> %d (%d bytes, %.1fs)"
                     % (method, path, resp.status, len(data),
                        time.monotonic() - t0))
        except OSError as err:
            self._reply(502, ('{"detail": "upstream unreachable: %s"}'
                              % type(err).__name__).encode("ascii"),
                        "application/json; charset=utf-8")
            shim_log("%s %s -> 502 (%r)" % (method, path, err))
        finally:
            conn.close()

    def do_GET(self):
        if self.path == "/api/v1/health":
            self._forward("GET", "/api/v1/health")
            return
        if _re_dl.match(self.path):
            # download: no delay, extension already waited in the poll loop.
            # Accept must NOT be application/json - the real neuronir answers
            # a JSON+base64 envelope for that Accept, while the extension
            # reads the raw body as text. "*/*" -> binary file branch.
            self._forward("GET", self.path, accept="*/*")
            return
        if _re_doc.match(self.path):
            # status poll: pace the extension's 120-poll no-sleep loop
            self._forward("GET", self.path, delay=STATUS_POLL_DELAY_S)
            return
        self._reply(404, b'{"detail": "Not Found"}',
                    "application/json; charset=utf-8")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        if _re_post.match(self.path):
            ctype = self.headers.get("Content-Type", "")
            # Debug dump of the raw multipart (PII!) - only behind
            # NEURONIR_DUMP=1, to a temp file, guaranteed delete in finally.
            dump_path = maybe_dump_multipart(body)
            try:
                body = rebuild_multipart(body, ctype)
                # upstream wants the trailing-slash URL; extension posts
                # without it and would get a 307 (mock exists for the same
                # reason, see tests/mock_neuronir_server.py).
                self._forward("POST", "/api/v1/documents/", body=body,
                              ctype=ctype)
            finally:
                if dump_path is not None:
                    try:
                        os.remove(dump_path)
                    except OSError:
                        pass
            return
        self._reply(404, b'{"detail": "Not Found"}',
                    "application/json; charset=utf-8")


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("Real-neuronir shim on http://%s:%d -> %s:%d (poll delay %.1fs)"
          % (HOST, PORT, UPSTREAM_HOST, UPSTREAM_PORT, STATUS_POLL_DELAY_S),
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
