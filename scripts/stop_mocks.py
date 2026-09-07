#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stop_mocks.py - stop ONLY the test mock servers (task 18).

Kills python processes whose command line contains the mock script paths
("tests\\mock_llm_server.py" / "tests\\mock_neuronir_server.py", any slash
style, case-insensitive). Everything else - proxies, uvicorn, 1C, editors -
is NEVER touched: processes with an unreadable/empty command line are
skipped and reported, not killed. No taskkill confirmation prompts are used
or needed (taskkill /F is non-interactive).

Enumeration: PowerShell Get-CimInstance Win32_Process (name python.exe or
pythonw.exe), called with a subprocess argv LIST (no shell interpolation),
UTF-8 output. Killing: taskkill /PID <pid> /F.

Usage (from the project root):
    python scripts/stop_mocks.py

Exit codes:
    0  no mock processes remain (killed now, or there were none)
    1  some mock process survived (kill failed or cmdline unreadable)
"""

import json
import os
import socket
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "127.0.0.1"

# Match tokens (lowercase, backslash-normalized): relative form used by
# manual/nohup starts AND absolute form under this project's root.
MOCK_SCRIPTS = ("mock_llm_server.py", "mock_neuronir_server.py")
REL_TOKENS = tuple("tests\\" + s for s in MOCK_SCRIPTS)
ABS_TOKENS = tuple(
    os.path.join(ROOT, "tests", s).replace("/", "\\").lower() for s in MOCK_SCRIPTS)

PS_ENUM = (
    "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
    "$r = Get-CimInstance Win32_Process -Filter "
    "\"Name='python.exe' OR Name='pythonw.exe'\" | "
    "Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress; "
    "if ($null -eq $r) { '[]' } else { $r }"
)


def normalize(cmdline):
    return (cmdline or "").replace("/", "\\").lower()


def is_mock_process(cmdline):
    cl = normalize(cmdline)
    if not cl:
        return False  # unreadable cmdline -> never kill
    for token in REL_TOKENS + ABS_TOKENS:
        if token in cl:
            return True
    return False


def list_python_processes():
    p = subprocess.run(
        ["powershell", "-NoProfile", "-Command", PS_ENUM],
        shell=False, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60)
    if p.returncode != 0:
        print("WARN: process enumeration failed (rc=%s): %s"
              % (p.returncode, (p.stderr or "").strip()[:200]))
        return []
    raw = (p.stdout or "").strip()
    if not raw or raw == "[]":
        return []
    data = json.loads(raw)
    if isinstance(data, dict):  # single object -> list of one
        data = [data]
    return [(int(d["ProcessId"]), d.get("CommandLine") or "") for d in data]


def kill_pid(pid):
    p = subprocess.run(
        ["taskkill", "/PID", str(pid), "/F"],
        shell=False, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30)
    out = ((p.stdout or "") + (p.stderr or "")).strip().replace("\n", " | ")
    return p.returncode == 0, out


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


def main():
    procs = list_python_processes()
    targets = [(pid, cl) for pid, cl in procs if is_mock_process(cl)]
    # defensive report: cmdline mentions a mock script but did not match
    # the kill rule -> report it, never kill it
    skipped = [(pid, cl) for pid, cl in procs
               if not is_mock_process(cl)
               and any(s in normalize(cl) for s in MOCK_SCRIPTS)]

    if not targets:
        print("STOP_MOCKS_OK no mock processes found (scanned %d python "
              "processes)" % len(procs))
    for pid, cl in targets:
        ok, out = kill_pid(pid)
        label = "killed" if ok else "KILL FAILED"
        print("[%s] PID %s: %s (%s)" % (label, pid, cl.strip(), out))
        if not ok:
            return 1

    # wait briefly and re-verify that no mock process survived
    time.sleep(1.0)
    procs = list_python_processes()
    survivors = [pid for pid, cl in procs if is_mock_process(cl)]
    if survivors:
        print("STOP_MOCKS_FAIL mock processes still alive: %s" % survivors)
        return 1

    for port in (11434, 8004):
        print("port %d: %s" % (port, "still OPEN" if port_open(port)
                               else "closed"))
    if skipped:  # defensive: mock-script basename outside our match rule
        for pid, cl in skipped:
            print("[skipped] PID %s cmdline=%r (does not match kill rule; "
                  "not touched)" % (pid, cl))
    print("STOP_MOCKS_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
