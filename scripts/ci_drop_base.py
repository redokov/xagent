# Drop the CI infobase ci_neurodoc from the local 1C cluster (idempotent).
# Terminates all sessions of the base, then rac infobase drop --drop-database.
# ASCII-only source. Exit 0 = base absent at the end (dropped or never existed).
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAC = r"C:\Program Files\1cv8\8.5.4.2028\bin\rac.exe"
RAC_HOST = os.environ.get("CI_RAC_HOST", "localhost:1545")
NEW_BASE = os.environ.get("CI_BASE_NAME", "ci_neurodoc")
DROP_DATABASE = os.environ.get("CI_DROP_DATABASE", "1") not in ("0", "false", "no")


def rac(args, timeout=300):
    p = subprocess.run([RAC] + args, capture_output=True, timeout=timeout)
    out = (p.stdout or b"").decode("cp866", errors="replace")
    err = (p.stderr or b"").decode("cp866", errors="replace")
    return p.returncode, out, err


def parse_blocks(text):
    blocks, cur = [], {}
    for line in text.splitlines():
        if not line.strip():
            if cur:
                blocks.append(cur)
                cur = {}
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            if len(v) >= 2 and v.startswith('"') and v.endswith('"'):
                v = v[1:-1].replace('""', '"')
            cur[k] = v
    if cur:
        blocks.append(cur)
    return blocks


def cluster_uuid():
    rc, out, err = rac(["cluster", "list", RAC_HOST])
    blocks = parse_blocks(out)
    if rc != 0 or not blocks or "cluster" not in blocks[0]:
        print("FAILED: cannot read cluster list via rac", flush=True)
        print((out + err).strip(), flush=True)
        sys.exit(1)
    return blocks[0]["cluster"]


def find_infobase(cu, name):
    rc, out, err = rac(["infobase", "summary", "list", "--cluster=" + cu, RAC_HOST])
    if rc != 0:
        print("FAILED: rac infobase summary list rc=%s" % rc, flush=True)
        print((out + err).strip(), flush=True)
        sys.exit(1)
    for b in parse_blocks(out):
        if b.get("name") == name:
            return b.get("infobase")
    return None


def main():
    cu = cluster_uuid()
    print("cluster: %s" % cu, flush=True)

    ib = find_infobase(cu, NEW_BASE)
    if not ib:
        print("OK: base %s is already absent" % NEW_BASE, flush=True)
        return 0

    print("found %s (%s), terminating sessions" % (NEW_BASE, ib), flush=True)
    rc, out, err = rac(["session", "list", "--cluster=" + cu,
                        "--infobase=" + ib, RAC_HOST])
    sessions = [b for b in parse_blocks(out) if b.get("session")]
    for s in sessions:
        rc, out, err = rac(["session", "terminate", "--cluster=" + cu,
                            "--session=" + s["session"], RAC_HOST])
        print("  terminate %s (%s) -> rc=%s"
              % (s["session"], s.get("user-name", "?"), rc), flush=True)
    if not sessions:
        print("  no active sessions", flush=True)

    args = ["infobase", "drop", "--cluster=" + cu, "--infobase=" + ib]
    if DROP_DATABASE:
        args.append("--drop-database")
    args.append(RAC_HOST)
    rc, out, err = rac(args, timeout=600)
    if rc != 0:
        print("FAILED: rac infobase drop rc=%s" % rc, flush=True)
        print((out + err).strip(), flush=True)
        return 1

    if find_infobase(cu, NEW_BASE):
        print("FAILED: base %s still present after drop" % NEW_BASE, flush=True)
        return 1
    print("OK: %s dropped%s" % (NEW_BASE,
          " (database dropped)" if DROP_DATABASE else " (cluster entry only)"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
