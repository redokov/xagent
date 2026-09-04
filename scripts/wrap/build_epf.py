#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_epf.py — W2a wrap: build an .epf from a root XML source.

    v8args.epf_build_args(source, out) -> subprocess.run(argv, shell=False)

The epf-build.py utility (skills/epf-build) finds 1cv8 itself; this wrap only
orchestrates argv, the JSONL log and the success criterion.

Success criterion: epf-build.py exit 0 AND <out> exists AND size > 0.
On failure the last 20 lines of stdout/stderr are written to the JSONL log.

R8 (2-attempt rule): a single build attempt. On failure -> STOP, full log is
in the JSONL file; do NOT retry blindly.

W2a scope: NO real build here (EPF sources src/epf/CheckCFE/ appear in W2b).
--dry-run must work even for a non-existent --source: it only prints argv.

Exit codes:
    0  BUILT_OK       epf-build.py exit 0 and <out> exists with size > 0
    3  BUILD_FAILED   epf-build.py error (non-zero exit or missing/empty <out>)
    4  TIMEOUT/INFRA  subprocess timeout (killed) or spawn failure

Usage (from the project root):
    python3 scripts/wrap/build_epf.py --source <xml> --out <epf> [--dry-run]

Frame:
    - JSONL log: tests/logs/build_epf-<UTC-timestamp>.log
      (entries: {"ts","level","msg","data"})
    - stdout: only the final line (OK ... / FAIL ... <code>) or the dry-run JSON
    - subprocess.run(argv, shell=False, capture_output=True, text=True,
      encoding='utf-8', errors='replace'); timeout: 600 s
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
TIMEOUT_BUILD = 600    # seconds, single epf-build attempt


def _log_path():
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    return os.path.join(LOG_DIR, "build_epf-%s.log" % ts)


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


def _tail(text, n=20):
    """Last n lines of a (possibly empty) string."""
    if not text:
        return []
    return text.splitlines()[-n:]


def _ensure_out_dir(out):
    d = os.path.dirname(os.path.abspath(out))
    if d:
        os.makedirs(d, exist_ok=True)


def build(source, out, log):
    """Single build attempt. Returns the process exit code (0/3/4)."""
    _ensure_out_dir(out)
    argv = v8args.epf_build_args(source, out)
    log("info", "build start", argv=argv, source=source, out=out, cwd=ROOT)
    try:
        p = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_BUILD,
            cwd=ROOT,
        )
    except subprocess.TimeoutExpired as e:
        out_txt = e.stdout
        if isinstance(out_txt, bytes):
            out_txt = out_txt.decode("utf-8", "replace") if out_txt else ""
        err_txt = e.stderr
        if isinstance(err_txt, bytes):
            err_txt = err_txt.decode("utf-8", "replace") if err_txt else ""
        log("error", "build timeout (killed)", timeout_s=TIMEOUT_BUILD,
            stdout=out_txt, stderr=err_txt)
        print("FAIL TIMEOUT 4")
        return 4
    except Exception as e:
        log("error", "could not spawn epf-build.py", error=repr(e))
        print("FAIL INFRA 4")
        return 4

    out_abs = os.path.abspath(out)
    out_exists = os.path.isfile(out_abs)
    out_size = os.path.getsize(out_abs) if out_exists else 0
    log("info", "build done", rc=p.returncode, out_exists=out_exists,
        out_size=out_size, stdout=p.stdout, stderr=p.stderr)

    if p.returncode == 0 and out_exists and out_size > 0:
        log("info", "BUILT_OK")
        print("OK BUILT_OK")
        return 0

    # R8: do not retry blindly. Full stdout/stderr is in the JSONL entry above;
    # additionally record the last 20 lines of each stream for quick review.
    log("error", "build failed", rc=p.returncode,
        stdout_tail=_tail(p.stdout, 20), stderr_tail=_tail(p.stderr, 20))
    print("FAIL BUILD_FAILED 3")
    return 3


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    os.chdir(ROOT)  # v8args/build_cyrillic read project-relative files
    ap = argparse.ArgumentParser(
        description="Build an .epf from a root XML source via epf-build.py")
    ap.add_argument("--source", required=True,
                    help="root XML of the external processing, e.g. src/epf/CheckCFE.xml")
    ap.add_argument("--out", required=True, help="output .epf path")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the JSON payload {argv, source, out} and exit 0")
    ns = ap.parse_args(list(argv))

    log_path = _log_path()
    log = _make_logger(log_path)
    log("info", "start", args=list(argv), log_file=log_path)

    if ns.dry_run:
        # A missing --source is fine for dry-run: argv is pure string building.
        argv = v8args.epf_build_args(ns.source, ns.out)
        payload = {"argv": argv, "source": ns.source, "out": ns.out}
        log("info", "dry-run", argv=argv, source=ns.source, out=ns.out)
        # ensure_ascii=True: keep the JSON pure ASCII (any pipe/console codepage)
        print(json.dumps(payload, ensure_ascii=True))
        return 0

    return build(ns.source, ns.out, log)


if __name__ == "__main__":
    sys.exit(main())
