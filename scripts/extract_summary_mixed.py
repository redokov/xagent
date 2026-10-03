# -*- coding: utf-8 -*-
"""Decode va_1c log with mixed encodings (UTF-8 / CP1251 per line) and
extract the full multi-line summary from the register record + PASS line."""
import io, sys

src = sys.argv[1]
out = sys.argv[2]

raw = open(src, "rb").read()
blines = raw.split(b"\n")

def dec(line_b):
    for enc in ("utf-8", "cp1251", "cp866"):
        try:
            return line_b.decode(enc)
        except Exception:
            continue
    return line_b.decode("utf-8", "replace")

lines = [dec(l) for l in blines]

start = None
for i, l in enumerate(lines):
    if u"NIGHT-REAL-01-INFO: \u0437\u0430\u043f\u0438\u0441\u044c \u0440\u0435\u0433\u0438\u0441\u0442\u0440\u0430" in l:
        start = i
        break

buf = io.open(out, "w", encoding="utf-8")
if start is None:
    buf.write("register record line not found\n")
    buf.write(u"\n".join(lines[-40:]) + u"\n")
else:
    end = start
    for j in range(start + 1, len(lines)):
        if u"\u043d\u0435\u0442; \u043e\u0448\u0438\u0431\u043a\u0430=" in lines[j]:
            end = j
            break
    block = [lines[j] for j in range(start, end + 1)]
    buf.write(u"=== register record block (lines %d..%d) ===\n" % (start, end))
    buf.write(u"\n".join(block) + u"\n\n")
    first = block[0]
    marker = u"\u0440\u0435\u0437\u044e\u043c\u0435="
    idx = first.find(marker)
    tail = first[idx + len(marker):] if idx != -1 else ""
    for extra in block[1:]:
        tail += u"\n" + extra
    endm = tail.find(u"; \u043e\u0448\u0438\u0431\u043a\u0430=")
    summary = tail[:endm] if endm != -1 else tail
    buf.write(u"=== SUMMARY len=%d first-300 ===\n" % len(summary))
    buf.write(summary[:300] + u"\n")
    piii = [w for w in [u"\u0418\u0432\u0430\u043d\u043e\u0432", u"7701234567", u"+7 (495)", u"romashka", u"40702810800000001234"]
            if w in summary]
    buf.write(u"PII_FOUND: " + (u",".join(piii) if piii else u"none") + u"\n")
    buf.write(u"Cyrillic_present: " + (u"yes" if any(u"\u0410" <= c <= u"\u042f" or u"\u0430" <= c <= u"\u044f" for c in summary) else u"no") + u"\n")
buf.close()
print("done -> " + out)
