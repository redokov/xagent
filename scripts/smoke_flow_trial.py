# -*- coding: utf-8 -*-
# Smoke stage trial (continuation prompt v4, section A): local trial of the
# Jenkins bdd stage flow in a sandbox: init-dev -> restore template ->
# compile cfe -> attach -> vrunner vanessa with the REAL tools/vrunner.json
# and tests/bdd/VAParams-ci.json (copied into the sandbox tree).
# ASCII-only source: all Cyrillic via \u escapes.
import io
import json
import os
import shutil
import subprocess
import sys
import time

LONGTEMP = r"C:\Users\r.edokov\AppData\Local\Temp"
WRAPPER = r"C:\Users\r.edokov\bin\vrunner.bat"
PROJECT = r"C:\MyProjects\1cDevTry"
SRC_EXT = os.path.join(PROJECT, "src", "cfe", "neurodoc-summary")
TEMPLATE_DT = os.path.join(PROJECT, "build", "ci_neurodoc_template.dt")
EXT_NAME = u"\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u044f"
EPF = u"$runnerRoot/epf/\u0417\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c\u0420\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u0438\u0435\u0412\u0420\u0435\u0436\u0438\u043c\u0435\u041f\u0440\u0435\u0434\u043f\u0440\u0438\u044f\u0442\u0438\u044f.epf"

SANDBOX = os.path.join(LONGTEMP, "smoke-flow")
LOGMAIN = os.path.join(SANDBOX, "trial.log")


def decode(raw):
    for enc in ("utf-8-sig", "utf-8", "cp866"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def run_step(tag, args, timeout=1500):
    print("[{}] START {}".format(tag, args[1] if len(args) > 1 else args))
    sys.stdout.flush()
    t0 = time.time()
    proc = subprocess.run([WRAPPER] + args, capture_output=True, timeout=timeout,
                          cwd=SANDBOX)
    out = decode(proc.stdout or b"") + decode(proc.stderr or b"")
    line = "[{}] rc={} elapsed={:.0f}s".format(tag, proc.returncode, time.time() - t0)
    print(line)
    with io.open(LOGMAIN, "a", encoding="utf-8") as f:
        f.write("== {} ==\n{}\n--output--\n{}\n\n".format(tag, " ".join(args), out))
    sys.stdout.flush()
    return proc.returncode, out


def main():
    if os.path.isdir(SANDBOX):
        shutil.rmtree(SANDBOX, ignore_errors=True)
    for d in ("build/ib", "build/tmp", "build/out/cfe", "tools",
              "tests/features", "tests/bdd"):
        os.makedirs(os.path.join(SANDBOX, d.replace("/", os.sep)))
    # real CI config files
    shutil.copyfile(os.path.join(PROJECT, "tools", "vrunner.json"),
                    os.path.join(SANDBOX, "tools", "vrunner.json"))
    shutil.copyfile(os.path.join(PROJECT, "tests", "bdd", "VAParams-ci.json"),
                    os.path.join(SANDBOX, "tests", "bdd", "VAParams-ci.json"))
    shutil.copyfile(os.path.join(PROJECT, "tests", "features", "00-smoke.feature"),
                    os.path.join(SANDBOX, "tests", "features", "00-smoke.feature"))
    shutil.copyfile(TEMPLATE_DT, os.path.join(SANDBOX, "build", "tmp", "dump.dt"))

    rc, _ = run_step("init-dev", ["init-dev", "--ibconnection", "/F./build/ib"])
    if rc != 0:
        sys.exit("init-dev failed")

    rc, _ = run_step("restore", ["restore", "--ibconnection", "/F./build/ib",
                                 "build/tmp/dump.dt"])
    if rc != 0:
        sys.exit("restore failed")

    out_cfe = os.path.join("build", "out", "cfe", EXT_NAME + u".cfe")
    rc, _ = run_step("compileexttocfe",
                     ["compileexttocfe", "--src", SRC_EXT, "--out", out_cfe])
    if rc != 0:
        sys.exit("compileexttocfe failed")
    full_cfe = os.path.join(SANDBOX, out_cfe)
    if not os.path.isfile(full_cfe):
        sys.exit("cfe not found: " + full_cfe)
    print("cfe size = {}".format(os.path.getsize(full_cfe)))

    cmd = u"\u041f\u0443\u0442\u044c={};\u0417\u0430\u0432\u0435\u0440\u0448\u0438\u0442\u044c\u0420\u0430\u0431\u043e\u0442\u0443\u0421\u0438\u0441\u0442\u0435\u043c\u044b;".format(full_cfe)
    rc, _ = run_step("run-attach", ["run", "--command", cmd, "--execute", EPF,
                                    "--ibconnection", "/F./build/ib",
                                    "--settings", "tools/vrunner.json"])
    if rc != 0:
        sys.exit("run-attach failed")

    # the stage under test: exactly what Bdd.groovy runs (minus appended
    # --ibconnection, which equals the settings default anyway)
    rc, out = run_step("vanessa", ["vanessa", "--settings", "tools/vrunner.json"])
    if rc != 0:
        sys.exit("vanessa failed")

    status_path = os.path.join(SANDBOX, "build", "out", "va_status_ci.log")
    status = ""
    if os.path.isfile(status_path):
        with io.open(status_path, "r", encoding="utf-8-sig") as f:
            status = f.read().strip()
    print("va_status_ci.log = [{}]".format(status))
    junit_dir = os.path.join(SANDBOX, "build", "out", "jUnit", "bdd")
    allure_dir = os.path.join(SANDBOX, "build", "out", "allure")
    junit_files = os.listdir(junit_dir) if os.path.isdir(junit_dir) else []
    allure_files = os.listdir(allure_dir) if os.path.isdir(allure_dir) else []
    print("junit files: {}".format(junit_files))
    print("allure files: {}".format(len(allure_files)))
    if status != "0":
        sys.exit("smoke status != 0")
    if not junit_files:
        sys.exit("no junit report produced")
    print("SMOKE STAGE TRIAL OK")


if __name__ == "__main__":
    main()
