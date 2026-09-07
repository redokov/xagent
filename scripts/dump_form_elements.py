#!/usr/bin/env python3
"""Dump managed form elements from 1C Form.xml (logform namespace).

Usage: python scripts/dump_form_elements.py <Form.xml> [--items|--attrs|--cmds]
Prints tree of form items (name / type / title / main attributes).
ASCII output only (names are escaped).
"""
import sys
import xml.etree.ElementTree as ET

LF = "{http://v8.1c.ru/8.3/xcf/logform}"


def txt(el, path):
    v = el.find(path)
    if v is None or v.text is None:
        return ""
    return v.text


def content(el, path):
    """v8:content of a Synonym/Title element."""
    v = el.find(path)
    if v is None:
        return ""
    item = v.find(f"{LF}item/{LF}content")
    if item is not None and item.text:
        return item.text
    return v.text or ""


def dump_item(el, depth):
    name = el.get("name") or ""
    title = content(el, f"{LF}Title")
    typ = el.tag.replace(LF, "")
    line = "  " * depth + (name if name else "<noname>") + f" ({typ})"
    if title and title != name:
        line += f" title='{title}'"
    vis = el.find(f"{LF}Visible")
    if vis is not None:
        line += f" visible={vis.text}"
    dp = el.find(f"{LF}DataPath")
    if dp is not None:
        line += f" data='{dp.text}'"
    print(line)
    # only descend into ChildItems
    ci = el.find(f"{LF}ChildItems")
    if ci is not None:
        for child in ci:
            dump_item(child, depth + 1)


def main():
    path = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "--items"
    tree = ET.parse(path)
    root = tree.getroot()
    if mode == "--items":
        ci = root.find(f"{LF}ChildItems")
        if ci is not None:
            for el in ci:
                dump_item(el, 0)
        # command bar is separate top-level child
        acb = root.find(f"{LF}AutoCommandBar")
        if acb is not None:
            print("[AutoCommandBar]")
            dump_item(acb, 1)
    elif mode == "--attrs":
        for a in root.find(f"{LF}Attributes"):
            name = a.get("name") or ""
            path = txt(a, f"{LF}DataPath")
            print(f"{name} path='{path}'")
    elif mode == "--cmds":
        # form commands: also attribute-based name
        for c in root.find(f"{LF}FormCommands") or []:
            print(c.get("name"))
    elif mode == "--params":
        for p in root.find(f"{LF}Parameters") or []:
            print(p.get("name"))


if __name__ == "__main__":
    main()
