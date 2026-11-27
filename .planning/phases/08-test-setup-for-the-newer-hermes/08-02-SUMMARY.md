---
phase: 08-test-setup-for-the-newer-hermes
plan: 02
subsystem: testing
tags: [pins, uv-lock, hermes, supply-chain, pytest]

requires:
  - phase: 08-test-setup-for-the-newer-hermes
    provides: "scripts/hermes_runtime.py, tests/fake_hermes.py and the installed_hermes fixture from plan 08-01"
provides:
  - "scripts/check_pins.py reads the installed Hermes packages and tool pins through the launcher, with no fixed venv path"
  - "Dev pins starlette 1.9.0, pydantic 2.14.1 and ruff 0.15.22, and a uv.lock that holds pydantic-core 2.50.1"
  - "tests/test_lock_matches_hermes.py: the locked artifacts of seven shared packages equal the installed Hermes uv.lock, and a committed snapshot carries that proof to every runner"
affects: [08-03, 08-04, 08-05, 08-06]

actuals:
  tokens: 23347
  tasks: 2
  commits: 4
plan_head_before: 29a5c67912e942d0d335cfa30f73dbe837b5436e
plan_head_after: 59b1b179496c28cbe967e46c848ba42107e079f5
commits: 4

tech-stack:
  added: []
  patterns:
    - "check_pins inserts its own folder at sys.path[0] because check.sh runs it under python -I"
    - "LOCK_SNAPSHOT holds one (version, sha256 digest of sorted artifact hashes) pair per shared package"

key-files:
  created:
    - tests/test_check_pins.py
    - tests/test_lock_matches_hermes.py
  modified:
    - scripts/check_pins.py
    - pyproject.toml
    - uv.lock

key-decisions:
  - "The pin gate skips only when find_launcher() returns None. A failed lookup with a launcher present gives one 'hermes runtime:' line and exit 1."
  - "The dev pins follow the installed Hermes (Hermes v0.23.2 on devpc), as the project rule in .claude/CLAUDE.md requires."
  - "LOCK_SNAPSHOT makes a changed version or hash of the seven shared packages fail an unmarked test on every runner, CI included."

patterns-established:
  - "compare_runtime and compare_hermes_pins produce findings in a fixed order: lock, hermes runtime, hermes"

requirements-completed: [ENV-01, ENV-02]

coverage:
  - id: D1
    description: "check_pins reads the installed Hermes through the launcher and prints 'pins ok' on devpc with no skip line"
    requirement: ENV-02
    verification:
      - kind: command
        ref: "uv run --no-project --python 3.11 -- python -I scripts/check_pins.py (output: pins ok, exit 0)"
        status: pass
      - kind: unit
        ref: "tests/test_check_pins.py#test_main_prints_pins_ok_when_dist_info_names_differ_only_in_case"
        status: pass
    human_judgment: false
  - id: D2
    description: "An absent runtime package, an absent launcher, a broken lookup and the finding order each have a test"
    requirement: ENV-02
    verification:
      - kind: unit
        ref: "tests/test_check_pins.py#test_compare_runtime_names_an_absent_package"
        status: pass
      - kind: unit
        ref: "tests/test_check_pins.py#test_main_skips_the_runtime_when_no_launcher_exists"
        status: pass
      - kind: unit
        ref: "tests/test_check_pins.py#test_main_fails_loudly_when_the_launcher_gives_no_runtime"
        status: pass
      - kind: unit
        ref: "tests/test_check_pins.py#test_main_prints_findings_in_the_fixed_order"
        status: pass
    human_judgment: false
  - id: D3
    description: "The seven shared packages lock the same version and a subset of the installed Hermes artifact hashes"
    requirement: ENV-01
    verification:
      - kind: integration
        ref: "tests/test_lock_matches_hermes.py#test_every_shared_package_locks_the_same_artifacts_as_the_installed_hermes"
        status: pass
    human_judgment: false
  - id: D4
    description: "With no hermes launcher, a changed version or hash in uv.lock fails an unmarked test"
    requirement: ENV-01
    verification:
      - kind: unit
        ref: "tests/test_lock_matches_hermes.py#test_the_lock_holds_the_snapshot_artifacts_of_every_shared_package"
        status: pass
      - kind: unit
        ref: "tests/test_lock_matches_hermes.py#test_a_changed_hash_in_the_lock_breaks_the_snapshot"
        status: pass
    human_judgment: false
  - id: D5
    description: "pyright exits 0 on Python 3.11 and 3.14 with the new pins, and no file under plugin/ changed"
    requirement: ENV-01
    verification:
      - kind: command
        ref: "pyright --pythonversion 3.11 and 3.14 (0 errors, 0 warnings, 0 informations)"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 02: Pin gate reads the installed Hermes

