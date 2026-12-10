# Phase 8: Test setup for the newer Hermes - Research

**Researched:** 2026-11-26
**Domain:** Test tooling that finds the installed Hermes (Python, checkout, packages) with no fixed venv path
**Confidence:** HIGH for the findings on devpc (every claim below comes from a command run on 2026-11-26). MEDIUM for the final helper design (prototyped, not yet built into the repo).

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase. There was no discuss-phase. The planner works from the requirements, the roadmap and this research.

### Locked Decisions
None from CONTEXT.md. These come from `.claude/CLAUDE.md` and PROJECT.md and bind the plan:
- Never read, write, wrap or replace `todo_list`.
- Plugin code runs and is tested on Python 3.11 and 3.14. It imports only the standard library plus fastapi and pydantic.
- House gate: `ruff check`, `ruff format --check`, `pyright`, `pytest`.
- No em dash or en dash anywhere. Use a spaced hyphen.
- The project must not restart the Hermes gateway and must not run `hermes plugins update` in this research. The plan must announce a gateway restart before it happens.

### Claude's Discretion
All design choices of the test setup (helper module name, resolution method, how the second Hermes tree is made).

### Deferred Ideas (OUT OF SCOPE)
None recorded. Phases 9 and 10 (item states, shared items) are out of scope for this phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ENV-01 | The pin check and every test that runs against the real Hermes find the Hermes Python and its packages from the installed Hermes, with no fixed venv path. | Section "Finding the installed Hermes". The launcher command `hermes --print-runtime-command --module site` gives the Python, the checkout and the package directory. Prototype ran under Python 3.11 with `-I`. |
| ENV-02 | `./scripts/check.sh` prints `check: all ok` on devpc with the Hermes that is installed there. | Section "Current failures". The pin gate stops the script today. The dev pins differ from the installed packages for starlette, pydantic and ruff. A full suite on 3.11 and 3.14 passed with the new pins (1146 passed each), and `ruff check` and `ruff format --check` passed on ruff 0.15.22. |
| ENV-03 | The contract test of the session reader runs against the real Hermes on both paths: the storage interface and the old `SessionDB`. | Section "Session reader contract". The installed Hermes is v0.23.2 and has no storage interface. A second Hermes tree from the installed checkout's own git gives the other path. Both paths passed the contract tests (4 passed each) in a prototype. |
</phase_requirements>

## Summary

The installed Hermes on devpc is Hermes Agent v0.23.2 (git tag `v0.23.2`, commit `ae2a81ccc0`). It does not use a venv inside the checkout any more. The checkout is `/home/theo/.hermes/hermes-agent`. The Python is a managed tool, `/home/theo/.hermes/tools/python-3.14.9+20261021-linux-x64/bin/python3`. The packages live in a dependency generation under `/home/theo/.hermes/installs/<install key>/environments/<hash>/venv/lib/python3.14/site-packages`. The old path `~/.hermes/hermes-agent/venv` does not exist. This one fact causes every failure today: `check.sh` stops at the pin gate, 25 `hermes` tests skip and 2 fail.

The orchestrator note "the installed Hermes is newer now" holds only in part. v0.23.2 is newer than v0.22.5, but it is older than the first release that has the storage interface. `persistence_assembly.py` is absent in v0.23.2 and present in v0.23.3, v0.23.4 and `origin/main`. So on devpc today the reader contract can run the `SessionDB` path only. The storage interface path needs a second Hermes tree. The installed checkout holds the tags of both releases in its own git, and `git archive` extracts a tree in under one second without network or any change to the checkout.

Two more facts shape the plan. First, any process that imports `hermes_bootstrap` under a temporary `HERMES_HOME` builds a new 479 MB dependency environment in that home (24 s, network). Test snippets must therefore run the tool Python directly with an explicit `sys.path`, never through the launcher. Second, the Hermes packages have no PyYAML. The `make_home.py` helper and its test use `import yaml` and fail. Use `hermes_yaml`.

**Primary recommendation:** Add one stdlib-only module `scripts/hermes_runtime.py` that resolves `{python, checkout, site_packages, version}` from `hermes --print-runtime-command --module site`. Use it in `check_pins.py` and `tests/conftest.py`. Run every snippet as `[python, "-I", "-c", PRELUDE]` with the resolved paths on `sys.path` and a temporary `HERMES_HOME`. Build the second Hermes tree for the contract test with `git archive` from the installed checkout.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Find the installed Hermes (Python, checkout, packages) | Dev tooling (`scripts/hermes_runtime.py`) | `hermes` launcher on PATH | The launcher is the only stable machine interface. The helper only parses its output. |
| Pin gate (dev pins against installed packages) | Dev tooling (`scripts/check_pins.py`) | uv lock file | It reads dist-info directories. It needs no import of Hermes. |
| Run a snippet against real Hermes | Test harness (`tests/` helper) | Hermes tool Python subprocess | The snippet needs Hermes packages. The test process does not have them. |
| Second Hermes tree (other reader path) | Test harness | Installed checkout git | `git archive` of a tag. Read-only. |
| Session reader selection (storage interface or `SessionDB`) | Plugin runtime (`plugin/session_tasks/session_reader.py`) | Hermes | Already built in v1.0. This phase only tests it. |
| CI skip of Hermes tests | CI workflow | Helper skip rule | The runner has no Hermes. The helper skips only when no `hermes` executable exists. |

## Standard Stack

No new package. The phase changes pins and adds stdlib-only code.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (`subprocess`, `json`, `ast`, `shutil`, `tarfile`, `importlib.metadata`) | 3.11 and 3.14 | Helper module | `check_pins.py` already runs stdlib only under `python -I` without the project environment. |
| pytest | 9.1.1 (unchanged) | Tests | Equals the Hermes pin. [VERIFIED: `~/.hermes/hermes-agent/pyproject.toml`, `"pytest==9.1.1"` at line 568 of the v0.23.4 file, identical text in the installed file] |
| ruff | 0.15.22 (was 0.15.10) | Lint and format | The pin gate message reads `hermes: ruff pin 0.15.10 but hermes pins 0.15.22`. `ruff check .` and `ruff format --check .` passed on 0.15.22 (113 files already formatted). |
| fastapi | 0.133.1 (unchanged) | Test client for the router | Installed generation holds `fastapi-0.133.1.dist-info`. |
| httpx | 0.28.1 (unchanged) | Starlette test client | Installed generation holds `httpx-0.28.1.dist-info`. |
| starlette | 1.9.0 (was 1.3.1) | Router tests | Installed generation holds `starlette-1.9.0.dist-info`. PyPI `requires_python >=3.11`. |
| pydantic | 2.14.1 (was 2.13.4) | Request validation tests | Installed generation holds `pydantic-2.14.1.dist-info`. PyPI `requires_python >=3.10`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `hermes --print-runtime-command --module site` | Parse the `hermes` shim or the `.hermes/bin/hermes` script | The script text is a private format and changes between releases. Reject. |
| Direct tool Python with explicit `sys.path` | Run snippets through the bootstrapped launcher | Under a temporary `HERMES_HOME` the launcher builds a new dependency environment (479 MB, 24 s). Reject for tests. |
| `git archive` of tags for the second tree | `hermes update` on devpc | The update restarts the gateway and changes the live machine. Offer it as a separate decision, not as test setup. |
| `git archive` of tags | `git worktree add` | A worktree writes metadata into the installed checkout's `.git`. Reject. |
| `scripts/hermes-python` or `scripts/run-in-hermes-env` of the checkout | n/a | They call `setup-hermes.sh --runtime-only --test-environment`, which syncs and may install. Do not use. [VERIFIED: `scripts/_activation.sh` lines 25-31 and 117-126, read this session] |

