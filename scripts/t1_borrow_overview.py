#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1: копирование общего модуля ОбзорЗадач из основной конфигурации в CFE.

- байтовая копия: src/cf/CommonModules/ОбзорЗадач.xml
                   src/cf/CommonModules/ОбзорЗадач/Ext/Module.bsl
  -> src/cfe/neurodoc-summary/CommonModules/...
- идемпотентные вставки в Configuration.xml и ConfigDumpInfo.xml
"""
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFE = ROOT / "src" / "cfe" / "neurodoc-summary"

SRC_XML = ROOT / "src" / "cf" / "CommonModules" / "ОбзорЗадач.xml"
SRC_MOD = ROOT / "src" / "cf" / "CommonModules" / "ОбзорЗадач" / "Ext" / "Module.bsl"
DST_XML = CFE / "CommonModules" / "ОбзорЗадач.xml"
DST_MOD = CFE / "CommonModules" / "ОбзорЗадач" / "Ext" / "Module.bsl"
CONF_XML = CFE / "Configuration.xml"
DUMP_XML = CFE / "ConfigDumpInfo.xml"

UUID = "c8817a95-b8c9-45eb-8317-adef4c971ac6"
NAME = "ОбзорЗадач"


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path: Path):
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if bom else "utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    return text, bom, nl


def write_text(path: Path, text: str, bom: bool, nl: str):
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))


def to_lines(text: str):
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def main():
    for p in (SRC_XML, SRC_MOD, CONF_XML, DUMP_XML):
        if not p.is_file():
            print("MISSING: %s" % p)
            sys.exit(2)

    if UUID not in SRC_XML.read_text(encoding="utf-8-sig"):
        print("UUID %s not found in source xml - abort" % UUID)
        sys.exit(2)

    # 1. байтовые копии
    DST_MOD.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC_XML, DST_XML)
    shutil.copyfile(SRC_MOD, DST_MOD)

    s_xml, d_xml = sha1(SRC_XML), sha1(DST_XML)
    s_mod, d_mod = sha1(SRC_MOD), sha1(DST_MOD)
    print("src  %s  size=%d sha1=%s" % (SRC_XML, SRC_XML.stat().st_size, s_xml))
    print("dst  %s  size=%d sha1=%s" % (DST_XML, DST_XML.stat().st_size, d_xml))
    print("src  Module.bsl  size=%d sha1=%s" % (SRC_MOD.stat().st_size, s_mod))
    print("dst  Module.bsl  size=%d sha1=%s" % (DST_MOD.stat().st_size, d_mod))
    if s_xml != d_xml or s_mod != d_mod:
        print("sha1 MISMATCH - abort")
        sys.exit(1)
    print("sha1 match: yes")

    # 2. Configuration.xml (идемпотентно)
    text, bom, nl = read_text(CONF_XML)
    lines = to_lines(text)
    conf_line = "\t\t\t<CommonModule>%s</CommonModule>" % NAME
    anchor = "\t\t\t<CommonModule>НейроРезюмеСервер</CommonModule>"
    if conf_line in lines:
        print("Configuration.xml: entry already present (no change)")
    else:
        idx = lines.index(anchor)
        lines.insert(idx + 1, conf_line)
        write_text(CONF_XML, nl.join(lines), bom, nl)
        print("Configuration.xml: inserted after line %d" % (idx + 1))

    # 3. ConfigDumpInfo.xml (идемпотентно)
    text, bom, nl = read_text(DUMP_XML)
    lines = to_lines(text)
    l1 = '\t\t<Metadata name="CommonModule.%s" id="%s" configVersion="%s"/>' % (NAME, UUID, d_xml)
    l2 = '\t\t<Metadata name="CommonModule.%s.Module" id="%s.0" configVersion="%s"/>' % (NAME, UUID, d_mod)
    has1 = any('name="CommonModule.%s"' % NAME in x for x in lines)
    has2 = any('name="CommonModule.%s.Module"' % NAME in x for x in lines)
    if has1 and has2:
        print("ConfigDumpInfo.xml: entries already present (no change)")
    else:
        anchor = next(
            x for x in lines if 'name="CommonModule.НейроРезюмеСервер.Module"' in x
        )
        idx = lines.index(anchor)
        lines.insert(idx + 2, l2)
        lines.insert(idx + 1, l1)
        write_text(DUMP_XML, nl.join(lines), bom, nl)
        print("ConfigDumpInfo.xml: inserted after line %d" % (idx + 1))

    print("OK: T1 borrow done")


if __name__ == "__main__":
    main()
