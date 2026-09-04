# -*- coding: utf-8 -*-
# Safe UTF-8 edits for BSL/XML sources.
#
# Usage:
#   python3 scripts/apply_bsl_edits.py ops.json    ops.json: [{"file": "...", "find": "...", "replace": "..."}]
#   python3 scripts/apply_bsl_edits.py             ops JSON from stdin
#
# "find" found -> replace applied once -> OK.
# "find" found and replace is None -> ALREADY_APPLIED (no change).
# "find" not found -> ANCHOR_MISSING.

import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def apply_ops(ops):
    results = []
    for op in ops:
        path = op['file']
        if not os.path.isabs(path):
            path = os.path.join(ROOT, path)
        find = op.get('find')
        replace = op.get('replace')
        if not os.path.exists(path):
            results.append({'file': path, 'status': 'NOT_FOUND'})
            continue
        text = io.open(path, 'r', encoding='utf-8').read()
        if find and find in text:
            if replace is None:
                results.append({'file': path, 'status': 'ALREADY_APPLIED'})
            else:
                text = text.replace(find, replace, 1)
                io.open(path, 'w', encoding='utf-8').write(text)
                results.append({'file': path, 'status': 'OK'})
        else:
            results.append({'file': path, 'status': 'ANCHOR_NOT_FOUND'})
    return results

def main():
    if len(sys.argv) > 1:
        ops = json.load(io.open(sys.argv[1], 'r', encoding='utf-8'))
    else:
        ops = json.loads(sys.stdin.read())
    results = apply_ops(ops)
    for r in results:
        print(r['status'], r['file'])
    bad = [r for r in results if r['status'] != 'OK']
    sys.exit(2 if bad else 0)

if __name__ == '__main__':
    main()