**The pin gate finds the installed Hermes through its launcher, the dev pins moved to starlette 1.9.0, pydantic 2.14.1 and ruff 0.15.22, and a lock test proves that the locked artifacts equal those of the installed Hermes.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- `scripts/check_pins.py` calls `hermes_runtime.find_launcher`, `resolve` and `package_versions`. It names the constant `RUNTIME_PACKAGES` and the compare function `compare_runtime`. The old venv path, `hermes_repo`, `gateway_versions` and `PIP_TIMEOUT_SECONDS` are gone.
- `main(root, env)` skips only when no launcher exists (`skip: no hermes launcher (PATH or HERMES_BIN)`). A broken lookup gives one `hermes runtime:` line and exit 1.
- `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py` prints `pins ok` with exit 0 and no skip line on devpc.
- `tests/test_lock_matches_hermes.py` holds `LOCK_SHARED`, `LOCK_SNAPSHOT`, `lock_artifacts`, `artifact_digest` and `snapshot_mismatches`.

## Pin versions

| Package | Old pin | New pin |
|---------|---------|---------|
| starlette | 1.3.1 | 1.9.0 |
| pydantic | 2.13.4 | 2.14.1 |
| pydantic-core (locked, no pin) | 2.46.4 | 2.50.1 |
| ruff | 0.15.10 | 0.15.22 |

`uv lock` resolved 26 packages and changed only these four. No other pin changed.

## Task Commits

1. **Task 1: Pin gate reads the installed Hermes** - `f53364e` (test, RED: 7 tests fail), `d057595` (feat, GREEN)
2. **Task 2: Move the pins and prove the locked artifacts match** - `d3b260f` (test, RED: 3 tests fail on starlette), `59b1b17` (chore, GREEN)

## Supply chain record (T-8-SC)

- Legitimacy verdicts from the plan-time check (`package-legitimacy check --ecosystem pypi`): SUS for ruff, starlette, pydantic and pydantic-core. The only reasons are "too-new" and "unknown-downloads". PyPI gives no download counts, and the newest release is recent. Each name already sat in uv.lock before this plan.
- Basis for the move: the rule in `.claude/CLAUDE.md` that the dev group repeats the installed Hermes packages, with a test that fails on drift. The installed Hermes (v0.23.2) runs starlette 1.9.0, pydantic 2.14.1 and pydantic-core 2.50.1. The pin gate confirms this on devpc.
- ruff 0.15.22 and pytest 9.1.1 are not in the Hermes runtime. Their proof is the Hermes pin (`pins ok` includes the `hermes:` check) and equal PyPI hashes in the two locks.
- Lock test results on devpc: the hermes test passes for all seven packages (same version, our hashes a non-empty subset of the Hermes hashes). The digests in `LOCK_SNAPSHOT` came from the Hermes lock and equal the repo lock digests. No package needed the "take the pair from the repo lock" fallback.
- Artifact counts in the Hermes lock: fastapi 2, httpx 2, pydantic 2, pydantic-core 93, pytest 2, ruff 18, starlette 2.
- With `HERMES_BIN=/nonexistent/hermes`: 4 passed, 1 skipped. Only the hermes test skips. Both snapshot tests show PASSED.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test fixtures used a dist-info name that the resolver cannot find**
- **Found during:** Task 1 (GREEN run)
- **Issue:** The plan lists the dist-info name "FastAPI". The resolver (plan 08-01) finds the package folder through the folder glob `fastapi-*.dist-info`, which is case-sensitive. With "FastAPI" the resolver fails with "no site-packages entry holds a fastapi dist-info folder".
- **Fix:** The fake Hermes uses the lowercase `fastapi` and the odd-case names `Starlette`, `Pydantic` and `HTTPX`. Real Hermes writes the lowercase folder name. The case-insensitive match is still tested for three of four packages.
- **Files modified:** tests/test_check_pins.py
- **Commit:** d057595

