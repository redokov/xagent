# -*- coding: utf-8 -*-
"""Extract full multi-line summary; cut at FIRST '; ошибка=' occurrence.
Usage: extract_summary2.py <va_1c_log> <out.txt> <FEATURE_TAG>"""
import io, sys

src, out, tag = sys.argv[1], sys.argv[2], sys.argv[3]
raw = open(src, "rb").read()
def dec(b):
    for enc in ("utf-8", "cp1251", "cp866"):
        try:
            return b.decode(enc)
        except Exception:
            pass
    return b.decode("utf-8", "replace")
lines = [dec(l) for l in raw.split(b"\n")]

start = None
for i, l in enumerate(lines):
    if (tag + u"-INFO: \u0437\u0430\u043f\u0438\u0441\u044c \u0440\u0435\u0433\u0438\u0441\u0442\u0440\u0430") in l:
        start = i
        break

PII = [u"\u0418\u0432\u0430\u043d\u043e\u0432", u"7701234567", u"+7 (495)",
       u"romashka", u"40702810800000001234"]

# gather the INFO block: from start until the line that contains the first '; ошибка='
block = []
end = None
for j in range(start, len(lines)):
    block.append(lines[j])
    if u"; \u043e\u0448\u0438\u0431\u043a\u0430=" in lines[j]:
        end = j
        break

first = block[0]
marker = u"\u0440\u0435\u0437\u044e\u043c\u0435="
idx = first.find(marker)
tail = first[idx + len(marker):] if idx != -1 else ""
for extra in block[1:]:
    tail += u"\n" + extra
cut = tail.find(u"; \u043e\u0448\u0438\u0431\u043a\u0430=")
summary = tail[:cut] if cut != -1 else tail
summary = summary.strip()

buf = io.open(out, "w", encoding="utf-8")
buf.write(u"=== SUMMARY len=%d ===\n" % len(summary))
buf.write(summary + u"\n")
found = [w for w in PII if w in summary]
buf.write(u"PII_FOUND: " + (u",".join(found) if found else u"none") + u"\n")
cyr = u"yes" if any(u"\u0410" <= c <= u"\u042f" or u"\u0430" <= c <= u"\u044f" for c in summary) else u"no"
buf.write(u"Cyrillic_present: " + cyr + u"\n")
buf.close()
print("done len=%d" % len(summary))
