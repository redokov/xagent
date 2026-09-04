#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_cfe.py — W1 wrap: run scripts/pre_load_validate.py as a subprocess.

Usage (from the project root):
    python3 scripts/wrap/validate_cfe.py [--dry-run]

Exit codes:
    0  validation OK
    1  validation errors (the validator exited with 1)
    4  could not run the validator (timeout -> killed, or spawn failure)

Frame (W1 ТЗ):
    - JSONL log: tests/logs/validate_cfe-<UTC-timestamp>.log
      entry: {"ts": ..., "level": ..., "msg": ..., "data": {...}}
    - the validator's stdout is printed (per spec), plus a final OK/FAIL line
    - subprocess.run(argv, shell=False, capture_output=True, text=True,
      encoding='utf-8', errors='replace'); timeout 180 s ("остальное")
    - no .cmd/.ps1, no inline Cyrillic in literals (ASCII-only source)
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATOR = os.path.join(ROOT, "scripts", "pre_load_validate.py")
LOG_DIR = os.path.join(ROOT, "tests", "logs")

TIMEOUT_VALIDATE = 180  # seconds, W1: 180 s for everything except the load passes


def _log_path():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    return os.path.join(LOG_DIR, "validate_cfe-%s.log" % ts)


def _make_logger(path):
    def log(level, msg, **data):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "msg": msg,
            "data": data,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return log


def build_argv():
    """argv for the validator subprocess (absolute paths, no shell)."""
    return [sys.executable, VALIDATOR]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    os.chdir(ROOT)  # W1: subprocess runs with cwd = project root
    log_path = _log_path()
    log = _make_logger(log_path)

    child_argv = build_argv()

    if "--dry-run" in argv:
        log("info", "dry-run", argv=child_argv, cwd=ROOT)
        # ensure_ascii=True: keep the JSON pure ASCII so it survives any pipe/console codepage
        print(json.dumps({"argv": child_argv}, ensure_ascii=True))
        return 0

    log("info", "run validator", argv=child_argv, cwd=ROOT)
    try:
        p = subprocess.run(
            child_argv,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_VALIDATE,
            cwd=ROOT,
        )
    except subprocess.TimeoutExpired as e:
        out = e.stdout
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace") if out else ""
        err = e.stderr
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace") if err else ""
        log("error", "validator timeout (killed)", timeout_s=TIMEOUT_VALIDATE,
            stdout=out, stderr=err)
        print("FAIL TIMEOUT 4")
        return 4
    except Exception as e:
        log("error", "could not run validator", error=repr(e))
        print("FAIL INFRA 4")
        return 4

    # print the validator's stdout to our stdout (per W1 spec)
    if p.stdout:
        sys.stdout.write(p.stdout if p.stdout.endswith("\n") else p.stdout + "\n")

    log("info", "validator finished", rc=p.returncode,
        stdout=p.stdout, stderr=p.stderr, log_file=log_path)

    if p.returncode == 0:
        print("OK validation passed")
        return 0
    if p.returncode == 1:
        print("FAIL VALIDATION_ERRORS 1")
        return 1
    log("error", "unexpected validator exit code", rc=p.returncode)
    print("FAIL INFRA 4")
    return 4


if __name__ == "__main__":
    sys.exit(main())
