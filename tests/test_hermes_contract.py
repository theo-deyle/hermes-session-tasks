"""Contract tests on the installed Hermes and on two Hermes release trees (marker hermes)."""

from __future__ import annotations

import dataclasses
import json
import shutil
import sqlite3
import subprocess
import sys
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
from fakes import SEVEN_ROW_FIXTURE, TITLE_FIXTURE, FakeSessionReader
from hermes_runtime import Runtime, python_command, snippet_env
from hermes_tree import SESSION_DB_TAG, STORAGE_TAG, extract_tree
from session_tasks import paths

pytestmark = pytest.mark.hermes

SNIPPET = Path(__file__).resolve().parent / "hermes_contract_snippet.py"
PLUGIN_DIR = Path(__file__).resolve().parents[1] / "plugin"
MISSING = "missing"
PRAGMAS = ("journal_mode", "foreign_keys", "busy_timeout")


INSTALLED = "installed"


@dataclasses.dataclass(frozen=True)
class ContractTree:
    """A Hermes tree that the snippet runs on, and the reader kinds it may report."""

    label: str
    path: Path
    kinds: frozenset[str]


@pytest.fixture
def hermes_checkout(monkeypatch: pytest.MonkeyPatch, installed_hermes: Runtime) -> Iterator[Path]:
    """Put the checkout on sys.path for one test. Remove every module the test imported."""
    known = set(sys.modules)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.syspath_prepend(str(installed_hermes.checkout))
    try:
        yield installed_hermes.checkout
    finally:
        for name in set(sys.modules) - known:
            del sys.modules[name]


