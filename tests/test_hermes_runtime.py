"""Tests for the Hermes runtime resolver in `scripts/hermes_runtime.py`.

Unmarked tests use a fake launcher and run in CI. Tests marked hermes use the installed Hermes.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fake_hermes import FakeHermes, make_fake_hermes, sys_path_text
from hermes_runtime import (
    HermesRuntimeError,
    Runtime,
    find_launcher,
    installed,
    package_versions,
    python_command,
    resolve,
    snippet_env,
)
from hermes_tree import git_env

PACKAGES = {"fastapi": "0.133.1", "starlette": "1.9.0"}

# The Hermes dependency store under the real home.
STORE = Path("installs")
# venv and workspace hold the package trees. A new generation shows as a new folder one level up.
# .leases holds the launcher lease lock files (hermes_cli/runtime_state.py, lease_directory).
STORE_SKIPPED = frozenset({"venv", "workspace", ".leases"})
DIRECTORY_STAMP = (0, 0)
StoreSnapshot = dict[str, tuple[int, int]]


def store_snapshot(root: Path) -> StoreSnapshot | None:
    """Map each path of root/installs to a stamp, relative to root. None when it is missing.

    A folder stamp is fixed. A file stamp is (size, mtime_ns). No file is opened.
    """
    store = root / STORE
    if not store.is_dir():
        return None
    entries: StoreSnapshot = {}
    for current, directories, files in os.walk(store):
        directories[:] = [name for name in directories if name not in STORE_SKIPPED]
        for name in directories:
            path = Path(current) / name
            entries[path.relative_to(root).as_posix()] = DIRECTORY_STAMP
        for name in files:
            path = Path(current) / name
            stat = path.stat()
            entries[path.relative_to(root).as_posix()] = (stat.st_size, stat.st_mtime_ns)
    return entries


def store_changes(before: StoreSnapshot, after: StoreSnapshot) -> list[str]:
    """One item per differing path, sorted by path: "new: ...", "changed: ..." or "removed: ..."."""
    changes: list[tuple[str, str]] = []
    for path, stamp in after.items():
        if path not in before:
            changes.append((path, "new"))
        elif before[path] != stamp:
            changes.append((path, "changed"))
    changes.extend((path, "removed") for path in before if path not in after)
    return [f"{label}: {path}" for path, label in sorted(changes)]


SCRIPT = "import json, sys\nprint(json.dumps({'argv': sys.argv, 'path': sys.path[:2]}))\n"


def path_env() -> dict[str, str]:
    """An explicit env with the real PATH, so the fake shell scripts find `cat`."""
    return {"PATH": os.environ["PATH"]}


def fake(
    root: Path, *, launcher_text: str | None = None, site_text: str | None = None
) -> FakeHermes:
    return make_fake_hermes(
        root, packages=PACKAGES, launcher_text=launcher_text, site_text=site_text
    )


@pytest.mark.hermes
def test_installed_hermes_gives_the_python_the_checkout_and_the_packages() -> None:
    runtime = installed()

    assert runtime is not None
    assert runtime.python.is_absolute()
    assert runtime.python.is_file()
    assert (runtime.checkout / "hermes_constants.py").is_file()
    assert list(runtime.site_packages.glob("fastapi-[0-9]*.dist-info"))


def test_find_launcher_gives_none_when_path_has_no_hermes_and_hermes_bin_is_unset(
    tmp_path: Path,
) -> None:
    assert find_launcher({"PATH": str(tmp_path)}) is None


def test_find_launcher_gives_none_when_hermes_bin_names_a_missing_file(tmp_path: Path) -> None:
    assert find_launcher({"PATH": str(tmp_path), "HERMES_BIN": str(tmp_path / "nope")}) is None


def test_find_launcher_treats_a_blank_hermes_bin_as_unset(tmp_path: Path) -> None:
    assert find_launcher({"PATH": str(tmp_path), "HERMES_BIN": "   "}) is None


def test_find_launcher_gives_the_file_that_hermes_bin_names(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path)

    found = find_launcher({"PATH": "", "HERMES_BIN": str(fake_hermes.launcher)})

    assert found == fake_hermes.launcher


def test_find_launcher_looks_up_a_bare_hermes_bin_name_on_path(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path)

    found = find_launcher({"PATH": str(tmp_path), "HERMES_BIN": "hermes"})

    assert found == fake_hermes.launcher


def test_resolve_picks_the_site_packages_that_holds_fastapi_when_another_comes_first(
    tmp_path: Path,
) -> None:
    fake_hermes = fake(tmp_path)

    runtime = resolve(fake_hermes.launcher, path_env())

    assert runtime == Runtime(
        python=fake_hermes.python,
        checkout=fake_hermes.checkout,
        site_packages=fake_hermes.site_packages,
    )
    assert fake_hermes.tool_site_packages != runtime.site_packages


def test_resolve_does_not_take_a_fastapi_cli_folder_for_the_fastapi_package(
    tmp_path: Path,
) -> None:
    fake_hermes = make_fake_hermes(
        tmp_path, packages=PACKAGES, tool_packages={"fastapi-cli": "0.0.1"}
    )
    assert (fake_hermes.tool_site_packages / "fastapi-cli-0.0.1.dist-info").is_dir()

    runtime = resolve(fake_hermes.launcher, path_env())

    assert runtime.site_packages == fake_hermes.site_packages


def test_resolve_runs_the_launcher_without_hermes_home_and_with_lazy_installs_off(
    tmp_path: Path,
) -> None:
    fake_hermes = fake(tmp_path)
    caller_env = {**path_env(), "HERMES_HOME": "/real/home"}

    resolve(fake_hermes.launcher, caller_env)

    assert fake_hermes.env_log.read_text(encoding="utf-8").splitlines() == [
        "HERMES_HOME=unset",
        "HERMES_DISABLE_LAZY_INSTALLS=1",
    ]


def test_resolve_leaves_the_caller_env_unchanged(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path)
    caller_env = {**path_env(), "HERMES_HOME": "/real/home"}
    before = dict(caller_env)

    resolve(fake_hermes.launcher, caller_env)

    assert caller_env == before


def break_launcher_with_exit_code(fake_hermes: FakeHermes) -> None:
    fake_hermes.launcher.write_text("#!/bin/sh\nexit 3\n", encoding="utf-8")


BAD_LAUNCHER_OUTPUT = {
    "empty-output": "",
    "not-a-list": "{}",
    "not-strings": "[1, 2]",
    "relative-python": json.dumps(["python", "-I"]),
    "missing-python": json.dumps(["/nowhere/at/all/python"]),
}


@pytest.mark.parametrize("launcher_text", BAD_LAUNCHER_OUTPUT.values(), ids=BAD_LAUNCHER_OUTPUT)
def test_resolve_names_the_launcher_when_its_output_is_bad(
    tmp_path: Path, launcher_text: str
) -> None:
    fake_hermes = fake(tmp_path, launcher_text=launcher_text)

    with pytest.raises(HermesRuntimeError, match="hermes runtime") as raised:
        resolve(fake_hermes.launcher, path_env())

    assert str(fake_hermes.launcher) in str(raised.value)


def test_resolve_names_the_launcher_when_it_exits_with_an_error(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path)
    break_launcher_with_exit_code(fake_hermes)

    with pytest.raises(HermesRuntimeError, match="exited 3") as raised:
        resolve(fake_hermes.launcher, path_env())

    assert str(fake_hermes.launcher) in str(raised.value)


def test_resolve_names_the_launcher_when_the_site_run_prints_no_sys_path(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path, site_text="nothing to see\n")

    with pytest.raises(HermesRuntimeError, match="no sys.path list") as raised:
        resolve(fake_hermes.launcher, path_env())

    assert str(fake_hermes.launcher) in str(raised.value)


def test_resolve_names_the_launcher_when_no_entry_holds_hermes_constants(tmp_path: Path) -> None:
    root_site = tmp_path / "gen" / "lib" / "python3.14" / "site-packages"
    fake_hermes = fake(tmp_path, site_text=sys_path_text([root_site]))

    with pytest.raises(HermesRuntimeError, match="hermes_constants.py") as raised:
        resolve(fake_hermes.launcher, path_env())

    assert str(fake_hermes.launcher) in str(raised.value)


def test_resolve_names_the_launcher_when_no_entry_holds_a_fastapi_dist_info(
    tmp_path: Path,
) -> None:
    fake_hermes = make_fake_hermes(tmp_path, packages={"starlette": "1.9.0"})

    with pytest.raises(HermesRuntimeError, match="fastapi dist-info") as raised:
        resolve(fake_hermes.launcher, path_env())

    assert str(fake_hermes.launcher) in str(raised.value)


def test_package_versions_gives_the_metadata_name_and_version(tmp_path: Path) -> None:
    fake_hermes = fake(tmp_path)

    assert package_versions(fake_hermes.site_packages) == PACKAGES


def run_python_command(command: list[str]) -> dict[str, list[str]]:
    done = subprocess.run(command, capture_output=True, text=True, timeout=60, check=True)
    return json.loads(done.stdout)


def own_runtime(tmp_path: Path) -> Runtime:
    checkout = tmp_path / "tree"
    site_packages = tmp_path / "site"
    checkout.mkdir()
    site_packages.mkdir()
    return Runtime(python=Path(sys.executable), checkout=checkout, site_packages=site_packages)


def test_python_command_runs_a_script_with_its_arguments_and_the_tree_first(
    tmp_path: Path,
) -> None:
    runtime = own_runtime(tmp_path)
    script = tmp_path / "show.py"
    script.write_text(SCRIPT, encoding="utf-8")

    seen = run_python_command(python_command(runtime, str(script), "a", "b"))

    assert seen["argv"] == [str(script), "a", "b"]
    assert seen["path"] == [str(runtime.checkout), str(runtime.site_packages)]


def test_python_command_runs_c_code_with_its_arguments_and_the_tree_first(tmp_path: Path) -> None:
    runtime = own_runtime(tmp_path)

    seen = run_python_command(python_command(runtime, "-c", SCRIPT, "x"))

    assert seen["argv"] == ["-c", "x"]
    assert seen["path"] == [str(runtime.checkout), str(runtime.site_packages)]


def test_python_command_puts_a_given_tree_before_the_checkout(tmp_path: Path) -> None:
    runtime = own_runtime(tmp_path)
    tree = tmp_path / "other-tree"
    tree.mkdir()

    seen = run_python_command(python_command(runtime, "-c", SCRIPT, tree=tree))

    assert seen["path"] == [str(tree), str(runtime.site_packages)]


def make_store(root: Path) -> Path:
    """A small fake dependency store: one key folder with facts, an input and one generation."""
    key = root / "installs" / "k"
    (key / "inputs").mkdir(parents=True)
    (key / "environments" / "g1").mkdir(parents=True)
    (key / "facts.json").write_text("a", encoding="utf-8")
    (key / "inputs" / "uv.lock").write_text("lock", encoding="utf-8")
    return key


def test_store_snapshot_gives_none_when_the_store_folder_is_missing(tmp_path: Path) -> None:
    assert store_snapshot(tmp_path) is None


def test_store_changes_names_each_new_changed_and_removed_entry_sorted_by_path(
    tmp_path: Path,
) -> None:
    key = make_store(tmp_path)
    before = store_snapshot(tmp_path)
    assert before is not None

    (key / "environments" / "g2").mkdir()
    (key / "facts.json").write_text("longer text", encoding="utf-8")
    (key / "inputs" / "uv.lock").unlink()
    after = store_snapshot(tmp_path)
    assert after is not None

    assert store_changes(before, after) == [
        "new: installs/k/environments/g2",
        "changed: installs/k/facts.json",
        "removed: installs/k/inputs/uv.lock",
    ]


@pytest.mark.parametrize("skipped", [".leases", "venv", "workspace"])
def test_store_changes_ignores_a_new_file_under_a_skipped_folder(
    tmp_path: Path, skipped: str
) -> None:
    key = make_store(tmp_path)
    before = store_snapshot(tmp_path)
    assert before is not None

    folder = key / "environments" / "g1" / skipped
    folder.mkdir()
    (folder / "lock-1").write_text("x", encoding="utf-8")
    after = store_snapshot(tmp_path)
    assert after is not None

    assert store_changes(before, after) == []


def test_snippet_env_points_hermes_home_at_the_given_folder(tmp_path: Path) -> None:
    before = dict(os.environ)

    env = snippet_env(tmp_path)

    assert env["HERMES_HOME"] == str(tmp_path)
    assert env["HERMES_DISABLE_LAZY_INSTALLS"] == "1"
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"
    assert dict(os.environ) == before


@pytest.mark.hermes
def test_the_resolver_leaves_the_real_dependency_store_unchanged() -> None:
    real_home = Path.home() / ".hermes"
    launcher = find_launcher()
    assert launcher is not None
    before = store_snapshot(real_home)
    assert before

    resolve(launcher)

    after = store_snapshot(real_home)
    assert after is not None
    changes = store_changes(before, after)
    assert changes == [], f"the resolver changed the real dependency store: {changes}"


def checkout_git_state(checkout: Path) -> tuple[str, str]:
    """Return `git status --porcelain` and HEAD of the checkout. Both commands only read."""
    outputs = [
        subprocess.run(
            ["git", "-C", str(checkout), *argv],
            capture_output=True,
            text=True,
            timeout=30,
            env=git_env(),
            check=True,
        ).stdout
        for argv in (["status", "--porcelain"], ["rev-parse", "HEAD"])
    ]
    return outputs[0], outputs[1].strip()


@pytest.mark.hermes
def test_the_resolver_leaves_the_installed_checkout_status_and_head_unchanged(
    installed_hermes: Runtime,
) -> None:
    launcher = find_launcher()
    assert launcher is not None
    before = checkout_git_state(installed_hermes.checkout)

    resolve(launcher)

    assert checkout_git_state(installed_hermes.checkout) == before
