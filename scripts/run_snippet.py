# -*- coding: utf-8 -*-
"""run_snippet.py — прогон BSL-сниппета через Vanessa-Automation ОДНОЙ командой.

Устраняет главный источник перерасхода токенов (цикл write->run->parse->fix
на 25+ с на прогон): одна команда на пробу.

Механика:
  1. Читает .bsl-файл (чистый BSL, БЕЗ символа '|').
  2. Валидатор отклоняет '|' в коде (ограничение таблиц VA — доказано
     ошибкой «Пропущен символ '"'» в задаче 22).
  3. Генерирует temp-фичу tests/features/tmp-snippet-<tag>.feature:
     каждая строка BSL -> ячейка вида |строка|
     (пустые строки и комментарии '// ...' пропускаются).
  4. Запускает ПЕРЕИСПОЛЬЗУЯ build_vaparams/build_cmd из tests/run_vanessa.py
     (импортом, не копией).
  5. После прогона печатает:
     - VERDICT от scripts/parse_va_results.py;
     - ВСЕ строки va_1c-лога, содержащие вывод Сообщить (маркеры вида SNIP-
       и/или строка «Сообщить» в логе; 1С-лог пишет текст сообщения как есть);
     - блок ошибок (при FAIL).
  6. УДАЛЯЕТ temp-фичу. Лог va_1c сохраняется в tests/logs (НЕ удаляется).

Использование:
  python scripts/run_snippet.py snippet.bsl              # серверный шаг
  python scripts/run_snippet.py snippet.bsl --tag mytag
  python scripts/run_snippet.py snippet.bsl --ui         # с Контекстом TestClient
  python scripts/run_snippet.py snippet.bsl --keep-feature # НЕ удалять temp-фичу
Exit codes: 0 PASS, 1 FAIL, 2 ошибка подготовки, 124 таймаут.
"""
from __future__ import print_function
import argparse, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

# Импортируем ВМЕСТО КОПИИ (требование ТЗ-23):
import run_vanessa      # tests/run_vanessa.py  (build_vaparams, build_cmd, parse_conn, kill_tree, ts)
import parse_va_results  # scripts/parse_va_results.py (parse_1c_log, parse_run_log)

FEATURES_DIR = os.path.join(ROOT, "tests", "features")
LOGS_DIR = os.path.join(ROOT, "tests", "logs")
DEFAULT_TIMEOUT = 600

CONTEXT_BLOCK = (
    u"Контекст:\n"
    u"    Дано Я запускаю сценарий открытия TestClient или подключаю уже существующий\n"
)
SCENARIO_HDR = u"Сценарий: snippet run\n"
CODE_STEP = u"    Когда я выполняю код встроенного языка на сервере\n"


