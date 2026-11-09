# Manage sessions of a cluster infobase: list / terminate all.
# 8.5 rac: `rac session list --cluster=<uuid> <host>`, output blocks
# "key : value" in cp866. terminate: `rac session terminate --cluster=... --session=<uuid>`.
import subprocess, sys, os

RAC = r"C:\Program Files\1cv8\8.5.4.2028\bin\rac.exe"
HOST = "localhost:1545"
CLUSTER = "67cdef87-7bfc-4dae-b8e4-3ea9f8529156"


def run(args):
    p = subprocess.run([RAC] + args, capture_output=True, timeout=120)
    out = p.stdout.decode("cp866", errors="replace")
    err = p.stderr.decode("cp866", errors="replace")
    return p.returncode, out, err


def parse_blocks(text, start_key="session"):
    blocks, cur = [], None
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key == start_key:
            cur = {key: val}
            blocks.append(cur)
        elif cur is not None:
            cur[key] = val
    return blocks


def sessions(infobase_uuid):
    rc, out, err = run(["session", "list", "--cluster=" + CLUSTER, HOST])
    if rc != 0:
        sys.exit("rac session list failed: " + err[:300])
    return [b for b in parse_blocks(out) if b.get("infobase") == infobase_uuid]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    ib_name = sys.argv[2] if len(sys.argv) > 2 else "dev_neirodoc_x"
    rc, out, err = run(["infobase", "summary", "list", "--cluster=" + CLUSTER, HOST])
    if rc != 0:
        sys.exit("rac infobase summary list failed: " + err[:300])
    ib = next((b for b in parse_blocks(out, "infobase") if b.get("name") == ib_name), None)
    if ib is None:
        sys.exit("infobase not found: " + ib_name)
    uuid = ib.get("infobase")
    ss = sessions(uuid)
    if cmd == "list":
        for s in ss:
            print(s.get("session-id"), s.get("app-id"), s.get("user-name"),
                  "hibernate=" + s.get("hibernate", "?"), s.get("started-at", ""))
        print("total:", len(ss))
    elif cmd == "terminate":
        n = 0
        for s in ss:
            rc, out, err = run(["session", "terminate", "--cluster=" + CLUSTER,
                                "--session=" + s["session"], HOST])
            print("terminate", s.get("session-id"), s.get("app-id"), "->", "ok" if rc == 0 else err[:80])
            n += 1 if rc == 0 else 0
        print("terminated:", n, "of", len(ss))
    else:
        sys.exit("usage: ci_sessions.py [list|terminate] [infobase-name]")


if __name__ == "__main__":
    main()
