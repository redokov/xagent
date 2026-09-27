# -*- coding: utf-8 -*-
"""Print FAIL/error/notification lines from a 1C VA out-log (cp1251-safe).

Usage: python scripts/inspect_log.py <log_1c> [context_lines]
"""
import re
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
ctx = int(sys.argv[2]) if len(sys.argv) > 2 else 3
raw = open(path, "rb").read()
text = None
for enc in ("cp1251", "utf-8"):
    try:
        text = raw.decode(enc)
        break
    except (UnicodeDecodeError, ValueError):
        continue
if text is None:
    text = raw.decode("cp1251", errors="replace")

lines = text.splitlines()
pat = re.compile(u"FAIL|Ошибк|Уведомл|не выполнен|Ход выполнения|уведомлени", re.I)
hits = [i for i, ln in enumerate(lines) if pat.search(ln)]
shown = set()
for i in hits:
    for j in range(max(0, i - ctx), min(len(lines), i + ctx + 1)):
        if j not in shown:
            shown.add(j)
            print("%d: %s" % (j + 1, lines[j]))
    print("-" * 40)
if not hits:
    print("NO_HITS; tail:")
    for ln in lines[-20:]:
        print(ln)
