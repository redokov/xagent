# -*- coding: utf-8 -*-
"""Print a byte/char region of the ITS v851 cmdline raw dump.
Usage: python its_dump_region.py START END
"""
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

PATH = r"c:/MyProjects/1cDevTry/docs/its-v851-cmdline-raw.md"

start = int(sys.argv[1])
end = int(sys.argv[2])
s = io.open(PATH, encoding="utf-8").read()
print(s[start:end])
