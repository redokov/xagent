# Provision the CI infobase ci_neurodoc on the local 1C cluster (8.5.4.2028).
# Flow: rac read source base params -> (drop existing) -> rac create -> /RestoreIB
#       -> /LoadConfigFromFiles -Extension -> /UpdateDBCfg -Extension.
# ASCII-only source: all Cyrillic via \u escapes.
# Read-only rac queries + documented mutations only. No interactive steps.
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

RAC = r"C:\Program Files\1cv8\8.5.4.2028\bin\rac.exe"
V8 = r"C:\Program Files\1cv8\8.5.4.2028\bin\1cv8.exe"
RAC_HOST = os.environ.get("CI_RAC_HOST", "localhost:1545")
SERVER = os.environ.get("CI_1C_SERVER", "localhost")

SRC_BASE = "dev_neirodoc_x"
NEW_BASE = "ci_neurodoc"
NEW_DBNAME = "ci_neurodoc_x"

DT = os.environ.get("CI_DT_TEMPLATE", r"C:\MyProjects\1cDevTry\build\ci_neurodoc_template.dt")
DT_MIN_BYTES = 100 * 1024 * 1024
BUILD = r"C:\MyProjects\1cDevTry\build"
LOG_RESTORE = os.path.join(BUILD, "ci_restore.log")
LOG_LOADEXT = os.path.join(BUILD, "ci_load_ext.log")
LOG_UPDDB = os.path.join(BUILD, "ci_update_dbcfg.log")

EXT_DIR = os.environ.get("CI_EXT_DIR", r"C:\MyProjects\1cDevTry\src\cfe\neurodoc-summary")
EXT_NAME = "\u041d\u0435\u0439\u0440\u043e\u0420\u0435\u0437\u044e\u043c\u0435\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u044f"
USER = "\u0410\u0434\u043c\u0438\u043d\u0438\u0441\u0442\u0440\u0430\u0442\u043e\u0440"
LOCALE = os.environ.get("CI_LOCALE", "ru_RU")

RESTORE_TIMEOUT = int(os.environ.get("CI_RESTORE_TIMEOUT", "7200"))
LOAD_TIMEOUT = int(os.environ.get("CI_LOAD_TIMEOUT", "3600"))

ERR_WORDS = ("\u041e\u0448\u0438\u0431\u043a\u0430", "rror", "FAILED")


# ---------------------------------------------------------------- rac helpers
def rac(args, timeout=180):
    """Run rac.exe with argv list. Output is cp866 -> decode with replace."""
    p = subprocess.run([RAC] + args, capture_output=True, timeout=timeout)
    out = (p.stdout or b"").decode("cp866", errors="replace")
    err = (p.stderr or b"").decode("cp866", errors="replace")
    return p.returncode, out, err


def parse_blocks(text):
    """rac prints 'key : value' pairs, blocks separated by blank lines."""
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
        die("cannot read cluster list via rac", out + err)
    return blocks[0]["cluster"]


def find_infobase(cu, name):
    rc, out, err = rac(["infobase", "summary", "list", "--cluster=" + cu, RAC_HOST])
    if rc != 0:
        die("rac infobase summary list failed", out + err)
    for b in parse_blocks(out):
        if b.get("name") == name:
            return b.get("infobase")
    return None


def infobase_info(cu, ib_uuid):
    rc, out, err = rac(["infobase", "info", "--cluster=" + cu,
                        "--infobase=" + ib_uuid, RAC_HOST])
    blocks = parse_blocks(out)
    if rc != 0 or not blocks:
        die("rac infobase info failed", out + err)
    return blocks[0]


def list_sessions(cu, ib_uuid):
    rc, out, err = rac(["session", "list", "--cluster=" + cu,
                        "--infobase=" + ib_uuid, RAC_HOST])
    if rc != 0:
        return []
    return [b for b in parse_blocks(out) if b.get("session")]


# ------------------------------------------------------------ misc utilities
def tail_log(path, n=10):
    if not os.path.exists(path):
        return ["<no log file: %s>" % path]
    raw = open(path, "rb").read()
    text = None
    for enc in ("utf-8-sig", "utf-16", "cp1251"):
        try:
            text = raw.decode(enc)
            break
        except Exception:
            continue
    if text is None:
        text = raw.decode("utf-8", errors="replace")
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return lines[-n:] if lines else ["<log is empty>"]


def die(msg, log_tail_text=None):
    print("FAILED: " + msg, flush=True)
    if log_tail_text:
        print("--- rac/1C output ---", flush=True)
        for ln in log_tail_text.splitlines()[-10:]:
            print(ln, flush=True)
    sys.exit(1)


def log_has_error(path):
    for ln in tail_log(path, 40):
        for w in ERR_WORDS:
            if w in ln:
                return ln
    return None


