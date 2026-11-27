"""Find the installed Hermes from its own launcher and build commands that run its Python.

Hermes keeps no venv in its checkout. The launcher prints the command that runs the Hermes
tool Python. This module runs that command, reads `sys.path` from it, and picks the checkout
and the package folder. It uses the standard library only, so scripts can run it before the
project environment exists.

The launcher run is read-only by design and never lets Hermes install. `launcher_env` removes
HERMES_HOME, so the launcher uses its own default home (`~/.hermes`). It sets
HERMES_DISABLE_LAZY_INSTALLS=1, so Hermes exits with an error when no dependency environment
exists. Two hermes-marked tests check that a fresh lookup leaves the dependency store and the
git status and HEAD of the installed checkout unchanged.
"""

from __future__ import annotations

import ast
import functools
import importlib.metadata
import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

LAUNCHER_TIMEOUT_SECONDS = 60
LAUNCHER_NAME = "hermes"
SYS_PATH_MARK = "sys.path = "
# A digit after the name keeps `fastapi-cli-0.0.1.dist-info` out of the match.
FASTAPI_DIST_INFO_PATTERN = "fastapi-[0-9]*.dist-info"

# Runs as `python -I -c PRELUDE <tree> <site> <script-or--c> ...`. Plain list inserts put the
# tree and the package folder first on sys.path. The prelude never reads the .pth files of the
# package folder: the Hermes generation holds an editable finder that maps Hermes modules back
# to the installed checkout, and so it would hide a tag tree.
PRELUDE = """
import runpy
import sys

sys.dont_write_bytecode = True
tree, site, *rest = sys.argv[1:]
sys.path.insert(0, site)
sys.path.insert(0, tree)
if not rest:
    sys.exit("hermes_runtime prelude: no script and no -c")
if rest[0] == "-c":
    code, *args = rest[1:]
    sys.argv = ["-c", *args]
    exec(compile(code, "<string>", "exec"), {"__name__": "__main__"})
else:
    script, *args = rest
    sys.argv = [script, *args]
    runpy.run_path(script, run_name="__main__")
"""


class HermesRuntimeError(RuntimeError):
    """A launcher exists, but its runtime cannot be read."""


@dataclass(frozen=True)
class Runtime:
    python: Path
    checkout: Path
    site_packages: Path


def find_launcher(env: Mapping[str, str] | None = None) -> Path | None:
    """Return the hermes launcher file, or None when none exists.

    HERMES_BIN names the launcher. A value with a slash is a path. A bare name goes through
    PATH. A blank value counts as unset.
    """
    source = os.environ if env is None else env
    configured = source.get("HERMES_BIN", "").strip()
    if "/" in configured:
        path = Path(configured)
        return path if path.is_file() else None
    found = shutil.which(configured or LAUNCHER_NAME, path=source.get("PATH", ""))
    return Path(found).absolute() if found else None


