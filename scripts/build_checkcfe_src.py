# -*- coding: utf-8 -*-
"""build_checkcfe_src.py - W2b: create src/epf/CheckCFE/ EPF probe sources.

Copies the known-good W2a sample (build/epf/CheckConstants.xml +
build/epf/CheckConstants/ tree) to src/epf/CheckCFE/ and renames the object
CheckConstants -> CheckCFE in every XML file (Python text replacement,
UUIDs untouched). Output files are written WITHOUT BOM (R1).

Cyrillic paths (Forms/<form>/...) are never typed here: the tree is copied
with shutil (copytree) and discovered with glob.glob(..., recursive=True)
(R3). This file is 100% ASCII source.

Usage (from the project root):
    python3 scripts/build_checkcfe_src.py

Layout produced (hierarchical Designer layout, like build/epf/CheckConstants.xml +
build/epf/CheckConstants/: root XML NEXT TO its children dir):
    src/epf/CheckCFE.xml                    <- root XML
    src/epf/CheckCFE/Ext/ObjectModule.bsl
    src/epf/CheckCFE/Forms/<form>.xml
    src/epf/CheckCFE/Forms/<form>/Ext/Form.xml
    src/epf/CheckCFE/Forms/<form>/Ext/Form/Module.bsl
(WV audit fix: the flat layout with the root XML INSIDE the dir made the
Designer look for children at CheckCFE/CheckCFE/... and fail with
"Файл объекта не существует".)
(Module.bsl is a placeholder copy; scripts/build_checkcfe_module.py
regenerates it afterwards.)
"""

import glob
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

SRC_ROOT_XML = "build/epf/CheckConstants.xml"
SRC_TREE = "build/epf/CheckConstants"
DST_DIR = os.path.join("src", "epf", "CheckCFE")
DST_ROOT_XML = os.path.join("src", "epf", "CheckCFE.xml")  # NEXT TO the dir (hierarchical)

OLD = "CheckConstants"
NEW = "CheckCFE"

# UUIDs that must survive the rename (from the W2a sample root XML).
MUST_KEEP_UUIDS = [
    b"c4b581c2-1fd0-4f21-b290-e6aff0da8d00",  # ExternalDataProcessor uuid
    b"f7ea6c6f-422a-4609-8e83-958741b4cf3b",  # xr:ObjectId
    b"083da497-04a9-45ab-95fe-925cf5b24030",  # xr:TypeId
    b"ff8342cf-4461-4f60-bbb7-d0e8d943e6a5",  # xr:ValueId
    b"d21a13f0-380f-4d88-a697-feb78072143b",  # Form uuid
]

BOM = b"\xef\xbb\xbf"


def rename_xml_bytes(data, label):
    """Strip BOM, replace the object name, return new bytes (no BOM)."""
    if data.startswith(BOM):
        data = data[len(BOM):]
    text = data.decode("utf-8")
    text = text.replace(OLD, NEW)
    return text.encode("utf-8")


