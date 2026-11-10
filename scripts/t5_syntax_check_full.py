# -*- coding: utf-8 -*-
# T5 prep (spec 004): local faithful replication of the pipeline syntax-check
# command (build #4 flags incl. default checkModes from globalConfiguration.json
# and the exception file), against the sandbox base from t3_flow_trial.
import io
import os
import shutil
import subprocess
import sys
import time

WRAPPER = r"C:\Users\r.edokov\bin\vrunner.bat"
PROJECT = r"C:\MyProjects\1cDevTry"
SANDBOX = r"C:\Users\r.edokov\AppData\Local\Temp\t3-flow"
LOGMAIN = os.path.join(SANDBOX, "fullcheck.log")

MODES = ["-ThinClient", "-WebClient", "-Server", "-ExtendedModulesCheck",
         "-IncorrectReferences", "-UnreferenceProcedures", "-HandlersExistence",
         "-EmptyHandlers", "-CheckUseModality", "-CheckUseSynchronousCalls",
         "-DistributiveModules"]


def decode(raw):
    for enc in ("utf-8-sig", "utf-8", "cp866"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def main():
    # exception file into sandbox tools
    src = os.path.join(PROJECT, "tools", "syntax-check-exception-file.txt")
    dst = os.path.join(SANDBOX, "tools", "syntax-check-exception-file.txt")
    shutil.copyfile(src, dst)
    junit = os.path.join(SANDBOX, "build", "out", "jUnit", "syntax-check",
                         "syntax-check.xml")
    d = os.path.dirname(junit)
    if not os.path.isdir(d):
        os.makedirs(d)
    if os.path.exists(junit):
        os.remove(junit)

    args = (["syntax-check", "--groupbymetadata", "--junitpath", junit,
             "--settings", "tools/vrunner.json",
             "--exception-file", "tools/syntax-check-exception-file.txt",
             "--mode"] + MODES)
    print("CMD:", " ".join(args))
    sys.stdout.flush()
    t0 = time.time()
    proc = subprocess.run([WRAPPER] + args, capture_output=True, timeout=2400,
                          cwd=SANDBOX)
    out = decode(proc.stdout or b"") + decode(proc.stderr or b"")
    line = "rc={} elapsed={:.0f}s".format(proc.returncode, time.time() - t0)
    print(line)
    with io.open(LOGMAIN, "a", encoding="utf-8") as f:
        f.write("== full syntax-check ==\n{}\n--output--\n{}\n".format(line, out))
    tail = out[-2500:]
    print(tail)
    if proc.returncode == 0:
        print("T5-PREP OK: full command passes locally")
    else:
        sys.exit("FAILED")


if __name__ == "__main__":
    main()
