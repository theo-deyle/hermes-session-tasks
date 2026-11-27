---
phase: 08
review: 08-REVIEW.md
titles: json
findings:
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "The launcher run uses the real Hermes home, and the docstring says it does not"
  - id: WR-02
    severity: warning
    disposition: deferred
    title: "A missing or mistyped launcher skips every Hermes test and the pin check with a green result"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "`git_env` keeps `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`, so a test can write to the project repo"
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "The `fastapi-*.dist-info` glob also matches `fastapi-cli` and `fastapi-cloud-cli`"
  - id: IN-01
    severity: info
    disposition: open
    title: "The live scripted edit does not use `snippet_env`"
  - id: IN-02
    severity: info
    disposition: open
    title: "`run_turn` calls the bare name `hermes` and ignores `HERMES_BIN`"
  - id: IN-03
    severity: info
    disposition: open
    title: "`check_pins.py` prints \"pins ok\" after it skips the Hermes pins"
  - id: IN-04
    severity: info
    disposition: open
    title: "`compare_hermes_pins` raises a bare `FileNotFoundError`"
  - id: IN-05
    severity: info
    disposition: open
    title: "`lock_artifacts` keeps only the last entry of a package that appears twice"
  - id: IN-06
    severity: info
    disposition: open
    title: "`extractall(filter=\"data\")` needs Python 3.11.4 or newer"
  - id: IN-07
    severity: info
    disposition: open
    title: "Only one snippet test proves that the real Hermes home stays untouched"
open: 7
total: 11
recorded: 2026-11-27T04:39:58.246Z
---

# Phase 08: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-01 | warning | fixed | 08-REVIEW-FIX.md |
| WR-02 | warning | deferred | By design in phase 8: with no Hermes launcher the Hermes checks skip, so CI and a machine with no Hermes stay green. On devpc the phase check requires 0 skipped. |
| WR-03 | warning | fixed | 08-REVIEW-FIX.md |
| WR-04 | warning | fixed | 08-REVIEW-FIX.md |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |
| IN-06 | info | open | - |
| IN-07 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
