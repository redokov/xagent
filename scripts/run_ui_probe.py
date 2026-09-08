# -*- coding: utf-8 -*-
"""run_ui_probe.py - UI-probe runner for T22 recon (blocker 2: tasks form).

Differences from tests/run_vanessa.py:
  * ЗавершитьРаботуСистемы = Ложь, ЗакрытьTestClientПослеЗапускаСценариев = Ложь
    -> TestClient windows STAY OPEN after the run (so window_shot.ps1 can
    capture the actual UI for OCR-based recon).
  * Optional --shot PATH: after the run, capture the 1cv8c TestClient window.

Usage:
  python scripts/run_ui_probe.py --feature tmp-ui-probe1 [--shot tests/logs/probe1.png]
  python scripts/run_ui_probe.py --feature tests/features/tmp-ui-probe1.feature

Exit codes: 0 ran (verdict in output), 1 VA fail, 124 timeout, 2 prep error.
NOTE: leaves 1cv8c processes alive - kill them manually after recon
(taskkill /IM 1cv8c.exe /F) or with the final feature run.
"""
from __future__ import print_function
import argparse, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import run_vanessa       # tests/run_vanessa.py (reuse build/kill/conn helpers)
import parse_va_results  # scripts/parse_va_results.py


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature", required=True, help="имя фичи без .feature или полный путь")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--timeout", type=int, default=run_vanessa.DEFAULT_TIMEOUT)
    ap.add_argument("--shot", default=None, help="путь PNG для window_shot.ps1 после прогона")
    args = ap.parse_args()

    feature = run_vanessa.pick_feature(args.feature)
    stem = os.path.splitext(os.path.basename(feature))[0]
    tag = args.tag or re.sub(r"[^0-9a-zA-Z_.-]", "_", "probe_" + stem)

    with open(run_vanessa.BASE_VAP, "rb") as f:
        base_vp = json.loads(f.read().decode("utf-8-sig"))
    conn = run_vanessa.parse_conn(base_vp["СтрокаПодключенияКБазе"])
    vap = run_vanessa.build_vaparams(feature, tag)

    # Keep clients alive after the run.
    with open(vap, "rb") as f:
        vp = json.loads(f.read().decode("utf-8-sig"))
    vp["ЗавершитьРаботуСистемы"] = "Ложь"
    vp["ЗакрытьTestClientПослеЗапускаСценариев"] = "Ложь"
    with open(vap, "wb") as f:
        f.write(json.dumps(vp, ensure_ascii=False, indent=2).encode("utf-8"))

    cmd, log_out = run_vanessa.build_cmd(vap, conn, use_manager=True)
    print("FEATURE:", feature.encode("unicode_escape").decode())
    print("CMD:", subprocess.list2cmdline(cmd))

    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT)
    timed_out = False
    try:
        rc = proc.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        run_vanessa.kill_tree(proc.pid)
        rc = 124
    print("RC: %d  timed_out: %s  duration_s: %d" % (rc, timed_out, int(time.time() - t0)))

    one = parse_va_results.parse_1c_log(log_out)
    print("VERDICT: %s" % one["verdict"])
    if one["finished"]:
        print("FINISHED: " + one["finished"])
    if one["verdict"] == "FAIL":
        print("CAUSE: " + one["cause"])
        for fs in one["failed_steps"]:
            print("  failed step: %s (tree line %s)" % (fs["step"], fs["tree_line"]))
        for e in one["errors"][:8]:
            print("  error: " + e)
    print("1C_OUT_LOG:", log_out)

    if args.shot:
        shot = os.path.join(ROOT, args.shot) if not os.path.isabs(args.shot) else args.shot
        ps = os.path.join(ROOT, "scripts", "window_shot.ps1")
        subprocess.call(["powershell.exe", "-NoProfile", "-File", ps, "-Out", shot])
        print("SHOT:", shot.replace("\\", "/"))

    if timed_out:
        sys.exit(124)
    sys.exit(0 if one["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
