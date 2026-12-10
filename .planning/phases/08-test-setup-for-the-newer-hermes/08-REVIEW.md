---
phase: 08-test-setup-for-the-newer-hermes
reviewed: 2026-11-26T00:00:00Z
depth: standard
files_reviewed: 27
files_reviewed_list:
  - .github/workflows/ci.yml
  - pyproject.toml
  - scripts/check_pins.py
  - scripts/hermes_runtime.py
  - tests/conftest.py
  - tests/fake_hermes.py
  - tests/hermes_contract_snippet.py
  - tests/hermes_tree.py
  - tests/live/cross/cross_live.py
  - tests/live/delta/delta_live.py
  - tests/live/delta/make_home.py
  - tests/live/delta/theo_edit.py
  - tests/test_catalog_entry.py
  - tests/test_check_pins.py
  - tests/test_ci_file.py
  - tests/test_desktop_plugin.py
  - tests/test_events.py
  - tests/test_hermes_contract.py
  - tests/test_hermes_dispatch.py
  - tests/test_hermes_runtime.py
  - tests/test_hermes_session_delete.py
  - tests/test_hermes_thirty_turn.py
  - tests/test_hermes_tree.py
  - tests/test_live_cross.py
  - tests/test_live_delta.py
  - tests/test_lock_matches_hermes.py
  - tests/test_no_fixed_hermes_path.py
findings:
  critical: 0
  warning: 4
  info: 7
  total: 11
status: issues_found
---

# Phase 8: Code Review Report

**Reviewed:** 2026-11-26
**Depth:** standard
**Files Reviewed:** 27
**Status:** issues_found

## Summary

I read every listed file and the diff since `ec454e1`. I read the installed launcher `/home/theo/.hermes/hermes-agent/.hermes/bin/hermes` to check the runtime lookup.

The design is sound. Every subprocess call uses an argument list, never a shell. The tar extraction uses the `data` filter, and a test proves that a `../escape` member is rejected. All snippet runs set a temporary `HERMES_HOME` through `snippet_env`. A broken launcher raises `HermesRuntimeError` and does not skip.

No Critical issue exists. Four Warnings remain. Two concern the safety points that the phase set: the launcher run uses the real Hermes home, and a missing launcher skips every Hermes test without a failure. One Warning is a repo-write hazard in the git helper. One is a wrong glob.

I did not load `necessity-review.md`. This review makes no necessity findings.

## Warnings

### WR-01: The launcher run uses the real Hermes home, and the docstring says it does not

**File:** `scripts/hermes_runtime.py:8-9, 80-89`
**Issue:** The module docstring says: "The module never runs the launcher with the real Hermes home". `launcher_env` removes `HERMES_HOME`. The launcher then sets `HERMES_HOME` to `get_default_hermes_root()` (launcher line 110), which is `~/.hermes`. So `resolve()` runs the launcher and the Hermes Python against the real home. The same applies to `scripts/check_pins.py` through `runtime_findings`.

The removal also drops a real custom `HERMES_HOME` that the user set on purpose. The launcher then reads the default home, not the user's home.

The launcher can write on this path. It runs `restore_interrupted_pull` on the checkout, and `_hermes_closure_repair` writes under the git dir. The test `test_the_resolver_leaves_the_real_dependency_store_unchanged` (`tests/test_hermes_runtime.py`) watches only `~/.hermes/installs`. It does not watch the rest of the home or the checkout. The safety claim is wider than the proof.

**Fix:** State the truth in the docstring: the launcher run is read-only by design and it uses the default home. Widen the test. Snapshot the top-level entries of `~/.hermes` (names, sizes, mtimes, with `logs` and `sessions` skipped) and the checkout `git status` and `HEAD`, as `checkout_state` does in `tests/test_hermes_tree.py`. If the run must never see the real home, test whether a temporary `HERMES_HOME` still lets `--print-runtime-command` answer. Keep the pop only if it does not.

### WR-02: A missing or mistyped launcher skips every Hermes test and the pin check with a green result

**File:** `tests/conftest.py:124-130`, `scripts/hermes_runtime.py:65-77`, `scripts/check_pins.py:90-93`
**Issue:** The phase goal says a broken lookup must fail, not skip. Two lookup failures still skip:

1. `find_launcher` returns `None` for a `HERMES_BIN` value that has a slash and names no file. A typo or an unexpanded `~/.local/bin/hermes` gives `None`. `Path(configured)` never calls `expanduser`.
2. `find_launcher` returns `None` when `PATH` has no `hermes`. A shell with a trimmed `PATH` (cron, a hook, `env -i`, an IDE task) does this.

In both cases `pytest_collection_modifyitems` skips every `hermes` test, and `check_pins.py` prints "skip" then "pins ok" and exits 0. `check.sh` ends with "check: all ok". The skip reason shows only as a count under `-q`. On this machine, the Hermes checks give no signal that they did not run. CI sets `HERMES_BIN=/nonexistent/hermes` on purpose, so the skip itself is wanted there, but not elsewhere.

**Fix:** Skip only on an explicit opt-out. Treat "`HERMES_BIN` is set and names no file" as the CI opt-out. Treat "`HERMES_BIN` unset and no `hermes` on `PATH`" as an error (`pytest.UsageError` in the collection hook, a finding in `check_pins.py`). Call `expanduser()` on `HERMES_BIN`. Update `test_ci_file` and the `find_launcher` tests to match.

### WR-03: `git_env` keeps `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`, so a test can write to the project repo

