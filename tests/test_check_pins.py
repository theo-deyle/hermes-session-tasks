"""Tests for the pin gate in scripts/check_pins.py. A fake launcher stands in for Hermes."""

from __future__ import annotations

from pathlib import Path

import check_pins
import pytest
from fake_hermes import make_fake_hermes

PINS = {
    "fastapi": "0.133.1",
    "starlette": "1.9.0",
    "pydantic": "2.14.1",
    "httpx": "0.28.1",
    "pytest": "9.1.1",
    "pytest-cov": "7.1.0",
    "ruff": "0.15.22",
    "pyright": "1.1.414",
}
RUNTIME_NAMES = {
    # The resolver finds the package folder by the lowercase fastapi-[0-9]*.dist-info folder name.
    "fastapi": "fastapi",
    "starlette": "Starlette",
    "pydantic": "Pydantic",
    "httpx": "HTTPX",
}
# find_launcher never reads PATH when HERMES_BIN holds a slash. The fake launcher is a sh script
# that needs `cat`, so the PATH holds only the system folders and never the real hermes folder.
SYSTEM_PATH = "/usr/bin:/bin"


def write_root(root: Path, lock_pins: dict[str, str] | None = None) -> Path:
    """A tmp repo root: a pyproject.toml with the dev pins and a minimal uv.lock."""
    root.mkdir()
    dev = "".join(f'    "{name}=={version}",\n' for name, version in PINS.items())
    (root / "pyproject.toml").write_text(
        f"[project]\nname = 'demo'\n\n[dependency-groups]\ndev = [\n{dev}]\n", encoding="utf-8"
    )
    locked = PINS if lock_pins is None else lock_pins
    packages = "".join(
        f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
        'source = { registry = "https://pypi.org/simple" }\n\n'
        for name, version in locked.items()
    )
    (root / "uv.lock").write_text(f"version = 1\n\n{packages}", encoding="utf-8")
    return root


def runtime_packages(**overrides: str) -> dict[str, str]:
    """Dist-info names in the odd case that Hermes uses, at the pinned versions."""
    versions = {name: PINS[name] for name in RUNTIME_NAMES} | overrides
    return {RUNTIME_NAMES[name]: version for name, version in versions.items()}


def env_for(launcher: Path) -> dict[str, str]:
    return {"PATH": SYSTEM_PATH, "HERMES_BIN": str(launcher)}


def test_compare_runtime_names_a_drifted_package() -> None:
    pins = {"starlette": "1.3.1", "fastapi": "0.133.1", "pydantic": "2.14.1", "httpx": "0.28.1"}
    installed = {**pins, "starlette": "1.9.0"}

    findings = check_pins.compare_runtime(pins, installed)

    assert findings == ["hermes runtime: starlette pin 1.3.1 but the installed Hermes has 1.9.0"]


def test_compare_runtime_names_an_absent_package() -> None:
    pins = {"starlette": "1.9.0", "fastapi": "0.133.1", "pydantic": "2.14.1", "httpx": "0.28.1"}
    installed = {name: version for name, version in pins.items() if name != "httpx"}

    findings = check_pins.compare_runtime(pins, installed)

    assert len(findings) == 1
    assert findings[0].startswith("hermes runtime: httpx pin 0.28.1")
    assert findings[0].endswith("has None")


def test_main_prints_pins_ok_when_dist_info_names_differ_only_in_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_root(tmp_path / "repo")
    fake = make_fake_hermes(tmp_path / "hermes", packages=runtime_packages())

    code = check_pins.main(root, env_for(fake.launcher))

    assert code == 0
    assert capsys.readouterr().out.splitlines() == ["pins ok"]


def test_main_skips_the_runtime_when_no_launcher_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_root(tmp_path / "repo")
    env = {"PATH": "", "HERMES_BIN": str(tmp_path / "missing" / "hermes")}

    code = check_pins.main(root, env)

    assert code == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines == ["skip: no hermes launcher (PATH or HERMES_BIN)", "pins ok"]


def test_main_still_checks_the_lock_when_no_launcher_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_root(tmp_path / "repo", lock_pins={**PINS, "starlette": "1.3.1"})
    env = {"PATH": "", "HERMES_BIN": str(tmp_path / "missing" / "hermes")}

    code = check_pins.main(root, env)

    assert code == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("skip: no hermes launcher")
    assert lines[1] == "lock: starlette pin 1.9.0 but uv.lock has 1.3.1"


def test_main_fails_loudly_when_the_launcher_gives_no_runtime(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_root(tmp_path / "repo")
    fake = make_fake_hermes(tmp_path / "hermes", packages={}, launcher_text="{}")

    code = check_pins.main(root, env_for(fake.launcher))

    assert code == 1
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("hermes runtime:")
    assert not any(line.startswith("skip:") for line in lines)


def test_main_prints_findings_in_the_fixed_order(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write_root(tmp_path / "repo", lock_pins={**PINS, "pytest": "9.0.0"})
    fake = make_fake_hermes(tmp_path / "hermes", packages=runtime_packages(starlette="1.3.1"))
    (fake.checkout / "pyproject.toml").write_text(
        '[project]\ndependencies = [\n    "pytest==9.1.1",\n    "ruff==0.15.10",\n]\n',
        encoding="utf-8",
    )

    code = check_pins.main(root, env_for(fake.launcher))

    assert code == 1
    assert capsys.readouterr().out.splitlines() == [
        "lock: pytest pin 9.1.1 but uv.lock has 9.0.0",
        "hermes runtime: starlette pin 1.9.0 but the installed Hermes has 1.3.1",
        "hermes: ruff pin 0.15.22 but hermes pins 0.15.10",
    ]
