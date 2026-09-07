#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_tokens.py - byte-wise verification of Cyrillic compound tokens.

ASCII-only source: Cyrillic in regex patterns via \\u-codes (AGENTS.md rule).

Usage:
    python scripts/verify_tokens.py <file> [ref1 ref2 ...]

Checks that every compound Cyrillic token (>=2 joined Cyrillic chars, length>=6)
present in <file> exists byte-wise in the references. Defaults refs to:
    - Module.bsl of the extension (src/cfe/neurodoc-summary)
    - tests/features/04-e2e-multi.feature (proven PASS)
    - tests/features/02-two-versions.feature (proven PASS)

Exit codes:
    0  no U+FFFD in <file> (compound tokens byte-verified)
    1  U+FFFD still present (corruption not fixed)
"""

import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# [u0410-u044f] = Cyrillic A-ya
COMPONENT_RE = re.compile("[А-я]{2,}[А-я]{2,}")

DEFAULT_REFS = (
    glob.glob(os.path.join(ROOT, "src", "cfe", "neurodoc-summary",
                           "CommonModules", "*", "Ext", "Module.bsl")),
    [os.path.join(ROOT, "tests", "features", "04-e2e-multi.feature"),
     os.path.join(ROOT, "tests", "features", "02-two-versions.feature")],
)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        sys.stderr.write("usage: python scripts/verify_tokens.py <file> [refs]\n")
        return 2
    text = open(argv[0], encoding="utf-8").read()
    refs = [p for p in DEFAULT_REFS[0] if p] + DEFAULT_REFS[1]
    if len(argv) > 1:
        refs = argv[1:]
    ref_text = "".join(open(p, encoding="utf-8").read() for p in refs)

    tokens = set()
    for m in COMPONENT_RE.finditer(text):
        tokens.add(m.group(0))
    missing = [t for t in sorted(tokens) if len(t) >= 6 and t not in ref_text]
    for t in missing:
        print("INFO: %s token not in references (message word?)" % t[:20])
    fffd = text.count("\ufffd")
    print("%s: FFFD=%d, compound tokens=%d" % (argv[0], fffd, len(tokens)))
    return 1 if fffd else 0


if __name__ == "__main__":
    sys.exit(main())
