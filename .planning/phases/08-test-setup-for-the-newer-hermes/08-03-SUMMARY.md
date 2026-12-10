---
phase: 08-test-setup-for-the-newer-hermes
plan: 03
subsystem: testing
tags: [hermes, git-archive, tarfile, pytest, session-reader, contract]

requires:
  - phase: 08-test-setup-for-the-newer-hermes
    provides: "hermes_runtime resolver (python_command, snippet_env) and the installed_hermes fixture from plan 08-01; the shared pins from plan 08-02"
provides:
  - "tests/hermes_tree.py: extracts a Hermes release tag tree from the installed checkout git, read-only"
  - "The session reader contract runs on three trees: v0.23.2 (SessionDB), v0.23.4 (storage) and the installed checkout"
  - "The contract snippet reports reader_kind and the hermes_state file it imported"
affects: [08-04, 08-05, 08-06]

actuals:
  tokens: 4400
  tasks: 2
  commits: 4
plan_head_before: cc516b525f8086e53547d89108822ed00c1cada1
plan_head_after: d6a623e8f3a91b8ed6c451df3df3b703c7b0ab5d
commits: 4

tech-stack:
  added: []
  patterns:
    - "git archive of a tag from the installed checkout, with GIT_NO_LAZY_FETCH=1 and GIT_OPTIONAL_LOCKS=0, instead of a second install"
    - "tarfile extraction with filter=data on a streamed archive"
    - "A module-scoped parametrized fixture builds one tag tree once and removes it after the last test"

key-files:
  created:
    - tests/hermes_tree.py
    - tests/test_hermes_tree.py
  modified:
    - tests/test_hermes_contract.py
    - tests/hermes_contract_snippet.py

key-decisions:
  - "The two tag names live in tests/hermes_tree.py only (SESSION_DB_TAG v0.23.2, STORAGE_TAG v0.23.4)."
  - "The installed tree is allowed to report either reader kind, so the test keeps working after a later hermes update."
  - "The snippet reads the hermes_state file with inspect.getfile, because module.__file__ is typed as optional."

patterns-established:
  - "extract_tree(checkout, tag, dest) then python_command(runtime, script, ..., tree=dest) runs Hermes code of any release with the installed packages"

requirements-completed: [ENV-01, ENV-03]

coverage:
  - id: D1
    description: "extract_tree gives the files of a tag, leaves out the excluded folders, and raises TreeError that names a missing tag"
    requirement: ENV-03
    verification:
      - kind: unit
        ref: "tests/test_hermes_tree.py#test_extract_tree_writes_the_files_and_leaves_out_the_excluded_folders"
        status: pass
      - kind: unit
        ref: "tests/test_hermes_tree.py#test_extract_tree_names_the_tag_when_the_tag_does_not_exist"
        status: pass
    human_judgment: false
  - id: D2
    description: "A tar member that leaves the target folder raises tarfile.FilterError and writes no file outside the folder"
    requirement: ENV-03
    verification:
      - kind: unit
        ref: "tests/test_hermes_tree.py#test_unpack_rejects_a_member_that_leaves_the_target_folder"
        status: pass
    human_judgment: false
  - id: D3
    description: "The two tags give the two reader paths, and extracting both leaves the installed checkout status, HEAD and pack file names unchanged"
    requirement: ENV-03
    verification:
      - kind: integration
        ref: "tests/test_hermes_tree.py#test_the_two_tags_give_the_two_reader_paths"
        status: pass
      - kind: integration
        ref: "tests/test_hermes_tree.py#test_extracting_a_tree_leaves_the_installed_checkout_unchanged"
        status: pass
    human_judgment: false
  - id: D4
    description: "The session reader contract passes on the v0.23.2 tree (session_db), the v0.23.4 tree (storage) and the installed tree, with hermes_state imported from the tree folder"
    requirement: ENV-03
    verification:
      - kind: integration
        ref: "tests/test_hermes_contract.py#test_reader_kind_matches_the_tree"
        status: pass
      - kind: integration
        ref: "tests/test_hermes_contract.py#test_fake_reader_and_resolver_match_the_real_session_db"
        status: pass
      - kind: integration
        ref: "tests/test_hermes_contract.py#test_fake_reader_titles_and_messages_match_the_real_session_db"
        status: pass
    human_judgment: false
  - id: D5
    description: "The hermes-marked contract tests pass with 0 skipped on Python 3.14 in .venv-py3.14"
    requirement: ENV-01
    verification:
      - kind: command
        ref: "UV_PROJECT_ENVIRONMENT=.venv-py3.14 uv run --locked --python 3.14 pytest -q -rs -m hermes tests/test_hermes_contract.py"
        status: pass
    human_judgment: false

