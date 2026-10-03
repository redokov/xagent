# -*- coding: utf-8 -*-
"""run_all.py - full regression suite runner (server + unit + UI) in one command.

Usage:
  python scripts/run_all.py                    # full suite (server + unit + ui)
  python scripts/run_all.py --suite server     # E2E 01-06 + UT only
  python scripts/run_all.py --suite ui         # UI features only
  python scripts/run_all.py --skip-failmock    # do not start/stop the 11499 fail-mock

What it does:
  1. Checks llm (11434) and neuronir (8004) mocks; starts them via
     scripts/start_mocks.py if closed. Starts the fail-mock on 11499
     (needed by 05-llm-error) unless --skip-failmock; stops it at the end.
  2. Server phase: E2E 01-06, then UT 10-ut-*.
  3. UI phase: pre-clean test garbage (scripts/snippets/p3_cleanup.bsl),
     restore notification subscription (subs_fix.bsl), then UI features.
     05-ui-e2e-multi needs a GUI desktop (TestClient windows).
  4. Prints a PASS/FAIL summary; exit code 0 iff all PASS.

Verdict source: scripts/parse_va_results.parse_1c_log on the newest
tests/logs/va_1c_*.log produced by each run (run_vanessa exit code is
always 0 - only the log decides).
"""
from __future__ import print_function
import argparse, glob, os, socket, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import parse_va_results  # noqa: E402

SERVER_FEATURES = [
    "01-basic-docx",
    "02-two-versions",
    "03-empty-file",
    "04-e2e-multi",
    "05-llm-error",
    "06-large-file",
    "07-dedup",
    "10-ut-01-02-queue",
    "10-ut-03-06-extract",
    "10-ut-07-09-previous-version",
    "10-ut-10-11-status",
    "10-ut-settings",
]
UI_FEATURES = [
    "00-ui-e2e",
    "05-ui-e2e-create",
    "06-ui-basic-docx",
    "06-ui-no-file",
    "05-ui-e2e-multi",
    "07-ui-settings",
]
PORT_DEFAULT_MOCKS = (11434, 8004)
PORT_FAIL_MOCK = 11499


def port_open(port):
    s = socket.socket()
    s.settimeout(2)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def run(cmd, timeout, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.Popen(cmd, cwd=ROOT, env=e)


def run_feature(feature, tag, timeout):
    cmd = [sys.executable, os.path.join("tests", "run_vanessa.py"),
           "--feature", feature, "--tag", tag, "--timeout", str(timeout)]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    proc.wait()
    logs = sorted(glob.glob(os.path.join(ROOT, "tests", "logs", "va_1c_*.log")),
                  key=os.path.getmtime)
    if not logs:
        return "FAIL", "no va_1c log"
    verdict = parse_va_results.parse_1c_log(logs[-1])
    return verdict.get("verdict") or "FAIL", (logs[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="all", choices=["all", "server", "ui"])
    ap.add_argument("--timeout-server", type=int, default=400)
    ap.add_argument("--timeout-ui", type=int, default=500)
    ap.add_argument("--timeout-multi", type=int, default=1500)
    ap.add_argument("--skip-failmock", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    failmock = None

    # 1. Mocks.
    missing = [p for p in PORT_DEFAULT_MOCKS if not port_open(p)]
    if missing:
        print("MOCKS: starting via start_mocks.py (closed: %s)" % missing)
        subprocess.call([sys.executable, os.path.join("scripts", "start_mocks.py")],
                        cwd=ROOT)
    for p in PORT_DEFAULT_MOCKS:
        print("MOCK %d: %s" % (p, "OPEN" if port_open(p) else "CLOSED"))
    if not args.skip_failmock:
        if port_open(PORT_FAIL_MOCK):
            print("FAIL-MOCK %d: already open (assumed fail-mock)" % PORT_FAIL_MOCK)
        else:
            failmock = run([sys.executable, os.path.join("tests", "mock_llm_server.py")],
                           timeout=None,
                           env={"MOCK_LLM_PORT": str(PORT_FAIL_MOCK), "MOCK_LLM_FAIL": "1"})
            time.sleep(2)
            print("FAIL-MOCK %d: %s" % (PORT_FAIL_MOCK,
                                        "OPEN" if port_open(PORT_FAIL_MOCK) else "FAILED TO START"))

    results = []
    try:
        # 2. Server + UT phase.
        if args.suite in ("all", "server"):
            for f in SERVER_FEATURES:
                v, log = run_feature(f, "all_" + f, args.timeout_server)
                results.append((f, v))
                print("[%s] %s" % (v, f))

        # 3. UI phase.
        if args.suite in ("all", "ui"):
            for snippet, tag in (("p3_cleanup", "allpre1"), ("subs_fix", "allpre2")):
                subprocess.call([sys.executable, os.path.join("scripts", "run_snippet.py"),
                                 os.path.join("scripts", "snippets", snippet + ".bsl"),
                                 "--tag", tag],
                                cwd=ROOT, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
            print("UI pre-checks done (p3_cleanup, subs_fix)")
            for f in UI_FEATURES:
                to = args.timeout_multi if f == "05-ui-e2e-multi" else args.timeout_ui
                v, log = run_feature(f, "all_" + f, to)
                results.append((f, v))
                print("[%s] %s" % (v, f))
    finally:
        if failmock is not None:
            try:
                failmock.kill()
            except OSError:
                pass
            print("FAIL-MOCK %d stopped" % PORT_FAIL_MOCK)

    # 4. Summary.
    print("")
    print("=== SUMMARY (%d features, %d min) ===" % (
        len(results), int((time.time() - t0) / 60)))
    failed = 0
    for f, v in results:
        print("  %-32s %s" % (f, v))
        if v != "PASS":
            failed += 1
    print("RESULT: %d/%d PASS" % (len(results) - failed, len(results)))
    sys.exit(0 if failed == 0 and results else 1)


if __name__ == "__main__":
    main()
