#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wormsoft_proxy.py - local OpenAI-compatible proxy -> wormsoft (night run).

Why it exists (night run 2026-10-02 setup):
  1. The 1C extension builds its request path as a hardcoded
     "/v1/chat/completions" on the host from the NeuronirURL/OpenAIURL
     constant. WormSoft lives at https://ai.wormsoft.ru/api/gpt/v1/...,
     unreachable with that hardcoded path. The proxy keeps the local
     127.0.0.1:11500/v1 contract.
  2. wormsoft qwen/qwen3.8:27b enables "thinking" by default: the module
     sends max_tokens=1000, the reasoning field eats the whole budget and
     message.content comes back null (empty summary). Injecting
     chat_template_kwargs {"enable_thinking": false} fixes it (verified
     2026-10-02: content non-null, finish=stop).
  3. The extension sends Authorization: Bearer ollama; the proxy replaces
     it with the real WormSoft key.

Listens on 127.0.0.1:11500:
  POST /v1/chat/completions  -> forwarded to wormsoft with the fixes above
  GET  /health               -> {"status": "ok"} (infra check)

Usage:
  python tests/wormsoft_proxy.py            # key from ~/.pi/agent/auth.json
  WORMSOFT_KEY=... python tests/wormsoft_proxy.py

Usage log (one line per forwarded call, for credit monitoring):
  tests/logs/wormsoft_usage.log
  format: ISO-ts model prompt_tokens completion_tokens total_tokens content_chars

Exit codes: none - serves until killed (night session manages lifecycle).
"""
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"
PORT = 11500
UPSTREAM = "https://ai.wormsoft.ru/api/gpt/v1/chat/completions"
FORWARD_TIMEOUT_S = 240  # module-side HTTP timeout is 120 s; leave headroom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USAGE_LOG = os.path.join(ROOT, "tests", "logs", "wormsoft_usage.log")


def load_key():
    env_key = os.environ.get("WORMSOFT_KEY")
    if env_key:
        return env_key.strip()
    auth_path = os.path.join(os.path.expanduser("~"),
                             ".pi", "agent", "auth.json")
    try:
        with open(auth_path, "r", encoding="utf-8") as f:
            return json.load(f)["wormsoft"]["key"]
    except Exception as err:
        sys.stderr.write("[wormsoft-proxy] cannot load key: %r\n" % (err,))
        sys.exit(1)


KEY = load_key()
SSL_CTX = ssl.create_default_context()


def log_usage(model, usage, content_chars):
    try:
        line = "%s %s %s %s %s %s\n" % (
            time.strftime("%Y-%m-%dT%H:%M:%S"),
            model, usage.get("prompt_tokens"), usage.get("completion_tokens"),
            usage.get("total_tokens"), content_chars)
        os.makedirs(os.path.dirname(USAGE_LOG), exist_ok=True)
        with open(USAGE_LOG, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError as err:
        sys.stderr.write("[wormsoft-proxy] usage log write failed: %r\n" % (err,))


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[wormsoft-proxy] %s\n" % (fmt % args))

    def _reply(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._reply(200, '{"status": "ok", "upstream": "wormsoft"}')
        else:
            self._reply(404, '{"detail": "Not Found"}')

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            self._reply(404, '{"detail": "Not Found"}')
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._reply(400, '{"detail": "body is not valid JSON"}')
            return

        # Fix 2: disable qwen thinking so message.content is not starved
        # by the reasoning field under the module's max_tokens=1000.
        ctk = payload.get("chat_template_kwargs")
        if not isinstance(ctk, dict):
            ctk = {}
        ctk.setdefault("enable_thinking", False)
        payload["chat_template_kwargs"] = ctk

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(UPSTREAM, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        # Fix 3: real key instead of the "ollama" placeholder.
        req.add_header("Authorization", "Bearer " + KEY)
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=FORWARD_TIMEOUT_S,
                                         context=SSL_CTX) as resp:
                body = resp.read()
                self._reply(resp.status, body)
        except urllib.error.HTTPError as err:
            body = err.read()
            self.log_message("upstream HTTP %s", err.code)
            self._reply(err.code, body)
            return
        except OSError as err:
            self.log_message("upstream transport error: %r", err)
            self._reply(502, '{"detail": "upstream unreachable: %s"}'
                        % type(err).__name__)
            return

        # Usage log (credit monitoring).
        try:
            parsed = json.loads(body.decode("utf-8", "replace"))
            usage = parsed.get("usage") or {}
            choices = parsed.get("choices") or []
            content_chars = 0
            if choices:
                content = (choices[0].get("message") or {}).get("content")
                content_chars = len(content or "")
            if content_chars == 0:
                self.log_message("WARNING: empty content, model=%s",
                                 payload.get("model"))
            log_usage(parsed.get("model", payload.get("model", "?")),
                      usage, content_chars)
            self.log_message("fwd ok: %d bytes, %.1fs",
                             len(body), time.monotonic() - t0)
        except (ValueError, OSError):
            pass


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("WormSoft proxy on http://%s:%d (upstream %s)"
          % (HOST, PORT, UPSTREAM), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
