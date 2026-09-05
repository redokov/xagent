# -*- coding: utf-8 -*-
"""jrn_summary.py — summary of tests/logs/jrn_t15*.xml (T15 diagnostics).

Usage: python scripts/jrn_summary.py [path] [out.txt]
Extracts Date | Level | Comment per event-log record into a UTF-8 report
(console is unreliable for Cyrillic — byte-first rule).

XML shape (v8e:EventLog): each record element is <v8e:Event> whose FIRST
child is <v8e:Level>; each record contains a nested <v8e:Event> (event name).
Records are split on "<v8e:Event><v8e:Level>" boundaries; Comment may be
self-closed (<v8e:Comment/>) or paired.
"""
import io
import re
import sys

DEFAULT = "tests/logs/jrn_t15_final.xml"


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    out_path = sys.argv[2] if len(sys.argv) > 2 else "tests/logs/jrn_t15_summary.txt"
    with open(path, encoding="utf-8") as f:
        t = f.read()
    # one chunk per record: record starts with <v8e:Event> + <v8e:Level>
    chunks = re.split(r"<v8e:Event>\s*<v8e:Level>", t)
    with io.open(out_path, "w", encoding="utf-8") as out:
        out.write("records=%d\n" % max(0, len(chunks) - 1))
        for chunk in chunks[1:]:
            lv = re.search(r"^([^<]*)", chunk).group(1).strip()
            d = re.search(r"<v8e:Date>([^<]*)</v8e:Date>", chunk)
            cm = re.search(
                r"<v8e:Comment[^>]*/>|<v8e:Comment[^>]*>(.*?)</v8e:Comment>",
                chunk, re.S)
            comment = ""
            if cm and cm.group(0).rstrip().endswith("/>") is False:
                comment = re.sub(r"<[^>]+>", "", cm.group(1) or "").strip()
            out.write("%s | %s | %s\n" % (d.group(1) if d else "?", lv, comment))
    print("written:", out_path)


if __name__ == "__main__":
    main()
