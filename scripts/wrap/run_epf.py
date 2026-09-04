#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_epf.py — W2b wrap: run an .epf headless with timeout + kill safety net.

    v8args.enterprise_execute_epf_args(epf, out_log)
        -> subprocess.run(argv, shell=False, timeout=timeout)

Flow:
  1. --dry-run: print JSON {"argv": ..., "timeout": N} (ensure_ascii=True), exit 0.
     Works even if --epf does not exist (argv is pure string building).
  2. Delete the stale --result file (if any) BEFORE the run.
  3. Run 1cv8.exe ENTERPRISE /Execute;
     out_log = tests/logs/epf-1c-out-<UTC-ts>.log.
  4. subprocess.TimeoutExpired -> kill the process (safety net only; R6: the
     EPF itself must self-close via ЗавершитьРаботуСистемы(Ложь)), exit 4,
     last lines of stdout/stderr go to the JSONL log.
  5. After termination: the --result file exists AND contains 'DONE=1'
     -> exit 0 (EPF_OK). Process finished but the file is missing or has no
     DONE=1 -> exit 3 (EPF_NO_RESULT), last 20 lines of out_log to the JSONL log.
  6. JSONL log: tests/logs/run_epf-<UTC-ts>.log (entries {"ts","level","msg","data"}).

Exit codes:
    0  EPF_OK
    3  EPF_NO_RESULT
    4  TIMEOUT/INFRA

W2b scope: NO real 1C run here (unit tests + dry-run only); the real run is
phase WV. R8 (2-attempt rule): a single attempt; on failure the JSONL log has
the full evidence - do not retry blindly.

Usage (from the project root):
    python3 scripts/wrap/run_epf.py --epf <path> [--result tests/logs/epf_result.txt]
                                    [--timeout 180] [--dry-run]
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import v8args  # noqa: E402

LOG_DIR = os.path.join(ROOT, "tests", "logs")
DEFAULT_RESULT = os.path.join(LOG_DIR, "epf_result.txt")
DEFAULT_TIMEOUT = 180  # seconds, safety net (the EPF must self-close itself)
DONE_MARK = "DONE=1"


def _log_path():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    return os.path.join(LOG_DIR, "run_epf-%s.log" % ts)


def _make_logger(path):
    def log(level, msg, **data):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "msg": msg,
            "data": data,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=True) + "\n")
    return log


def _to_text(v):
    """subprocess stdout/stderr can be str or bytes depending on the path."""
    if v is None:
        return ""
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    return v


def _tail(text, n=20):
    """Last n lines of a (possibly empty) string."""
    if not text:
        return []
    return text.splitlines()[-n:]


def _read_tail(path, n=20):
    """Last n lines of a file if it exists (1C's own /Out log)."""
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return _tail(f.read(), n)


def check_result(result_path):
    """Return (exists, has_done_mark) for the EPF result file."""
    if not os.path.isfile(result_path):
        return (False, False)
    with open(result_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    return (True, DONE_MARK in text)


def run(epf, result, timeout, log):
    """Single headless EPF attempt. Returns the process exit code (0/3/4)."""
    os.makedirs(LOG_DIR, exist_ok=True)
    result_abs = os.path.abspath(result)

    # Step 2: remove the stale result file so a leftover DONE=1 from a
    # previous run cannot fake success.
    if os.path.isfile(result_abs):
        os.remove(result_abs)
        log("info", "removed stale result file", path=result_abs)

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    out_log = os.path.join(LOG_DIR, "epf-1c-out-%s.log" % ts)
    argv = v8args.enterprise_execute_epf_args(epf, out_log)
    log("info", "epf run start", argv=argv, epf=epf, result=result_abs,
        out_log=out_log, timeout_s=timeout, cwd=os.getcwd())

    try:
        p = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            cwd=ROOT,
        )
    except subprocess.TimeoutExpired as e:
        # subprocess.run() already kills the direct child before re-raising;
        # this is the explicit safety net (R6) for the 1cv8.exe process.
        proc = getattr(e, "process", None)
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        out_txt = _to_text(getattr(e, "stdout", None))
        err_txt = _to_text(getattr(e, "stderr", None))
        log("error", "epf run timeout (killed)", timeout_s=timeout,
            stdout_tail=_tail(out_txt, 20), stderr_tail=_tail(err_txt, 20))
        print("FAIL TIMEOUT 4")
        return 4
    except Exception as e:
        log("error", "could not spawn 1cv8.exe", error=repr(e))
        print("FAIL INFRA 4")
        return 4

    log("info", "epf run done", rc=p.returncode,
        stdout_tail=_tail(p.stdout, 20), stderr_tail=_tail(p.stderr, 20))

    # Step 5: the success criterion is the result file written by the EPF
    # itself (1C's own exit code is not the criterion - 1C can return 0
    # even when the EPF did nothing).
    exists, has_done = check_result(result_abs)
    log("info", "result check", result=result_abs, exists=exists,
        has_done=has_done)
    if exists and has_done:
        log("info", "EPF_OK")
        print("OK EPF_OK")
        return 0

    log("error", "EPF_NO_RESULT", exists=exists, has_done=has_done,
        out_log=out_log, out_log_tail=_read_tail(out_log, 20))
    print("FAIL EPF_NO_RESULT 3")
    return 3


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    os.chdir(ROOT)  # v8args/build_cyrillic read project-relative files
    ap = argparse.ArgumentParser(
        description="Run an .epf headless (1cv8.exe ENTERPRISE /Execute) "
                    "with timeout + kill safety net")
    ap.add_argument("--epf", required=True, help="path to the .epf file")
    ap.add_argument("--result", default=DEFAULT_RESULT,
                    help="EPF result file to verify (default: %s)" % DEFAULT_RESULT)
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                    help="timeout in seconds (default: %d)" % DEFAULT_TIMEOUT)
    ap.add_argument("--dry-run", action="store_true",
                    help="print the JSON payload {argv, timeout} and exit 0")
    ns = ap.parse_args(list(argv))

    log_path = _log_path()
    log = _make_logger(log_path)
    log("info", "start", args=list(argv), log_file=log_path)

    if ns.dry_run:
        # A missing --epf is fine for dry-run: argv is pure string building.
        dry_out_log = os.path.join(LOG_DIR, "epf-1c-out-dryrun.log")
        argv = v8args.enterprise_execute_epf_args(ns.epf, dry_out_log)
        payload = {"argv": argv, "timeout": ns.timeout}
        log("info", "dry-run", argv=argv, timeout=ns.timeout)
        # ensure_ascii=True: keep the JSON pure ASCII (any pipe/console codepage)
        print(json.dumps(payload, ensure_ascii=True))
        return 0

    return run(ns.epf, ns.result, ns.timeout, log)


if __name__ == "__main__":
    sys.exit(main())
