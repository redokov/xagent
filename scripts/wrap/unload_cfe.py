#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unload_cfe.py — W1 wrap: delete the CFE extension via 1cv8 DESIGNER /DeleteExtension.

argv comes from v8args.designer_delete_extension_args() (never typed here).

NOTE (W1 ТЗ): in this platform build the /DeleteExtension command may not be
supported. That is NORMAL: the script honestly returns exit 3 with the full log.
Do not try to "fix" it.

Exit codes:
    0  DELETED
    3  DELETE_FAILED (including "unknown command" / non-zero platform exit)
    4  TIMEOUT/INFRA (subprocess timeout -> killed, or spawn failure)

Usage (from the project root):
    python3 scripts/wrap/unload_cfe.py [--dry-run]

Frame:
    - JSONL log: tests/logs/unload_cfe-<UTC-timestamp>.log
    - stdout: only final lines (OK ... / FAIL ... <code>)
    - subprocess.run(argv, shell=False, capture_output=True, text=True,
      encoding='utf-8', errors='replace'); timeout 180 s
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import v8args  # noqa: E402

LOG_DIR = os.path.join(ROOT, "tests", "logs")
TIMEOUT_OTHER = 180  # seconds, W1: everything except the load passes


def _log_path():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    return os.path.join(LOG_DIR, "unload_cfe-%s.log" % ts)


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
    """argv for 1cv8.exe DESIGNER /DeleteExtension (from v8args, never typed here)."""
    return v8args.designer_delete_extension_args()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    os.chdir(ROOT)  # v8args/build_cyrillic read project-relative files
    log_path = _log_path()
    log = _make_logger(log_path)

    child_argv = build_argv()

    if "--dry-run" in argv:
        log("info", "dry-run", argv=child_argv, cwd=ROOT)
        # ensure_ascii=True: keep the JSON pure ASCII (any pipe/console codepage)
        print(json.dumps({"argv": child_argv}, ensure_ascii=True))
        return 0

    log("info", "start delete extension", argv=child_argv, cwd=ROOT)
    try:
        p = subprocess.run(
            child_argv,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_OTHER,
            cwd=ROOT,
        )
    except subprocess.TimeoutExpired as e:
        out = e.stdout
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace") if out else ""
        err = e.stderr
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace") if err else ""
        # W1: kill on timeout (subprocess.run kills the child on TimeoutExpired).
        log("error", "delete timeout (killed)", timeout_s=TIMEOUT_OTHER,
            stdout=out, stderr=err)
        print("FAIL TIMEOUT 4")
        return 4
    except Exception as e:
        log("error", "could not run designer /DeleteExtension", error=repr(e))
        print("FAIL INFRA 4")
        return 4

    # Full raw output preserved in the JSONL log (as-is, no redaction).
    log("info", "delete finished", rc=p.returncode,
        stdout=p.stdout, stderr=p.stderr, log_file=log_path)

    if p.returncode == 0:
        print("OK DELETED")
        return 0

    # Non-zero (including "unknown command" in this platform build) is honest FAIL 3.
    log("error", "delete failed", rc=p.returncode)
    print("FAIL DELETE_FAILED 3")
    return 3


if __name__ == "__main__":
    sys.exit(main())
