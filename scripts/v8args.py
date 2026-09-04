# -*- coding: utf-8 -*-
"""v8args.py - argv builders for 1C launch recipes (ASCII-only source).

Every function returns a plain list of strings suitable for:
    subprocess.run(argv, shell=False)

Cyrillic strings are imported ONLY from scripts/build_cyrillic.py
(never typed inline). Slashes are always '/'. For an EMPTY password the
password key (/P, -Password) is not passed at all.

Source of truth: docs/1c-launch-recipes.md (recipes) and .v8-project.json
(v8path, server/ref/user/password).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_cyrillic import build_user, build_ext_name  # noqa: E402

# --- Module constants -------------------------------------------------------

V8_BIN_DIR = "C:/Program Files/1cv8/8.5.4.1683/bin"
V8_EXE = V8_BIN_DIR + "/1cv8.exe"
IBCMD_EXE = V8_BIN_DIR + "/ibcmd.exe"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_FILE = PROJECT_ROOT + "/.v8-project.json"
CFE_DIR = PROJECT_ROOT + "/src/cfe/neurodoc-summary"
LOG_DIR = PROJECT_ROOT + "/tests/logs"

DB_LOAD_XML = "C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.py"
EPF_BUILD = "C:/Users/r.edokov/.pi/agent/skills/epf-build/scripts/epf-build.py"

PY = sys.executable

# NOTE: build_ext_name() parses 'src/cfe/neurodoc-summary/Configuration.xml'
# with a path relative to CWD - call these functions from the project root.


def load_project():
    """Read .v8-project.json and return it as a dict."""
    with open(PROJECT_FILE, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def _db():
    """Return databases[0] (server/ref/user/password) of the default entry."""
    return load_project()["databases"][0]


def _auth_args(db):
    """'-UserName <user>' (from build_cyrillic) + '-Password <pw>' only if non-empty."""
    args = ["-UserName", build_user()]
    if db["password"]:
        args += ["-Password", db["password"]]
    return args


def designer_load_extension_args(update_db):
    """argv for db-load-xml.py: Full load of the CFE extension.

    update_db=False - first pass (without -UpdateDB)
    update_db=True  - second pass (with -UpdateDB)
    """
    db = _db()
    args = [
        PY, DB_LOAD_XML,
        "-V8Path", V8_BIN_DIR,
        "-InfoBaseServer", db["server"],
        "-InfoBaseRef", db["ref"],
    ]
    args += _auth_args(db)
    args += [
        "-ConfigDir", CFE_DIR,
        "-Mode", "Full",
        "-Extension", build_ext_name(),
    ]
    if update_db:
        args.append("-UpdateDB")
    return args


def epf_build_args(source_xml, output_epf):
    """argv for epf-build.py: build an .epf from a root XML source file."""
    db = _db()
    args = [
        PY, EPF_BUILD,
        "-V8Path", V8_BIN_DIR,
        "-InfoBaseServer", db["server"],
        "-InfoBaseRef", db["ref"],
    ]
    args += _auth_args(db)
    args += [
        "-SourceFile", source_xml,
        "-OutputFile", output_epf,
    ]
    return args


def enterprise_execute_epf_args(epf_path, out_log):
    """argv for 1cv8.exe ENTERPRISE /Execute (headless EPF run).

    NO /P - the password is empty. /S is a single 'server/ref' argument.
    """
    db = _db()
    return [
        V8_EXE,
        "ENTERPRISE",
        "/S", db["server"] + "/" + db["ref"],
        "/N" + build_user(),
        "/Execute", epf_path,
        "/DisableStartupDialogs",
        "/DisableStartupMessages",
        "/Out", out_log,
    ]


def designer_delete_extension_args():
    """argv for 1cv8.exe DESIGNER /DeleteExtension (fallback path).

    NO /P - the password is empty. Log goes to tests/logs/designer-delete-ext.log.
    """
    db = _db()
    return [
        V8_EXE,
        "DESIGNER",
        "/S", db["server"] + "/" + db["ref"],
        "/N" + build_user(),
        "/DeleteExtension", build_ext_name(),
        "/DisableStartupDialogs",
        "/Out", LOG_DIR + "/designer-delete-ext.log",
    ]