**Installation:** none. Re-lock after the pin change:
```bash
uv lock          # bash on devpc; uv.lock must show starlette 1.9.0, pydantic 2.14.1, ruff 0.15.22
```

**Version verification:** run on 2026-11-26.
```bash
curl -s https://pypi.org/pypi/ruff/0.15.22/json        # requires_python >=3.7
curl -s https://pypi.org/pypi/starlette/1.9.0/json     # requires_python >=3.11
curl -s https://pypi.org/pypi/pydantic/2.14.1/json     # requires_python >=3.10
curl -s https://pypi.org/pypi/pydantic-core/2.50.1/json  # requires_python >=3.10
```
The installed generation holds `pydantic_core-2.50.1`. `uv.lock` holds pydantic-core 2.46.4 today, so the lock changes for it as well.

## Package Legitimacy Audit

No new package enters the project. Four pins move to versions that are already pinned by Hermes and installed on devpc.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| ruff 0.15.22 | PyPI | long-lived project | not queried | github.com/astral-sh/ruff | not run | Version bump of an existing dev dependency. Pinned by the Hermes `pyproject.toml`. |
| starlette 1.9.0 | PyPI | long-lived project | not queried | github.com/encode/starlette | not run | Version bump. Present in the installed Hermes generation. |
| pydantic 2.14.1 | PyPI | long-lived project | not queried | github.com/pydantic/pydantic | not run | Version bump. Present in the installed Hermes generation. |
| pydantic-core 2.50.1 | PyPI | long-lived project | not queried | github.com/pydantic/pydantic | not run | Transitive. Present in the installed Hermes generation. |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none
The `gsd_run query package-legitimacy check` seam was not run because no package is new. The names are existing dependencies of the project. Existence on PyPI with the stated `requires_python` was confirmed with `curl` on 2026-11-26. [ASSUMED] that the planner accepts this reasoning; the lock file shows the registry source for each entry, and `check_pins.py` already fails when a lock source is not `https://pypi.org/simple`.

## Finding the installed Hermes (answers question 1)

### What is installed
[VERIFIED: commands run 2026-11-26]
```text
$ command -v hermes
/home/theo/.local/bin/hermes            (71 bytes, "#!/bin/sh" then "exec /home/theo/.hermes/hermes-agent/.hermes/bin/hermes "$@"")
$ hermes --version
Hermes Agent v0.23.2 (2026.9.24) · stable · local ae2a81ccc00e
Install directory: /home/theo/.hermes/hermes-agent
Install method: git
Python: 3.14.9
Update available - run 'hermes update'
```
- Checkout: `/home/theo/.hermes/hermes-agent`, HEAD detached at tag `v0.23.2`. `git status` shows one local change, `hermes_cli/cli_single_query.py`. Do not touch it.
- No `venv` directory in the checkout (`ls venv` fails).
- Python: `/home/theo/.hermes/tools/python-3.14.9+20261021-linux-x64/bin/python3` (3.14.9, SQLite 3.53.1). It has only `pip` in its own site-packages.
- Packages: one dependency generation per install key. `sys.path` as the launcher sets it:
```text
'/home/theo/.hermes/hermes-agent',
'/home/theo/.hermes/installs/33051a290b175956/environments/609e8d0c6beb4a8da0412353e81494f0/venv/lib/python3.14/site-packages',
'/home/theo/.hermes/tools/python-3.14.9+20261021-linux-x64/lib/python314.zip', ...
```
- Installed pins in that generation: fastapi 0.133.1, starlette 1.9.0, pydantic 2.14.1, pydantic_core 2.50.1, httpx 0.28.1, uvicorn 0.54.0. No pytest, no ruff, no PyYAML. `ruamel` is present (Hermes uses `hermes_yaml`).
- `hermes_state.SessionDB` exists. `persistence_assembly` does not exist.
- The old gateway on Python 3.11.16 is gone. The Desktop and the gateway now run the same Python 3.14.9.

### Most stable method (recommended)
Ask the launcher. The Hermes source calls it "Machine boundary for consumers holding the exact published launcher" and Hermes Desktop uses it the same way (`apps/desktop/electron/local-gateway-python.ts`, takes `command[0]` as the interpreter). [VERIFIED: `hermes_cli/_launchers.py` docstring of `print_runtime_command`; `local-gateway-python.ts` lines 175-216, both read this session]

1. `shutil.which("hermes")`, or the `HERMES_BIN` override.
2. Run `hermes --print-runtime-command` with `HERMES_HOME` removed from the environment. It prints one JSON list: `[python, "-I", "-c", <bootstrap code>]`. `command[0]` is the Python.
3. Run the same command with `--module site`. `python -m site` prints `sys.path = [ ... ]`. Parse the list with `ast.literal_eval`. Pick the entry that holds `hermes_constants.py` as the checkout. Pick the entry that ends with `site-packages` and holds a `fastapi-*.dist-info` as the package directory.
4. Read package versions with `importlib.metadata.distributions(path=[site])`. This reads dist-info files and imports nothing. It works under Python 3.11 with `-I`.

Prototype output under `uv run --no-project --python 3.11 -- python -I`:
```text
python: /home/theo/.hermes/tools/python-3.14.9+20261021-linux-x64/bin/python3
checkout: /home/theo/.hermes/hermes-agent
site: /home/theo/.hermes/installs/33051a290b175956/environments/609e8d0c6beb4a8da0412353e81494f0/venv/lib/python3.14/site-packages
{'fastapi': '0.133.1', 'starlette': '1.9.0', 'pydantic': '2.14.1', 'httpx': '0.28.1'}
```
The call takes about one second. Cache it once per process (a `functools.cache` function, or a session fixture).