def read_bsl(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8-sig")


def validate_and_cells(bsl_text):
    """Возвращает (cells, errors). cells — список строк BSL (без '|')."""
    errors = []
    cells = []
    for i, raw in enumerate(bsl_text.splitlines(), 1):
        ln = raw.rstrip("\r")
        if "|" in ln:
            errors.append(u"строка %d содержит '|' (запрещено): %s" % (i, ln.strip()[:120]))
        if not ln.strip():
            continue
        stripped = ln.strip()
        if stripped.startswith("//"):
            continue
        cells.append(stripped)
    if not cells:
        errors.append(u"ни одной строки кода (пустой или только комментарии)")
    return cells, errors


def gen_feature(bsl_path, tag, ui, out_feature):
    bsl_text = read_bsl(bsl_path)
    cells, errors = validate_and_cells(bsl_text)
    if errors:
        return None, errors
    lines = [u"# language: ru", u"", u"Функционал: temp snippet " + tag, u""]
    if ui:
        lines.append(CONTEXT_BLOCK)
    lines.append(SCENARIO_HDR)
    lines.append(CODE_STEP)
    for c in cells:
        lines.append(u"|" + c + u"|")
    feature_text = u"\n".join(lines) + u"\n"
    with open(out_feature, "wb") as f:
        f.write(feature_text.encode("utf-8"))
    return out_feature, []


def print_snip_log(log_path):
    """Печатает ВСЕ строки va_1c-лога, содержащие вывод Сообщить
    (маркеры вида SNIP- и сами строки лога с текстом Сообщить-вывода)."""
    if not os.path.isfile(log_path):
        print("WARN: 1C log not found: %s" % log_path)
        return
    text = parse_va_results.read_text(log_path)
    n = 0
    for ln in text.splitlines():
        if u"SNIP-" in ln or u"Сообщить" in ln:
            print("SNIP> " + ln.strip())
            n += 1
    print("snip_lines_found: %d" % n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bsl", help="путь к .bsl-файлу (чистый BSL, без '|')")
    ap.add_argument("--tag", default=None, help="тег фичи (по умолчанию имя файла)")
    ap.add_argument("--ui", action="store_true", help="добавить Контекст TestClient")
    ap.add_argument("--keep-feature", action="store_true", help="не удалять temp-фичу")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    args = ap.parse_args()

    tag = args.tag or os.path.splitext(os.path.basename(args.bsl))[0]
    tag = re.sub(r"[^0-9a-zA-Z_.-]", "_", tag)
    feature = os.path.join(FEATURES_DIR, "tmp-snippet-" + tag + u".feature")

    if not os.path.isfile(args.bsl):
        sys.stderr.write("BSL not found: %s\n" % args.bsl)
        sys.exit(2)
    generated, errors = gen_feature(args.bsl, tag, args.ui, feature)
    if errors:
        for e in errors:
            print("VALIDATOR: " + e)
        sys.exit(2)
    print("FEATURE:", feature.replace("\\", "/"))

    # === запуск через ПЕРЕИСПОЛЬЗУЕМЫЕ функции run_vanessa.py ===
    with open(run_vanessa.BASE_VAP, "rb") as f:
        base_vp = __import__("json").loads(f.read().decode("utf-8-sig"))
    conn = run_vanessa.parse_conn(base_vp[u"СтрокаПодключенияКБазе"])
    vap = run_vanessa.build_vaparams(feature, tag)
    cmd, log_out = run_vanessa.build_cmd(vap, conn, use_manager=True)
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
    dur = int(time.time() - t0)
    print("RC: %d  timed_out: %s  duration_s: %d" % (rc, timed_out, dur))

    # === вердикт — ТОЛЬКО из 1С out-лога (RC процесса всегда 0) ===
    one = parse_va_results.parse_1c_log(log_out)
    runlog_path = None
    m = re.search(r"va_run_[^/\\]*\.log", vap.replace("\\", "/"))
    if m:
        runlog_path = os.path.dirname(vap) + "/" + m.group(0)
        runlog_path = re.sub(r"tests/bdd/", "tests/logs/", runlog_path)
    scenarios = parse_va_results.parse_run_log(runlog_path) if runlog_path else []

    print("VERDICT: %s" % one["verdict"])
    if one["finished"]:
        print("FINISHED: " + one["finished"])
    if one["verdict"] == "FAIL":
        print("CAUSE: " + one["cause"])
        for fs in one["failed_steps"]:
            print("  failed step: %s (tree line %s)" % (fs["step"], fs["tree_line"]))
        for e in one["errors"][:5]:
            print("  error: " + e)

    # === вывод Сообщить-строк из va_1c-лога ===
    print_snip_log(log_out)

    print("1C_OUT_LOG:", log_out)
    print("RUN_LOG:", runlog_path or "(not found)")

    if not args.keep_feature:
        try:
            os.remove(feature)
            print("TEMP_FEATURE_REMOVED: " + feature.replace("\\", "/"))
        except OSError as e:
            print("WARN: temp feature not removed: %s" % e)
    else:
        print("TEMP_FEATURE_KEPT: " + feature.replace("\\", "/"))

    if timed_out:
        sys.exit(124)
    sys.exit(0 if one["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