@pytest.fixture(
    scope="module", params=[INSTALLED, SESSION_DB_TAG, STORAGE_TAG], ids=lambda label: label
)
def contract_tree(
    request: pytest.FixtureRequest,
    installed_hermes: Runtime,
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[ContractTree]:
    """The installed checkout, or one release tree extracted into a tmp folder."""
    label: str = request.param
    if label == INSTALLED:
        yield ContractTree(label, installed_hermes.checkout, frozenset({"session_db", "storage"}))
        return
    folder = tmp_path_factory.mktemp(f"hermes-{label}")
    try:
        extract_tree(installed_hermes.checkout, label, folder)
        kind = "session_db" if label == SESSION_DB_TAG else "storage"
        yield ContractTree(label, folder, frozenset({kind}))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def pragma_values(conn: sqlite3.Connection, names: tuple[str, ...] = PRAGMAS) -> dict[str, Any]:
    return {name: conn.execute(f"PRAGMA {name}").fetchone()[0] for name in names}


def project(row: dict[str, Any] | None) -> dict[str, Any] | None:
    """Reduce a `sessions` row to the keys the fake carries. Apply it to both sides."""
    if row is None:
        return None
    projected: dict[str, Any] = {
        key: row.get(key) for key in ("id", "source", "parent_session_id", "end_reason")
    }
    for key in ("_branched_from", "_reset_from"):
        if key in row:
            projected[key] = row[key]
    projected["model_config"] = decode_config(row.get("model_config"))
    return projected


def decode_config(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, str) or not raw:
        return {}
    try:
        decoded = json.loads(raw)
    except ValueError:
        return {}
    return decoded if isinstance(decoded, dict) else {}


def test_plugin_db_lands_under_hermes_home_with_the_expected_pragmas(
    hermes_checkout: Path, hermes_home: Path
) -> None:
    conn = paths.connect()
    try:
        values = pragma_values(conn)
        location = conn.execute("PRAGMA database_list").fetchone()[2]
    finally:
        conn.close()

    expected = hermes_home / "plugin-data" / "hermes-session-tasks" / "data.db"
    assert Path(location).resolve() == expected.resolve()
    # `plugin_db()` passes the journal mode to `apply_wal_with_fallback()`, which leaves a new
    # database in DELETE on a WAL-reset-vulnerable SQLite build and on a cross-VM filesystem, and
    # never live-downgrades a database that is already WAL. The twin reaches the same mode through
    # `paths.is_wal_reset_vulnerable()`; the parity assertion below holds both sides to it.
    assert values["foreign_keys"] == 1
    assert values["busy_timeout"] == 5000
    assert not (hermes_home / "state.db").exists()


def test_connect_path_twin_reports_the_same_pragmas_as_plugin_db(
    hermes_checkout: Path, tmp_path: Path
) -> None:
    with closing(paths.connect()) as real, closing(paths.connect_path(tmp_path / "t.db")) as twin:
        assert pragma_values(twin) == pragma_values(real)


def run_snippet(tmp_path: Path, hermes_home: Path, runtime: Runtime, tree: Path) -> dict[str, Any]:
    """Run the snippet under the installed Hermes Python on the combined fixture and one tree."""
    fixture_json = tmp_path / "fixture.json"
    specs = {**SEVEN_ROW_FIXTURE, **TITLE_FIXTURE}
    fixture = {sid: dataclasses.asdict(spec) for sid, spec in specs.items()}
    fixture_json.write_text(json.dumps(fixture), encoding="utf-8")
    env = {**snippet_env(hermes_home), "PYTEST_CURRENT_TEST": "contract"}

    done = subprocess.run(
        python_command(
            runtime, str(SNIPPET), str(PLUGIN_DIR), str(tree), str(fixture_json), tree=tree
        ),
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_fake_reader_and_resolver_match_the_real_session_db(
    tmp_path: Path, hermes_home: Path, contract_tree: ContractTree, installed_hermes: Runtime
) -> None:
    real = run_snippet(tmp_path, hermes_home, installed_hermes, contract_tree.path)
    fake = FakeSessionReader(SEVEN_ROW_FIXTURE)
    for session_id in [*SEVEN_ROW_FIXTURE, MISSING]:
        assert real["fork"][session_id] == fake.is_explicit_fork_child(session_id), session_id
        assert real["lineage"][session_id] == fake.get_compression_lineage(session_id), session_id
        assert project(real["sessions"][session_id]) == project(fake.get_session(session_id)), (
            session_id
        )
    resolutions = real["resolutions"]
    assert resolutions["root"][:2] == ["root", "plain"]
    assert resolutions["comp1"][:2] == ["root", "compression"]
    assert resolutions["comp2"][:2] == ["root", "compression"]
    assert resolutions["br"] == ["br", "branch", "root"]
    assert resolutions["dg"][:2] == ["root", "delegate"]
    assert resolutions["rs"][:2] == ["rs", "plain"]
    assert resolutions["plain"][:2] == ["plain", "plain"]
    assert resolutions[MISSING][:2] == [MISSING, "plain"]
    assert real["state_db_unchanged"] is True
    assert real["branch_texts"] == ["Call John"]
    expected = hermes_home / "plugin-data" / "hermes-session-tasks" / "data.db"
    assert Path(real["plugin_db_path"]).resolve() == expected.resolve()


def test_fake_reader_titles_and_messages_match_the_real_session_db(
    tmp_path: Path, hermes_home: Path, contract_tree: ContractTree, installed_hermes: Runtime
) -> None:
    real = run_snippet(tmp_path, hermes_home, installed_hermes, contract_tree.path)

    fake = FakeSessionReader({**SEVEN_ROW_FIXTURE, **TITLE_FIXTURE})
    for session_id in [*TITLE_FIXTURE, MISSING]:
        assert real["real_titles"][session_id] == fake.get_session_title(session_id), session_id
        fake_pairs = [
            [row["role"], row["content"]] for row in fake.get_messages(session_id, limit=5)
        ]
        assert real["real_messages"][session_id] == fake_pairs, session_id
    expected = {
        "titled": "Lease renewal",
        "worded": "Plan the trip to Ottawa",
        "blank": "Untitled session",
        "missing": "Untitled session",
    }
    assert {sid: real["titles"][sid] for sid in expected} == expected
    assert real["state_db_unchanged"] is True


def test_reader_kind_matches_the_tree(
    tmp_path: Path, hermes_home: Path, contract_tree: ContractTree, installed_hermes: Runtime
) -> None:
    real = run_snippet(tmp_path, hermes_home, installed_hermes, contract_tree.path)

    assert real["reader_kind"] in contract_tree.kinds
    state_file = Path(real["hermes_state_file"])
    assert state_file.is_relative_to(contract_tree.path.resolve())