### Fallback
- `HERMES_BIN` points at another launcher (for a second machine or a test).
- `hermes --version` prints `Install directory:` and `Python:`. Use it only to produce a clear error message, not to find packages.
- Do not guess a glob under `~/.hermes/installs/`. The install key is a hash of the checkout path and the committed generation is recorded in `installs/<key>/facts.json`. [VERIFIED: `pm/environments.py` lines 20-22 and 285-305]. A glob can pick a stale generation (three exist on devpc).
- Rule for failure: when a `hermes` executable exists but resolution fails, fail loudly (collection error or non-zero exit). Skip only when no `hermes` executable exists at all. This keeps "0 skipped" honest on devpc and keeps CI (no Hermes) green.

### How snippets run
Run the resolved Python directly. Do not run the launcher with a temporary `HERMES_HOME`.
```python
PRELUDE = "import sys, runpy; sys.path[:0] = [{checkout!r}, {site!r}]; ..."
subprocess.run([python, "-I", "-c", code, *args], env={**os.environ, "HERMES_HOME": str(tmp_home)}, ...)
```
This mirrors the old `venv/bin/python -I script` model. Run on devpc, a temporary home stayed at 48 KB and the run took 1 s. [VERIFIED: command run 2026-11-26]

## Current failures (answers question 2)

Nothing was fixed. All commands ran in `/home/theo/local_repo/hermes-session-tasks`.

### `./scripts/check.sh`
Exit code 1. It stops in step 1 (`set -euo pipefail`), so lint, pyright and pytest never ran. Output, verbatim:
```text
skip: gateway venv python not found at /home/theo/.hermes/hermes-agent/venv/bin/python
hermes: ruff pin 0.15.10 but hermes pins 0.15.22
```
| Finding | Cause |
|---------|-------|
| `skip: gateway venv python not found` | `gateway_versions()` looks for `repo / "venv" / "bin" / "python"` (`scripts/check_pins.py:71`). |
| `ruff pin 0.15.10 but hermes pins 0.15.22` | `compare_hermes_pins` reads `ruff==0.15.22` from the installed `pyproject.toml`. The dev group pins `ruff==0.15.10`. |

Because the venv is missing, the pin gate also does not compare starlette and pydantic today. When it finds the real packages it will report: `gateway: starlette pin 1.3.1 but gateway has 1.9.0` and `gateway: pydantic pin 2.13.4 but gateway has 2.14.1`. fastapi (0.133.1), httpx (0.28.1) and pytest (9.1.1) already match.

### `uv run pytest -q -rs -m hermes`
Result: `2 failed, 3 passed, 25 skipped, 1146 deselected in 1.30s`.

| Test | Result | Cause |
|------|--------|-------|
| `tests/test_catalog_entry.py::test_hermes_validator_accepts_the_entry` | FAILED | `FileNotFoundError: ... '/home/theo/.hermes/hermes-agent/venv/bin/python'`. No skip guard in this file. |
| `tests/test_catalog_entry.py::test_hermes_loader_gives_the_install_identifier` | FAILED | Same. |
| `tests/test_events.py` (1) | SKIPPED | `gateway venv python not found at ...` |
| `tests/test_hermes_contract.py` (2) | SKIPPED | same, line 102 |
| `tests/test_hermes_dispatch.py` (5) | SKIPPED | same, line 39 |
| `tests/test_hermes_session_delete.py` (1) | SKIPPED | same, line 27 |
| `tests/test_hermes_thirty_turn.py` (5) | SKIPPED | same, line 30 |
| `tests/test_live_cross.py` (1) | SKIPPED | same, line 50 |
| `tests/test_live_delta.py` (10) | SKIPPED | same, line 49 |
| 3 passed | PASSED | Run in the test process, need only the checkout on `sys.path`: the two `plugin_db` pragma tests in `test_hermes_contract.py` and `test_every_plugin_class_ships_in_desktop`. |

### What fails after the path alone is fixed (prototype)
I built a throw-away wrapper in the scratchpad that made `HERMES_AGENT_REPO/venv/bin/python` run the tool Python with the right `sys.path`. No repo file changed. Result: `8 failed, 22 passed`. The 8 failures have two causes that the path fix does not cover:

| Cause | Tests | Fix |
|-------|-------|-----|
| `import yaml` fails: the Hermes generation has no PyYAML. `make_home.py:153` imports `yaml`. `test_live_delta.py` has `PARSE_YAML = "import json, sys, yaml; ..."`. | 7 tests in `tests/test_live_delta.py` (`make_home` tests) | Use `hermes_yaml.safe_load` and `hermes_yaml.safe_dump(config, handle, sort_keys=False)`. The API exists in the installed checkout (`hermes_yaml.py` lines 28-70). `test_catalog_entry.py` already uses `hermes_yaml.safe_load`. |
| `tests/test_events.py::test_hermes_event_name_matches_the_wire_name`: `events.publish` calls `broadcast_plugin_event`, which imports `tui_gateway.server`. That import chain imports `hermes_bootstrap`. With a temporary `HERMES_HOME` it builds a new dependency environment (about 25 s, 479 MB), then the snippet loses its "no raise" line. | 1 test | Block the gateway import in the snippet: set `sys.modules["tui_gateway.server"] = None` before `events.publish`. Real `broadcast_plugin_event` then takes its documented "no tui_gateway in this process" branch and returns. Prototype: 0.1 s, no `installs` directory, both lines printed. |

## Every file that finds the real Hermes today (answers question 3)

The literal `hermes-agent/venv` is absent from `tests/` and `scripts/`. The fixed path is written as `HERMES_AGENT_REPO / "venv" / "bin" / "python"`. [VERIFIED: grep this session]

