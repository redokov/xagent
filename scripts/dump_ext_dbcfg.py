# -*- coding: utf-8 -*-
"""Dump DB configuration of an extension (cyrillic-safe, list-args only).

Dumps what is SAVED IN DB for the extension (DESIGNER /DumpDBCfg -Extension),
not the saved/loaded main config (/DumpCfg) and not the XML dump
(/DumpConfigToFiles). Then checks for a method name in the dumped cfe
(if the result is a cfe binary, only reports size; the cfe is a container,
method name may be compressed - use -Extension compare via db-load-xml instead).

Base: Srvr=localhost Ref=dev_neirodoc_x User=Администратор no password.
Pattern etalon: TabDocLoad/scripts/dt_manager.py.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(r"C:\Program Files\1cv8\8.5.4.1683\bin")
SRVR_REF = r"localhost\dev_neirodoc_x"
IB_USER = "Администратор"
OUT_DIR = ROOT / ".tmp-ext-dump"


def run(cmd, timeout=3600):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    for k in ("TEMP", "TMP"):
        v = env.get(k)
        if v and "~" in v:
            try:
                long_p = os.path.realpath(v)
                if long_p and os.path.isdir(long_p):
                    env[k] = long_p
            except Exception:
                pass
    return subprocess.run(cmd, capture_output=True, timeout=timeout, env=env)


def designer(args, log_name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log = OUT_DIR / log_name
    cmd = [str(BIN / "1cv8.exe"), "DESIGNER", "/S", SRVR_REF,
           f"/N{IB_USER}", "/DisableStartupDialogs", "/Out", str(log)] + args
    r = run(cmd)
    log_path = Path(str(log))
    text = ""
    if log_path.exists():
        data = log_path.read_bytes()
        for enc in ("utf-8", "cp866"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    return r.returncode, text


def main():
    ext = sys.argv[1] if len(sys.argv) > 1 else "НейроРезюмеСогласования"
    out = str(OUT_DIR / "dbcfg_dump.cfe")
    rc, text = designer(["/DumpDBCfg", out, "-Extension", ext], "dumpdb_log.txt")
    print("returncode:", rc)
    print(text[:600])
    f = Path(out)
    print("dumped:", f.exists(), f.stat().st_size if f.exists() else 0, "bytes")


if __name__ == "__main__":
    main()
