---
phase: 08-test-setup-for-the-newer-hermes
fixed_at: 2026-11-26T00:00:00Z
review_path: .planning/phases/08-test-setup-for-the-newer-hermes/08-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 8: Code Review Fix Report

**Fixed at:** 2026-11-26
**Source review:** .planning/phases/08-test-setup-for-the-newer-hermes/08-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 3 (WR-01, WR-03, WR-04, as the request set)
- Fixed: 3
- Skipped: 0

WR-02 and every Info finding are out of scope by request. They stay open in REVIEW.md.

## Fixed Issues

### WR-01: The launcher run uses the real Hermes home, and the docstring says it does not

**Files modified:** `scripts/hermes_runtime.py`, `tests/test_hermes_runtime.py`
**Commit:** d170111
**Applied fix:** The module docstring now says the truth. `launcher_env` removes `HERMES_HOME`, so the launcher uses its default home. The run is read-only by design, with lazy installs off. The behaviour of `launcher_env` is unchanged. A new `hermes` test reads `git status --porcelain` and `HEAD` of the installed checkout before and after one fresh `resolve` call and asserts both are equal. It uses `git_env` from `tests/hermes_tree.py`, so it only reads.
**Status:** fixed. The reviewer's other ideas (a snapshot of the whole home, and a trial with a temporary home) were not in the request scope.

### WR-03: `git_env` keeps `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`, so a test can write to the project repo

**Files modified:** `tests/hermes_tree.py`, `tests/test_hermes_tree.py`
**Commit:** 15b7153
**Applied fix:** `git_env()` drops `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR` and `GIT_OBJECT_DIRECTORY` through the constant `GIT_LOCATION_VARS`. A new test sets all five with `monkeypatch.setenv` and asserts `git_env()` holds none. The test failed before the fix.

### WR-04: The `fastapi-*.dist-info` glob also matches `fastapi-cli` and `fastapi-cloud-cli`

**Files modified:** `scripts/hermes_runtime.py`, `tests/test_hermes_runtime.py`, `tests/fake_hermes.py`, `tests/test_check_pins.py`
**Commit:** 068fee4
**Applied fix:** The lookup uses `fastapi-[0-9]*.dist-info` (constant `FASTAPI_DIST_INFO_PATTERN`). `make_fake_hermes` takes a new `tool_packages` argument. A new fake-launcher test puts `fastapi-cli-0.0.1.dist-info` first on the tool path and asserts the lookup picks the real package folder. The test failed before the fix. The glob in the installed-Hermes test and a comment in `tests/test_check_pins.py` use the same pattern. `scripts/check_pins.py` and `tests/fake_hermes.py` held no loose glob.

## Verification

Gates ran in the main checkout on branch `main` (no worktree).

- `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`: all clean, 0 errors.
- `uv run pytest -q -rs tests/test_hermes_runtime.py tests/test_hermes_tree.py tests/test_check_pins.py tests/test_no_fixed_hermes_path.py`: 46 passed.
- `uv run pytest -q -rs -m hermes`: 43 passed, 0 skipped.

---

_Fixed: 2026-11-26_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
