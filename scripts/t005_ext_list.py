# -*- coding: utf-8 -*-
# T4 (spec 005): dump extension list of dev_neirodoc_x to detect
# duplicate/stale extensions shadowing НейроРезюмеСервер.
import io
import os
import subprocess

V8 = r"C:\Program Files\1cv8\8.5.4.2028\bin\1cv8.exe"
SERVER = u"localhost"
REF = u"dev_neirodoc_x"
IB_USER = u"Администратор"
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "t005_extlist.log")


def main():
    log = os.path.abspath(LOG)
    if os.path.exists(log):
        os.remove(log)
    cmdline = u'"{}" DESIGNER /S"{}" /N"{}" /DumpDBCfgList -AllExtensions /Out"{}" /DisableStartupDialogs'.format(
        V8, u"{}/{}".format(SERVER, REF), IB_USER, log)
    proc = subprocess.run(cmdline, timeout=300)
    text = u""
    if os.path.exists(log):
        raw = open(log, "rb").read()
        for enc in ("utf-8-sig", "utf-8", "cp1251"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    print("rc={}".format(proc.returncode))
    print(text)


if __name__ == "__main__":
    main()
