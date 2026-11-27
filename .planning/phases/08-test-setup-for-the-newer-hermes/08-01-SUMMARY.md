---
phase: 08-test-setup-for-the-newer-hermes
plan: 01
subsystem: testing
tags: [hermes, launcher, pytest, resolver, stdlib]

requires:
  - phase: 07-hermes-session-lineage
    provides: "plugin code and the hermes marker tests that this phase points at the installed Hermes"
provides:
  - "scripts/hermes_runtime.py: finds the installed Hermes Python, checkout and package folder from the launcher"
  - "installed_hermes session fixture and a skip rule that skips only when no hermes launcher exists"
  - "tests/fake_hermes.py: a fake launcher and fake Hermes folders for CI tests"
  - "A check that one resolver run leaves the real dependency store unchanged"
affects: [08-02, 08-03, 08-04, 08-05, 08-06]

actuals:
  tokens: 6541
  tasks: 3
  commits: 5
plan_head_before: ec454e12102aa7587edaa2dbdf2310c29bf26f08
plan_head_after: 8320d8333f6de24eca9e7458e644d383fe66b62c
commits: 5

tech-stack:
  added: []
  patterns:
    - "Resolve the Hermes runtime from `hermes --print-runtime-command --module site`, never from a fixed venv path"
    - "Run snippets as [python, -I, -c, PRELUDE, tree, site, ...] with an explicit sys.path and no .pth processing"
    - "Fake launcher in a tmp directory for CI tests of the resolver"

key-files:
  created:
    - scripts/hermes_runtime.py
    - tests/fake_hermes.py
    - tests/test_hermes_runtime.py
  modified:
    - tests/conftest.py
    - tests/test_events.py
    - pyproject.toml

key-decisions:
  - "A hermes test skips only when find_launcher() finds no launcher. A failed lookup with a launcher present raises HermesRuntimeError and gives a test error."
  - "The resolver removes HERMES_HOME and sets HERMES_DISABLE_LAZY_INSTALLS=1 for every launcher run, so the bootstrap never installs into the real home."
  - "The real dependency store check compares ~/.hermes/installs just before and just after one fresh resolver run. It skips only venv, workspace and .leases."

patterns-established:
  - "python_command(runtime, ...) plus snippet_env(tmp_home) is the way to run a Hermes snippet"
  - "store_snapshot and store_changes name each new, changed and removed entry in a failure message"

requirements-completed: [ENV-01]

coverage:
  - id: D1
    description: "hermes_runtime.installed() returns the Hermes tool Python, the checkout and the site-packages folder with a fastapi dist-info folder on devpc"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_hermes_runtime.py#test_installed_hermes_gives_the_python_the_checkout_and_the_packages"
        status: pass
    human_judgment: false
  - id: D2
    description: "The resolver passes no HERMES_HOME and HERMES_DISABLE_LAZY_INSTALLS=1 to the launcher, picks the fastapi site-packages when another comes first, and fails with the launcher named on each bad output"
    requirement: ENV-01
    verification:
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_resolve_runs_the_launcher_without_hermes_home_and_with_lazy_installs_off"
        status: pass
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_resolve_picks_the_site_packages_that_holds_fastapi_when_another_comes_first"
        status: pass
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_resolve_names_the_launcher_when_its_output_is_bad"
        status: pass
    human_judgment: false
  - id: D3
    description: "python_command keeps the tree first, the package folder second and the script arguments in order, for the script form and the -c form"
    requirement: ENV-01
    verification:
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_python_command_runs_a_script_with_its_arguments_and_the_tree_first"
        status: pass
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_python_command_runs_c_code_with_its_arguments_and_the_tree_first"
        status: pass
    human_judgment: false
  - id: D4
    description: "The events contract test runs in the installed Hermes Python with 0 skipped, and its tmp home holds no installs folder"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_events.py#test_hermes_event_name_matches_the_wire_name"
        status: pass
    human_judgment: false
  - id: D5
    description: "One fresh resolver run leaves the real dependency store of ~/.hermes/installs unchanged, and snippet_env gives a tmp home"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_hermes_runtime.py#test_the_resolver_leaves_the_real_dependency_store_unchanged"
        status: pass
      - kind: unit
        ref: "tests/test_hermes_runtime.py#test_snippet_env_points_hermes_home_at_the_given_folder"
        status: pass
    human_judgment: false
  - id: D6
    description: "Sessions, config, logs and the data of other plugins under the real Hermes home have no test (plan prohibition, status unresolved)"
    verification: []
    human_judgment: true
    rationale: "The live gateway writes these paths all the time, so no before-and-after compare is possible. The guard is a mechanism (the autouse hermes_home fixture and snippet_env), not a test."

duration: 7min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 01: Find the installed Hermes from its launcher

**A stdlib-only resolver finds the Hermes Python, checkout and packages from `hermes --print-runtime-command --module site`, and the events contract test now runs against the installed Hermes with no skip.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-11-27T02:59:16Z
- **Completed:** 2026-11-27T03:06:45Z
- **Tasks:** 3
- **Files modified:** 6

## Accomplishments

- `scripts/hermes_runtime.py` (224 lines, standard library only) holds `Runtime`, `HermesRuntimeError`, `find_launcher`, `launcher_env`, `resolve`, `installed`, `package_versions`, `python_command` and `snippet_env`.
- `tests/conftest.py` has the `installed_hermes` session fixture. A hermes test skips only when no launcher exists. A lookup error with a launcher present gives a test error.
- `tests/test_events.py::test_hermes_event_name_matches_the_wire_name` runs in the installed Hermes Python (3.14.9) and passes with 0 skipped. Its tmp home holds no `installs` folder after the run.
- `tests/fake_hermes.py` and 21 fake-launcher tests cover every failure path of the resolver. They run in CI.
- `test_the_resolver_leaves_the_real_dependency_store_unchanged` compared the real `~/.hermes/installs` store around one fresh resolver run. It found no change on devpc.

