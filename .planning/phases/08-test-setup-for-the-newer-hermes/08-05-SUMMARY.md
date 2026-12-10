---
phase: 08-test-setup-for-the-newer-hermes
plan: 05
subsystem: testing
tags: [hermes, pytest, hermes_yaml, python_command, live-tools, delta, cross]

requires:
  - phase: 08-test-setup-for-the-newer-hermes
    provides: "hermes_runtime.installed, python_command, snippet_env and the installed_hermes fixture (plan 08-01); the synced shared environment (plan 08-02)"
provides:
  - "The live delta tools run theo_edit.py and make_home.py in the installed Hermes Python"
  - "make_home.py and the config parse in the delta test use hermes_yaml, so no PyYAML is needed"
  - "The live cross tool seeds a board in the installed Hermes Python"
  - "No live script or live test reads HERMES_AGENT_REPO or builds a default checkout or venv path"
affects: [08-06]

actuals:
  tokens: 6233
  tasks: 2
  commits: 4
plan_head_before: 4729984c7ab2c6f7755d21dddfb191dbdc4f816f
plan_head_after: f9371d11bb9c23b67c5956d9bc4555468ab35302
commits: 4

tech-stack:
  added: []
  patterns:
    - "A live script inserts a checkout path only when --checkout names one; python_command puts the Hermes modules on sys.path"
    - "delta_live.write_edit builds its command with hermes_runtime.python_command and raises BrokenRun when no launcher exists"
    - "A hermes test takes the installed_hermes fixture and passes the runtime to run_gateway_python"

key-files:
  created: []
  modified:
    - tests/test_live_delta.py
    - tests/live/delta/make_home.py
    - tests/live/delta/delta_live.py
    - tests/live/delta/theo_edit.py
    - tests/test_live_cross.py
    - tests/live/cross/cross_live.py

key-decisions:
  - "Keep the cross test's board read on sys.executable: the board subcommand uses the standard library only and needs no Hermes."
  - "Insert the scripts folder at sys.path[0] once at module level in delta_live.py and import hermes_runtime with noqa E402, as the plan states. Nothing from hermes_runtime runs at import time."

requirements-completed:
  - ENV-01

coverage:
  - id: D1
    description: "The 10 Hermes tests of tests/test_live_delta.py pass on devpc with 0 skipped"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "uv run pytest -q -rs -m hermes tests/test_live_delta.py (10 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The Hermes test of tests/test_live_cross.py passes on devpc with 0 skipped"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "uv run pytest -q -rs -m hermes tests/test_live_cross.py (1 passed)"
        status: pass
    human_judgment: false
  - id: D3
    description: "write_edit uses python_command with the installed runtime and raises BrokenRun that names the hermes launcher when none exists; _checkout returns None without an argument in theo_edit.py and cross_live.py"
    requirement: ENV-01
    verification:
      - kind: unit
        ref: "tests/test_live_delta.py#test_write_edit_runs_theo_edit_in_the_installed_hermes_python"
        status: pass
      - kind: unit
        ref: "tests/test_live_delta.py#test_write_edit_names_the_missing_launcher"
        status: pass
      - kind: unit
        ref: "tests/test_live_delta.py#test_theo_edit_checkout_is_optional"
        status: pass
      - kind: unit
        ref: "tests/test_live_cross.py#test_cross_live_checkout_is_optional"
        status: pass
    human_judgment: false

duration: ~15min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 05: Live Tools on the Installed Hermes Summary

**The live delta and cross tools run in the installed Hermes Python through python_command, make_home.py uses hermes_yaml, and all 11 live Hermes tests pass with 0 skipped.**

## Performance

- **Duration:** about 15 min
- **Completed:** 2026-11-27T03:55Z
- **Tasks:** 2 (4 commits, each task has a RED and a GREEN commit)
- **Files modified:** 6

## Accomplishments

- `make_home.py` reads and writes the test config through `hermes_yaml`. The installed Hermes holds no PyYAML.
- `delta_live.write_edit` runs `theo_edit.py` through `hermes_runtime.python_command`. It raises `BrokenRun("no hermes launcher: ...")` when `installed()` returns None.
- `theo_edit.py` and `cross_live.py` drop the default checkout and the `HERMES_AGENT_REPO` lookup. `_checkout` returns None without `--checkout`, and the script inserts a path only when one is given.
- `tests/test_live_delta.py` and `tests/test_live_cross.py` drop the conftest import, the fixed venv Python and the skip branch. Each Hermes test takes `installed_hermes`.
- Four new unmarked tests cover `write_edit` and both `_checkout` functions.

## Task Commits

1. **Task 1: delta tools on the installed Hermes and hermes_yaml**
   - RED: `caf2942` (test)
   - GREEN: `db2d5dc` (test)
2. **Task 2: cross tool on the installed Hermes**
   - RED: `9994746` (test)
   - GREEN: `f9371d1` (test)

**Plan metadata:** the docs commit that holds this file, STATE.md and ROADMAP.md.

## Test Results

| Run | Result |
|-----|--------|
| `tests/test_live_delta.py -m hermes` | 10 passed, 0 skipped |
| `tests/test_live_cross.py -m hermes` | 1 passed, 0 skipped |
| Both files, `-m hermes` | 11 passed |
| `tests/test_live_delta.py -m "not hermes"` | 33 passed |
| `tests/test_live_cross.py -m "not hermes"` | 13 passed |
| Full suite | 1233 passed, 0 skipped, 0 failed |
| ruff check, ruff format --check, pyright | exit 0 |

The suite started at 1218 passed and 11 skipped. The 11 skips now pass, and the 4 new tests add to the total.

## Files Created/Modified

- `tests/live/delta/make_home.py` - hermes_yaml in place of PyYAML.
- `tests/live/delta/delta_live.py` - old checkout and venv constants removed; `write_edit` uses the installed runtime.
- `tests/live/delta/theo_edit.py` - optional `--checkout`, no environment lookup.
- `tests/live/cross/cross_live.py` - optional `--checkout`, no environment lookup.
- `tests/test_live_delta.py` - runtime passed to `run_gateway_python`, `run_make_home` and `written_config`; three new tests.
- `tests/test_live_cross.py` - runtime passed to `run_gateway_python`; one new test.

## Decisions Made

See key-decisions in the frontmatter. No decision went beyond the plan.

## Deviations from Plan

None - plan executed exactly as written.

Two small additions inside the plan scope: the module docstrings of `make_home.py` and `delta_live.py` now name the installed Hermes Python, so no docstring still says "gateway venv".

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. T-8-11: `make_home.py` changed only its YAML library, and its secret and listener tests pass on hermes_yaml. T-8-12: every test run passes `snippet_env(hermes_home)` with the tmp home, and `cross_live` keeps `refuse_real_home`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- The live tools no longer depend on the old venv path or the old checkout path.
- A live run with a real gateway stayed out of scope, as the plan states. Only the path logic and the YAML library changed.

## Self-Check: PASSED

- All six modified files exist.
- Commits `caf2942`, `db2d5dc`, `9994746` and `f9371d1` are ancestors of HEAD.
- Every acceptance criterion of both tasks passed.

---
*Phase: 08-test-setup-for-the-newer-hermes*
*Completed: 2026-11-27*