def main():
    assert os.path.isfile(SRC_ROOT_XML), "missing sample root: " + SRC_ROOT_XML
    assert os.path.isdir(SRC_TREE), "missing sample tree: " + SRC_TREE

    # Idempotent regeneration: clean only our own target dir + root XML.
    if os.path.isdir(DST_DIR):
        shutil.rmtree(DST_DIR)
    elif os.path.isfile(DST_DIR):
        os.remove(DST_DIR)
    if os.path.isfile(DST_ROOT_XML):
        os.remove(DST_ROOT_XML)

    # 1) Copy the source tree (Ext/, Forms/<cyrillic>/...) with shutil.
    #    copytree creates DST_DIR itself; the Cyrillic path components are
    #    produced by copytree - never typed in this ASCII script (R3).
    shutil.copytree(SRC_TREE, DST_DIR)

    # 2) Root XML: copy + rename, placed NEXT TO the children dir
    #    (hierarchical Designer layout, like the build/epf sample).
    root_src = open(SRC_ROOT_XML, "rb").read()
    root_dst = rename_xml_bytes(root_src, "root")
    with open(DST_ROOT_XML, "wb") as f:
        f.write(root_dst)

    # 3) Rename the object in every XML file of the destination tree.
    #    glob pattern is ASCII; the returned paths may contain Cyrillic.
    xml_files = sorted(
        glob.glob(os.path.join(DST_DIR, "**", "*.xml"), recursive=True)
    )
    assert xml_files, "no XML files found in " + DST_DIR
    for p in xml_files:
        raw = open(p, "rb").read()
        new = rename_xml_bytes(raw, p)
        with open(p, "wb") as f:
            f.write(new)

    # 3b) Bind the OnOpen (client ПриОткрытии) handler in the form dump so the
    #     probe's module actually runs when /Execute opens the form. The sample
    #     form has NO <Events> block (nothing was auto-invoked - WV evidence).
    #     Canonical order (observed in real config dumps):
    #       <AutoCommandBar .../> <Events> <ChildItems> <Attributes> ...
    #     English XML event names: OnOpen = ПриОткрытии (client),
    #     OnCreateAtServer = ПриСозданииНаСервере.
    ONOPEN = "OnOpen"
    PROC = "\u041f\u0440\u0438\u041e\u0442\u043a\u0440\u044b\u0442\u0438\u0438"  # ПриОткрытии
    form_xml = glob.glob(
        os.path.join(DST_DIR, "Forms", "**", "Ext", "Form.xml"), recursive=True
    )
    assert len(form_xml) == 1, form_xml
    fx = form_xml[0]
    raw = open(fx, "rb").read()
    assert b"<Events>" not in raw, "already has Events: " + fx
    text = raw.decode("utf-8")
    events_block = (
        "\t<Events>\n"
        "\t\t<Event name=\"" + ONOPEN + "\">" + PROC + "</Event>\n"
        "\t</Events>\n"
    )
    import re as _re
    m2 = _re.search(r"</AutoCommandBar>\s*", text)
    assert m2, "AutoCommandBar close marker missing in " + fx
    text = text[:m2.start()] + "</AutoCommandBar>\n" + events_block + text[m2.end():]
    with open(fx, "wb") as f:
        f.write(text.encode("utf-8"))
    # byte-verify the inserted binding
    data = open(fx, "rb").read()
    assert b"<Event name=\"OnOpen\">" in data
    assert PROC.encode("utf-8") in data

    # 4) Byte verification (bytes, not display).
    for p in xml_files + [DST_ROOT_XML]:
        data = open(p, "rb").read()
        assert not data.startswith(BOM), "BOM in " + p
        assert NEW.encode("utf-8") in data or OLD not in data.decode("utf-8"), p
        assert OLD.encode("utf-8") not in data, "old name left in " + p
        assert data.count(NEW.encode("utf-8")) >= 0

    root_data = open(DST_ROOT_XML, "rb").read()
    assert root_data.count(NEW.encode("utf-8")) == 4, (
        "expected 4 renamed spots in root XML, got %d"
        % root_data.count(NEW.encode("utf-8"))
    )
    for u in MUST_KEEP_UUIDS:
        assert u in root_data or u in b"".join(
            open(p, "rb").read() for p in xml_files
        ), "uuid lost: " + u.decode("ascii")

    # 5) Structure sanity: same file count as the sample tree.
    src_files = glob.glob(os.path.join(SRC_TREE, "**", "*"), recursive=True)
    src_files = [
        s for s in src_files if os.path.isfile(s)
    ]
    dst_files = [
        d
        for d in glob.glob(os.path.join(DST_DIR, "**", "*"), recursive=True)
        if os.path.isfile(d)
    ]
    assert len(dst_files) == len(src_files), (
        "file count mismatch: dst=%d src=%d" % (len(dst_files), len(src_files))
    )
    assert os.path.isfile(DST_ROOT_XML), "root XML missing next to the dir"

    print("OK src/epf/CheckCFE: %d files" % len(dst_files))
    for d in sorted(dst_files):
        print("  " + d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
