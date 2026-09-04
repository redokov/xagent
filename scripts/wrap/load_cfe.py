#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""load_cfe.py — W1 wrap: TWO-PASS CFE load via db-load-xml.py (R6/R7).

    pass 1: v8args.designer_load_extension_args(update_db=False)  (no -UpdateDB)
    pass 2: v8args.designer_load_extension_args(update_db=True)   (with -UpdateDB)

The two-pass sequence bypasses the "db-load-xml does not overwrite an existing
CFE" limitation.

Step 1: scripts/wrap/validate_cfe.py as a subprocess; its exit 1 -> stop, exit 1.
        (skippable with --skip-validate)

Exit codes:
    0  LOADED_OK        both passes exit 0 and their stdout has no
                        lines containing Error|Exception|Ошибка: (case-insensitive)
    1  VALIDATION_FAILED  validate_cfe.py step returned exit 1
    3  LOAD_REJECTED      db-load-xml error (non-zero exit or error lines in stdout)
    4  TIMEOUT/INFRA      subprocess timeout (killed) or spawn failure

Usage (from the project root):
    python3 scripts/wrap/load_cfe.py [--dry-run] [--skip-validate]

Frame:
    - JSONL log: tests/logs/load_cfe-<UTC-timestamp>.log
      (full stdout+stderr of BOTH passes is stored inside the JSONL entries)
    - stdout: only final lines (OK ... / FAIL ... <code>)
    - subprocess.run(argv, shell=False, capture_output=True, text=True,
      encoding='utf-8', errors='replace'); timeouts: 600 s per load pass,
      180 s for the validate step
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import v8args  # noqa: E402

LOG_DIR = os.path.join(ROOT, "tests", "logs")
TIMEOUT_LOAD = 600     # seconds, W1: load passes
TIMEOUT_OTHER = 180    # seconds, W1: everything else (validate step)

# --- R2: no inline Cyrillic in literals -------------------------------------
# "Ошибка" is built from code points (ASCII-only source) and byte-verified
# against the \u-escape literal — same convention as scripts/build_cyrillic.py.
_OSCHIBKA = chr(0x41E) + chr(0x448) + chr(0x438) + chr(0x431) + chr(0x43A)
assert _OSCHIBKA == "\u041e\u0448\u0438\u0431\u043a", (
    "oshibka byte-verify failed: %r" % _OSCHIBKA.encode("utf-8"))

# Success criterion (W1): a line containing Error|Exception|Ошибка: (case-insensitive)
# makes the pass failed. Warnings like "already loaded" are NOT errors.
BAD_LINE_RE = re.compile("Error|Exception|" + _OSCHIBKA + ":", re.IGNORECASE)


def _log_path():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    return os.path.join(LOG_DIR, "load_cfe-%s.log" % ts)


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


def build_pass_args():
    """argv of both load passes: [pass1 (no -UpdateDB), pass2 (with -UpdateDB)]."""
    return [
        v8args.designer_load_extension_args(update_db=False),
        v8args.designer_load_extension_args(update_db=True),
    ]


def _validate_step(log):
    """Step 1: run validate_cfe.py. Returns its exit code (None on timeout/spawn fail)."""
    val_argv = [sys.executable, os.path.join(ROOT, "scripts", "wrap", "validate_cfe.py")]
    log("info", "step1 validate_cfe", argv=val_argv, cwd=ROOT)
    try:
        p = subprocess.run(
            val_argv,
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
        log("error", "validate step timeout (killed)", timeout_s=TIMEOUT_OTHER,
            stdout=out, stderr=err)
        return None
    except Exception as e:
        log("error", "could not run validate_cfe.py", error=repr(e))
        return None
    log("info", "validate step done", rc=p.returncode,
        stdout=p.stdout, stderr=p.stderr)
    return p.returncode


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    os.chdir(ROOT)  # v8args/build_cyrillic read project-relative files
    log_path = _log_path()
    log = _make_logger(log_path)
    log("info", "start", args=argv, log_file=log_path)

    if "--dry-run" in argv:
        passes = build_pass_args()
        payload = {"argv": {"pass1": passes[0], "pass2": passes[1]}}
        log("info", "dry-run", argv=payload["argv"])
        # ensure_ascii=True: keep the JSON pure ASCII (any pipe/console codepage)
        print(json.dumps(payload, ensure_ascii=True))
        return 0

    # --- Step 1: validation -------------------------------------------------
    if "--skip-validate" not in argv:
        rc = _validate_step(log)
        if rc is None:
            print("FAIL TIMEOUT 4")
            return 4
        if rc == 1:
            log("error", "validation failed, stopping (W1)")
            print("FAIL VALIDATION_FAILED 1")
            return 1
        if rc != 0:
            log("error", "validate step infra failure", rc=rc)
            print("FAIL INFRA 4")
            return 4

    # --- Steps 2+3: two-pass load --------------------------------------------
    passes = build_pass_args()
    results = []
    for idx, upd in enumerate((False, True), start=1):
        pargv = passes[idx - 1]
        log("info", "pass%d start" % idx, argv=pargv, update_db=upd, cwd=ROOT)
        try:
            p = subprocess.run(
                pargv,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=TIMEOUT_LOAD,
                cwd=ROOT,
            )
        except subprocess.TimeoutExpired as e:
            out = e.stdout
            if isinstance(out, bytes):
                out = out.decode("utf-8", "replace") if out else ""
            err = e.stderr
            if isinstance(err, bytes):
                err = err.decode("utf-8", "replace") if err else ""
            # W1: kill on timeout (subprocess.run kills the child on TimeoutExpired),
            # full partial log preserved here.
            log("error", "pass%d timeout (killed)" % idx, timeout_s=TIMEOUT_LOAD,
                stdout=out, stderr=err)
            print("FAIL TIMEOUT 4")
            return 4

        bad_lines = [ln for ln in (p.stdout or "").splitlines()
                     if BAD_LINE_RE.search(ln)]
        log("info", "pass%d done" % idx, rc=p.returncode,
            stdout=p.stdout, stderr=p.stderr, bad_lines=bad_lines)
        ok = (p.returncode == 0) and not bad_lines
        results.append({"pass": idx, "update_db": upd, "rc": p.returncode,
                        "bad_lines": bad_lines, "ok": ok})

    if all(r["ok"] for r in results):
        log("info", "LOADED_OK")
        print("OK LOADED_OK")
        return 0

    for r in results:
        if not r["ok"]:
            log("error", "pass failed", pass_idx=r["pass"], rc=r["rc"],
                bad_lines=r["bad_lines"])
    # W1 2-attempt rule: both defined passes are done -> STOP, full log is in the
    # JSONL file above; do not retry blindly.
    print("FAIL LOAD_REJECTED 3")
    return 3


if __name__ == "__main__":
    sys.exit(main())
