# -*- coding: utf-8 -*-
# T4 (spec 005): dump every EF_* extension from dev_neirodoc_x and grep
# for РезюмеДляОбзораПредмета / НейроРезюмеСервер to find a shadowing copy.
import io
import os
import shutil
import subprocess

V8 = r"C:\Program Files\1cv8\8.5.4.2028\bin\1cv8.exe"
SERVER = u"localhost"
REF = u"dev_neirodoc_x"
IB_USER = u"Администратор"
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUTDIR = os.path.join(ROOT, "build", "t005_efdump")
LISTFILE = os.path.join(ROOT, "build", "t005_extlist.log")

EXTS = [line.strip().decode("utf-8") if isinstance(line.strip(), bytes) else line.strip()
        for line in open(LISTFILE, "rb").read().decode("utf-8", "ignore").splitlines()]
EXTS = [e for e in EXTS if e.startswith("EF_")]


def dump(ext):
    target = os.path.join(OUTDIR, ext)
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target)
    log = os.path.join(OUTDIR, ext + ".log")
    if os.path.exists(log):
        os.remove(log)
    cmdline = u'"{}" DESIGNER /S"{}" /N"{}" /DumpConfigToFiles "{}" -Extension "{}" /Out"{}" /DisableStartupDialogs'.format(
        V8, u"{}/{}".format(SERVER, REF), IB_USER, target, ext, log)
    proc = subprocess.run(cmdline, timeout=600)
    return proc.returncode, target


def main():
    if os.path.isdir(OUTDIR):
        shutil.rmtree(OUTDIR)
    os.makedirs(OUTDIR)
    report = []
    for ext in EXTS:
        rc, target = dump(ext)
        found = []
        for dirpath, dirnames, filenames in os.walk(target):
            for fn in filenames:
                if fn.lower().endswith((".bsl", ".xml", ".txt")):
                    p = os.path.join(dirpath, fn)
                    try:
                        raw = open(p, "rb").read()
                    except OSError:
                        continue
                    for probe in (u"РезюмеДляОбзораПредмета".encode("utf-8"),
                                  u"НейроРезюмеСервер".encode("utf-8")):
                        if probe in raw:
                            found.append(os.path.relpath(p, target) + " :: " + probe.decode("utf-8"))
        nfiles = sum(len(f) for _, _, f in os.walk(target))
        report.append(u"{} rc={} files={} hits={}".format(ext, rc, nfiles, len(found)))
        for h in found:
            report.append(u"   HIT " + h)
        print(report[-len(found) - 1].encode("ascii", "replace").decode("ascii"))
        for h in found:
            print(("   " + h).encode("ascii", "replace").decode("ascii"))
    with io.open(os.path.join(OUTDIR, "_report.txt"), "w", encoding="utf-8") as f:
        f.write(u"\n".join(report))


if __name__ == "__main__":
    main()
