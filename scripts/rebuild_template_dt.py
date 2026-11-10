# -*- coding: utf-8 -*-
# T1 (spec 004): rebuild DT template without extension "НейроРезюмеСогласования".
# Base: sandbox restored from current template (vrun-repro3), file base.
# Steps: baseline DumpDBCfgList -> /DeleteCfg -> DumpDBCfgList -> /DumpIB (replace template).
# All designer calls: single ready command-line string, /Out + /DisableStartupDialogs, no /P.
import io
import os
import subprocess
import sys
import tempfile
import time

V8 = r"C:\Program Files\1cv8\8.5.4.2028\bin\1cv8.exe"
IB_USER = u"Администратор"
EXT_NAME = u"НейроРезюмеСогласования"
BASE = os.path.join(tempfile.gettempdir(), "vrun-repro3", "build", "ib")
TEMPLATE_DT = r"C:\MyProjects\1cDevTry\build\ci_neurodoc_template.dt"
LOGDIR = os.path.join(tempfile.gettempdir(), "t1-template")
LOGMAIN = os.path.join(LOGDIR, "main.log")


def run_designer(args, tag, timeout=1800):
    """Run 1cv8 DESIGNER batch command; return (rc, log text)."""
    log = os.path.join(LOGDIR, tag + ".log")
    cmdline = u'"{}" DESIGNER /F"{}" /N"{}" {} /Out"{}" /DisableStartupDialogs'.format(
        V8, BASE, IB_USER, u" ".join(args), log)
    if os.path.exists(log):
        os.remove(log)
    proc = subprocess.run(cmdline, shell=False, timeout=timeout)
    text = u""
    if os.path.exists(log):
        raw = open(log, "rb").read()
        for enc in ("utf-8-sig", "utf-8", "cp1251"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    return proc.returncode, text


def report(step, rc, text):
    line = u"[{}] rc={}".format(step, rc)
    print(line)
    with io.open(LOGMAIN, "a", encoding="utf-8") as f:
        f.write(u"== {} ==\n{}\n--log--\n{}\n\n".format(step, line, text))


def main():
    if not os.path.isdir(LOGDIR):
        os.makedirs(LOGDIR)
    t0 = time.time()

    # 1) baseline: extension list before delete
    rc, text = run_designer([u"/DumpDBCfgList", u"-AllExtensions"], "01-baseline")
    report("baseline DumpDBCfgList", rc, text)
    if rc != 0:
        sys.exit("baseline failed")

    # 2) delete our extension from sandbox base
    rc, text = run_designer(
        [u"/DeleteCfg", u"-Extension", u'"{}"'.format(EXT_NAME)],
        "02-deletecfg")
    report("DeleteCfg -Extension", rc, text)
    if rc != 0:
        sys.exit("DeleteCfg failed")

    # 3) control: extension list after delete
    rc, text = run_designer([u"/DumpDBCfgList", u"-AllExtensions"], "03-control")
    report("control DumpDBCfgList", rc, text)
    if rc != 0:
        sys.exit("control DumpDBCfgList failed")
    if EXT_NAME in text:
        sys.exit(u"FAIL: extension {} still present".format(EXT_NAME))

    # 4) dump IB to template (replace old file)
    rc, text = run_designer([u"/DumpIB", u'"{}"'.format(TEMPLATE_DT)], "04-dumpib")
    report("DumpIB", rc, text)
    if rc != 0:
        sys.exit("DumpIB failed")

    size = os.path.getsize(TEMPLATE_DT)
    report("done", 0, u"template size = {} bytes, elapsed {:.0f}s".format(
        size, time.time() - t0))
    print("T1 OK")


if __name__ == "__main__":
    main()