def launcher_env(env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Copy env for a launcher run: no HERMES_HOME, and no lazy install.

    With HERMES_DISABLE_LAZY_INSTALLS=1 the Hermes bootstrap exits loudly when no dependency
    environment is committed. It never installs into the real home.
    """
    copy = dict(os.environ if env is None else env)
    copy.pop("HERMES_HOME", None)
    copy["HERMES_DISABLE_LAZY_INSTALLS"] = "1"
    return copy


def _failure(launcher: Path, step: str) -> HermesRuntimeError:
    return HermesRuntimeError(f"hermes runtime: {launcher}: {step}")


def _run(argv: list[str], launcher: Path, env: dict[str, str], step: str) -> str:
    try:
        done = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=LAUNCHER_TIMEOUT_SECONDS,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise _failure(launcher, f"{step} timed out after {LAUNCHER_TIMEOUT_SECONDS} s") from error
    except OSError as error:
        raise _failure(launcher, f"{step} did not start: {error}") from error
    if done.returncode != 0:
        tail = done.stderr.strip()[-200:]
        raise _failure(launcher, f"{step} exited {done.returncode}: {tail}")
    return done.stdout


def _parse_command(launcher: Path, text: str) -> list[str]:
    try:
        command = json.loads(text)
    except json.JSONDecodeError as error:
        raise _failure(launcher, "launcher output is not JSON") from error
    if not isinstance(command, list) or not command:
        raise _failure(launcher, "launcher output is not a non-empty JSON list")
    if not all(isinstance(item, str) for item in command):
        raise _failure(launcher, "launcher output holds an item that is not a string")
    python = Path(command[0])
    if not python.is_absolute() or not python.is_file():
        raise _failure(launcher, f"command[0] is not an absolute existing file: {command[0]!r}")
    return command


def _parse_sys_path(launcher: Path, text: str) -> list[str]:
    start = text.find(SYS_PATH_MARK + "[")
    end = text.find("]", start) if start >= 0 else -1
    if end < 0:
        raise _failure(launcher, "site run printed no sys.path list")
    try:
        entries = ast.literal_eval(text[start + len(SYS_PATH_MARK) : end + 1])
    except (ValueError, SyntaxError) as error:
        raise _failure(launcher, "sys.path list cannot be parsed") from error
    if not isinstance(entries, list) or not all(isinstance(item, str) for item in entries):
        raise _failure(launcher, "sys.path list holds an item that is not a string")
    return entries


def _pick(launcher: Path, entries: list[str]) -> tuple[Path, Path]:
    checkout = next(
        (Path(entry) for entry in entries if (Path(entry) / "hermes_constants.py").is_file()),
        None,
    )
    if checkout is None:
        raise _failure(launcher, "no sys.path entry holds hermes_constants.py")
    site_packages = next(
        (
            Path(entry)
            for entry in entries
            if entry.endswith("site-packages") and any(Path(entry).glob(FASTAPI_DIST_INFO_PATTERN))
        ),
        None,
    )
    if site_packages is None:
        raise _failure(launcher, "no site-packages entry holds a fastapi dist-info folder")
    return checkout, site_packages


def resolve(launcher: Path, env: Mapping[str, str] | None = None) -> Runtime:
    """Run the launcher, then its Python, and read the checkout and the package folder."""
    run_env = launcher_env(env)
    command = _parse_command(
        launcher,
        _run(
            [str(launcher), "--print-runtime-command", "--module", "site"],
            launcher,
            run_env,
            "print-runtime-command",
        ),
    )
    entries = _parse_sys_path(launcher, _run(command, launcher, run_env, "site run"))
    checkout, site_packages = _pick(launcher, entries)
    return Runtime(python=Path(command[0]), checkout=checkout, site_packages=site_packages)


@functools.cache
def installed() -> Runtime | None:
    """Return the installed Hermes runtime, or None when no launcher exists.

    A launcher that exists but fails raises HermesRuntimeError. The error is never caught here.
    """
    launcher = find_launcher()
    return None if launcher is None else resolve(launcher)


def package_versions(site_packages: Path) -> dict[str, str]:
    """Return {metadata Name: Version} for the dist-info folders in site_packages."""
    versions: dict[str, str] = {}
    for dist in importlib.metadata.distributions(path=[str(site_packages)]):
        name = dist.metadata["Name"]
        if name:
            versions[name] = dist.version
    return versions


def python_command(runtime: Runtime, *argv: str, tree: Path | None = None) -> list[str]:
    """Build a command that runs the Hermes Python with the tree and the packages first.

    argv follows the python command line: a script then its arguments, or "-c", code, arguments.
    """
    return [
        str(runtime.python),
        "-I",
        "-c",
        PRELUDE,
        str(tree or runtime.checkout),
        str(runtime.site_packages),
        *argv,
    ]


def snippet_env(hermes_home: Path) -> dict[str, str]:
    """Return an environment for a snippet run: the tmp home, no bytecode, no lazy install."""
    copy = dict(os.environ)
    copy["HERMES_HOME"] = str(hermes_home)
    copy["PYTHONDONTWRITEBYTECODE"] = "1"
    copy["HERMES_DISABLE_LAZY_INSTALLS"] = "1"
    return copy