def run_designer(cmd, log_path, timeout, step):
    print("CMD(%s): %s" % (step, cmd), flush=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        die("%s: timeout after %ss" % (step, timeout), "\n".join(tail_log(log_path)))
    if p.returncode != 0:
        die("%s: exit code %s" % (step, p.returncode), "\n".join(tail_log(log_path)))
    bad = log_has_error(log_path)
    if bad:
        die("%s: log reports an error: %s" % (step, bad.strip()),
            "\n".join(tail_log(log_path)))
    print("OK: %s (rc=0)" % step, flush=True)


# -------------------------------------------------------------- provision steps
def step_check_template():
    if not os.path.exists(DT):
        die("DT template not found: %s (wait for ci_dump_ib.py to finish)" % DT)
    size = os.path.getsize(DT)
    if size < DT_MIN_BYTES:
        die("DT template too small: %s bytes (need > %s)" % (size, DT_MIN_BYTES))
    print("OK: DT template %s (%d bytes)" % (DT, size), flush=True)
    return size


def step_drop_existing(cu):
    ib = find_infobase(cu, NEW_BASE)
    if not ib:
        print("OK: no existing %s, nothing to drop" % NEW_BASE, flush=True)
        return
    print("DROP: %s exists (%s), terminating sessions" % (NEW_BASE, ib), flush=True)
    for s in list_sessions(cu, ib):
        rc, out, err = rac(["session", "terminate", "--cluster=" + cu,
                            "--session=" + s["session"], RAC_HOST])
        print("  terminate %s -> rc=%s %s" % (s["session"], rc,
              s.get("user-name", "")), flush=True)
    rc, out, err = rac(["infobase", "drop", "--cluster=" + cu,
                        "--infobase=" + ib, "--drop-database", RAC_HOST])
    if rc != 0:
        die("rac infobase drop failed (drop-database)", out + err)
    if find_infobase(cu, NEW_BASE):
        die("base %s still present after drop" % NEW_BASE)
    print("OK: %s dropped (with database)" % NEW_BASE, flush=True)


def step_create(cu, src):
    dbms = src.get("dbms") or "PostgreSQL"
    dbserver = src.get("db-server") or "localhost"
    dbschema = src.get("db-schema") or ""
    dbuser = os.environ.get("CI_DBMS_LOGIN") or src.get("db-user") or ""
    dbpwd = os.environ.get("CI_DBMS_PASSWORD") or ""

    args = ["infobase", "create", "--cluster=" + cu,
            "--name=" + NEW_BASE,
            "--dbms=" + dbms,
            "--db-server=" + dbserver,
            "--db-name=" + NEW_DBNAME,
            "--locale=" + LOCALE,
            "--create-database"]
    if dbschema:
        args.append("--db-schema=" + dbschema)
    if dbpwd:
        args.append("--db-user=" + dbuser)
        args.append("--db-pwd=" + dbpwd)
    else:
        print("NOTE: no CI_DBMS_PASSWORD set -> creating without db-user/db-pwd"
              " (source security-level=%s)" % src.get("security-level", "?"), flush=True)
    args.append(RAC_HOST)

    print("CREATE: %s / dbms=%s db-server=%s db-name=%s"
          % (NEW_BASE, dbms, dbserver, NEW_DBNAME), flush=True)
    rc, out, err = rac(args, timeout=600)
    if rc != 0:
        die("rac infobase create failed", out + err)
    ib = find_infobase(cu, NEW_BASE)
    if not ib:
        die("created base not visible in cluster list", out)
    print("OK: %s created (%s)" % (NEW_BASE, ib), flush=True)
    return ib


def step_restore(cu):
    # empty base has no users yet -> connect WITHOUT /N /P
    cmd = (f'"{V8}" DESIGNER /S "{SERVER}\\{NEW_BASE}" '
           f'/RestoreIB "{DT}" /Out "{LOG_RESTORE}" /DisableStartupDialogs')
    run_designer(cmd, LOG_RESTORE, RESTORE_TIMEOUT, "RestoreIB")


def step_load_extension():
    cmd = (f'"{V8}" DESIGNER /S "{SERVER}\\{NEW_BASE}" /N "{USER}" /P "" '
           f'/LoadConfigFromFiles "{EXT_DIR}" -Extension "{EXT_NAME}" '
           f'/Out "{LOG_LOADEXT}" /DisableStartupDialogs')
    run_designer(cmd, LOG_LOADEXT, LOAD_TIMEOUT, "LoadConfigFromFiles -Extension")


def step_update_dbcfg():
    cmd = (f'"{V8}" DESIGNER /S "{SERVER}\\{NEW_BASE}" /N "{USER}" /P "" '
           f'/UpdateDBCfg -Extension "{EXT_NAME}" '
           f'/Out "{LOG_UPDDB}" /DisableStartupDialogs')
    run_designer(cmd, LOG_UPDDB, LOAD_TIMEOUT, "UpdateDBCfg -Extension")


def main():
    os.makedirs(BUILD, exist_ok=True)

    size = step_check_template()

    cu = cluster_uuid()
    print("OK: cluster %s" % cu, flush=True)

    src_ib = find_infobase(cu, SRC_BASE)
    if not src_ib:
        die("source base %s not found in cluster %s" % (SRC_BASE, cu))
    src = infobase_info(cu, src_ib)
    print("OK: source %s -> dbms=%s db-server=%s db-name=%s db-user=%s security-level=%s"
          % (SRC_BASE, src.get("dbms"), src.get("db-server"), src.get("db-name"),
             src.get("db-user"), src.get("security-level")), flush=True)

    step_drop_existing(cu)
    ib = step_create(cu, src)
    step_restore(cu)
    step_load_extension()
    step_update_dbcfg()

    info = infobase_info(cu, ib)
    print("", flush=True)
    print("==== SUMMARY ====", flush=True)
    print("base          : %s (%s)" % (NEW_BASE, ib), flush=True)
    print("db            : %s / %s / %s" % (info.get("dbms"), info.get("db-server"),
                                            info.get("db-name")), flush=True)
    print("template      : %s (%d bytes)" % (DT, size), flush=True)
    print("restored      : yes (log %s)" % LOG_RESTORE, flush=True)
    print("extension     : %s loaded and applied (logs %s, %s)"
          % (EXT_NAME, LOG_LOADEXT, LOG_UPDDB), flush=True)
    print("config-version: %s" % info.get("config-version", "?"), flush=True)
    print("OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