duration: 12min
completed: 2026-11-27
status: complete
---

# Phase 8 Plan 03: Run the session reader contract on both reader paths

**The contract test now runs on three Hermes trees: a v0.23.2 tag tree (SessionDB), a v0.23.4 tag tree (storage interface) and the installed checkout. Each tag tree comes from the installed checkout's own git with `git archive`, and the checkout stays unchanged.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-11-27T03:26:00Z
- **Completed:** 2026-11-27T03:38:00Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- `tests/hermes_tree.py` extracts one release tag tree. It runs only `rev-parse` and `archive` on the checkout. It sets `GIT_NO_LAZY_FETCH=1` and `GIT_OPTIONAL_LOCKS=0`. It extracts with `filter="data"`. It leaves out seven folders that the reader never imports.
- A missing tag raises `TreeError` with the tag name. A test error, not a skip, reports it.
- `tests/test_hermes_contract.py` has a module fixture `contract_tree` with three params. Each tag tree is extracted once and removed after its last test.
- `tests/hermes_contract_snippet.py` returns `reader_kind` and `hermes_state_file`. The new test asserts the kind and that the `hermes_state` file lies under the tree folder.
- The old module docstring, the fixed venv constant and the old checkout environment variable are gone from both contract files.

## Results

| Run | Result |
|-----|--------|
| `tests/test_hermes_tree.py -m "not hermes"` | 3 passed |
| `-m hermes tests/test_hermes_contract.py tests/test_hermes_tree.py` (Python 3.11) | 13 passed, 0 skipped |
| `-m hermes tests/test_hermes_contract.py` on Python 3.14 (`.venv-py3.14`) | 11 passed, 0 skipped |
| Full suite without `tests/test_catalog_entry.py` | 1198 passed, 22 skipped |
| `tests/test_catalog_entry.py` | 7 passed, 2 failed (the two known failures, plan 08-04) |
| ruff check, ruff format --check, pyright | exit 0 |

Reader path results:

| Tree | Reader kind | Contract result |
|------|-------------|-----------------|
| v0.23.2 tag tree | session_db | pass |
| v0.23.4 tag tree | storage | pass |
| Installed checkout (v0.23.2, one local change) | session_db | pass |

The installed checkout showed the same `git status --porcelain` output (one modified file, `hermes_cli/cli_single_query.py`), the same HEAD (`ae2a81cc`) and the same pack file names before and after the extracts.

## Task Commits

1. **Task 1: Extract a Hermes release tree** - `3833397` (test, RED: missing module), `7a7a7e5` (feat, GREEN)
2. **Task 2: Contract on three trees** - `19287b0` (test, RED: missing fixture), `d6a623e` (feat, GREEN)

## Files Created/Modified

- `tests/hermes_tree.py` - tag tree extraction, `SESSION_DB_TAG`, `STORAGE_TAG`, `TreeError`, `git_env`, `unpack`, `extract_tree`
- `tests/test_hermes_tree.py` - 3 CI tests and 2 hermes tests
- `tests/test_hermes_contract.py` - `ContractTree`, `contract_tree`, `test_reader_kind_matches_the_tree`, new `run_snippet` signature
- `tests/hermes_contract_snippet.py` - `READER_KINDS`, `reader_kind`, `hermes_state_file`

## Decisions Made

- The installed tree may report either reader kind. A later `hermes update` then keeps the test green and the two tag trees keep both paths covered.
- The snippet uses `inspect.getfile` for the `hermes_state` path. Pyright types `module.__file__` as optional.

## Deviations from Plan

**1. [Rule 3 - Blocking] Precondition command form**
- **Found during:** Task 1, precondition check
- **Issue:** The precondition line passes two revisions to one `git rev-parse --verify --quiet`. Git accepts one revision with `--verify`, so the command exits 1 even when both tags exist.
- **Fix:** I ran the same read-only check once per tag. Both exit 0. `v0.23.2` has no `persistence_assembly.py` and `v0.23.4` has it. The precondition holds.
- **Files modified:** none
- **Commit:** none

**Total deviations:** 1 (a defect in the plan's check command only). **Impact:** none on the build.

## Issues Encountered

None. The two failures of `tests/test_catalog_entry.py` are the known failures that plan 08-04 fixes.

## Known Stubs

None.

## Threat Flags

None. Mitigations T-8-07, T-8-08 and T-8-09 are in place and each has a test: the unchanged checkout test, the `../escape` member test, and the `hermes_state_file` under-tree assertion.

## Self-Check: PASSED

All four files exist. All four commits are ancestors of HEAD.
