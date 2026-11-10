# -*- coding: utf-8 -*-
"""Runner Vanessa scenario(s) — F01 of docs/vanessa-mastery-plan.md.

Запускает vanessa-automation-single.epf в режиме TestManager через 1cv8c,
формируя отдельный VAParams (КаталогФич -> один feature-файл) и собственные
логи под tests/logs/. Управляет таймаутом и kill дерева процессов.

Использование:
  python tests/run_vanessa.py                    # прогнать 01-basic-docx.feature
  python tests/run_vanessa.py --feature 02       # прогнать 02-two-versions.feature
  python tests/run_vanessa.py --feature tests/features/05-llm-error.feature
  python tests/run_vanessa.py --dry-run          # только показать команду

Exit codes:
  0  - прогон завершился (VA exit code 0)
  1  - VA exit code != 0
  2  - ошибка подготовки (нет файлов/таймаут не при чём)
  124- превышен таймаут, процесс убит
"""
from __future__ import print_function
import argparse, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root
V8_DIR = r"C:\Program Files\1cv8\8.5.4.2028\bin"
V8C = os.path.join(V8_DIR, "1cv8c.exe")
V8 = os.path.join(V8_DIR, "1cv8.exe")
EPF = r"C:\Program Files\OneScript\lib\vanessa-automation-single\vanessa-automation-single.epf"
BASE_VAP = os.path.join(ROOT, "tests", "bdd", "VAParams.json")
FEATURES_DIR = os.path.join(ROOT, "tests", "features")
LOGS_DIR = os.path.join(ROOT, "tests", "logs")

DEFAULT_TIMEOUT = 600  # s


def ts():
    return time.strftime("%Y%m%dT%H%M%S")


def parse_conn(conn_str):
    """Разбор строки подключения вида:
    ENTERPRISE /S "localhost\dev_neirodoc_x" /N "Администратор" /P ""
    Возвращает dict(srv, ref, usr, pwd). Кириллицу не хардкодим."""
    m_s = re.search(r'/S\s+"([^"]+)"', conn_str)
    m_n = re.search(r'/N\s+"([^"]*)"', conn_str)
    m_p = re.search(r'/P\s+"([^"]*)"', conn_str)
    srv_ref = m_s.group(1) if m_s else ""
    srv, _, ref = srv_ref.partition("\\")
    return {
        "srv": srv,
        "ref": ref,
        "usr": m_n.group(1) if m_n else "",
        "pwd": m_p.group(1) if m_p else "",
    }


def pick_feature(arg):
    if not arg:
        arg = "01-basic-docx"
    if not arg.endswith(".feature"):
        arg = os.path.join(FEATURES_DIR, arg + ".feature")
    if not os.path.isabs(arg):
        # VA в 1cv8c резолвит относительные пути не от cwd проекта - нормализуем
        # до абсолютного, иначе "Ошибка доступа к файлу" при построении дерева шагов.
        cand = os.path.abspath(arg)
        if not os.path.isfile(cand):
            cand = os.path.join(ROOT, arg)
        arg = cand
    arg = os.path.normpath(arg)
    p = arg
    # R5.4 (finding #37): tmp-* probe-фичи исключаются из любых прогонов.
    if os.path.basename(p).startswith("tmp-"):
        sys.stderr.write("Feature is a tmp-* probe (excluded, R5.4): %s\n" % p)
        sys.exit(2)
    if not os.path.isfile(p):
        sys.stderr.write("Feature not found: %s\n" % p)
        sys.exit(2)
    return p


def build_vaparams(feature, tag):
    with open(BASE_VAP, "rb") as f:
        vp = json.loads(f.read().decode("utf-8-sig"))
    vp["ИмяСборки"] = "neurodoc " + os.path.basename(feature)
    vp["КаталогФич"] = feature.replace("\\", "/")
    vp["ИмяФайлаЛогВыполненияСценариев"] = os.path.join(
        LOGS_DIR, "va_run_%s_%s.log" % (tag, ts())).replace("\\", "/")
    vp["ПутьКФайлуДляВыгрузкиСтатусаВыполненияСценариев"] = os.path.join(
        LOGS_DIR, "va_status_%s_%s.log" % (tag, ts())).replace("\\", "/")
    out = os.path.join(ROOT, "tests", "bdd", "VAParams_run_%s.json" % tag)
    with open(out, "wb") as f:
        f.write(json.dumps(vp, ensure_ascii=False, indent=2).encode("utf-8"))
    return out


def build_cmd(vap, conn, use_manager=True):
    # Соединение через /S (проверено: /IBConnectionString даёт ошибку
    # DataExchangeTcpClientImpl на порту старого рабочего процесса).
    base = [V8C if use_manager else V8, "ENTERPRISE"]
    if use_manager:
        base += ["/TESTMANAGER"]
    base += ["/S", "%s\\%s" % (conn["srv"], conn["ref"])]
    base += ["/N", conn["usr"]]
    base += ["/P", conn["pwd"]]
    log_out = os.path.join(LOGS_DIR, "va_1c_%s.log" % ts())
    base += [
        "/Execute", EPF,
        '/CStartFeaturePlayer;VAParams=' + vap.replace("\\", "/"),
        "/DisableStartupDialogs", "/DisableStartupMessages",
        "/Out", log_out,
    ]
    return base, log_out


def kill_tree(pid):
    """Завершить процесс и его дерево (Windows)."""
    subprocess.call(
        ["taskkill", "/F", "/T", "/PID", str(pid)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature", default="01-basic-docx",
                    help="имя фичи без .feature или полный путь")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    ap.add_argument("--no-manager", action="store_true",
                    help="обычный толстый клиент вместо /TESTMANAGER")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    feature = pick_feature(args.feature)
    tag = args.tag or os.path.splitext(os.path.basename(feature))[0]

    with open(BASE_VAP, "rb") as f:
        base_vp = json.loads(f.read().decode("utf-8-sig"))
    conn = parse_conn(base_vp["СтрокаПодключенияКБазе"])
    vap = build_vaparams(feature, tag)
    cmd, log_out = build_cmd(vap, conn, use_manager=not args.no_manager)

    print("FEATURE:", feature.encode("unicode_escape").decode())
    print("VAPARAMS:", vap.replace("\\", "/"))
    print("CMD:", subprocess.list2cmdline(cmd))
    if args.dry_run:
        sys.exit(0)

    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT)
    timed_out = False
    try:
        rc = proc.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill_tree(proc.pid)
        rc = 124

    dur = int(time.time() - t0)
    print("RC: %d  timed_out: %s  duration_s: %d" % (rc, timed_out, dur))
    print("1C_OUT_LOG:", log_out)
    if timed_out:
        sys.exit(124)
    sys.exit(0 if rc == 0 else 1)


if __name__ == "__main__":
    main()