| File | How it finds Hermes today | Change |
|------|---------------------------|--------|
| `tests/conftest.py:20-22` | `HERMES_AGENT_REPO = Path(os.environ.get("HERMES_AGENT_REPO", str(Path.home() / ".hermes" / "hermes-agent"))).expanduser()`. Lines 118-122 `pytest_collection_modifyitems` add a skip to every `hermes` item when the directory is missing. | Replace with the shared resolver. Keep the skip only for "no `hermes` executable". |
| `tests/test_hermes_contract.py:23,35,116-123` | `GATEWAY_PYTHON = HERMES_AGENT_REPO / "venv" / "bin" / "python"`. Also `monkeypatch.syspath_prepend(HERMES_AGENT_REPO)` for in-process tests, and `cwd=HERMES_AGENT_REPO`. | Resolver. See contract section for the two trees. |
| `tests/test_hermes_dispatch.py:21,39-42` | same `GATEWAY_PYTHON`, `-I` script, checkout as argv | Resolver |
| `tests/test_hermes_thirty_turn.py:21,30-33` | same | Resolver |
| `tests/test_hermes_session_delete.py:27` | same (skip guard) | Resolver |
| `tests/test_events.py:39,149-156` | same, `-I -c SNIPPET` | Resolver plus the `tui_gateway` block |
| `tests/test_catalog_entry.py:20-21,135,149-153` | `GATEWAY_PYTHON` and `VALIDATOR = HERMES_AGENT_REPO / "scripts" / "validate_plugin_catalog.py"`. No skip guard. Loader snippet runs with `cwd=HERMES_AGENT_REPO`. | Resolver. The validator needs the package directory too. |
| `tests/test_desktop_plugin.py:13,377` | `DESKTOP_SRC = HERMES_AGENT_REPO / "apps" / "desktop" / "src"` | Resolver `.checkout` |
| `tests/test_live_cross.py:16,21,48-53` | `GATEWAY_PYTHON = HERMES_AGENT_REPO / "venv" / "bin" / "python"` | Resolver |
| `tests/test_live_delta.py:49,475` and `PARSE_YAML` | skip guard, `import yaml` | Resolver plus `hermes_yaml` |
| `tests/live/cross/cross_live.py:41,73-76` | `DEFAULT_CHECKOUT = Path.home() / ".hermes" / "hermes-agent"` then `HERMES_AGENT_REPO` | Resolver or required `--checkout` |
| `tests/live/delta/delta_live.py:48-50` | `AGENT_REPO = Path(os.environ.get("HERMES_AGENT_REPO") or Path.home() / ".hermes" / "hermes-agent")`, `GATEWAY_PYTHON = AGENT_REPO.expanduser() / "venv" / "bin" / "python"` | Resolver |
| `tests/live/delta/theo_edit.py:22,29-32` | `DEFAULT_CHECKOUT` as above | Resolver |
| `tests/live/delta/make_home.py:153` | `import yaml` | `hermes_yaml` |
| `scripts/check_pins.py:64-87` | `hermes_repo()` default `~/.hermes/hermes-agent`; `gateway_versions()` runs `repo/venv/bin/python -m pip list` | Resolver plus dist-info read |
| `pyproject.toml` marker | `markers = ["hermes: needs the hermes-agent checkout (HERMES_AGENT_REPO); skipped when absent"]` | Reword |
| `.github/workflows/ci.yml:16` | `HERMES_AGENT_REPO: /nonexistent/hermes-agent` | Replace (see CI pitfall) |
| `tests/test_ci_file.py:66` | asserts the line `HERMES_AGENT_REPO: /nonexistent/hermes-agent` | Change with the workflow |
| `CONTRIBUTING.md:9` | tells contributors to run `HERMES_AGENT_REPO=/nonexistent/hermes-agent ./scripts/check.sh` | Change with the workflow |
| `.claude/CLAUDE.md` lines 14, 44-48, 139-140, 187 | name the old venv, Python 3.11.16, starlette 1.3.1, pydantic 2.13.4 | Update the stale facts |
| `tests/live/own_job/run.sh` | `OWN_JOB_PYTHON` default `.venv-py3.14/bin/python`. This is the repo venv, not Hermes. | Leave |

`tests/live/*` scripts are manual live checks. Only the path logic belongs to this phase. A live run starts a real gateway under a temporary home. That is out of scope here.

## The pin check (answers question 4)

`scripts/check_pins.py` compares three things. [VERIFIED: file read this session]
1. The dev group pins against `uv.lock` (`read_lock`, `compare_lock`).
2. `GATEWAY_PACKAGES = ("fastapi", "starlette", "pydantic", "httpx")` against `pip list --format json` of `repo/venv/bin/python` (`gateway_versions`, `compare_gateway`).
3. `HERMES_PINNED_TOOLS = ("pytest", "ruff")` against `"name==version"` text in the Hermes `pyproject.toml` (`compare_hermes_pins`).

State today against the installed Hermes (v0.23.2):

| Package | Dev pin | Installed Hermes | Match |
|---------|---------|------------------|-------|
| fastapi | 0.133.1 | 0.133.1 | yes |
| httpx | 0.28.1 | 0.28.1 | yes |
| starlette | 1.3.1 | 1.9.0 | NO |
| pydantic | 2.13.4 | 2.14.1 | NO |
| pytest | 9.1.1 | 9.1.1 (pyproject) | yes |
| ruff | 0.15.10 | 0.15.22 (pyproject) | NO |

The pins in the v0.23.4 `pyproject.toml` are identical to the installed ones (`diff` of the six pin lines printed nothing). A later `hermes update` to v0.23.4 will not move the pin gate.

Proof that the bump is safe (scratch environments, repo untouched):
- Python 3.11.15 and Python 3.14.6 (uv managed), both with fastapi 0.133.1, starlette 1.9.0, pydantic 2.14.1, httpx 0.28.1, pytest 9.1.1, pytest-cov 7.1.0: `1146 passed, 30 skipped` on each (30 are the `hermes` tests, skipped because `HERMES_AGENT_REPO=/nonexistent`). The `filterwarnings = ["error", ...]` setting caused no failure.
- `uvx --from ruff==0.15.22 ruff check .` printed `All checks passed!`. `ruff format --check .` printed `113 files already formatted`.
- Not run: `pyright` with the new pins. Add it to the task verification.

Required changes: pins `starlette==1.9.0`, `pydantic==2.14.1`, `ruff==0.15.22` in `pyproject.toml`, then `uv lock`. Rename "gateway" in messages to "hermes runtime". Read versions from dist-info of the resolved package directory.

A design choice that the planner must fix: the pin gate reads Python 3.14 packages, but the dev group also runs on 3.11. Hermes pins `pydantic==2.14.1; python_version >= '3.14'` (line 75). On 3.11 the real gateway would use another pydantic. Since the gateway now runs on 3.14 only, compare against the installed generation and keep one lock for both interpreters. The 3.11 run passed with these pins.

## Session reader contract (answers questions 5 and 6)

### Where it is and what it does
- Test: `tests/test_hermes_contract.py`. The two snippet tests (`test_fake_reader_and_resolver_match_the_real_session_db`, `test_fake_reader_titles_and_messages_match_the_real_session_db`) call `run_snippet`, which runs `tests/hermes_contract_snippet.py` under the gateway Python.
- The snippet seeds sessions with `from hermes_state import SessionDB` (`db.create_session`, `end_session`, `set_session_title`) and plain SQL for messages. It then calls `session_reader.open_session_reader()` and compares real values with `FakeSessionReader` (`tests/fakes.py`).
- `plugin/session_tasks/session_reader.py` picks the path: `import persistence_assembly` succeeds, so `_open_store_reader`; `ImportError`, so `SessionDB(read_only=True)`. [VERIFIED: file lines 22-28, read this session]
- Today the test names no path. Which path runs depends on the tree. It does not report the path.

### Which path the installed Hermes gives
[VERIFIED: commands run 2026-11-26]
| Tree | `persistence_assembly.py` | `hermes_state.SessionDB` | `open_session_reader()` returns |
|------|---------------------------|--------------------------|---------------------------------|
| Installed, v0.23.2 | absent | present, with `get_compression_lineage` (`hermes_state_compression.py:918`), `is_explicit_fork_child` (`hermes_state_messages.py:1930`), `get_session_title` (`hermes_state_titles.py:192`) | `SessionDB` |
| Tag v0.23.3 | present | stand-in | `_StoreReader` |
| Tag v0.23.4 and `origin/main` | present | stand-in, "removed in v0.27.0" | `_StoreReader` |

