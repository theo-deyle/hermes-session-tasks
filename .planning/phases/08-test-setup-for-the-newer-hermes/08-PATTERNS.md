# Phase 8: Test setup for the newer Hermes - Pattern Map

**Mapped:** 2026-11-26
**Files analyzed:** 20 new or modified
**Analogs found:** 20 / 20 (the new helper has a partial analog only)

All analog paths are git-tracked files of this repo. No mirror paths.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `scripts/hermes_runtime.py` (new) | utility | request-response (subprocess) | `scripts/check_pins.py` (`gateway_versions`) | role-match |
| `scripts/check_pins.py` (modify) | utility | batch | itself | exact |
| `tests/conftest.py` (modify) | test config | event-driven (collection hook) | itself, lines 24-26 and 117-123 | exact |
| `tests/test_hermes_contract.py` (modify) | test | request-response (subprocess) | itself, lines 99-131 | exact |
| `tests/test_events.py` (modify) | test | request-response (subprocess) | itself, lines 39-53 and 147-167 | exact |
| `tests/test_catalog_entry.py`, `test_hermes_dispatch.py`, `test_hermes_thirty_turn.py`, `test_hermes_session_delete.py`, `test_live_cross.py`, `test_live_delta.py`, `test_desktop_plugin.py` (modify) | test | request-response | `tests/test_hermes_contract.py` | exact |
| `tests/live/**` scripts, `make_home.py` (modify) | utility | file-I/O | `tests/live/delta/make_home.py` lines 145-160 | exact |
| `tests/test_hermes_runtime.py` (new) | test | request-response | `tests/test_ci_file.py` (static file tests) | partial |
| `tests/test_check_pins.py` (new) | test | transform | `tests/test_ci_file.py` | partial |
| `tests/test_no_fixed_hermes_path.py` (new) | test | file-I/O | `tests/test_ci_file.py` | role-match |
| `.github/workflows/ci.yml`, `tests/test_ci_file.py`, `CONTRIBUTING.md`, `pyproject.toml`, `.claude/CLAUDE.md` (modify) | config/docs | n/a | themselves | exact |

## Pattern Assignments

### `scripts/hermes_runtime.py` (utility, subprocess)

**Analog:** `scripts/check_pins.py`. Copy: stdlib-only header, `from __future__ import annotations`, a timeout constant, a `subprocess.run(..., capture_output=True, text=True, timeout=..., check=False)` call, and the (value, reason) return on failure.

**Subprocess and timeout pattern** (lines 21, 74-87):
```python
PIP_TIMEOUT_SECONDS = 60
try:
    result = subprocess.run(
        [str(python), "-m", "pip", "list", "--format", "json"],
        capture_output=True, text=True, timeout=PIP_TIMEOUT_SECONDS, check=False,
    )
except subprocess.TimeoutExpired:
    return None, "gateway pip list timed out"
if result.returncode != 0:
    return None, f"gateway pip list exited {result.returncode}"
```
Change: the helper raises on failure when `hermes` exists. It returns "absent" only when `shutil.which("hermes")` and `HERMES_BIN` find nothing.

**Normalizer to reuse** (line 24-25): `re.sub(r"[-_.]+", "-", name).lower()`.

**Core body:** use RESEARCH.md "Pattern 1" (launcher with `HERMES_HOME` removed, `--print-runtime-command`, `--module site`, `ast.literal_eval`, `importlib.metadata.distributions(path=[site])`). Add: `command[0]` must be an absolute file. Add `functools.cache` on `resolve()`. Add `tree(tag)` with `git archive` and `GIT_NO_LAZY_FETCH=1`. Check member names on extract. Keep the two tags as constants `SESSION_DB_TAG`, `STORAGE_TAG` in this one file. Add a `snippet_command(runtime, tree, code)` that builds `[python, "-I", "-c", PRELUDE + code]`.

### `scripts/check_pins.py` (modify)

**Import path rule:** the script runs under `python -I`, so `sys.path[0]` is not `scripts/`. Add before the helper import:
```python
sys.path.insert(0, str(Path(__file__).resolve().parent))
```
**Replace** `hermes_repo()` (lines 64-66) and `gateway_versions()` (lines 69-87) with helper calls. Keep `compare_gateway`, `compare_hermes_pins`, `compare_lock`, `read_lock` as they are (they are pure functions, so they unit test well). Rename the `gateway:` finding prefix to `hermes runtime:`.

**main() skip branch** (lines 120-129): keep the shape. Skip only when no `hermes` exists. Fail otherwise.

### `tests/conftest.py` (modify)

**Remove** lines 24-26 (`HERMES_AGENT_REPO` constant). Many test files do `from conftest import HERMES_AGENT_REPO`. Replace those imports with a session fixture.

**Skip hook to keep, change condition** (lines 117-123):
```python
def pytest_collection_modifyitems(config, items):
    if HERMES_AGENT_REPO.is_dir():
        return
    skip = pytest.mark.skip(reason=...)
    for item in items:
        if "hermes" in item.keywords:
            item.add_marker(skip)
```
New condition: skip only when the helper reports no `hermes` executable. Any other failure raises.

**Autouse home fixture** (lines 43-49) sets `HERMES_HOME`. Resolve the runtime before it runs, with `HERMES_HOME` removed. Use a `scope="session"` fixture, or resolve in `pytest_configure`. The helper removes the variable itself for the launcher call.

**Add fixtures:** `hermes_runtime` (session) and `hermes_tree` (session, parametrised by tag, temp dir from `tmp_path_factory`).

