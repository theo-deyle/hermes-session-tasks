---
phase: quick-261210-gud
plan: 01
subsystem: desktop-pane
tags: [desktop, pane, dock, release]
status: complete
commits: 1
plan_head_before: 9f373485
plan_head_after: f3b4a87c979858bde83a4728c8fe8ecb8aa42aa8
key-files:
  modified:
    - plugin/desktop/plugin.js
    - tests/test_desktop_plugin.py
    - .planning/PROJECT.md
decisions:
  - "Pane docks at the bottom of the Overview pane group (portal-overview, enforce true), height 360px, right-side fallback kept"
actuals:
  tokens: 4000
  tasks: 2
  commits: 1
---

# Quick 261210-gud: Dock the session tasks pane under the Overview

The Session tasks pane now docks as a split at the bottom of the Desktop Overview pane at each boot, 360px high, with the right-side fallback when the Overview is absent. The change is live on `public/main` and in the devpc install.

## Tasks

| Task | Result | Commit |
|------|--------|--------|
| 1 Dock the pane (tracer, TDD) | RED: 2 registration tests failed on the dock. GREEN: plugin.js, tests and PROJECT.md updated | f3b4a87 |
| 2 Release | Pushed to `public`, installed copy updated | no repo commit |

## Gate results

- `node --check plugin/desktop/plugin.js`: pass
- `uv run pytest -q tests/test_desktop_plugin.py`: 44 passed
- `uv run ruff check .`: All checks passed
- `uv run ruff format --check .`: 121 files already formatted
- `uv run pyright`: 0 errors, 0 warnings, 0 informations
- Full `uv run pytest -q`: 2 failed, 1236 passed. One failure was caused by this change and fixed (see Deviations). The other is pre-existing (see Deferred Issues). The full suite was not run a second time after the fix; the line ceiling test and the whole desktop test file pass (44 passed).

## Release

- History scan: `history-scan: commits 544, diff lines 88154, credential hits 0` (exit 0)
- Fast-forward check: `merge-base --is-ancestor public/main main` exit 0
- Push: `9f37348..f3b4a87  main -> main` on `public`. `git ls-remote public refs/heads/main` equals `git rev-parse main` (f3b4a87c979858bde83a4728c8fe8ecb8aa42aa8)
- Plugin update: `Plugin hermes-session-tasks updated. Re-installed ... 9f373485..f3b4a87c`. Hermes printed "Gateway reloaded plugins - active in the running gateway now: hooks". This is a hot reload by the update command. I did not restart the gateway.
- Installed `~/.hermes/plugins/hermes-session-tasks/desktop/plugin.js` equals `plugin/desktop/plugin.js` (cmp equal) and holds `portal-overview`
- `origin/main` unchanged (b54042ae52e808cf7ba95d8c60d908043930b91e). No push to `origin`, no pull request
- Public CI read, once: `status: queued`, `conclusion: ""`, headSha f3b4a87c979858bde83a4728c8fe8ecb8aa42aa8

## Deviations from Plan

**1. [Rule 3 - Blocking] Line ceiling test failed after the two-line comment**
- **Found during:** Task 1 full gate
- **Issue:** `test_plugin_stays_under_the_line_ceiling` caps `plugin.js` at 1400 lines. The file was already at 1400, so the two comment lines made 1401.
- **Fix:** Merged both comment statements into one comment line. The file is 1400 lines.
- **Files modified:** plugin/desktop/plugin.js
- **Commit:** f3b4a87

## Deferred Issues

- `tests/test_hermes_session_delete.py::test_hermes_delete_paths_reach_the_plugin` fails. The installed Hermes now deprecates `hermes_state.SessionDB` (removed in v0.27.0) and `tests/hermes_session_delete_snippet.py` calls `db._execute_write`, which raises AttributeError. It does not touch the pane and is not caused by this change. It needs its own task: move the snippet to `persistence_assembly.open_persistence`.

## Human check

After the next Desktop start, the Session tasks pane sits as a split under the Overview pane in the right column, about 360px high.

## Self-Check: PASSED

- plugin/desktop/plugin.js, tests/test_desktop_plugin.py, .planning/PROJECT.md: found, in commit f3b4a87
- Commit f3b4a87 is an ancestor of HEAD
- `.planning/sketches/09-item-states.html` left untracked and untouched
