# -*- coding: utf-8 -*-
"""W1 unit tests for scripts/wrap/ (pytest).

Approach (permitted by the W1 ТЗ): dry-run behavior is verified by running the
wrap scripts as subprocesses with --dry-run and parsing the JSON from stdout —
simpler and more reliable than mocking internal functions. The
validation-failure path (test_load_stops_on_validation_fail) is verified by
patching subprocess.run inside the imported load_cfe module.
"""

import glob
import importlib.util
import json
import os
import subprocess
import sys
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_cyrillic import build_user, build_ext_name  # noqa: E402

WRAP_DIR = os.path.join(ROOT, "scripts", "wrap")
PY = sys.executable


def _run_wrap(script, *extra):
    """Run a wrap script with --dry-run etc. as a subprocess, cwd = project root."""
    return subprocess.run(
        [PY, os.path.join(WRAP_DIR, script)] + list(extra),
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        cwd=ROOT,
    )


def _import_wrap(name):
    """Import scripts/wrap/<name>.py as a module (dry-run-free import)."""
    path = os.path.join(WRAP_DIR, name + ".py")
    spec = importlib.util.spec_from_file_location("wrap_" + name.replace("_", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_load_dry_run_argv():
    p = _run_wrap("load_cfe.py", "--dry-run")
    assert p.returncode == 0, (
        "load_cfe --dry-run rc=%r stdout=%r stderr=%r"
        % (p.returncode, p.stdout, p.stderr))
    data = json.loads(p.stdout)
    argv1 = data["argv"]["pass1"]
    argv2 = data["argv"]["pass2"]

    # pass 1: NO -UpdateDB; pass 2: HAS -UpdateDB (W1 two-pass rule R6/R7)
    assert "-UpdateDB" not in argv1
    assert "-UpdateDB" in argv2

    # no password key at all (empty password -> /P and -Password must be absent)
    for a in argv1 + argv2:
        assert not str(a).startswith("/P"), "unexpected /P flag in argv: %r" % a
    assert "-Password" not in argv1
    assert "-Password" not in argv2

    # the username comes from build_cyrillic (never inline Cyrillic).
    # W1 literal check: any argument starting with /N must equal '/N' + build_user().
    # (db-load-argv passes the user via a separate '-UserName' argument per v8args,
    # so the /N rule is applied to any /N argument present + the -UserName value
    # is explicitly verified against build_user().)
    for a in argv1 + argv2:
        if str(a).startswith("/N"):
            assert a == "/N" + build_user()
    assert "-UserName" in argv1
    assert argv1[argv1.index("-UserName") + 1] == build_user()
    assert "-UserName" in argv2
    assert argv2[argv2.index("-UserName") + 1] == build_user()


def test_load_stops_on_validation_fail():
    mod = _import_wrap("load_cfe")
    calls = []

    def fake_run(argv, **kw):
        argv = list(argv)
        calls.append(argv)
        if any(str(a).endswith("validate_cfe.py") for a in argv):
            return subprocess.CompletedProcess(argv, 1, stdout="ERROR: fake\n", stderr="")
        return subprocess.CompletedProcess(argv, 0, stdout="ok\n", stderr="")

    with mock.patch.object(mod.subprocess, "run", side_effect=fake_run):
        rc = mod.main([])

    # validation failed (exit 1) -> load returns 1 and db-load-xml was NOT called
    assert rc == 1
    assert len(calls) == 1, "expected exactly the validate call, got: %r" % calls
    assert any("validate_cfe.py" in " ".join(str(a) for a in c) for c in calls)
    assert not any("db-load-xml.py" in " ".join(str(a) for a in c) for c in calls)


def test_unload_dry_run_argv():
    p = _run_wrap("unload_cfe.py", "--dry-run")
    assert p.returncode == 0, (
        "unload_cfe --dry-run rc=%r stdout=%r stderr=%r"
        % (p.returncode, p.stdout, p.stderr))
    data = json.loads(p.stdout)
    argv = data["argv"]
    assert "/DeleteExtension" in argv
    os.chdir(ROOT)  # build_ext_name() parses a project-relative path
    ext = build_ext_name()
    assert ext in argv
    assert argv[argv.index("/DeleteExtension") + 1] == ext


def test_no_bom_in_created_files():
    files = sorted(glob.glob(os.path.join(WRAP_DIR, "*.py")))
    assert files, "no scripts/wrap/*.py found"
    for f in files:
        with open(f, "rb") as fh:
            head = fh.read(3)
        assert head != b"\xef\xbb\xbf", "BOM found in %s" % f
