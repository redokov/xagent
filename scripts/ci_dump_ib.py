# Dump dev_neirodoc_x to a DT template for CI base provisioning.
# Runs 1cv8 DESIGNER in batch mode (single command string, /Out log).
import subprocess, sys, os

V8 = r"C:\Program Files\1cv8\8.5.4.2028\bin\1cv8.exe"
DT = r"C:\MyProjects\1cDevTry\build\ci_neurodoc_template.dt"
LOG = r"C:\MyProjects\1cDevTry\build\ci_dumpib.log"
USER = "\u0410\u0434\u043c\u0438\u043d\u0438\u0441\u0442\u0440\u0430\u0442\u043e\u0440"  # Cyrillic-safe

os.makedirs(os.path.dirname(DT), exist_ok=True)
cmd = (
    f'"{V8}" DESIGNER /S "localhost\\dev_neirodoc_x" /N "{USER}" /P "" '
    f'/DumpIB "{DT}" /Out "{LOG}" /DisableStartupDialogs'
)
print("CMD:", cmd.encode("utf-8"), flush=True)
p = subprocess.run(cmd, capture_output=True, text=True, timeout=7200)
print("RC:", p.returncode, flush=True)
sys.exit(p.returncode)
