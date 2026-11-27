---
phase: 08-test-setup-for-the-newer-hermes
plan: 06
subsystem: testing
tags: [hermes, ci, HERMES_BIN, launcher, docs, phase-gate]

requires:
  - phase: 08-test-setup-for-the-newer-hermes
    provides: "find_launcher and the HERMES_BIN rule (plan 08-01); the pinned environments (plan 08-02); the converted tests and scripts (plans 08-03 to 08-05)"
provides:
  - "tests/test_no_fixed_hermes_path.py proves that no scanned file names a fixed Hermes path"
  - "CI sets HERMES_BIN to a missing path, so the hermes tests and the Hermes pin checks skip on the runner"
  - "CONTRIBUTING.md shows the CI-style run and the launcher rule"
  - "PROJECT.md and .claude/CLAUDE.md state the facts of the installed Hermes v0.23.2"
  - "A todo records the plugin doc fix for the next plugin release"
affects: [09-plugin-release]

actuals:
  tokens: 5389
  tasks: 2
  commits: 3
plan_head_before: ff01384
plan_head_after: ce13ac55d721e7ca13a98c2a8de07719d7d8e2a3
commits: 3

tech-stack:
  added: []
  patterns:
    - "A static scan test lists forbidden path forms as regexes, checks each against a known-bad sample, then scans the tracked text files"
    - "CI skips the hermes tests through HERMES_BIN with a path that does not exist, never through a checkout variable"

key-files:
  created:
    - tests/test_no_fixed_hermes_path.py
    - .planning/todos/pending/2026-11-26-storage-interface-version-in-plugin-docs.md
  modified:
    - tests/conftest.py
    - .github/workflows/ci.yml
    - tests/test_ci_file.py
    - CONTRIBUTING.md
    - .planning/PROJECT.md
    - .claude/CLAUDE.md

key-decisions:
  - "The old checkout constant and the os import left tests/conftest.py together, because the constant was the only use of os."
  - "The plugin docs that say v0.24 stay unchanged in this phase. A todo carries them to the next plugin release."

requirements-completed: [ENV-01, ENV-02, ENV-03]

coverage:
  - id: D1
    description: "No file under tests/ or scripts/, and neither ci.yml nor CONTRIBUTING.md, names a fixed Hermes path"
    requirement: ENV-01
    verification:
      - kind: unit
        ref: "tests/test_no_fixed_hermes_path.py#test_no_file_names_a_fixed_hermes_path"
        status: pass
      - kind: other
        ref: "git grep over the scanned set prints no line, exit 1"
        status: pass
    human_judgment: false
  - id: D2
    description: "CI skips the hermes tests and the pin checks through HERMES_BIN=/nonexistent/hermes"
    requirement: ENV-02
    verification:
      - kind: unit
        ref: "tests/test_ci_file.py#test_the_runner_skips_the_hermes_tests_and_has_a_time_limit"
        status: pass
      - kind: other
        ref: "HERMES_BIN=/nonexistent/hermes uv run pytest -q -rs -m hermes: 42 skipped, 0 failed"
        status: pass
      - kind: other
        ref: "HERMES_BIN=/nonexistent/hermes check_pins.py: skip line, then pins ok"
        status: pass
    human_judgment: false
  - id: D3
    description: "The hermes-marked tests run on devpc with 0 skipped and 0 failed on Python 3.11 and 3.14, and ./scripts/check.sh ends with check: all ok"
    requirement: ENV-03
    verification:
      - kind: other
        ref: "uv run pytest -q -rs -m hermes: 42 passed"
        status: pass
      - kind: other
        ref: "UV_PROJECT_ENVIRONMENT=.venv-py3.14 uv run --locked --python 3.14 pytest -q -rs -m hermes: 42 passed"
        status: pass
      - kind: other
        ref: "./scripts/check.sh: 1235 passed on 3.11 and 3.14 ok, last line check: all ok, no skip: line"
        status: pass
    human_judgment: false
  - id: D4
    description: "PROJECT.md and .claude/CLAUDE.md state the runtime facts of the installed Hermes"
    verification:
      - kind: other
        ref: "grep checks of the verify block of Task 2"
        status: pass
    human_judgment: false

