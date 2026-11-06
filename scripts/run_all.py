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

Verdict source: scripts/parse_va_results.parse_1c_log on the FRESH
va_1c_*.log of THIS run only (mtime/список фиксируются до запуска; если
раннер упал и нового лога нет — FAIL с причиной, устаревший лог предыдущего
прогона НЕ парсится). run_vanessa exit code is always 0 - only the log
decides.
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
    "08-admin-email",
    "09-retry-error",
    "10-admin-email-e2e",
    "11-pii-chain",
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
# R5.4 (finding #37): tmp-* probe-фичи не попадают в прогон ни при каком
# перечислении (защитный фильтр; основная защита — pick_feature в run_vanessa.py).
SERVER_FEATURES = [f for f in SERVER_FEATURES
                   if not os.path.basename(f).startswith("tmp-")]
UI_FEATURES = [f for f in UI_FEATURES
               if not os.path.basename(f).startswith("tmp-")]
PORT_DEFAULT_MOCKS = (11434, 8004)
PORT_FAIL_MOCK = 11499
PORT_SMTP_MOCK = 2525   # 08-admin-email (mock_smtp_server.py)
PRE_SANITIZE_SNIPPET = "pre_sanitize"   # З26: санация отравы перед прогоном
SANITIZE_MARKERS = ("PRESCAN_TESTNAMED_DOCS", "POISON_DELETED", "POISON_ERR",
                    "QUEUE_TOTAL", "SANITIZE_DELETED", "SANITIZE_KEPT",
                    "SANITIZE_ERR", "QUEUE_AFTER")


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
    log_glob = os.path.join(ROOT, "tests", "logs", "va_1c_*.log")
    # R4.3: fix the log set + mtimes BEFORE the run so only a FRESH log of
    # THIS run can be parsed - never a stale log of a previous run.
    before = {p: os.path.getmtime(p) for p in glob.glob(log_glob)}
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    proc.wait()
    fresh = [p for p in glob.glob(log_glob)
             if p not in before or os.path.getmtime(p) > before[p]]
    if not fresh:
        return "FAIL", ("no fresh va_1c log of this run (runner rc=%s)"
                        % proc.returncode)
    log = max(fresh, key=os.path.getmtime)
    verdict = parse_va_results.parse_1c_log(log)
    return verdict.get("verdict") or "FAIL", log


def run_snippet_markers(snippet, tag, timeout):
    """Прогон сниппета run_snippet.py с перехватом Сообщить-маркеров.
    Возвращает (rc, {маркер: значение}). Маркеры ASCII, значения — до пробела."""
    cmd = [sys.executable, os.path.join("scripts", "run_snippet.py"),
           os.path.join("scripts", "snippets", snippet + ".bsl"),
           "--tag", tag, "--timeout", str(timeout)]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE)
    out, _ = proc.communicate()
    text = out.decode("utf-8", errors="replace")
    markers = {}
    # Сообщить-маркеры читаем напрямую из va_1c-лога (print_snip_log фильтрует
    # по подстроке «Сообщить», которой в чистых строках MARKER=value нет).
    log_path = None
    for ln in text.splitlines():
        if ln.startswith("1C_OUT_LOG:"):
            log_path = ln.split(":", 1)[1].strip()
            break
    if log_path and os.path.isfile(log_path):
        for ln in open(log_path, encoding="utf-8-sig", errors="replace").read().splitlines():
            ln = ln.strip()
            for m in SANITIZE_MARKERS:
                if ln.startswith(m + "=") and m not in markers:
                    markers[m] = ln.split("=", 1)[1]
            if ln == "DIRECT_OK" and "DIRECT" not in markers:
                markers["DIRECT"] = "OK"
            if ln.startswith("DIRECT_FAIL") and "DIRECT" not in markers:
                markers["DIRECT"] = ln.split(":", 1)[1].strip() if ":" in ln else "FAIL"
    return proc.returncode, markers


