#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""start_mocks.py - start test mock servers (task 18, docs/tasks/task-18-mocks-infra.md).

Starts tests/mock_llm_server.py (127.0.0.1:11434) and
tests/mock_neuronir_server.py (127.0.0.1:8004) as child processes, then
verifies health via POST (never GET):

  LLM      POST /v1/chat/completions -> 200, content starts with the Cyrillic
           prefix "protokol izmeneniy " (built from \\u-codes, byte-verified;
           the source file itself is ASCII-only).
  neuronir POST /api/v1/documents/   -> 202, JSON body has non-empty "id".

Idempotent: if a port is already open and the service on it passes the health
check, that mock is NOT started again. If a port is open but health fails,
that is an infrastructure error (foreign process on the port): exit 2. The
foreign process is NEVER killed (use scripts/stop_mocks.py for mocks), but
every mock started by THIS invocation is rolled back (R4.2: no partially
started mocks left behind on any failure).

Per-mock output: tests/logs/mock_<name>_stdout.log and mock_<name>_stderr.log
(append mode; the mock servers write their request log to stderr).

Usage (from the project root):
    python scripts/start_mocks.py

Exit codes:
    0  both mocks alive (started now or already healthy)
    1  a mock was started but did not become healthy within the timeout
       (all mocks started by this invocation are stopped first)
    2  a port is occupied by a process that is not our mock (that process is
       not killed; mocks started by this invocation are stopped first)
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "tests", "logs")
PID_FILE = os.path.join(LOG_DIR, "mocks.pids")

HOST = "127.0.0.1"
START_TIMEOUT_S = 20.0
POLL_S = 0.25
HTTP_TIMEOUT_S = 8.0

# Cyrillic prefix of every mock summary answer: "protokol izmeneniy "
# (ASCII-only source: built from code points, byte-verified against the
# \\u-escape literal - same convention as scripts/wrap/load_cfe.py).
_PREFIX = (
    chr(0x43F) + chr(0x440) + chr(0x43E) + chr(0x442) + chr(0x43E) + chr(0x43A)
    + chr(0x43E) + chr(0x43B) + " "
    + chr(0x438) + chr(0x437) + chr(0x43C) + chr(0x435) + chr(0x43D)
    + chr(0x435) + chr(0x43D) + chr(0x438) + chr(0x439) + " "
)
assert _PREFIX == (
    "\u043f\u0440\u043e\u0442\u043e\u043a\u043e\u043b "
    "\u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0439 "), (
    "summary prefix byte-verify failed: %s" % _PREFIX.encode("utf-8"))


class InfraError(Exception):
    """Port occupied by a process that is not our mock."""