`git ls-tree --name-only <tag> | grep -c '^persistence_assembly.py'` printed 0 for `v0.23.2`, 1 for `v0.23.3`, `v0.23.4`, the canary tag and `origin/main`. `hermes_state.py` of `origin/main` opens with `Compatibility module for outside plugins that still import hermes_state; removed in v0.27.0.`

So the `SessionDB` path exists only on the installed v0.23.2 and the storage path exists only from v0.23.3. A single install gives one path. The roadmap sentence "passes on the storage interface path, and on the SessionDB path when the installed Hermes still has it" cannot be met on devpc today without a second tree or an update.

### Evidence that both paths pass
Prototype, scratchpad only. I extracted `git archive v0.23.4` into the scratchpad, pointed the old test fixtures at it with the installed Python and packages, and ran `tests/test_hermes_contract.py`: `4 passed in 4.20s`. A direct check printed:
```text
== <v0.23.4 tree>        _StoreReader True ['a']
== /home/theo/.hermes/hermes-agent   SessionDB True ['a']
```
The v1.0 adapter (`_StoreReader`) therefore works on the real storage interface. The seed step `SessionDB().create_session` still works on the v0.23.4 stand-in.

### Recommended design (one recommendation)
Run the contract on two Hermes trees. Report the reader kind. Deselect nothing and skip nothing.

1. `hermes_runtime.tree(tag)` returns a checkout directory. `tag=None` returns the installed checkout. A tag runs `git -C <installed checkout> archive <tag> -- . ':!apps' ':!website' ':!tests' ':!evals' ':!optional-skills' ':!contributors' ':!plugin-catalog'` into a pytest session temp directory with `GIT_NO_LAZY_FETCH=1`. Measured: 0.8 s, 92 MB. The installed checkout is a `blob:none` partial clone, and `GIT_NO_LAZY_FETCH=1 git archive` worked offline for `v0.23.2` and `v0.23.4`.
2. Two pinned tags, kept as named constants in the helper: `SESSION_DB_TAG = "v0.23.2"` (last release with a full `SessionDB`) and `STORAGE_TAG = "v0.23.4"` (newest stable with the storage interface).
3. The snippet prints `reader_kind` (`"session_db"` or `"storage"`), taken from the class name of the object that `open_session_reader()` returns. The test asserts the expected kind for each tree.
4. One extra test runs the same snippet on the installed tree and asserts `reader_kind` is one of the two. It gives the report for "the installed Hermes" and keeps working after a later `hermes update`.
5. The same helper keeps the contract valid when Theo updates devpc to v0.23.4: the installed tree then gives `storage`, and the old tag still gives `session_db`.

If Theo wants the storage path on the installed Hermes itself, that needs `hermes update`. That is a live-machine change that restarts the gateway and drops Desktop connections. See Open Question 1.

### Python versions (question 6)
- Hermes snippets run on the Hermes tool Python 3.14.9 (SQLite 3.53.1, same as the dev interpreters). Nothing about the plugin's 3.11 requirement changes: the plugin tests run on uv Python 3.11.15 and 3.14.6, as `check.sh` does.
- The uv dev environment does not change, except for the three pins and the lock file. `python-preference = "only-managed"`, `.python-version` (3.11), the per-version environments `.venv-py3.11` and `.venv-py3.14` stay. No Hermes package goes into any uv environment.
- Risk: in-process Hermes tests (the two `plugin_db` tests in `test_hermes_contract.py`) import the checkout inside the 3.11 pytest process. They passed on 3.11 against v0.23.2. A future Hermes release could use 3.12+ syntax in `plugins/plugin_storage.py`. Hermes still declares `requires-python = ">=3.11,<3.15"` in `pyproject.toml` (line 15 of origin/main). Accept it. If it breaks, move those tests into a snippet.

## Architecture Patterns

### System Architecture Diagram
```text
 hermes on PATH ---------------+            check.sh (bash)
 (or HERMES_BIN)               |               |
                               v               v
              scripts/hermes_runtime.py <--- scripts/check_pins.py (uv, py3.11, -I)
              resolve(): runs launcher with HERMES_HOME removed
                 |  hermes --print-runtime-command            -> python
                 |  hermes --print-runtime-command --module site
                 |      -> sys.path list -> checkout + site-packages
                 |  importlib.metadata(path=[site]) -> versions
                 v
        Runtime(python, checkout, site, version)  [cached per process]
                 |
     +-----------+---------------------------+
     |                                       |
 tests/conftest.py (session)          pin check (dist-info vs pins)
 - no hermes on PATH: skip marker             |
 - hermes found, resolve fails: error         v
 - tree(tag): git archive -> tmp dir       exit 1 with findings
     |
     v
 run_snippet(script, args, hermes_home=tmp):
   [python, -I, -c, PRELUDE(sys.path=[tree, site]) + script]  env HERMES_HOME=tmp
     |
     v  (no hermes_bootstrap import, no dependency build)
 snippet prints one JSON object -> test compares with fakes
```

### Recommended Project Structure
```text
scripts/
  hermes_runtime.py      # new: resolve(), tree(tag), snippet_command(); stdlib only
  check_pins.py          # uses hermes_runtime
tests/
  conftest.py            # fixtures: hermes_runtime, hermes_tree; skip rule
  hermes_run.py          # new (or fold into hermes_runtime): run_snippet helper
```
`check_pins.py` runs under `python -I`, so `sys.path[0]` is not the script folder. Add `sys.path.insert(0, str(Path(__file__).resolve().parent))` before the import. Add `scripts` to `pythonpath` in `[tool.pytest.ini_options]` and to pyright `extraPaths`. Choose a module name that cannot shadow a Hermes module (the checkout has `hermes_*` modules). `hermes_runtime` is not among the entries listed in `ls` of the installed checkout.

### Pattern 1: Resolve once, run directly
**What:** one frozen dataclass `Runtime(python: Path, checkout: Path, site_packages: Path, version: str)`.
**When to use:** every test and the pin gate.
**Example (prototype that ran, trimmed):**
```python
# Source: prototype run 2026-11-26, based on hermes_cli/_launchers.py print_runtime_command
env = {k: v for k, v in os.environ.items() if k != "HERMES_HOME"}   # never let a temp home reach the launcher
command = json.loads(subprocess.run([hermes, "--print-runtime-command", "--module", "site"],
                                    capture_output=True, text=True, check=True, timeout=60, env=env).stdout)
python = command[0]
text = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60, env=env).stdout
paths = ast.literal_eval(text[text.index("[") : text.index("]") + 1])
checkout = next(Path(p) for p in paths if (Path(p) / "hermes_constants.py").is_file())
site = next(Path(p) for p in paths if p.endswith("site-packages") and any(Path(p).glob("fastapi-*.dist-info")))
versions = {d.metadata["Name"].lower(): d.version for d in metadata.distributions(path=[str(site)])}
```

