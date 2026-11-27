---
phase: 08-test-setup-for-the-newer-hermes
plan: 04
subsystem: testing
tags: [hermes, pytest, python_command, snippet_env, catalog, desktop]

requires:
  - phase: 08-test-setup-for-the-newer-hermes
    provides: "hermes_runtime.python_command, snippet_env and the installed_hermes fixture (plan 08-01)"
provides:
  - "Dispatch, thirty-turn and session-delete Hermes tests run on the installed Hermes with a temporary HERMES_HOME"
  - "Catalog validator and loader tests run on the installed Hermes and pass"
  - "Desktop class check reads the Desktop sources from the installed checkout"
affects: [08-05, 08-06]

actuals:
  tokens: 3809
  tasks: 2
  commits: 2
plan_head_before: 1fd7c9935ffaeb32285e56f697cbf791de306331
plan_head_after: 4952b76c49aae70446a4e7176fd817f619cab994
commits: 2

tech-stack:
  added: []
  patterns:
    - "run_snippet(hermes_home, runtime) builds its command with python_command and runs it with snippet_env(hermes_home)"
    - "A hermes test takes the installed_hermes fixture and builds no Hermes path of its own"

key-files:
  created: []
  modified:
    - tests/test_hermes_dispatch.py
    - tests/test_hermes_thirty_turn.py
    - tests/test_hermes_session_delete.py
    - tests/test_catalog_entry.py
    - tests/test_desktop_plugin.py

key-decisions:
  - "No snippet reached the Hermes bootstrap under the temporary home, so the stop rule and its remedy were not needed."
  - "The loader test runs with cwd tmp_path. The python_command prelude puts the checkout on sys.path."

requirements-completed: [ENV-01]

coverage:
  - id: D1
    description: "The dispatch, thirty-turn and session-delete Hermes tests run on the installed Hermes with a temporary HERMES_HOME, and all 11 pass with 0 skipped"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_hermes_dispatch.py, tests/test_hermes_thirty_turn.py, tests/test_hermes_session_delete.py (-m hermes): 11 passed"
        status: pass
    human_judgment: false
  - id: D2
    description: "The Hermes catalog validator and the Hermes loader run through python_command and both pass"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_catalog_entry.py#test_hermes_validator_accepts_the_entry and #test_hermes_loader_gives_the_install_identifier"
        status: pass
    human_judgment: false
  - id: D3
    description: "test_every_plugin_class_ships_in_desktop reads installed_hermes.checkout / apps / desktop / src and passes"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_desktop_plugin.py#test_every_plugin_class_ships_in_desktop"
        status: pass
    human_judgment: false

duration: 7min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 04: Point the five remaining snippet tests at the installed Hermes

**The dispatch, thirty-turn, session-delete, catalog and Desktop class tests now find Hermes through `python_command` and the `installed_hermes` fixture, and all 14 pass on devpc with 0 skipped.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-11-27T03:39:59Z
- **Completed:** 2026-11-27T03:46:12Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Three snippet files use `run_snippet(hermes_home: Path, runtime: Runtime)`. It runs `python_command(runtime, str(SNIPPET), str(PLUGIN_DIR), str(runtime.checkout))` with `snippet_env(hermes_home)`. The skip branch and the venv constant are gone.
- The two catalog tests run the Hermes validator script and the loader snippet through `python_command` with `snippet_env(hermes_home)`. Both failed with FileNotFoundError before. Both pass now.
- The Desktop class test reads the Desktop sources from the installed checkout.
- No assertion changed. Only the way each test finds Hermes changed.

## Task Commits

1. **Task 1: Dispatch, thirty-turn and session-delete tests on the installed Hermes** - `43bb493` (test)
2. **Task 2: Catalog and Desktop class tests on the installed Hermes** - `4952b76` (test)

**Plan metadata:** the docs commit that holds this file.

## Files Created/Modified

- `tests/test_hermes_dispatch.py` - 5 tests, run_snippet takes the runtime
- `tests/test_hermes_thirty_turn.py` - 5 tests, run_snippet takes the runtime
- `tests/test_hermes_session_delete.py` - 1 test, run_snippet takes the runtime
- `tests/test_catalog_entry.py` - validator and loader tests use `python_command` and `snippet_env`
- `tests/test_desktop_plugin.py` - the class check takes `installed_hermes`

## Decisions Made

- No snippet reached the Hermes bootstrap under the temporary home. The stop rule of the plan was not needed. No block of `sys.modules[...] = None` was added.
- The loader test uses `cwd=tmp_path`, as the plan says.

## Deviations from Plan

### Attribution line of the commits

**1. [Instruction conflict] Co-author trailer**
- **Found during:** Task 1 commit
- **Issue:** The dispatch message named the trailer `Co-Authored-By: Claude Fable 5.2`. The harness attribution reminder for this session names `Co-Authored-By: Claude Sonnet 5.5`. The harness reminder carries the real model name.
- **Fix:** Both task commits and the docs commit use the Sonnet 5.5 line. I amended the unpushed Task 1 commit once to fix the trailer (`1860aec` became `43bb493`).
- **Files modified:** none (commit messages only)

---

**Total deviations:** 1 (commit message trailer). No code deviation.
**Impact on plan:** None. No file differs from the plan.

## Issues Encountered

None. The full suite ended with 1218 passed, 11 skipped, 0 failed. The 11 skips are `tests/test_live_cross.py` (1) and `tests/test_live_delta.py` (10). They look for the old venv Python. Plan 08-05 owns both files.

## Known Stubs

None.

## Threat Flags

None. The plan changes only tests. No file under `plugin/` changed. Every snippet run passes `snippet_env(hermes_home)`, so it sees a temporary HERMES_HOME. No test unsets HERMES_DISABLE_LAZY_INSTALLS or builds the real home path (threat T-8-10).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 08-05 converts the two live test files that still skip.
- Plan 08-06 removes `HERMES_AGENT_REPO` from `tests/conftest.py`. No file of this plan imports it now.

## Verification results

- Task 1: `uv run pytest -q -rs -m hermes` on the three files: 11 passed, 0 skipped.
- Task 2: `uv run pytest -q -rs -m hermes` on the two files: 3 passed, 0 skipped. `-m "not hermes"` on the same files: 50 passed.
- Per file under `-m hermes`: dispatch 5 passed, thirty-turn 5 passed, session-delete 1 passed, catalog 2 passed, Desktop 1 passed.
- Plan check, all five files: 14 passed, 0 skipped.
- `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright`: exit 0 (pyright 0 errors).
- Full suite `uv run pytest -q -rs`: 1218 passed, 11 skipped, 0 failed. Start of plan: 1205 passed, 22 skipped, 2 failed.
- Forbidden-form greps (conftest import, skip, venv path, LAZY_INSTALLS, `Path.home()`): 0 matches in all five files. No em dash or en dash in the five files.

## Self-Check: PASSED

All five files exist. Commits `43bb493` and `4952b76` are ancestors of HEAD.

---
*Phase: 08-test-setup-for-the-newer-hermes*
*Completed: 2026-11-27*
