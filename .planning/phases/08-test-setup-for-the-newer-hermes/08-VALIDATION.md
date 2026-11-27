---
phase: "8"
slug: "test-setup-for-the-newer-hermes"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-26"
---

# Phase 8 - Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1.1, pytest-cov 7.1.0 (dev group) |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest -q -x tests/test_hermes_runtime.py tests/test_check_pins.py` |
| **Full suite command** | `./scripts/check.sh` |
| **Estimated runtime** | Quick run: under 10 seconds. `uv run pytest -q -rs -m hermes`: about 70 seconds (measured 2026-11-26). Full suite: about 220 seconds for each Python version. |

---

## Sampling Rate

- **After every task commit:** Run the quick run command, then `uv run ruff check . && uv run ruff format --check .`
- **After every plan wave:** Run `uv run pytest -q -rs -m hermes` and `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py`
- **Before `/gsd-verify-work`:** `./scripts/check.sh` must print `check: all ok`
- **Max feedback latency:** 40 seconds

---

## Per-Task Verification Map

Task IDs are `<phase>-<plan>-<task>`. Each task writes its new test first (RED), so the test files of the old Wave 0 list appear in the task that needs them.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 1 | ENV-01 | T-8-01, T-8-02, T-8-04 | The resolver removes `HERMES_HOME` and sets `HERMES_DISABLE_LAZY_INSTALLS=1`; the events snippet leaves no installs folder in its tmp home | tracer (end to end) | `uv run pytest -q -rs -m hermes tests/test_events.py tests/test_hermes_runtime.py` | ✅ | ✅ green |
| 08-01-02 | 01 | 1 | ENV-01 | T-8-01, T-8-03 | The resolver fails loudly, with the launcher named, on each bad launcher output | unit (fake launcher) | `uv run pytest -q tests/test_hermes_runtime.py -m "not hermes"` | ✅ | ✅ green |
| 08-01-03 | 01 | 1 | ENV-01 | T-8-01, T-8-02 | One fresh resolver run leaves the content of the real dependency store unchanged, and the failure names each change; snippets get a tmp `HERMES_HOME` | unit + integration | `uv run pytest -q tests/test_hermes_runtime.py -m "not hermes"` and `uv run pytest -q -rs -m hermes tests/test_hermes_runtime.py tests/test_events.py` | ✅ | ✅ green |
| 08-02-01 | 02 | 2 | ENV-02 | T-8-06 | check_pins skips only with no launcher; a broken lookup exits 1 | unit (fake launcher) | `uv run pytest -q tests/test_check_pins.py` | ✅ | ✅ green |
| 08-02-02 | 02 | 2 | ENV-02 | T-8-SC | Every locked hash of the shared packages also sits in the installed Hermes uv.lock (devpc); a committed snapshot fails any runner, CI too, on a changed version or hash | unit + integration | `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py`, `uv run pytest -q -rs -m hermes tests/test_lock_matches_hermes.py` and `HERMES_BIN=/nonexistent/hermes uv run pytest -v -rs tests/test_lock_matches_hermes.py` | ✅ / ❌ lock test created by the task | ✅ green |
| 08-03-01 | 03 | 3 | ENV-03 | T-8-07, T-8-08 | The tree extract does not write to the installed Hermes checkout; a tar member outside the target is rejected | unit + integration | `uv run pytest -q -rs tests/test_hermes_tree.py` | ✅ | ✅ green |
| 08-03-02 | 03 | 3 | ENV-03 | T-8-09 | hermes_state comes from the tree under test, on Python 3.11 and 3.14 | integration | `uv run pytest -q -rs -m hermes tests/test_hermes_contract.py` and `UV_PROJECT_ENVIRONMENT=.venv-py3.14 uv run --locked --python 3.14 pytest -q -rs -m hermes tests/test_hermes_contract.py` | ✅ | ✅ green |
| 08-04-01 | 04 | 3 | ENV-01 | T-8-10 | Snippets get a tmp `HERMES_HOME`; a snippet that reaches the bootstrap never moves to the real home | integration | `uv run pytest -q -rs -m hermes tests/test_hermes_dispatch.py tests/test_hermes_thirty_turn.py tests/test_hermes_session_delete.py` | ✅ | ✅ green |
| 08-04-02 | 04 | 3 | ENV-01 | T-8-10 | Snippets get a tmp `HERMES_HOME`; a snippet that reaches the bootstrap never moves to the real home | integration | `uv run pytest -q -rs -m hermes tests/test_catalog_entry.py tests/test_desktop_plugin.py` | ✅ | ✅ green |
| 08-05-01 | 05 | 3 | ENV-01 | T-8-11, T-8-12 | The test home holds no secret and prints no config value | unit + integration | `uv run pytest -q -rs tests/test_live_delta.py` | ✅ | ✅ green |
| 08-05-02 | 05 | 3 | ENV-01 | T-8-12 | Seeds go only to a tmp home | unit + integration | `uv run pytest -q -rs tests/test_live_cross.py` | ✅ | ✅ green |
| 08-06-01 | 06 | 4 | ENV-01, ENV-02, ENV-03 | T-8-13, T-8-14 | The installed checkout keeps its git status | static + integration | `uv run pytest -q tests/test_no_fixed_hermes_path.py`, `uv run pytest -q -rs -m hermes`, `UV_PROJECT_ENVIRONMENT=.venv-py3.14 uv run --locked --python 3.14 pytest -q -rs -m hermes`, `./scripts/check.sh` | ✅ | ✅ green |
| 08-06-02 | 06 | 4 | ENV-01 | - | N/A | doc check (grep) | grep gates in the 08-06 plan, Task 2 | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `tests/test_hermes_runtime.py` and `tests/fake_hermes.py` - resolver tests with a fake `hermes` launcher in `tmp_path` (ENV-01). Task 08-01-01 and 08-01-02.
- [x] `tests/test_check_pins.py` - pin gate tests with the fake launcher and fake dist-info folders (ENV-02). Task 08-02-01.
- [x] `tests/test_lock_matches_hermes.py` - locked artifacts equal the installed Hermes lock, and an unmarked snapshot check of them (ENV-02, T-8-SC). Task 08-02-02.
- [x] Store helpers and the real store check in `tests/test_hermes_runtime.py` - one resolver run leaves the real dependency store unchanged (ENV-01, T-8-01, T-8-02). Task 08-01-03.
- [x] `tests/test_hermes_tree.py` - tag tree extraction (ENV-03). Task 08-03-01.
- [x] `tests/test_no_fixed_hermes_path.py` - static check that no file under `tests/` or `scripts/` holds a fixed Hermes path (ENV-01). Task 08-06-01.
- [x] `scripts/hermes_runtime.py` - the helper that finds the installed Hermes. `scripts` goes on pytest `pythonpath` and pyright `extraPaths`. Task 08-01-01.
- [x] Framework install: none

---

## Manual-Only Verifications

All phase behaviors have automated verification. One prohibition has no test and no manual check: the sessions, config, logs and data of other plugins under the real Hermes home. Plan 08-01 marks it `unresolved` and lists it under "Flagged assumptions".

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 40s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-26 - every command in the map ran green on devpc

## Validation Audit 2026-11-27

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
