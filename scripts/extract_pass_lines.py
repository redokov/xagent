# -*- coding: utf-8 -*-
"""Extract summary + PII check lines from a fresh va_1c log -> ASCII-safe file."""
import io, re, sys

src = sys.argv[1]
out = sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else "PASS"

raw = open(src, "rb").read().decode("utf-8-sig", "replace")
lines = raw.splitlines()
hits = []
for ln in lines:
    if ("NIGHT-REAL-01-PASS" in ln or "NIGHT-REAL-02-PASS" in ln
        or "NIGHT-REAL-01-INFO" in ln or "NIGHT-REAL-02-INFO" in ln
        or "NIGHT-REAL-01-FAIL" in ln or "NIGHT-REAL-02-FAIL" in ln
        or "не выполнен" in ln):
        hits.append(ln.strip()[:600])

buf = io.open(out, "w", encoding="utf-8")
for h in hits:
    buf.write(h + "\n")
buf.close()
print("extracted %d lines -> %s" % (len(hits), out))