### `tests/test_hermes_contract.py` (modify)

**Analog:** itself. Replace `GATEWAY_PYTHON` (line 23) and the `run_snippet` subprocess (lines 99-131).

**Pattern to keep** (lines 107-131): env with `HERMES_HOME`, `PYTEST_CURRENT_TEST`, `PYTHONDONTWRITEBYTECODE`; `timeout=90`; `assert done.returncode == 0, done.stderr`; `json.loads(done.stdout)`.

**Change:** command becomes `[runtime.python, "-I", str(SNIPPET), plugin, tree, fixture]` with `tree` and the package directory on `sys.path` through the prelude. Parametrise over `SESSION_DB_TAG`, `STORAGE_TAG` and the installed tree. The snippet prints `reader_kind`. Assert `"session_db"` for v0.23.2 and `"storage"` for v0.23.4.

**In-process fixture to keep** (lines 30-40): `hermes_checkout` with `monkeypatch.syspath_prepend` and module cleanup. Feed it `runtime.checkout`.

**Snippet** `tests/hermes_contract_snippet.py` lines 14-30: reads `sys.argv[1:4]`, inserts paths, imports `SessionDB`. Keep. Add one `reader_kind` key to the printed JSON, taken from the class name of `session_reader.open_session_reader()`.

### `tests/test_events.py` (modify)

**Snippet pattern** (lines 40-53) and subprocess test (lines 147-167). Change only the command and add the gateway block as the first lines of the snippet:
```python
sys.modules["tui_gateway.server"] = None   # real broadcast_plugin_event takes its "no tui_gateway" branch
```
Keep the final assertions (`[WIRE_NAME, "no raise"]`, `plugin-data` absent).

### `tests/live/delta/make_home.py` and its test snippet (modify)

**Current** (lines 145-160): `import yaml`, `yaml.safe_load(...)`, `yaml.safe_dump(config, sort_keys=False)`.
**New:** `import hermes_yaml`; `hermes_yaml.safe_load(text)`; `hermes_yaml.safe_dump(config, handle, sort_keys=False)`. Note `safe_dump` takes a handle in this API (RESEARCH.md lines 450-456). Apply the same change to `PARSE_YAML` in `tests/test_live_delta.py`. `tests/test_catalog_entry.py` already uses `hermes_yaml.safe_load`; copy its import style.

### Other `GATEWAY_PYTHON` users (modify)

`test_hermes_dispatch.py:21,39-42`, `test_hermes_thirty_turn.py:21,30-33`, `test_hermes_session_delete.py:27`, `test_catalog_entry.py:20-21,135,149-153`, `test_live_cross.py:16,21,48-53`, `test_live_delta.py:49,475`, `test_desktop_plugin.py:13,377`. Each follows the `run_snippet` shape above. Swap `GATEWAY_PYTHON` and `HERMES_AGENT_REPO` for the `hermes_runtime` fixture. `test_catalog_entry.py` has no skip guard today; the marker skip in conftest covers it once it is marked. `tests/live/*` scripts: use the helper or a required `--checkout`.

### New tests (Wave 0)

**Analog:** `tests/test_ci_file.py` for static file checks (reads a file, asserts on text). For `test_hermes_runtime.py`, write a fake `hermes` shell script in `tmp_path` that prints a JSON list and a `sys.path = [...]` line, set `HERMES_BIN`, and assert on the resolved fields. Cases: wrong output raises, absent `hermes` returns "absent", `HERMES_HOME` is not passed to the launcher. For `test_check_pins.py`, import the pure `compare_*` functions and feed fake dist-info directories. For `test_no_fixed_hermes_path.py`, read every file under `tests/` and `scripts/` and assert none contains the forms listed in RESEARCH.md line 526. Exclude the test file itself. Follow house test style: Arrange-Act-Assert, behaviour names.

### CI and docs (modify)

`tests/test_ci_file.py:66` asserts `"HERMES_AGENT_REPO: /nonexistent/hermes-agent" in stripped`. Change it and `.github/workflows/ci.yml:16` together to `HERMES_BIN: /nonexistent/hermes`. Update `CONTRIBUTING.md:9`, the `hermes` marker text in `pyproject.toml`, and the stale facts in `.claude/CLAUDE.md`. Pins: `starlette==1.9.0`, `pydantic==2.14.1`, `ruff==0.15.22`, then `uv lock`.

## Shared Patterns

### No temporary home reaches the launcher
**Source:** RESEARCH.md Pitfalls 1 and 2. **Apply to:** `hermes_runtime.py`, every snippet runner. Run the tool Python with `-I` and an explicit `sys.path`. Never run snippets through the `hermes` launcher.

### Home guard
**Source:** `tests/home_guard.py` (loaded through `pytest_plugins` at conftest line 22). Keep. Never pass the real `HERMES_HOME` to a snippet.

### Skip rule
**Apply to:** conftest and the helper. Skip only when no `hermes` executable exists. Any other resolution failure raises.

### House style
No em dash or en dash. `from __future__ import annotations`. Type annotations on all signatures. Pyright ignore comments on Hermes-only imports, as in `tests/hermes_contract_snippet.py` lines 23-24.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `tree(tag)` in `hermes_runtime.py` | utility | file-I/O (git archive extract) | No code in the repo extracts an archive. Use RESEARCH.md Security Domain rules. |

## Metadata

**Analog search scope:** `scripts/`, `tests/`, `tests/live/`, `.github/`
**Files scanned:** 84 tracked test files listed, 5 read in full or in part
**Pattern extraction date:** 2026-11-26