**File:** `tests/hermes_tree.py:40-49`, used by `tests/test_hermes_tree.py:21-30, 33-41`
**Issue:** `git_env()` copies `os.environ` and adds three variables. It does not remove `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE` or `GIT_COMMON_DIR`. Git sets these in hook scripts. If a hook (pre-commit, pre-push) runs `check.sh`, the `tagged_repo` fixture runs `git init`, `git add`, `git commit` and `git tag v1` with the project's `GIT_DIR` and `GIT_INDEX_FILE`. The test then stages `a.txt` into the real index, creates a commit and tags `v1` in the real project repo. No hook exists today (`.git/hooks` has only samples), so the hazard is latent. It is a data-write risk the first time a hook is added. The same variables would also point `extract_tree` at the wrong repository.

**Fix:**
```python
GIT_LOCATION_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")

def git_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}
    ...
```

### WR-04: The `fastapi-*.dist-info` glob also matches `fastapi-cli` and `fastapi-cloud-cli`

**File:** `scripts/hermes_runtime.py:156`
**Issue:** `Path(entry).glob("fastapi-*.dist-info")` matches `fastapi-cli-0.0.x.dist-info` and `fastapi_cloud_cli`-style names that start with `fastapi-`. `_pick` takes the first `site-packages` entry that matches. A tool `site-packages` that holds only `fastapi-cli` (the fake layout in `tests/fake_hermes.py` has the tool path first on `sys.path`) would be chosen as the package folder. `package_versions` then reads the wrong folder, and `check_pins` reports `fastapi` as `None`. The failure is loud, but the message points at a pin drift that does not exist. `tests/test_hermes_runtime.py::test_installed_hermes_gives_the_python_the_checkout_and_the_packages` uses the same glob and shares the weakness.

**Fix:** Match a version after the name: `glob("fastapi-[0-9]*.dist-info")`. Add a fake-Hermes test with a `fastapi-cli` folder in the tool path.

## Info

### IN-01: The live scripted edit does not use `snippet_env`

**File:** `tests/live/delta/delta_live.py:462`
**Issue:** `_run` builds its env as `{**os.environ, "HERMES_HOME": str(home)}`. It lacks `HERMES_DISABLE_LAZY_INSTALLS=1` and `PYTHONDONTWRITEBYTECODE`. `write_edit` now runs the Hermes Python through `python_command`, and the tests use `snippet_env` for the same call. The home is a test home, so no real-home write follows, but the rule differs between the test and the live tool.
**Fix:** In `write_edit`, pass `hermes_runtime.snippet_env(home)` as the env. `delta_live.py` already imports `hermes_runtime`.

### IN-02: `run_turn` calls the bare name `hermes` and ignores `HERMES_BIN`

**File:** `tests/live/delta/delta_live.py:496`
**Issue:** `write_edit` finds Hermes through `hermes_runtime.installed()`. `run_turn` runs the literal command `hermes`. When `HERMES_BIN` names a launcher that is not on `PATH`, the two steps use different Hermes installs.
**Fix:** Call `hermes_runtime.find_launcher()` and use its path as the command (raise `BrokenRun` when it is `None`).

### IN-03: `check_pins.py` prints "pins ok" after it skips the Hermes pins

**File:** `scripts/check_pins.py:90-93, 121`
**Issue:** With no launcher, the output is "skip: ..." then "pins ok". A reader sees "ok" for a check that did not run. This adds to WR-02.
**Fix:** Print "pins ok (hermes pins skipped)" when the skip ran.

### IN-04: `compare_hermes_pins` raises a bare `FileNotFoundError`

**File:** `scripts/check_pins.py:103`
**Issue:** `runtime.checkout / "pyproject.toml"` is read with `read_text`. If a checkout has no `pyproject.toml`, the script exits with a traceback and no finding. The failure is loud, but the other lookup errors become `hermes runtime: ...` lines.
**Fix:** Catch `OSError` in `runtime_findings` and return `[f"hermes: cannot read {path}: {error}"]`.

### IN-05: `lock_artifacts` keeps only the last entry of a package that appears twice

**File:** `tests/test_lock_matches_hermes.py:43-50`
**Issue:** A `uv.lock` can hold one package under several versions (with `resolution-markers`). `found[name] = ...` overwrites the earlier entry without a warning. The Hermes lock check could compare against the wrong entry and pass or fail by order.
**Fix:** Raise `AssertionError` when `name` is already in `found`, or collect a list per name.

### IN-06: `extractall(filter="data")` needs Python 3.11.4 or newer

**File:** `tests/hermes_tree.py:55`
**Issue:** CLAUDE.md says tests run on Python 3.11. `filter=` does not exist in 3.11.0 to 3.11.3 (the system 3.11.2 on this box) and raises `TypeError`. `uv` uses its own 3.11.15 (`python-preference = "only-managed"`), so `check.sh` is safe. A direct `pytest` run under the system Python is not.
**Fix:** Add one line to the module docstring that names the 3.11.4 floor, or add `requires-python = ">=3.11.4"` to `pyproject.toml`.

### IN-07: Only one snippet test proves that the real Hermes home stays untouched

**File:** `tests/test_events.py:169`, `tests/home_guard.py`
**Issue:** `home_guard` watches `plugin-data/hermes-session-tasks` in the pytest process. The snippet subprocesses (`test_hermes_dispatch`, `test_hermes_session_delete`, `test_hermes_thirty_turn`, `test_hermes_contract`, `test_catalog_entry`) run the installed Hermes with only `HERMES_HOME` as the guard. Only `test_events` asserts that `installs/` stays absent in the temporary home. A Hermes release that writes to a fixed path outside `HERMES_HOME` (for example `~/.cache`) would pass these tests.
**Fix:** Extend `home_guard` to snapshot the top-level entries of `~/.hermes` (not only the plugin folder) at session start and finish, so every subprocess run is covered.

---

_Reviewed: 2026-11-26_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