### Pattern 2: Snippet prelude
**What:** the snippet keeps its own `sys.path.insert(0, CHECKOUT)` today. The harness adds the package directory and the tree before the snippet runs.
**Example:**
```python
code = f"import sys; sys.path[:0] = [{tree!r}, {site!r}]; sys.dont_write_bytecode = True\n" + snippet_source
subprocess.run([python, "-I", "-c", code, *args], env={**os.environ, "HERMES_HOME": str(tmp_home), "PYTHONDONTWRITEBYTECODE": "1"}, ...)
```
With `-I`, the script folder is not on `sys.path`. Keep that: snippets that import `hermes_snippet_setup` must add `tests/` themselves, as they do today.

### Anti-Patterns to Avoid
- **Run snippets through the launcher with a temporary `HERMES_HOME`:** builds a 479 MB dependency environment per home. [VERIFIED: first prototype run, 479 MB in the scratch home]
- **Call the launcher with the test's temporary `HERMES_HOME` set:** same effect. Remove `HERMES_HOME` for the resolver call. `tests/conftest.py` sets it in an autouse fixture, so resolve at session start or in a session fixture created before it, with the variable removed.
- **Glob `~/.hermes/installs/*`:** three generations exist. A glob can pick a stale one.
- **Use `scripts/hermes-python`:** it syncs the dev environment of the checkout.
- **A fixed tag list in several files:** put the two tags in one place.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Find the Hermes Python | A search for `venv`, `.venv` or `tools/python-*` | `hermes --print-runtime-command` | The layout changed once already (venv to store Python plus generation). The launcher follows each layout. |
| Find the package directory | A hash computation of the install key | `--module site` sys.path | The key and the committed generation are internal to `pm`. |
| Read package versions | `pip list` in a subprocess | `importlib.metadata.distributions(path=[site])` | No process, no pip, works on 3.11. |
| Second Hermes tree | A `git clone` or `git worktree` | `git archive <tag>` | Read-only, offline, 0.8 s. |
| YAML for Hermes configs in helper scripts | PyYAML | `hermes_yaml.safe_load` and `safe_dump` | The Hermes generation has no PyYAML. |

**Key insight:** the launcher is the contract between Hermes and its consumers. Parse its output. Never copy its internal rules.

## Common Pitfalls

### Pitfall 1: A temporary `HERMES_HOME` triggers a dependency build
**What goes wrong:** 25 s, 479 MB per temporary home, network use, and lost output.
**Why it happens:** `hermes_bootstrap` activates dependencies per data root. [VERIFIED: `pm/environments.py` `dependency_home_root`, `activate_dependencies`, read this session]. `tui_gateway.server` imports it.
**How to avoid:** run the tool Python with an explicit `sys.path`. Block `tui_gateway.server` in the events snippet. `HERMES_DISABLE_LAZY_INSTALLS=1` is not a fix: with it the bootstrap exits with `hermes: no dependency environment is committed for this install; run 'hermes pm repair'`. [VERIFIED: run 2026-11-26]
**Warning signs:** `Installing Python dependencies` on stderr, an `installs/` directory inside a test home, a test that takes over 10 s.

### Pitfall 2: The resolver call sees the test's `HERMES_HOME`
**What goes wrong:** the launcher builds an environment in the temporary home.
**How to avoid:** remove `HERMES_HOME` from the environment of the resolver call. Cache the result.

### Pitfall 3: "0 skipped" hides a failed resolution
**What goes wrong:** a broken resolver returns "not found" and every test skips with exit 0.
**How to avoid:** skip only when no `hermes` executable exists. Any other failure raises. Success criterion 2 reads the `-rs` output, so add a test or script step that counts skips.

### Pitfall 4: CI has no Hermes
**What goes wrong:** removing `HERMES_AGENT_REPO` from the workflow makes CI run the resolver. `hermes` is absent, so the rule above skips the 30 tests. That is correct, but `tests/test_ci_file.py:66` asserts the old line and `CONTRIBUTING.md:9` tells people to set it.
**How to avoid:** replace the workflow env line with `HERMES_BIN: /nonexistent/hermes` (explicit, like today), or delete it. Change `test_ci_file.py` and `CONTRIBUTING.md` in the same task.

### Pitfall 5: The old pin message text is part of the docs
`.claude/CLAUDE.md` still states Python 3.11.16, starlette 1.3.1 and pydantic 2.13.4. Update it, or the next agent plans from stale facts.

### Pitfall 6: ruff format drift after the pin move
ruff 0.15.22 passed on the current code. Re-run `ruff format --check .` after any change in this phase. A new rule set could differ if the pin moves again.

## Code Examples

### Expected check output after the fix
```text
pins ok
...
check: python 3.11 ok
check: python 3.14 ok
check: all ok
```
(`check.sh` echoes `check: python ${v} ok` and `check: all ok`. [VERIFIED: `scripts/check.sh` lines 23 and 26])

### Events snippet with the gateway import blocked
```python
# Source: prototype run 2026-11-26 (0.1 s, no installs directory)
import sys
sys.modules["tui_gateway.server"] = None   # real broadcast_plugin_event takes its "no tui_gateway" branch
from hermes_cli.plugin_events import plugin_event_name
from session_tasks import events
print(plugin_event_name(events.PLUGIN_ID, events.EVENT))
events.publish("a", "a", 1, "user")
print("no raise")
```

### YAML in `make_home.py` and its test
```python
import hermes_yaml                       # in the Hermes runtime only
loaded = hermes_yaml.safe_load(source_path.read_text(encoding="utf-8"))
hermes_yaml.safe_dump(config, handle, sort_keys=False)
```
[VERIFIED: signatures in `hermes_yaml.py` lines 28 and 55-60, read this session]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `~/.hermes/hermes-agent/venv` with Python 3.11.16 | Managed tool Python 3.14.9 plus a dependency generation under `~/.hermes/installs/<key>/environments/<hash>/venv` | Before 2026-11-26 (installed checkout built 2026-11-06 to 2026-11-18) | No fixed venv path. Launcher gives the runtime. |
| PyYAML in the Hermes venv | `hermes_yaml` (ruamel) | present in v0.23.2 | `import yaml` fails in snippets. |
| `hermes_state.SessionDB` for reads | `persistence_assembly` storage interface | v0.23.3 | The contract needs two trees. `hermes_state` is removed in v0.27.0 (per its own docstring). |
| One shared gateway venv for tests | Per data root dependency build on bootstrap | current | Test snippets must avoid the bootstrap. |