def port_open(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        s.connect((HOST, port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def http_post(url, body, headers, timeout=HTTP_TIMEOUT_S):
    """POST -> (status, body_bytes). Raises on transport errors."""
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def health_llm():
    """POST /v1/chat/completions -> 200 and content prefix OK."""
    payload = json.dumps({
        "model": "mock-model",
        "messages": [{"role": "user", "content": "health"}],
    }).encode("utf-8")
    status, body = http_post(
        "http://%s:%d/v1/chat/completions" % (HOST, 11434), payload,
        {"Content-Type": "application/json"})
    if status != 200:
        return False, "HTTP %s" % status
    data = json.loads(body.decode("utf-8", "replace"))
    content = data["choices"][0]["message"]["content"]
    ok = content.encode("utf-8").startswith(_PREFIX.encode("utf-8"))
    return ok, "content prefix %s" % ("OK" if ok else "MISMATCH")


def health_neuronir():
    """POST /api/v1/documents/ (trailing slash, real-FastAPI contract) -> 202 + id."""
    boundary = "MockHealthBoundary7c1f"
    mp = (
        "--%s\r\nContent-Disposition: form-data; name=\"file\"; "
        "filename=\"health.txt\"\r\nContent-Type: text/plain\r\n\r\nhealth\r\n"
        "--%s--\r\n" % (boundary, boundary)
    ).encode("ascii")
    status, body = http_post(
        "http://%s:%d/api/v1/documents/" % (HOST, 8004), mp,
        {"Content-Type": "multipart/form-data; boundary=" + boundary})
    if status != 202:
        return False, "HTTP %s" % status
    data = json.loads(body.decode("utf-8", "replace"))
    job_id = data.get("id")
    return bool(job_id), "202 id=%s" % ("OK" if job_id else "MISSING")


MOCKS = [
    {"name": "llm", "port": 11434,
     "script": os.path.join("tests", "mock_llm_server.py"),
     "health": health_llm},
    {"name": "neuronir", "port": 8004,
     "script": os.path.join("tests", "mock_neuronir_server.py"),
     "health": health_neuronir},
]


def start_mock(mock):
    """Start one mock and wait until healthy. Returns the Popen object."""
    script = os.path.join(ROOT, mock["script"])
    out_path = os.path.join(LOG_DIR, "mock_%s_stdout.log" % mock["name"])
    err_path = os.path.join(LOG_DIR, "mock_%s_stderr.log" % mock["name"])
    with open(out_path, "ab") as out_f, open(err_path, "ab") as err_f:
        flags = 0
        if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP"):
            flags |= subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen(
            [sys.executable, script],
            stdout=out_f, stderr=err_f, stdin=subprocess.DEVNULL,
            cwd=ROOT, creationflags=flags)
    deadline = time.monotonic() + START_TIMEOUT_S
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(
                "mock %s exited immediately (rc=%s), see %s"
                % (mock["name"], proc.returncode, err_path))
        try:
            ok, why = mock["health"]()
        except (OSError, ValueError) as err:
            ok, why = False, repr(err)
        if ok:
            return proc
        time.sleep(POLL_S)
    proc.kill()
    # R4.2: after kill() always wait() - no zombies / no held ports.
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
            proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass
    raise RuntimeError(
        "mock %s did not become healthy in %.0fs (%s); process killed, see %s"
        % (mock["name"], START_TIMEOUT_S, why, err_path))


def stop_all(procs):
    """Stop every mock process started by THIS invocation (R4.2):
    kill() + wait(5); one more kill()+wait(5) if the first wait timed out."""
    for proc in procs:
        if proc.poll() is not None:
            continue  # already exited
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
                proc.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    pids = {}
    started = []   # [(name, Popen)] started by THIS invocation
    success = False
    try:
        for mock in MOCKS:
            name = mock["name"]
            if not port_open(mock["port"]):
                try:
                    proc = start_mock(mock)
                except InfraError:
                    raise
                except RuntimeError as err:
                    print("START_MOCKS_FAIL [%s] %s" % (name, err))
                    return 1
                pids[name] = proc.pid
                started.append((name, proc))
                print("[%s] started %s (PID %s) -> mock_%s_stdout.log"
                      % (name, mock["script"], proc.pid, name))
            else:
                try:
                    ok, why = mock["health"]()
                except (OSError, ValueError) as err:
                    ok, why = False, repr(err)
                if not ok:
                    print("START_MOCKS_FAIL [%s] port %d is occupied, but health "
                          "check failed (%s) - foreign process; refusing to start "
                          "or kill anything (exit 2)" % (name, mock["port"], why))
                    return 2
                pids[name] = None  # healthy but pre-existing: pid unknown here
                print("[%s] port %d already open, health OK (%s) - not duplicating"
                      % (name, mock["port"], why))

        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(json.dumps({"pids": pids,
                                "started": [n for n, _ in started]},
                               sort_keys=True) + "\n")
        success = True
    finally:
        # R4.2: on ANY failure stop every process this invocation started
        # (a foreign port occupant is never touched).
        if not success and started:
            stop_all([proc for _, proc in started])
            print("START_MOCKS: rolled back %d mock(s) started by this run: %s"
                  % (len(started), ", ".join(n for n, _ in started)))
    print("START_MOCKS_OK llm_pid=%s neuronir_pid=%s"
          % (pids["llm"], pids["neuronir"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
