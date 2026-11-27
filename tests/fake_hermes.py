"""A fake hermes launcher, a fake Hermes Python and fake Hermes folders in a tmp directory.

The fake launcher mimics `hermes --print-runtime-command --module site`. It prints a JSON list
whose item 0 is the fake Python. The fake Python prints a `sys.path = [...]` block. The launcher
also appends two lines to an env log, so a test sees the environment that the resolver passes.
"""

from __future__ import annotations

import json
import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

EXECUTABLE = 0o755


@dataclass(frozen=True)
class FakeHermes:
    launcher: Path
    python: Path
    env_log: Path
    checkout: Path
    site_packages: Path
    tool_site_packages: Path


def sys_path_text(entries: Sequence[Path]) -> str:
    """Text that the real site module prints: `sys.path = [` and one quoted path per line."""
    lines = ["sys.path = ["] + [f"    {str(entry)!r}," for entry in entries] + ["]", ""]
    return "\n".join(lines)


def _write_script(path: Path, body: str) -> None:
    path.write_text(f"#!/bin/sh\n{body}", encoding="utf-8")
    path.chmod(EXECUTABLE)


def _write_dist_info(site_packages: Path, name: str, version: str) -> None:
    folder = site_packages / f"{name}-{version}.dist-info"
    folder.mkdir(parents=True)
    lines = ["Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}", ""]
    (folder / "METADATA").write_text("\n".join(lines), encoding="utf-8")


def make_fake_hermes(
    root: Path,
    *,
    packages: Mapping[str, str],
    tool_packages: Mapping[str, str] | None = None,
    launcher_text: str | None = None,
    site_text: str | None = None,
) -> FakeHermes:
    """Build the fake folders under root. The tool site-packages comes first on the sys.path.

    tool_packages adds dist-info folders to the tool site-packages.
    """
    checkout = root / "checkout"
    site_packages = root / "gen" / "lib" / "python3.14" / "site-packages"
    tool_site_packages = root / "tool" / "lib" / "python3.14" / "site-packages"
    for folder in (checkout, site_packages, tool_site_packages):
        folder.mkdir(parents=True)
    (checkout / "hermes_constants.py").write_text("", encoding="utf-8")
    (checkout / "pyproject.toml").write_text(
        '[project]\nname = "hermes-agent"\ndependencies = [\n    "pytest==9.1.1",\n'
        '    "ruff==0.15.22",\n]\n',
        encoding="utf-8",
    )
    for name, version in packages.items():
        _write_dist_info(site_packages, name, version)
    for name, version in (tool_packages or {}).items():
        _write_dist_info(tool_site_packages, name, version)

    python = root / "python"
    site_out = root / "site.out"
    if site_text is None:
        site_text = sys_path_text([tool_site_packages, checkout, site_packages])
    site_out.write_text(site_text, encoding="utf-8")
    _write_script(python, f"cat {shlex.quote(str(site_out))}\n")

    env_log = root / "env.log"
    launcher_out = root / "launcher.out"
    if launcher_text is None:
        launcher_text = json.dumps([str(python), "-I", "-c", "pass"])
    launcher_out.write_text(launcher_text, encoding="utf-8")
    launcher = root / "hermes"
    _write_script(
        launcher,
        f"printf '%s\\n' \"HERMES_HOME=${{HERMES_HOME-unset}}\" "
        f'"HERMES_DISABLE_LAZY_INSTALLS=${{HERMES_DISABLE_LAZY_INSTALLS-unset}}" '
        f">> {shlex.quote(str(env_log))}\n"
        f"cat {shlex.quote(str(launcher_out))}\n",
    )
    return FakeHermes(launcher, python, env_log, checkout, site_packages, tool_site_packages)
