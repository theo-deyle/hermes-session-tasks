"""Pin gate: compare the dev-group pins with uv.lock, the installed Hermes packages and the Hermes tool pins.

Run it before the first `uv sync` and in every check.sh run. It uses the standard
library only, so it runs without the project environment.
"""

from __future__ import annotations

import re
import sys
import tomllib
from collections.abc import Mapping
from pathlib import Path

# check.sh runs this file under `python -I`, so its own folder is not on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import hermes_runtime  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = "https://pypi.org/simple"
RUNTIME_PACKAGES = ("fastapi", "starlette", "pydantic", "httpx")
HERMES_PINNED_TOOLS = ("pytest", "ruff")


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_dev_pins(pyproject: Path) -> dict[str, str]:
    """Return {package: version} for every `name==version` entry of the dev group."""
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    pins: dict[str, str] = {}
    for entry in data.get("dependency-groups", {}).get("dev", []):
        match = re.fullmatch(r"\s*([A-Za-z0-9._-]+)\s*==\s*([^\s;]+)\s*", str(entry))
        if match is None:
            raise ValueError(f"dev entry is not an exact pin: {entry!r}")
        pins[normalize(match.group(1))] = match.group(2)
    return pins


def read_lock(lock: Path) -> tuple[dict[str, str], list[str]]:
    """Return ({package: version}, [findings]) for uv.lock, without the project entry."""
    data = tomllib.loads(lock.read_text(encoding="utf-8"))
    versions: dict[str, str] = {}
    findings: list[str] = []
    for package in data.get("package", []):
        name = normalize(package["name"])
        source = package.get("source", {})
        if "virtual" in source or "editable" in source:
            continue
        versions[name] = package.get("version", "")
        if source.get("registry") != REGISTRY:
            findings.append(f"source: {name} is not from {REGISTRY}: {source!r}")
    return versions, findings


def compare_lock(pins: dict[str, str], locked: dict[str, str]) -> list[str]:
    findings: list[str] = []
    for name, version in sorted(pins.items()):
        if locked.get(name) != version:
            findings.append(f"lock: {name} pin {version} but uv.lock has {locked.get(name)}")
    return findings


def compare_runtime(pins: dict[str, str], installed: dict[str, str]) -> list[str]:
    findings: list[str] = []
    for name in RUNTIME_PACKAGES:
        if installed.get(name) != pins.get(name):
            findings.append(
                f"hermes runtime: {name} pin {pins.get(name)}"
                f" but the installed Hermes has {installed.get(name)}"
            )
    return findings


def compare_hermes_pins(pins: dict[str, str], hermes_pyproject: Path) -> list[str]:
    text = hermes_pyproject.read_text(encoding="utf-8")
    findings: list[str] = []
    for name in HERMES_PINNED_TOOLS:
        match = re.search(rf'["\']{re.escape(name)}==([^"\'\s]+)["\']', text)
        hermes_version = match.group(1) if match else None
        if hermes_version != pins.get(name):
            findings.append(f"hermes: {name} pin {pins.get(name)} but hermes pins {hermes_version}")
    return findings


def runtime_findings(pins: dict[str, str], env: Mapping[str, str] | None) -> list[str]:
    """Compare the pins with the installed Hermes. Skip only when no launcher exists."""
    launcher = hermes_runtime.find_launcher(env)
    if launcher is None:
        print("skip: no hermes launcher (PATH or HERMES_BIN)")
        return []
    try:
        runtime = hermes_runtime.resolve(launcher, env)
    except hermes_runtime.HermesRuntimeError as error:
        return [str(error)]
    installed = {
        normalize(name): version
        for name, version in hermes_runtime.package_versions(runtime.site_packages).items()
    }
    findings = compare_runtime(pins, installed)
    findings.extend(compare_hermes_pins(pins, runtime.checkout / "pyproject.toml"))
    return findings


def main(root: Path = ROOT, env: Mapping[str, str] | None = None) -> int:
    pins = read_dev_pins(root / "pyproject.toml")
    lock_path = root / "uv.lock"
    if not lock_path.is_file():
        print("lock: uv.lock is missing; run `uv lock` first")
        return 1
    locked, findings = read_lock(lock_path)
    findings.extend(compare_lock(pins, locked))
    findings.extend(runtime_findings(pins, env))

    for finding in findings:
        print(finding)
    if findings:
        return 1
    print("pins ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