duration: 14min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 06: Last fixed path, CI launcher rule and phase gate Summary

**The tests no longer name a fixed Hermes path (a static scan proves it), CI skips the hermes tests through HERMES_BIN, and the phase gate is green on devpc with 1235 passed, 42 hermes tests passed on Python 3.11 and 3.14, and 0 skipped.**

## Performance

- **Duration:** 14 min
- **Started:** 2026-11-27T04:01:23Z
- **Completed:** 2026-11-27T04:15:38Z
- **Tasks:** 2
- **Files modified:** 8 (2 created, 6 modified)

## Accomplishments

- `tests/test_no_fixed_hermes_path.py` scans `tests/`, `scripts/`, `ci.yml` and `CONTRIBUTING.md` for four forbidden forms. A second test checks each pattern against a known-bad sample.
- The old checkout constant is gone from `tests/conftest.py`, with the unused `os` import.
- `ci.yml` sets `HERMES_BIN: /nonexistent/hermes`. `tests/test_ci_file.py` asserts that line.
- `CONTRIBUTING.md` step 3 shows the CI-style run. New step 4 names the launcher rule.
- The docs that agents read state the facts of Hermes v0.23.2.

## Task Commits

1. **Task 1 RED: failing static check** - `0c63a74` (test)
2. **Task 1 GREEN: drop the fixed path, switch CI to HERMES_BIN** - `d820621` (feat)
3. **Task 2: correct the runtime facts in the project docs** - `ce13ac5` (docs)

**Plan metadata:** the SUMMARY commit that follows this file (docs: complete plan).

## Files Created/Modified

- `tests/test_no_fixed_hermes_path.py` - the static check for roadmap criterion 3
- `tests/conftest.py` - old checkout constant and `os` import removed
- `.github/workflows/ci.yml` - env comment and `HERMES_BIN` line
- `tests/test_ci_file.py` - asserts the new env line
- `CONTRIBUTING.md` - CI-style run and the launcher rule
- `.planning/PROJECT.md`, `.claude/CLAUDE.md` - runtime facts (list below)
- `.planning/todos/pending/2026-11-26-storage-interface-version-in-plugin-docs.md` - plugin doc fix for the next plugin release

## Phase gate

| Command | Exit | Result |
|---------|------|--------|
| `./scripts/check.sh` | 0 | 1235 passed in 284.95s on 3.11, `check: python 3.14 ok`, last line `check: all ok`, no `skip:` line |
| `uv run pytest -q -rs -m hermes` (3.11, `.venv`) | 0 | 42 passed, 1193 deselected |
| `UV_PROJECT_ENVIRONMENT=.venv-py3.14 uv run --locked --python 3.14 pytest -q -rs -m hermes` | 0 | 42 passed, 1193 deselected |
| `HERMES_BIN=/nonexistent/hermes uv run pytest -q -rs -m hermes` | 0 | 42 skipped, 1193 deselected |
| `HERMES_BIN=/nonexistent/hermes ... check_pins.py` | 0 | `skip: no hermes launcher (PATH or HERMES_BIN)`, then `pins ok` |
| Installed checkout `git status --porcelain` | 0 | ` M hermes_cli/cli_single_query.py` only |
| `uv run pytest -q tests/test_no_fixed_hermes_path.py tests/test_ci_file.py tests/test_docs.py` | 0 | 28 passed |

The suite grew from 1233 to 1235 tests (the two new static-check tests).

## Decisions Made

- Delete the `os` import with the constant. `grep -nE '\bos\.' tests/conftest.py` listed only the constant line, and `ruff check` passes.
- Leave `README.md`, `plugin/README.md` and the docstring of `plugin/session_tasks/session_reader.py` unchanged. They name v0.24. A plugin change needs a version step and a deploy, which this phase does not run.

