---
phase: "8"
slug: "test-setup-for-the-newer-hermes"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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
| **Estimated runtime** | Quick run: under 10 seconds. `uv run pytest -q -rs -m hermes`: about 40 seconds. Full suite: about 220 seconds for each Python version. |

---

## Sampling Rate

- **After every task commit:** Run the quick run command, then `uv run ruff check . && uv run ruff format --check .`
- **After every plan wave:** Run `uv run pytest -q -rs -m hermes` and `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py`
- **Before `/gsd-verify-work`:** `./scripts/check.sh` must print `check: all ok`
- **Max feedback latency:** 40 seconds

---

## Per-Task Verification Map

The planner sets the task IDs, the plan numbers and the waves. The rows below come from 08-RESEARCH.md.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | 0 | ENV-01 | - | The resolver removes `HERMES_HOME` from the child environment and fails loudly on wrong launcher output | unit | `uv run pytest -q tests/test_hermes_runtime.py` | ❌ W0 | ⬜ pending |
| TBD | TBD | 0 | ENV-01 | - | N/A | static | `uv run pytest -q tests/test_no_fixed_hermes_path.py` | ❌ W0 | ⬜ pending |
| TBD | TBD | 0 | ENV-02 | - | N/A | unit | `uv run pytest -q tests/test_check_pins.py` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | ENV-02 | - | N/A | integration | `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py` | ✅ | ⬜ pending |
| TBD | TBD | TBD | ENV-02 | - | N/A | integration | `./scripts/check.sh` | ✅ | ⬜ pending |
| TBD | TBD | TBD | ENV-03 | - | The tree extract does not write to the installed Hermes checkout | integration | `uv run pytest -q -rs tests/test_hermes_contract.py` | ✅ | ⬜ pending |
| TBD | TBD | TBD | ENV-01, ENV-03 | - | N/A | integration | `uv run pytest -q -rs -m hermes` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_hermes_runtime.py` - resolver unit tests with a fake `hermes` launcher in `tmp_path` (ENV-01)
- [ ] `tests/test_check_pins.py` - unit tests for the pin comparisons against fake dist-info directories (ENV-02)
- [ ] `tests/test_no_fixed_hermes_path.py` - static check that no file under `tests/` or `scripts/` holds a fixed Hermes venv path (ENV-01)
- [ ] `scripts/hermes_runtime.py` - the helper that finds the installed Hermes. Add `scripts` to pytest `pythonpath` and pyright `extraPaths`.
- [ ] Framework install: none

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 40s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
