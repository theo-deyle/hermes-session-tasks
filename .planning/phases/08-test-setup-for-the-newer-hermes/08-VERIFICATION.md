---
phase: 08-test-setup-for-the-newer-hermes
verified: 2026-11-26T00:00:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - ".github/workflows/ci.yml"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-01-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-01-SUMMARY.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-02-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-02-SUMMARY.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-03-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-03-SUMMARY.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-04-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-04-SUMMARY.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-05-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-05-SUMMARY.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-06-PLAN.md"
  - ".planning/phases/08-test-setup-for-the-newer-hermes/08-06-SUMMARY.md"
  - "pyproject.toml"
  - "scripts/check.sh"
  - "scripts/check_pins.py"
  - "scripts/hermes_runtime.py"
  - "tests/conftest.py"
  - "tests/hermes_tree.py"
  - "tests/test_ci_file.py"
  - "tests/test_hermes_contract.py"
  - "tests/test_no_fixed_hermes_path.py"
  - "uv.lock"
covered_digest: "v4:sha256:86ee204bf2123f4994dffd5b5886b4686f1e8260639de8d98542e429c510507d"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 8: Test setup for the newer Hermes - Verification Report

**Phase Goal:** Every check that names the real Hermes finds it from the installed Hermes, so each later change is tested against the real Hermes on devpc.
**Verified:** 2026-11-26
**Status:** passed
**Re-verification:** No - initial verification (code at HEAD `5d006db`, after the three review fixes)

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `./scripts/check.sh` prints `check: all ok` on devpc | VERIFIED | Ran it at HEAD. Output: `pins ok`, ruff and pyright clean, 1238 passed on 3.11 with 97.17% coverage (gate 80%), 1238 passed on 3.14, `check: all ok`, exit 0. |
| 2 | `uv run pytest -q -rs -m hermes` runs with 0 skipped and 0 failed on devpc | VERIFIED | 3.11: `43 passed, 1195 deselected`, no SKIPPED line. 3.14: the full run in `check.sh` reports `1238 passed` with no skip, and that run includes the 43 hermes tests. |
| 3 | No file under `tests/` or `scripts/` names `~/.hermes/hermes-agent/venv` | VERIFIED | `git grep "hermes-agent/venv" -- tests scripts` gives 2 hits, both in `tests/test_no_fixed_hermes_path.py` (the forbidden-pattern list and a known-bad sample). Those lines are the static guard, not a live path. The guard tests pass. |
| 4 | Session reader contract passes on the storage path, and on the `SessionDB` path when the installed Hermes still has it | VERIFIED | `tests/test_hermes_contract.py` runs on three trees: `installed`, `v0.23.2` (reader kind `session_db`) and `v0.23.4` (reader kind `storage`). All 11 tests pass, including `test_reader_kind_matches_the_tree` on each tree. |

**Score:** 4/4 truths verified. 0 present, behavior-unverified.

### Plan-level truths checked

| Truth | Status | Evidence |
|-------|--------|----------|
| The resolver finds the Hermes Python, checkout and site-packages from the launcher (08-01) | VERIFIED | `scripts/hermes_runtime.py` reads the launcher output, strips HERMES_HOME, sets HERMES_DISABLE_LAZY_INSTALLS=1, and raises `HermesRuntimeError` on a broken launcher. `tests/test_hermes_runtime.py` passes. |
| The dist-info glob skips `fastapi-cli` (review WR-04) | VERIFIED | `FASTAPI_DIST_INFO_PATTERN = "fastapi-[0-9]*.dist-info"`. |
| Pin gate reads the installed Hermes (08-02) | VERIFIED | `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py` prints `pins ok`, no `skip:` line, exit 0. |
| The Hermes tests use the installed Hermes, not a fixed path (08-04, 08-05) | VERIFIED | The 43 hermes tests pass with `installed_hermes` and no skip. |
| CI runs with `HERMES_BIN` set to a missing path, so Hermes tests skip there (08-06) | VERIFIED | `.github/workflows/ci.yml:16` sets `HERMES_BIN: /nonexistent/hermes`. `tests/test_ci_file.py:66` asserts it. With that value locally, 43 tests skip with a clear reason and none fail. |
| Plugin code is unchanged (08-02) | VERIFIED | `git diff --stat ec454e1..HEAD -- plugin` is empty. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ENV-01 | 08-01, 08-02, 08-04, 08-05, 08-06 | Pin check and real-Hermes tests find the Hermes from the installed Hermes, no fixed venv path | SATISFIED | Truths 2 and 3, resolver tests, `check_pins.py` run. |
| ENV-02 | 08-02, 08-06 | `./scripts/check.sh` prints `check: all ok` on devpc | SATISFIED | Truth 1. |
| ENV-03 | 08-03 | Contract test of the session reader runs on both the storage path and the old `SessionDB` path | SATISFIED | Truth 4. |

No orphaned requirement: REQUIREMENTS.md maps only ENV-01, ENV-02 and ENV-03 to phase 8, and the plans claim all three. The traceability table still shows "Pending" in REQUIREMENTS.md line 55. That is a bookkeeping field for the orchestrator to update.

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| none | No `TBD`, `FIXME` or `XXX` marker found in the phase files by the review. Review warnings WR-01, WR-03 and WR-04 are fixed at HEAD. | - | - |

### Advisory (not blocking)

- WR-02 (deferred in 08-REVIEW-DISPOSITION.md): a missing or mistyped launcher, or a trimmed `PATH`, skips all 43 Hermes tests and the pin check with a green result. I confirmed the skip with `HERMES_BIN=/nonexistent/hermes`. On devpc the launcher exists, so the success criteria hold. CI uses this skip on purpose. The risk is a silent skip in a shell with no `hermes` on `PATH`. The owner chose to defer it.
- IN-01 to IN-07 stay open as info items.

### Human Verification Required

None. Every check ran in this session. Phase 8 has no UI change.

### Gaps Summary

No gaps. All four success criteria hold at HEAD, and all three requirement IDs are accounted for.

---

_Verified: 2026-11-26_
_Verifier: Claude (gsd-verifier)_