## Task Commits

1. **Task 1: End-to-end "find the installed Hermes" (tracer)** - `e068443` (test, RED: fails on the missing module), `53ed648` (feat, GREEN)
2. **Task 2: Resolver edge cases with a fake launcher** - `0288201` (test)
3. **Task 3: Real dependency store check and snippet_env test** - `8ee897d` (test, RED: NameError on the missing helpers), `8320d83` (feat, GREEN)

**Plan metadata:** the docs commit that holds this file.

## Files Created/Modified

- `scripts/hermes_runtime.py` - finds the installed Hermes from the launcher and builds commands that run its Python
- `tests/fake_hermes.py` - builds a fake launcher, a fake Python and fake Hermes folders in a tmp directory
- `tests/test_hermes_runtime.py` - resolver tests, the store snapshot helpers and the real store check
- `tests/conftest.py` - `installed_hermes` fixture and the launcher skip rule. The old `HERMES_AGENT_REPO` constant stays for the eight unconverted test files. Plan 08-06 removes it.
- `tests/test_events.py` - the hermes test uses `python_command` and `snippet_env`, and the snippet blocks `tui_gateway.server`
- `pyproject.toml` - `scripts` on the pytest `pythonpath` and the pyright `extraPaths`, and the new `hermes` marker text. No pin changed.

## Decisions Made

- A hermes test skips only when `find_launcher()` returns None (threat T-8-04). A broken lookup gives an error, not a green run that tested nothing.
- The launcher runs with no HERMES_HOME and with HERMES_DISABLE_LAZY_INSTALLS=1 (threat T-8-01). A fake-launcher test checks both values.
- `python_command` runs the tool Python with `-I` and a prelude that inserts the tree and the package folder at the front of `sys.path`. It never processes `.pth` files, so the editable finder of the Hermes generation cannot hide a tag tree (T-8-02).

## RED evidence and TDD notes

- Task 1 RED: `uv run pytest tests/test_hermes_runtime.py` failed at collection with `ModuleNotFoundError: No module named 'hermes_runtime'`. The plan asks for this form of RED. A collection error is not a failed assertion on the planned behavior.
- Task 2: every test passed at once, because the Task 1 resolver already holds every failure path that the plan lists. I checked that the tests catch regressions with two temporary mutations of `scripts/hermes_runtime.py`, then restored the file. Removing the `HERMES_HOME` pop failed 1 test. Removing the fastapi dist-info check failed 2 tests.
- Task 3 RED: 6 tests failed with `NameError: name 'store_snapshot' is not defined`. The snippet_env test passed at once, because Task 1 already built `snippet_env`.

## Deviations from Plan

None - plan executed exactly as written.

Notes that are not deviations:

- Task 2 had no failing RED step, for the reason in the TDD notes above. The plan expected this when it wrote "the cases that Task 1 covers pass at once".
- `ruff check --fix` sorted the new import lines in `tests/conftest.py` and `tests/test_events.py`.

## Issues Encountered

- The full suite (`uv run pytest -q`) ended with 2 failed, 1179 passed, 24 skipped. The 2 failures are `tests/test_catalog_entry.py::test_hermes_validator_accepts_the_entry` and `test_hermes_loader_gives_the_install_identifier`. They call `~/.hermes/hermes-agent/venv/bin/python`, which does not exist on the installed Hermes. This is the known failure that 08-RESEARCH.md lists under "Current failures". Plan 08-06 converts the eight unconverted test files. I did not change them.
- The Hermes launcher on devpc is v0.23.2. `hermes --version` printed "Update available". I did not run `hermes update`.

## Known Stubs

None.

## Threat Flags

None. The plan changes only tests, one script and `pyproject.toml`. No file under `plugin/` changed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 08-02 can import `hermes_runtime` for `check_pins.py`. `make_fake_hermes` already writes `checkout/pyproject.toml` with the lines `pytest==9.1.1` and `ruff==0.15.22`.
- Plans 08-03 to 08-05 can use `python_command(runtime, ..., tree=...)` and `snippet_env(hermes_home)` for snippets.
- `git diff --quiet b2d7199 -- tests/home_guard.py tests/test_layout.py` exits 0. Neither file changed.

## Verification results

- `uv run pytest -q -rs -m hermes tests/test_events.py tests/test_hermes_runtime.py`: 3 passed, 51 deselected, 0 skipped.
- `uv run pytest -q tests/test_hermes_runtime.py -m "not hermes"`: 27 passed, 2 deselected.
- `uv run ruff check .`, `uv run ruff format --check .` and `uv run pyright`: all exit 0 (pyright 0 errors).
- Forbidden-form grep: 0 matches in `tests/test_events.py`, `scripts/hermes_runtime.py`, `tests/test_hermes_runtime.py` and `tests/fake_hermes.py`. `tests/conftest.py` has 2 matches (the old constant that plan 08-06 removes).
- `wc -l scripts/hermes_runtime.py`: 224 lines.
- No file under `plugin/` changed.

## Self-Check: PASSED

All six files exist. All five commits are ancestors of HEAD.

---
*Phase: 08-test-setup-for-the-newer-hermes*
*Completed: 2026-11-27*