def pre_sanitize(args):
    """Префикс-санация регресса (протокол З26): отравленные ДействиеЗадачи
    (тестовый мусор с битыми ссылками) + битые записи ОчередьУведомлений +
    контрольный прямой дренаж. Гейт: DIRECT_OK, иначе РЗ уведомлений умрёт
    и 05-ui-e2e-multi упадёт — лучше упасть сразу с диагнозом."""
    print("PRE-SANITIZE: %s.bsl (poison docs + queue + direct drain)" % PRE_SANITIZE_SNIPPET)
    rc, mk = run_snippet_markers(PRE_SANITIZE_SNIPPET, "allpre0", args.timeout_snippet)
    for m in ("PRESCAN_TESTNAMED_DOCS", "POISON_DELETED", "POISON_ERR",
              "QUEUE_TOTAL", "SANITIZE_DELETED", "SANITIZE_KEPT", "QUEUE_AFTER"):
        print("  %s=%s" % (m, mk.get(m, "?")))
    if rc != 0 or mk.get("DIRECT") != "OK" or "QUEUE_AFTER" not in mk:
        print("PRE-SANITIZE: GATE FAILED (rc=%s DIRECT=%s)" % (rc, mk.get("DIRECT", "?")))
        print("  РЗ уведомлений не переживёт прогон — чини по протоколу З26 "
              "(env-facts §3/§6), не жди FAIL на 05-ui-e2e-multi.")
        sys.exit(2)
    print("PRE-SANITIZE: DIRECT_OK — gate passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="all", choices=["all", "server", "ui"])
    ap.add_argument("--timeout-server", type=int, default=400)
    ap.add_argument("--timeout-ui", type=int, default=500)
    ap.add_argument("--timeout-multi", type=int, default=1500)
    ap.add_argument("--skip-failmock", action="store_true")
    ap.add_argument("--skip-smtpmock", action="store_true",
                    help="do not start/stop the 2525 SMTP mock (08-admin-email)")
    ap.add_argument("--skip-sanitize", action="store_true",
                    help="skip З26 pre-sanitize gate (debug only)")
    ap.add_argument("--timeout-snippet", type=int, default=600)
    args = ap.parse_args()

    t0 = time.time()
    failmock = None

    # 1. Mocks.
    missing = [p for p in PORT_DEFAULT_MOCKS if not port_open(p)]
    if missing:
        print("MOCKS: starting via start_mocks.py (closed: %s)" % missing)
        rc = subprocess.call(
            [sys.executable, os.path.join("scripts", "start_mocks.py")],
            cwd=ROOT)
        if rc != 0:
            # R4.3/finding #22: do NOT ignore a failed mock start - the suite
            # would run against missing/partial mocks and produce false FAIL.
            print("MOCKS: start_mocks.py failed (rc=%s) - aborting run" % rc)
            sys.exit(2)
        still_missing = [p for p in PORT_DEFAULT_MOCKS if not port_open(p)]
        if still_missing:
            print("MOCKS: ports still CLOSED after start_mocks.py: %s "
                  "- aborting run" % still_missing)
            sys.exit(2)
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

    smtpmock = None
    if args.suite in ("all", "server") and not args.skip_smtpmock:
        if port_open(PORT_SMTP_MOCK):
            print("SMTP-MOCK %d: already open (assumed mock-smtp)" % PORT_SMTP_MOCK)
        else:
            smtpmock = run([sys.executable, os.path.join("tests", "mock_smtp_server.py")],
                           timeout=None,
                           env={"MOCK_SMTP_PORT": str(PORT_SMTP_MOCK)})
            time.sleep(1)
            print("SMTP-MOCK %d: %s" % (PORT_SMTP_MOCK,
                                        "OPEN" if port_open(PORT_SMTP_MOCK) else "FAILED TO START"))

    results = []
    try:
        # 2. Pre-sanitize (З26) — до обеих фаз: РЗ уведомлений общий.
        if not args.skip_sanitize:
            pre_sanitize(args)

        # 3. Server + UT phase.
        if args.suite in ("all", "server"):
            for f in SERVER_FEATURES:
                v, log = run_feature(f, "all_" + f, args.timeout_server)
                results.append((f, v))
                print("[%s] %s" % (v, f))

        # 4. UI phase.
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
        if smtpmock is not None:
            try:
                smtpmock.kill()
            except OSError:
                pass
            print("SMTP-MOCK %d stopped" % PORT_SMTP_MOCK)

    # 5. Summary.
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
