# -*- coding: utf-8 -*-
# T3 (spec 004): local trial of the FULL pipeline flow in a sandbox.
# Mirrors library commands exactly (CreateInfobase, GetExtensions,
# LoadExtensions, SyntaxCheck from an/jenkins-lib), using the agent wrapper
# C:\Users\r.edokov\bin\vrunner.bat (PATH now points to 8.5.4.2028 first).
import io
import os
import shutil
import subprocess
import sys
import time

LONGTEMP = r"C:\Users\r.edokov\AppData\Local\Temp"  # avoid 8.3 short path for OneScript cwd

WRAPPER = r"C:\Users\r.edokov\bin\vrunner.bat"
PROJECT = r"C:\MyProjects\1cDevTry"
SRC_EXT = os.path.join(PROJECT, "src", "cfe", "neurodoc-summary")
TEMPLATE_DT = os.path.join(PROJECT, "build", "ci_neurodoc_template.dt")
EXT_NAME = u"НейроРезюмеСогласования"
EPF = u"$runnerRoot/epf/ЗагрузитьРасширениеВРежимеПредприятия.epf"

SANDBOX = os.path.join(LONGTEMP, "t3-flow")
LOGMAIN = os.path.join(SANDBOX, "trial.log")

VRUNNER_JSON = u'''{
    "$schema": "https://raw.githubusercontent.com/vanella-opensource/vanessa-runner/develop/schema/vrunner-schema.json",
    "default": {
        "--ibconnection": "/F./build/ib",
        "--db-user": "\u0410\u0434\u043c\u0438\u043d\u0438\u0441\u0442\u0440\u0430\u0442\u043e\u0440",
        "--db-pwd": "",
        "--v8version": "8.5.4.2028",
        "--additional": "/DisplayAllFunctions /L ru"
    },
    "vanessa": {
        "--path": "./tests/features",
        "--vanessasettings": "./tests/bdd/VAParams.json"
    },
    "smoke": {
        "--path": "./tests/features/00-smoke.feature"
    }
}
'''


def decode(raw):
    for enc in ("utf-8-sig", "utf-8", "cp866"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def run_step(tag, args, timeout=1500):
    print(u"[{}] START {}".format(tag, args[1] if len(args) > 1 else args))
    sys.stdout.flush()
    t0 = time.time()
    proc = subprocess.run([WRAPPER] + args, capture_output=True, timeout=timeout,
                          cwd=SANDBOX)
    out = decode(proc.stdout or b"") + decode(proc.stderr or b"")
    line = u"[{}] rc={} elapsed={:.0f}s".format(tag, proc.returncode, time.time() - t0)
    print(line)
    with io.open(LOGMAIN, "a", encoding="utf-8") as f:
        f.write(u"== {} ==\n{}\n--output--\n{}\n\n".format(tag, " ".join(args), out))
    sys.stdout.flush()
    return proc.returncode, out


def main():
    if os.path.isdir(SANDBOX):
        shutil.rmtree(SANDBOX, ignore_errors=True)
    for d in ("build/ib", "build/tmp", "build/out/cfe", "tools"):
        os.makedirs(os.path.join(SANDBOX, d.replace("/", os.sep)))
    io.open(os.path.join(SANDBOX, "tools", "vrunner.json"), "w",
            encoding="utf-8").write(VRUNNER_JSON)
    shutil.copyfile(TEMPLATE_DT, os.path.join(SANDBOX, "build", "tmp", "dump.dt"))

    # 1) create empty file base (library: createInfobase -> init-dev, no v8version)
    rc, out = run_step("init-dev", ["init-dev", "--ibconnection", "/F./build/ib"])
    if rc != 0:
        sys.exit("init-dev failed")

    # 2) restore template (library: restore, no v8version)
    rc, out = run_step("restore", ["restore", "--ibconnection", "/F./build/ib",
                                   "build/tmp/dump.dt"])
    if rc != 0:
        sys.exit("restore failed")

    # 3) compile cfe from source (library: compileexttocfe, no v8version)
    out_cfe = os.path.join("build", "out", "cfe", EXT_NAME + u".cfe")
    rc, out = run_step("compileexttocfe",
                       ["compileexttocfe", "--src", SRC_EXT, "--out", out_cfe])
    if rc != 0:
        sys.exit("compileexttocfe failed")
    full_cfe = os.path.join(SANDBOX, out_cfe)
    if not os.path.isfile(full_cfe):
        sys.exit(u"cfe not found: " + full_cfe)
    print(u"cfe size = {}".format(os.path.getsize(full_cfe)))

    # 4) attach cfe in enterprise mode (library: LoadExtensions loadCommand)
    cmd = u"Путь={};ЗавершитьРаботуСистемы;".format(full_cfe)
    rc, out = run_step("run-attach", ["run", "--command", cmd, "--execute", EPF,
                                      "--ibconnection", "/F./build/ib",
                                      "--settings", "tools/vrunner.json"])
    if rc != 0:
        sys.exit("run-attach failed")

    # 5) syntax-check against sandbox build/ib via settings only
    rc, out = run_step("syntax-check", ["syntax-check", "--settings",
                                        "tools/vrunner.json"], timeout=1500)
    if rc != 0:
        sys.exit("syntax-check failed")
    if u"Ошибок не обнаружено" not in out and u"ошибок не обнаружено" not in out.lower():
        sys.exit(u"syntax-check rc=0 but no success marker; see " + LOGMAIN)

    print("T3 OK: full flow trial passed")


if __name__ == "__main__":
    main()