**Deprecated or outdated:** `.claude/CLAUDE.md` answers table (gateway on 3.11.16, PyYAML 6.0.3, starlette 1.3.1, pydantic 2.13.4). The Hermes plugin docs say SQLAlchemy is not installed; recheck is not needed for this phase.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The tags `v0.23.2` and `v0.23.4` stay in the installed checkout's git (local tags, blobs present). | Contract design | The tree helper fails after a checkout prune. Mitigation: it fails loudly, and a test records the tag check. |
| A2 | `hermes --print-runtime-command --module site` keeps its output format (`sys.path = [...]`) in later Hermes releases. | Resolution | The resolver breaks after an update. Mitigation: loud failure, one place to fix. |
| A3 | Theo prefers the two-tree design over updating devpc Hermes to v0.23.4 now. | Open Questions 1 | If he wants the update, the plan adds a gated step (gateway restart). The helper design still holds. |
| A4 | `uv lock` with the three new pins resolves on both 3.11 and 3.14 without other changes. | Pin gate | Verified by scratch `uv pip install` only, not by `uv lock`. The executor must run `uv lock` and `uv sync --locked`. |
| A5 | No `package-legitimacy` seam run is needed because no package is new. | Package Legitimacy | Low. |

## Open Questions (RESOLVED)

1. **Should devpc Hermes be updated to v0.23.4 (storage interface) as part of this phase?**
   - What we know: installed is v0.23.2 with `Update available`. v0.23.4 has `persistence_assembly`. The pins are identical in both. The two-tree design needs no update.
   - What's unclear: whether Theo wants the live Hermes on the newer release now. `hermes update` restarts the gateway and drops Desktop connections.
   - Recommendation: do not update inside Phase 8. Build the two-tree helper. Ask Theo in one line before any update.
   - RESOLVED (2026-11-26, plan-phase): Phase 8 does not update Hermes on devpc. The plans use the two-tree design, which works before and after an update. A Hermes update is outside this phase.

2. **How strict is "0 skipped" on a machine with no Hermes?**
   - What we know: CI has no Hermes; devpc has it.
   - Recommendation: skip only when no `hermes` executable exists. Fail on any other resolution error.
   - RESOLVED (2026-11-26, plan-phase): adopted. Plans 08-01 and 08-06 skip only when no `hermes` executable exists, and fail on any other resolution error.

3. **Is pyright clean with starlette 1.9.0 and pydantic 2.14.1?**
   - Not run during research. The executor runs `pyright --pythonversion 3.11` and `3.14` after the lock change. The `check.sh` run covers it.
   - RESOLVED (2026-11-26, plan-phase): yes. A scratch copy of HEAD with starlette 1.9.0, pydantic 2.14.1 (pydantic-core 2.50.1) and ruff 0.15.22 gave `0 errors, 0 warnings, 0 informations` from pyright on Python 3.11 and on Python 3.14, with the same command that `scripts/check.sh` uses.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| `hermes` launcher | Resolver | yes | v0.23.2, `/home/theo/.local/bin/hermes` | `HERMES_BIN` |
