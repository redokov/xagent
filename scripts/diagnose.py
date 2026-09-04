"""One-shot Cyrillic / binary diagnostic.

Usage:
    python3 scripts/diagnose.py <file> [<reference>]

Prints:
    - File size
    - Replacement chars (\ufffd) check — indicates mangled source
    - First 100 bytes in hex + utf-8 lossy
    - Non-ASCII byte positions in first 500 bytes
    - If reference given: first byte-level mismatch with context
"""
import sys


def diagnose(path, ref_path=None):
    data = open(path, 'rb').read()
    print(f"=== {path} ===")
    print(f"size: {len(data)} bytes")
    decoded = data.decode('utf-8', errors='replace')
    if '\ufffd' in decoded:
        cnt = decoded.count('\ufffd')
        print(f"!!! {cnt} REPLACEMENT CHARS \u2014 source was mangled")
    print(f"first 100 bytes hex: {data[:100].hex()}")
    print(f"first 100 bytes utf-8 (lossy): {decoded[:100]!r}")
    non_ascii = [i for i, b in enumerate(data[:500]) if b >= 128]
    if non_ascii:
        sample = non_ascii[:10]
        more = '...' if len(non_ascii) > 10 else ''
        print(f"non-ASCII byte positions in first 500: {sample}{more}")
    if ref_path:
        ref = open(ref_path, 'rb').read()
        for i, (a, b) in enumerate(zip(data, ref)):
            if a != b:
                print()
                print(f"=== MISMATCH at byte {i} ===")
                print(f"  got:  0x{a:02x}")
                print(f"  want: 0x{b:02x}")
                ctx_a = data[max(0, i - 15):i + 15].decode('utf-8', errors='replace')
                ctx_b = ref[max(0, i - 15):i + 15].decode('utf-8', errors='replace')
                print(f"  context got:  {ctx_a!r}")
                print(f"  context want: {ctx_b!r}")
                return 1
        if len(data) != len(ref):
            print()
            print(f"length differs: got {len(data)}, want {len(ref)}")
            return 1
        print()
        print("MATCH")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(diagnose(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
