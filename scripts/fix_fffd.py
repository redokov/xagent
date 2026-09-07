#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_fffd.py - remove transport-corrupted U+FFFD chars from 1C feature files.

Known transport corruption (AGENTS.md "Inline Cyrillic is unreliable"): when
Cyrillic compound words (BSL identifiers like "KolichestvoIteratsiy") pass
through the tool transport, a U+FFFD REPLACEMENT CHARACTER is inserted at the
compound-word join. Removing U+FFFD restores the correct text, because 1C BSL
compound identifiers are joined without any separator
("KolichestvoIteratsiy", "RabotaSFailami", "PomestitVoVremennoeHranilishche").

Usage:
    python scripts/fix_fffd.py <file1> [file2 ...]

Verification (exit 1 on failure):
    - after removal, no U+FFFD remains in each file;
    - every token that was adjacent to a removed U+FFFD must exist byte-wise
      in the reference texts (Module.bsl of the extension + the reference
      features 04-e2e-multi / 02-two-versions). A corrupted token that
      cannot be found anywhere is reported and fails the run.
"""

import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_cfe_root = os.path.join(ROOT, "src", "cfe", "neurodoc-summary")
candidates = glob.glob(os.path.join(_cfe_root, "CommonModules", "*", "Ext", "Module.bsl"))
if not candidates:
    sys.stderr.write("Module.bsl not found under %s\n" % _cfe_root)
    sys.exit(2)
MODULE_BSL = candidates[0]

REF_FEATURES = [
    os.path.join(ROOT, "tests", "features", "04-e2e-multi.feature"),
    os.path.join(ROOT, "tests", "features", "02-two-versions.feature"),
]

TOKEN_RE = re.compile("[\u0410-\u044f]{2,}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        sys.stderr.write("usage: python scripts/fix_fffd.py <file1> [file2 ...]\n")
        return 2

    reference_text = ""
    with open(MODULE_BSL, "rb") as f:
        reference_text += f.read().decode("utf-8-sig", "replace")
    for ref in REF_FEATURES:
        if os.path.isfile(ref):
            with open(ref, "rb") as f:
                reference_text += f.read().decode("utf-8-sig", "replace")

    ok_all = True
    for path in argv:
        with open(path, "rb") as f:
            text = f.read().decode("utf-8-sig", "replace")
        # tokens adjacent to removed U+FFFD are the corrupted ones
        suspect = set()
        for m in re.finditer("[А-я�]*�[А-я�]*", text):
            for token in TOKEN_RE.findall(m.group(0)):
                suspect.add(token)
        n = text.count("\ufffd")
        text = text.replace("\ufffd", "")
        with open(path, "wb") as f:
            f.write(text.encode("utf-8"))
        print("%s: removed %d U+FFFD chars" % (path, n))
        missing = [t for t in suspect if t not in reference_text]
        for t in suspect:
            if t in reference_text:
                print("%s: OK %s" % (path, t))
        for t in missing:
            print("%s: SUSPICIOUS %r (not found in references)" % (path, t))
        if missing:
            ok_all = False
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
