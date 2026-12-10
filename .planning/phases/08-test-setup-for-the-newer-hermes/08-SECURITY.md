---
phase: "8"
slug: "test-setup-for-the-newer-hermes"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-26"
---

# Phase 8 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

Phase 8 changes tests, two scripts, the CI file and docs. No file under `plugin/` changed (`git diff ec454e1..HEAD -- plugin/` is empty).

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Test run to the real Hermes home | A test or a script starts the installed Hermes launcher or its Python. | Environment variables, the dependency store under `~/.hermes/installs`, the real `state.db` and plugin data. |
| Test run to the installed Hermes checkout | The contract test reads release trees from the git data of the installed checkout. | Git objects, read only. |
| Launcher output to the test code | The lookup parses text that the launcher prints. | A command list and a `sys.path` list. |
| Package index to the dev environment | `uv lock` and `uv sync` fetch the pinned packages. | Package artifacts and their hashes. |
| Test home to the live test tools | The live tools build a Hermes home for a test. | Config keys. No secret. |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-8-01 | Tampering | `hermes_runtime.resolve`, `launcher_env` | high | mitigate | `scripts/hermes_runtime.py:87-88` removes `HERMES_HOME` and sets `HERMES_DISABLE_LAZY_INSTALLS=1`. Line 171 calls only `--print-runtime-command --module site`. `tests/test_hermes_runtime.py:342` compares the real dependency store before and after one lookup. | closed |
| T-8-02 | Tampering | `python_command`, `snippet_env`, events snippet | medium | mitigate | `scripts/hermes_runtime.py:209` runs the tool Python with `-I`. `snippet_env` (line 218) sets a tmp `HERMES_HOME` and `HERMES_DISABLE_LAZY_INSTALLS=1`. `tests/test_events.py:169` asserts no `installs` folder in the tmp home. `tests/home_guard.py` watches the real plugin data folder. | closed |
| T-8-03 | Tampering | lookup output parsing | low | mitigate | `scripts/hermes_runtime.py:118` uses `json.loads`, and line 137 uses `ast.literal_eval`. Line 126 requires an absolute existing file. Commands are argument lists with no shell. | closed |
| T-8-04 | Repudiation | conftest skip rule | medium | mitigate | `tests/conftest.py:125-130` skips only when `find_launcher()` gives None. The `installed_hermes` fixture raises on a broken lookup, so the test errors. | closed |
| T-8-06 | Repudiation | `check_pins.main` | medium | mitigate | `scripts/check_pins.py:71` reports a `hermes runtime:` finding and exits 1. `tests/test_check_pins.py:66,76` cover it. With no launcher the script prints one `skip:` line. | closed |
| T-8-07 | Tampering | `extract_tree` on the installed partial clone | medium | mitigate | `tests/hermes_tree.py:46-47` sets `GIT_NO_LAZY_FETCH=1` and `GIT_OPTIONAL_LOCKS=0`. `tests/test_hermes_tree.py:107` asserts the same status, HEAD and pack files before and after. | closed |
| T-8-08 | Tampering | unpack | low | mitigate | `tests/hermes_tree.py:55` extracts with `filter="data"`. `tests/test_hermes_tree.py:45` feeds a `../escape` member and expects a refusal. | closed |
| T-8-09 | Repudiation | contract run on a tag tree | medium | mitigate | `tests/test_hermes_contract.py:204-210` asserts `reader_kind` and that `hermes_state` comes from the tree folder. | closed |
| T-8-10 | Tampering | `run_snippet` in the five converted test files | high | mitigate | Each file that runs a snippet passes `snippet_env(hermes_home)`: dispatch, thirty-turn, session-delete and catalog. `tests/test_desktop_plugin.py` runs no snippet: it only reads source files of the installed checkout. `tests/home_guard.py` keeps its session check. | closed |
| T-8-11 | Information disclosure | `make_home.py` YAML library change | medium | mitigate | `tests/test_live_delta.py:505,559,572` hold the no-secret-file test, the no-config-value test and the real-home refusal test. All pass on `hermes_yaml`. | closed |
| T-8-12 | Tampering | `theo_edit.py` and `cross_live.py` runs in tests | high | mitigate | `tests/test_live_delta.py` and `tests/test_live_cross.py` pass `snippet_env(hermes_home)`. `tests/live/cross/cross_live.py:60,83` keeps `refuse_real_home`. | closed |
| T-8-13 | Repudiation | CI env and the skip rule | low | mitigate | `.github/workflows/ci.yml:16` sets `HERMES_BIN: /nonexistent/hermes`. `tests/test_ci_file.py:66` asserts the line. On devpc the real Hermes run gives 42 passed and 0 skipped. | closed |
| T-8-14 | Tampering | phase check against the installed checkout | medium | mitigate | `git -C ~/.hermes/hermes-agent status --porcelain` shows one change, `hermes_cli/cli_single_query.py`, last written 2026-11-18. This is before phase 8. | closed |
| T-8-SC (plan 08-02) | Tampering | `uv lock`, `uv sync` of starlette 1.9.0, pydantic 2.14.1, pydantic-core 2.50.1, ruff 0.15.22 | high | mitigate | `tests/test_lock_matches_hermes.py` proves that every locked hash of the shared packages also sits in the installed Hermes `uv.lock`. Its snapshot test fails on every runner when a version or a hash changes. `scripts/check_pins.py` prints `pins ok`. | closed |
| T-8-SC (plans 08-03 to 08-06) | Tampering | package installs | low | accept | These plans install no package. `check.sh` runs `uv sync --locked`, which installs only the hashes that plan 08-02 locked. | closed |

*Status: open · closed · open - below high threshold (non-blocking)*
*Severity: critical > high > medium > low - only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| R-8-01 | T-8-SC (plans 08-03 to 08-06) | The plans install no package. The locked hashes come from plan 08-02 and equal the installed Hermes lock. | Phase 8 plans (threat model) | 2026-11-26 |

*Accepted risks do not resurface in future audit runs.*

One prohibition has no test: the sessions, config, logs and data of other plugins under the real Hermes home. Plan 08-01 lists it under "Flagged assumptions". The controls of T-8-01 and T-8-02 keep every test run in a tmp Hermes home, so no code path of this phase writes there.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-26 | 15 | 15 | 0 | Claude (orchestrator, code read and grep at ASVS level 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-26
