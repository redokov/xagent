# -*- coding: utf-8 -*-
"""Парсер результатов Vanessa-прогона — F02 docs/vanessa-mastery-plan.md.

Источник истины — 1С out-лог (va_1c_*.log): строка «Выполнение сценариев
закончено. Ошибок не было.|БЫЛИ ОШИБКИ.». RC процесса всегда 0, поэтому
вердикт берётся ТОЛЬКО из лога. run-лог (va_run_*.log) даёт детали по шагам.

Использование:
  python scripts/parse_va_results.py <va_1c_log> [va_run_log] [--json]

Exit codes:
  0 — «Ошибок не было» (PASS)
  1 — «БЫЛИ ОШИБКИ» (FAIL)
  2 — не удалось определить вердикт (нет строки завершения)
"""
from __future__ import print_function
import argparse, json, os, re, sys

VERSION = "1.0"


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    return raw.decode("utf-8-sig", "replace")


def parse_1c_log(path):
    """Возвращает dict: verdict, failed_steps, finished, detail_lines."""
    text = read_text(path)
    res = {
        "verdict": None,       # "PASS" | "FAIL" | None
        "finished": None,      # сырая строка завершения или None
        "failed_steps": [],    # список {line, text}
        "errors": [],          # первые строки «Failed:» / «Ошибка» из лога
    }
    re_fin = re.compile(r"Выполнение сценариев закончено\.\s*(.*)")
    re_fail = re.compile(r"Шаг\s*\(([^)]*)\)\s*не выполнен\.\s*(?:Строка дерева №?(\d+))?")
    re_failed_pref = re.compile(r"^Failed:\s*(.*)")
    for ln in text.splitlines():
        m = re_fin.search(ln)
        if m:
            res["finished"] = m.group(1).strip()
            res["verdict"] = "PASS" if "Ошибок не было" in m.group(1) else "FAIL"
            continue
        m = re_fail.search(ln)
        if m:
            res["failed_steps"].append({"step": m.group(1), "tree_line": m.group(2)})
            continue
        m = re_failed_pref.search(ln.strip())
        if m:
            res["errors"].append(m.group(1)[:500])
    # первая ошибка как причина
    res["cause"] = ""
    for ln in text.splitlines():
        if "не выполнен" in ln or "возникла ошибка" in ln or "Ошибка" in ln:
            res["cause"] = ln[:400]
            break
    return res


def parse_run_log(path):
    """Детали по сценариям: названия и наличие «не выполнен» под ними."""
    if not path:
        return []
    text = read_text(path)
    scenarios = []
    cur = None
    re_sc = re.compile(r"Сценарий:\s*(.+)")
    for ln in text.splitlines():
        m = re_sc.search(ln)
        if m:
            cur = {"name": m.group(1).strip(), "failed": False, "steps": 0}
            scenarios.append(cur)
            continue
        if cur is None:
            continue
        if "не выполнен" in ln:
            cur["failed"] = True
        if "Шаг (" in ln:
            cur["steps"] += 1
    # Вердикт сценария: сценарий PASS, если под ним нет «не выполнен»
    for s in scenarios:
        s["verdict"] = "FAIL" if s["failed"] else "PASS"
    return scenarios


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log_1c", help="1С out-лог (va_1c_*.log)")
    ap.add_argument("log_run", nargs="?", default=None, help="run-лог (va_run_*.log)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.isfile(args.log_1c):
        sys.stderr.write("Log not found: %s\n" % args.log_1c)
        sys.exit(2)

    onec = parse_1c_log(args.log_1c)
    scenarios = parse_run_log(args.log_run)

    report = {
        "parser": "parse_va_results.py " + VERSION,
        "log_1c": os.path.basename(args.log_1c),
        "log_run": os.path.basename(args.log_run) if args.log_run else None,
        "verdict": onec["verdict"],
        "finished": onec["finished"],
        "cause": onec["cause"],
        "scenarios": scenarios,
        "n_failed_steps": len(onec["failed_steps"]),
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("VERDICT: %s" % onec["verdict"])
        if onec["finished"]:
            print("FINISHED: %s" % onec["finished"])
        for s in scenarios:
            print("  scenario[%s]: %s" % (s["verdict"], s["name"]))
        if onec["verdict"] == "FAIL":
            print("CAUSE: %s" % onec["cause"])
            for fs in onec["failed_steps"]:
                print("  failed step: %s (tree line %s)" % (fs["step"], fs["tree_line"]))
            for e in onec["errors"][:3]:
                print("  error: %s" % e)

    if onec["verdict"] is None:
        sys.exit(2)
    sys.exit(0 if onec["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
