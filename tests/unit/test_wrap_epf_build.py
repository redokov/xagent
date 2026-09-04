# -*- coding: utf-8 -*-
"""W2a unit tests for scripts/wrap/build_epf.py (pytest).

Same approach as W1 (tests/unit/test_wrap_load.py): dry-run is verified by
running the wrap script as a subprocess and parsing the JSON from stdout;
the mocked success path patches subprocess.run inside the imported module
(the exact object the script uses for the real build).
"""

import importlib.util
import json
import os
import subprocess
import sys
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_cyrillic import build_user  # noqa: E402

WRAP_DIR = os.path.join(ROOT, "scripts", "wrap")
PY = sys.executable


def _run_wrap(script, *extra):
    """Run a wrap script as a subprocess, cwd = project root."""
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


def test_dry_run_argv(tmp_path):
    src = "src/epf/CheckCFE.xml"  # does not exist yet (appears in W2b)
    out = str(tmp_path / "sub" / "CheckCFE.epf")
    p = _run_wrap("build_epf.py", "--source", src, "--out", out, "--dry-run")
    assert p.returncode == 0, (
        "build_epf --dry-run rc=%r stdout=%r stderr=%r"
        % (p.returncode, p.stdout, p.stderr))
    data = json.loads(p.stdout)

    assert data["source"] == src
    assert data["out"] == out
    argv = data["argv"]

    # the epf-build.py utility is the target of the subprocess
    assert any(str(a).endswith("epf-build.py") for a in argv), argv

    # -SourceFile <X> and -OutputFile <Y>
    assert "-SourceFile" in argv
    assert argv[argv.index("-SourceFile") + 1] == src
    assert "-OutputFile" in argv
    assert argv[argv.index("-OutputFile") + 1] == out

    # -UserName value comes from build_cyrillic (never inline Cyrillic)
    assert "-UserName" in argv
    assert argv[argv.index("-UserName") + 1] == build_user()

    # empty password -> -Password must be absent at all
    assert "-Password" not in argv


def test_creates_out_dir(tmp_path):
    out = str(tmp_path / "no" / "such" / "dir" / "CheckCFE.epf")
    p = _run_wrap("build_epf.py", "--source", "X.xml", "--out", out, "--dry-run")
    assert p.returncode == 0, (
        "build_epf --dry-run rc=%r stdout=%r stderr=%r"
        % (p.returncode, p.stdout, p.stderr))
    json.loads(p.stdout)  # payload must still be valid JSON


def test_mocked_success(tmp_path):
    mod = _import_wrap("build_epf")
    out = tmp_path / "build" / "CheckCFE.epf"
    out.parent.mkdir(parents=True)
    out.write_bytes(b"stub-epf-bytes")  # stub <out> created BEFORE the call
    calls = []

    def fake_run(argv, **kw):
        calls.append(list(argv))
        return subprocess.CompletedProcess(argv, 0, stdout="built\n", stderr="")

    with mock.patch.object(mod.subprocess, "run", side_effect=fake_run):
        rc = mod.main(["--source", "src/epf/CheckCFE.xml", "--out", str(out)])

    # epf-build.py exit 0 + existing non-empty <out> -> 0, exactly one attempt
    assert rc == 0
    assert len(calls) == 1, "expected exactly one build attempt, got %d" % len(calls)
    argv = calls[0]
    assert any(str(a).endswith("epf-build.py") for a in argv)
    assert "-SourceFile" in argv and "-OutputFile" in argv
