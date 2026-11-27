"""Supply chain check: our locked artifacts equal the artifacts that the installed Hermes locks.

Two layers. The hermes test reads the Hermes uv.lock and runs only on a host with Hermes. The
snapshot tests run on every runner, CI included, and fail when a version or a hash of a shared
package changes in our uv.lock.
"""

from __future__ import annotations

import hashlib
import re
import tomllib
from collections.abc import Iterable
from pathlib import Path

import pytest
from hermes_runtime import Runtime

ROOT = Path(__file__).resolve().parents[1]
LOCK_SHARED = ("fastapi", "starlette", "pydantic", "pydantic-core", "httpx", "pytest", "ruff")
HASH_PATTERN = re.compile(r"sha256:[0-9a-f]{64}")
ZERO_HASH = "sha256:" + "0" * 64

# The hermes test below proves on devpc that these artifacts sit in the installed Hermes lock
# (Hermes v0.23.2). This snapshot carries that proof to a runner with no Hermes.
# Each pair is (version, artifact_digest of the wheel and sdist hashes).
LOCK_SNAPSHOT: dict[str, tuple[str, str]] = {
    "fastapi": ("0.133.1", "8a24d3a3a5f2215a32edbb800f95b1fd3fe4f8dc9c7d3b7671a2e2f5845ffdcb"),
    "starlette": ("1.9.0", "1032942b55111fd9f7c359f28c8c2e19c65e14358bc0ae4ca88782e6ee23560d"),
    "pydantic": ("2.14.1", "a65929c0b37916e48e2c6cff6925fa40c4e4078d21076fffeaa698303c527465"),
    "pydantic-core": ("2.50.1", "5d5cbf17d20a017579f91df8b5ba347aaaa1dc330b91a42418210df0fc99f173"),
    "httpx": ("0.28.1", "a007cb589fc9fb13e830557940edfb4fa35660241bb9d67a9332ce29186ca8a6"),
    "pytest": ("9.1.1", "d5c61e69dc36dc0720ea699441a10949a50dc950a86d44459e4a896ce1cb5268"),
    "ruff": ("0.15.22", "4e031c090151da913254aa1dee276237fdffbc61c2f48e3ca7c55c77109a2192"),
}


def lock_artifacts(lock: Path, names: Iterable[str]) -> dict[str, tuple[str, frozenset[str]]]:
    """Return {name: (version, hashes of every wheel and of the sdist)} for the named packages."""
    wanted = set(names)
    data = tomllib.loads(lock.read_text(encoding="utf-8"))
    found: dict[str, tuple[str, frozenset[str]]] = {}
    for package in data.get("package", []):
        name = package["name"]
        if name not in wanted:
            continue
        hashes = {wheel["hash"] for wheel in package.get("wheels", [])}
        if "sdist" in package:
            hashes.add(package["sdist"]["hash"])
        found[name] = (package["version"], frozenset(hashes))
    return found


def artifact_digest(hashes: frozenset[str]) -> str:
    return hashlib.sha256("\n".join(sorted(hashes)).encode("utf-8")).hexdigest()


def snapshot_mismatches(lock: Path) -> list[str]:
    """Return the sorted shared names whose version or artifact digest differs from the snapshot."""
    found = lock_artifacts(lock, LOCK_SHARED)
    mismatches: list[str] = []
    for name in LOCK_SHARED:
        version, hashes = found.get(name, ("", frozenset[str]()))
        if (version, artifact_digest(hashes)) != LOCK_SNAPSHOT[name]:
            mismatches.append(name)
    return sorted(mismatches)


def test_lock_artifacts_reads_the_version_and_every_hash(tmp_path: Path) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text(
        'version = 1\n\n[[package]]\nname = "demo"\nversion = "1.0"\n'
        'sdist = { url = "u", hash = "sha256:aa" }\n'
        'wheels = [\n    { url = "u1", hash = "sha256:bb" },\n    { url = "u2", hash = "sha256:cc" },\n]\n\n'
        '[[package]]\nname = "other"\nversion = "2.0"\n',
        encoding="utf-8",
    )

    found = lock_artifacts(lock, ["demo"])

    assert found == {"demo": ("1.0", frozenset({"sha256:aa", "sha256:bb", "sha256:cc"}))}


def test_artifact_digest_ignores_the_order_and_sees_a_changed_hash() -> None:
    first = artifact_digest(frozenset({"sha256:aa", "sha256:bb"}))

    assert first == artifact_digest(frozenset(["sha256:bb", "sha256:aa"]))
    assert first != artifact_digest(frozenset({"sha256:aa", "sha256:cc"}))


def test_the_lock_holds_the_snapshot_artifacts_of_every_shared_package() -> None:
    assert snapshot_mismatches(ROOT / "uv.lock") == []


def test_a_changed_hash_in_the_lock_breaks_the_snapshot(tmp_path: Path) -> None:
    text = (ROOT / "uv.lock").read_text(encoding="utf-8")
    start = text.index('[[package]]\nname = "starlette"\n')
    match = HASH_PATTERN.search(text, start)
    assert match is not None
    changed = tmp_path / "uv.lock"
    changed.write_text(text[: match.start()] + ZERO_HASH + text[match.end() :], encoding="utf-8")

    assert snapshot_mismatches(changed) == ["starlette"]


@pytest.mark.hermes
def test_every_shared_package_locks_the_same_artifacts_as_the_installed_hermes(
    installed_hermes: Runtime,
) -> None:
    ours = lock_artifacts(ROOT / "uv.lock", LOCK_SHARED)
    theirs = lock_artifacts(installed_hermes.checkout / "uv.lock", LOCK_SHARED)

    for name in LOCK_SHARED:
        our_version, our_hashes = ours[name]
        their_version, their_hashes = theirs[name]
        assert our_version == their_version, name
        assert our_hashes, name
        assert our_hashes <= their_hashes, name