**2. [Rule 1 - Bug] The changed-hash test edited the wrong package block**
- **Found during:** Task 2 (full non-hermes suite)
- **Issue:** The first `name = "starlette"` in uv.lock sits in the dependency list of fastapi. The test replaced a fastapi hash, so `snapshot_mismatches` returned `["fastapi"]`.
- **Fix:** The test now starts at `[[package]]\nname = "starlette"\n`.
- **Files modified:** tests/test_lock_matches_hermes.py
- **Commit:** 59b1b17

**3. [Minor - test setup] The test env uses PATH `/usr/bin:/bin`, not an empty PATH**
- **Issue:** The plan says to pass PATH "". The fake launcher is a sh script that needs `cat` and `printf`, so an empty PATH breaks it. `find_launcher` never reads PATH when HERMES_BIN holds a slash, so the real hermes cannot be found either way. The two no-launcher tests keep PATH "".
- **Files modified:** tests/test_check_pins.py

**Total deviations:** 3 (2 Rule 1 bugs in my own tests, 1 test setup note). **Impact:** none on scope. No file under plugin/ changed.

## Issues Encountered

- Full suite: 1191 passed, 24 skipped, 2 failed. The 2 failures are the known `tests/test_catalog_entry.py::test_hermes_validator_accepts_the_entry` and `::test_hermes_loader_gives_the_install_identifier`. They call the missing `~/.hermes/hermes-agent/venv/bin/python`. Plan 08-04 fixes them. The 24 skips are the old gateway-venv skips that plan 08-06 converts. No new failure.
- The first full non-hermes run found deviation 2 (1 failed, 1183 passed).

## Known Stubs

None.

## Threat Flags

None. No file under plugin/ changed. No network endpoint, auth path or schema changed.

## User Setup Required

None.

## Next Phase Readiness

- `./scripts/check.sh` passes its pin gate step on devpc. It was not run end to end here, to keep the run short. Each of its steps ran on its own: pin gate, per-version sync, ruff, ruff format, pyright on 3.11 and 3.14, and the pytest suite.
- Plans 08-03 to 08-06 can proceed. The old `HERMES_AGENT_REPO` constant in tests/conftest.py stays for plan 08-06.

## Verification results

- `check_pins` on devpc: `pins ok`, exit 0, no `skip:` line.
- `uv run pytest -q -rs -m hermes tests/test_lock_matches_hermes.py tests/test_hermes_runtime.py tests/test_events.py`: 4 passed, 55 deselected, 0 skipped.
- `uv run pytest -q tests/test_check_pins.py`: 7 passed.
- pyright on 3.11 and 3.14: 0 errors, 0 warnings, 0 informations. `ruff check` and `ruff format --check` pass.
- `HERMES_BIN=/nonexistent/hermes`: both snapshot tests PASSED, the hermes test SKIPPED.
- Acceptance greps: RUNTIME_PACKAGES 2, GATEWAY_PACKAGES 0, hermes_runtime 5, forbidden-form grep 0 in all three files, the three pins 1 each, `version = "2.50.1"` 1, LOCK_SNAPSHOT 2.
- `git diff --stat -- plugin`: empty.

## Self-Check: PASSED

All five files exist. The four commits f53364e, d057595, d3b260f and 59b1b17 are ancestors of HEAD.

---
*Phase: 08-test-setup-for-the-newer-hermes*
*Completed: 2026-11-27*