## Doc facts changed

`.planning/PROJECT.md`:

| Fact | Old | New |
|------|-----|-----|
| Validated bullet, storage interface | on Hermes v0.24 and later | on Hermes v0.23.3 and later |
| Runtime constraint | Desktop SSH gateways run Python 3.14.9 (verified 2026-10-30); `~/.hermes/hermes-agent/venv` is Python 3.11.16 | Hermes v0.23.2 runs one Python 3.14.9 (verified 2026-11-26); the checkout has no venv; packages sit under `~/.hermes/installs/`; tests find Hermes with `hermes --print-runtime-command` |
| Hermes versions constraint | (no storage interface sentence) | adds: The storage interface (`persistence_assembly`) starts in v0.23.3. |

`.claude/CLAUDE.md`:

| Fact | Old | New |
|------|-----|-----|
| Runtime bullet | same as the PROJECT.md old text | same as the PROJECT.md new text |
| Answer row 1 | Gateway Python 3.11.16; pydantic 2.13.4 (core 2.46.4); starlette 1.3.1; uvicorn 0.41.0; PyYAML 6.0.3 | Hermes v0.23.2: Python 3.14.9, no venv; pydantic 2.14.1 (core 2.50.1); starlette 1.9.0; uvicorn 0.54.0; no PyYAML (`hermes_yaml`) |
| Answer row 4 | ruff 0.15.10 | ruff 0.15.22 |
| Verified facts, four rows | gateway Python 3.11.16; starlette 1.3.1 and pydantic 2.13.4; ruff 0.15.10 and starlette 1.3.1 pins; gateway SQLite | Hermes Python 3.14.9; starlette 1.9.0 and pydantic 2.14.1; pytest 9.1.1 and ruff 0.15.22 pins; Hermes Python SQLite 3.53.1 |
| Core Technologies Python row | 3.11 (gateway has 3.11.16; dev uses 3.11.15) | 3.11 and 3.14 (Hermes runs 3.14.9; dev uses 3.11.15 and 3.14.6); Hermes accepts Python 3.11 to 3.14 |
| pydantic row | 2.13.4 (gateway-owned) | 2.14.1 (Hermes-owned) |
| ruff row | 0.15.10 | 0.15.22 |
| Pin check bullet | a hermes test runs the venv Python | `scripts/check_pins.py` reads dist-info folders found by `scripts/hermes_runtime.py` |
| `hermes` marker bullet | tests put `HERMES_AGENT_REPO` on `sys.path` | tests use the `installed_hermes` fixture and `hermes --print-runtime-command --module site` |
| Version Compatibility row | starlette 1.3.1, pydantic 2.13.4, "Gateway set" | starlette 1.9.0, pydantic 2.14.1, "Hermes set" |

## Deviations from Plan

None - plan executed exactly as written.

**Note:** the GSD marker sections of `.claude/CLAUDE.md` stayed intact. The file was edited by hand with scoped replacements, and `generate-claude-md` did not run.

## Issues Encountered

None. The full gate ran once, in the background, and passed.

## Threat Flags

None. No new network endpoint, auth path or schema. T-8-13 and T-8-14 are mitigated: `test_ci_file` asserts the CI env line, and the installed checkout shows its one pre-phase local change.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 8 is complete: every plan has a SUMMARY.
- Phase 9 (plugin release) carries the todo for the three plugin files that still say v0.24.
- Nothing was pushed, no pull request was opened and no CI run was triggered. The change reaches `origin` only through a pull request.

## Self-Check: PASSED

- Created files exist: `tests/test_no_fixed_hermes_path.py`, the todo file.
- Commits `0c63a74`, `d820621` and `ce13ac5` are ancestors of HEAD.
- No file under `plugin/` changed.

---
*Phase: 08-test-setup-for-the-newer-hermes*
*Completed: 2026-11-27*