| Hermes tool Python | Snippets | yes | 3.14.9, SQLite 3.53.1 | none needed |
| Hermes package generation | Snippets, pin gate | yes | fastapi 0.133.1, starlette 1.9.0, pydantic 2.14.1, httpx 0.28.1 | none |
| git | Second tree | yes | 2.39.5 | none |
| uv | check.sh | yes | 0.11.26 | none |
| uv Python 3.11 and 3.14 | check.sh | yes | 3.11.15, 3.14.6 | none |
| Node | pane tests | yes | v24.19.0 | none |
| pwsh | install script tests | yes | 7.6.4 | none |
| PyPI network | `uv lock` | yes | reached with `curl` | none |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** none. The storage interface is missing from the installed tree. The fallback is the `git archive` tree (Open Question 1).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1.1, pytest-cov 7.1.0 (dev group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` (`testpaths = ["tests"]`, `pythonpath = ["plugin", "tests"]`, `--import-mode=importlib --strict-markers`, `filterwarnings = ["error", ...]`) |
| Quick run command | `uv run pytest -q -rs -m hermes` (about 40 s expected after the events fix) |
| Full suite command | `./scripts/check.sh` (runs the pin gate, then ruff, pyright and pytest on 3.11 and 3.14; one full suite takes about 220 s) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|--------------|
| ENV-01 | Resolver returns python, checkout and packages with no fixed path; resolver removes `HERMES_HOME`; no `venv` path string in `tests/` and `scripts/` | unit + grep test | `uv run pytest -q tests/test_hermes_runtime.py` | no, Wave 0 |
| ENV-01 | Resolver parses `site` output, picks the right entries, fails loudly when `hermes` exists but output is wrong | unit (fake launcher script in `tmp_path`) | same | no, Wave 0 |
| ENV-01 | Skip only when no `hermes` executable | unit | same | no, Wave 0 |
| ENV-01 | No file under `tests/` or `scripts/` holds `"venv" / "bin"` for Hermes, `hermes-agent/venv`, or `Path.home() / ".hermes" / "hermes-agent"` | static test (read files) | `uv run pytest -q tests/test_no_fixed_hermes_path.py` | no, Wave 0 |
| ENV-02 | `check_pins.py` prints `pins ok` against the installed Hermes | integration | `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py` | exists, to change |
| ENV-02 | `check.sh` prints `check: all ok` | integration | `./scripts/check.sh` | exists |
| ENV-02 | `compare_gateway` and `compare_hermes_pins` report a drift | unit with fake dist-info directories | `uv run pytest -q tests/test_check_pins.py` | no, Wave 0 (no test of `check_pins.py` exists today) |
| ENV-03 | Contract on the `SessionDB` tree (`v0.23.2`): `reader_kind == "session_db"`, all fake-vs-real comparisons pass | integration, marker `hermes` | `uv run pytest -q -rs tests/test_hermes_contract.py` | exists, to change |
| ENV-03 | Contract on the storage tree (`v0.23.4`): `reader_kind == "storage"` | integration, marker `hermes` | same | exists, to change |
| ENV-03 | Contract on the installed tree: `reader_kind` is one of the two | integration, marker `hermes` | same | to add |
| ENV-03 | `tree(tag)` extracts without a write to the installed checkout (`git status` unchanged) | integration | same | to add |
| Roadmap 2 | `-m hermes` run has 0 skipped and 0 failed | integration | `uv run pytest -q -rs -m hermes` then read `passed` with no `skipped` | to verify |

### Sampling Rate
- **Per task commit:** `uv run pytest -q -x tests/test_hermes_runtime.py tests/test_check_pins.py` plus `uv run ruff check . && uv run ruff format --check .`.
- **Per wave merge:** `uv run pytest -q -rs -m hermes` and `uv run --no-project --python 3.11 -- python -I scripts/check_pins.py`.
- **Phase gate:** `./scripts/check.sh` prints `check: all ok`, `uv run pytest -q -rs -m hermes` shows 0 skipped and 0 failed, and `grep` for the fixed path forms finds nothing under `tests/` and `scripts/`.

### Wave 0 Gaps
- [ ] `tests/test_hermes_runtime.py` - resolver unit tests with a fake `hermes` launcher in `tmp_path`.
- [ ] `tests/test_check_pins.py` - unit tests for the pin comparisons against fake dist-info directories.
- [ ] `tests/test_no_fixed_hermes_path.py` - static check for success criterion 3.
- [ ] `scripts/hermes_runtime.py` - the helper. Add `scripts` to pytest `pythonpath` and pyright `extraPaths`.
- [ ] Framework install: none.

## Security Domain

`security_enforcement` is `true` and `security_asvs_level` is 1 in `.planning/config.json`. The phase changes test and dev tooling only. It adds no endpoint, no user input and no secret.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | none |
| V3 Session Management | no | none |
| V4 Access Control | no | none |
| V5 Input Validation | yes (small) | The resolver parses launcher output with `json.loads` and `ast.literal_eval`. Never `eval`. Check that `command[0]` is an absolute file path, as Hermes Desktop does (`local-gateway-python.ts` lines 209-213). |
| V6 Cryptography | no | none |
| V12 Files and resources | yes (small) | `tarfile`/`tar` extraction of a tag archive into a pytest temp directory. Use `git archive` output only from the installed checkout. Reject paths outside the target (`tarfile` `filter="data"` on 3.12+; on 3.11 check member names). |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Tests write into the real Hermes home | Tampering | Keep `tests/home_guard.py` (snapshot of `plugin-data/hermes-session-tasks`). Never pass the real `HERMES_HOME` to a snippet. Remove `HERMES_HOME` only for the read-only resolver call. |
| A resolver call mutates the installed Hermes (update, repair) | Tampering | Call only `--print-runtime-command`. Never call `hermes update`, `hermes pm repair`, `hermes pm install`, `scripts/hermes-python` or `run-in-hermes-env`. |
| `git archive` triggers a lazy network fetch into the installed checkout | Tampering | Set `GIT_NO_LAZY_FETCH=1`. Fail when a blob is missing. |
| Untrusted archive content | Tampering | The archive comes from the local repo of the same user. Extract into a temp directory. Never execute files from it with `-m` or from the current directory (`-I` removes the current directory). |
| Secret exposure | Information disclosure | No secret is needed. Do not run Infisical. Do not print `~/.hermes/.env` or `auth.json`. |

## Sources

### Primary (HIGH confidence)
- Commands run on devpc 2026-11-26: `hermes --version`, `hermes --print-runtime-command` (plain and `--module site`), `hermes pm status`, `hermes pm doctor`, `git ls-tree`, `git archive`, `git describe`, `./scripts/check.sh`, `uv run pytest -q -rs -m hermes`, scratch environments for the pin bump, `uvx --from ruff==0.15.22 ruff check . / format --check .`.
- `/home/theo/.hermes/hermes-agent/hermes_cli/_launchers.py` (`runtime_command`, `print_runtime_command`, `resolve_store_python`).
- `/home/theo/.hermes/hermes-agent/hermes_bootstrap.py` (lines 548-620), `pm/environments.py` (lines 20-110, 285-310, 440-520), `hermes_cli/venv_sync.py` (lines 428-498, the `HERMES_DISABLE_LAZY_INSTALLS` check at line 459).
- `/home/theo/.hermes/hermes-agent/apps/desktop/electron/local-gateway-python.ts` (lines 175-260), `hermes_cli/windows_ssh_runtime.py` (lines 365-380).
- `/home/theo/.hermes/hermes-agent/scripts/_activation.sh`, `scripts/hermes-python`, `scripts/run-in-hermes-env`.
- `/home/theo/.hermes/hermes-agent/hermes_yaml.py`, `hermes_cli/plugin_events.py` (lines 70-100).
- Repo files read in full or in part: `scripts/check.sh`, `scripts/check_pins.py`, `pyproject.toml`, `tests/conftest.py`, `tests/home_guard.py`, `tests/test_hermes_contract.py`, `tests/hermes_contract_snippet.py`, `tests/test_events.py`, `tests/test_catalog_entry.py`, `tests/test_desktop_plugin.py`, `tests/test_ci_file.py`, `tests/live/**`, `plugin/session_tasks/session_reader.py`, `.github/workflows/ci.yml`, `.claude/CLAUDE.md`, `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md`, `.planning/PROJECT.md`.
- PyPI JSON pages for ruff 0.15.22, starlette 1.9.0, pydantic 2.14.1, pydantic-core 2.50.1, fastapi 0.133.1, httpx 0.28.1, pytest 9.1.1.

### Secondary (MEDIUM confidence)
- None.

### Tertiary (LOW confidence)
- None.

## Project Constraints (from CLAUDE.md)

From `./.claude/CLAUDE.md` and the global `~/.claude/CLAUDE.md`:
- uv, ruff, pyright and pytest are the tools. House gate: `ruff check`, `ruff format --check`, `pyright`, `pytest`.
- Plugin code imports only the standard library plus fastapi and pydantic. It must run on 3.11 and 3.14.
- Small modules with one responsibility each. Plan the structure first.
- No secret. If one is ever needed it comes from Infisical (not needed here).
- No em dash or en dash in any file. Use a spaced hyphen.
- Commit identity: Theo Deyle <theo.deyle@donmor.ca>.
- Never read, write, wrap or replace `todo_list`.
- Announce a gateway restart before it happens. `hermes plugins update` runs only on a push to `public`; do not run it in this phase.
- Test-first for new helper code (RED, then GREEN). Tests follow Arrange, Act, Assert with behaviour names. Coverage gate stays at 80 percent (`fail_under = 80`; the gate covers `plugin/session_tasks` only).
- Every reply and file the agent writes follows the ASD-STE100 style. Plans give one recommendation, not an option menu.
- A rule for Theo as developer: never hand him a check that the agent can run. Run `./scripts/check.sh` and the `-m hermes` suite in the executor.
- Staging twin and app-template rules do not apply: this is a dev-tooling phase of a plugin, with no deploy.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - pins read from the installed generation and `pyproject.toml`; the suite passed on 3.11 and 3.14 with the new pins.
- Architecture: MEDIUM - the resolver and the tag trees ran as prototypes in the scratchpad, not as repo code. The prelude and the events block ran.
- Pitfalls: HIGH - each one reproduced with a command on 2026-11-26.

**Research date:** 2026-11-26
**Valid until:** 2026-12-03 (the Hermes launcher and the dependency layout changed within one release cycle; `hermes update` is pending and moves the installed version).
