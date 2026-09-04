# -*- coding: utf-8 -*-
r"""W2b unit tests for scripts/wrap/run_epf.py (pytest).

Same approach as W1/W2a (tests/unit/test_wrap_epf_build.py): the dry-run is
verified by running the wrap script as a subprocess and parsing the JSON from
stdout; the mocked success/no-result paths patch subprocess.run inside the
imported module (the exact object the script uses for the real run).

Cyrillic references are \u-escape literals (ASCII-only source - no inline
Cyrillic in this file at all).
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
from build_cyrillic import build_user  # noqa: E402

WRAP_DIR = os.path.join(ROOT, "scripts", "wrap")
PY = sys.executable

# 'ЗавершитьРаботуСистемы(Ложь)' as an ASCII escape literal (independent ref)
ZAPR = (
    "\u0417\u0430\u0432\u0435\u0440\u0448\u0438\u0442\u044c"
    "\u0420\u0430\u0431\u043e\u0442\u0443"
    "\u0421\u0438\u0441\u0442\u0435\u043c\u044b"
    "(\u041b\u043e\u0436\u044c)"
)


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
    spec = importlib.util.spec_from_file_location("wrap_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_dry_run_argv():
    epf = "tests/tools/CheckCFE.epf"  # need not exist: dry-run is string building
    p = _run_wrap("run_epf.py", "--epf", epf, "--dry-run")
    assert p.returncode == 0, (
        "run_epf --dry-run rc=%r stdout=%r stderr=%r"
        % (p.returncode, p.stdout, p.stderr)
    )
    data = json.loads(p.stdout)

    assert data["timeout"] == 180
    argv = data["argv"]

    # the 1cv8 ENTERPRISE /Execute <epf> recipe
    assert argv[0].endswith("1cv8.exe"), argv
    assert argv[1] == "ENTERPRISE"
    assert "/Execute" in argv
    assert argv[argv.index("/Execute") + 1] == epf
    assert "/Out" in argv
    assert "/DisableStartupDialogs" in argv
    assert "/DisableStartupMessages" in argv
    assert "/S" in argv
    assert argv[argv.index("/S") + 1] == "localhost/dev_neirodoc_x"

    # empty password -> NO argument starting with /P at all
    assert not any(str(a).startswith("/P") for a in argv), argv

    # /N is glued to the user name from build_cyrillic (never inline)
    n_args = [a for a in argv if str(a).startswith("/N")]
    assert len(n_args) == 1, argv
    assert n_args[0] == "/N" + build_user()


def test_result_check_ok_and_missing(tmp_path):
    mod = _import_wrap("run_epf")
    logs = []
    logger = lambda level, msg, **data: logs.append((level, msg, data))

    # OK case: the (mocked) EPF writes the result file with DONE=1.
    result = tmp_path / "epf_result.txt"
    result.write_text("STALE=1\n", encoding="utf-8")  # stale file from a "previous" run

    def fake_run_ok(argv, **kw):
        # the real flow must have deleted the stale file before the run
        assert not result.exists(), "stale result file was not removed before the run"
        result.write_text("TS=123\nEXT=ext1;version=1\nDONE=1\n", encoding="utf-8")
        return subprocess.CompletedProcess(argv, 0, stdout="ok\n", stderr="")

    with mock.patch.object(mod.subprocess, "run", side_effect=fake_run_ok):
        rc = mod.run("X.epf", str(result), 10, logger)
    assert rc == 0
    assert "DONE=1" in result.read_text(encoding="utf-8")

    # Missing case: the process exits 0 but no result file appears.
    result2 = tmp_path / "nope.txt"

    def fake_run_missing(argv, **kw):
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    with mock.patch.object(mod.subprocess, "run", side_effect=fake_run_missing):
        rc = mod.run("X.epf", str(result2), 10, logger)
    assert rc == 3
    assert not result2.exists()

    # the JSONL-style logger was used for the result check in both cases
    msgs = [m for (_, m, _) in logs]
    assert "result check" in msgs


def test_bs_module_selfcloses():
    os.chdir(ROOT)
    p = glob.glob(
        os.path.join("src", "epf", "CheckCFE", "**", "Module.bsl"), recursive=True
    )
    assert len(p) == 1, p
    data = open(p[0], "rb").read()
    # no BOM
    assert data[:3] != b"\xef\xbb\xbf", "BOM!"
    # R6: the self-close call appears exactly once
    assert data.count(ZAPR.encode("utf-8")) == 1
