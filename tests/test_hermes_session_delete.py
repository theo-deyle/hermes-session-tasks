"""Real Hermes SessionDB delete and archive paths reach the plugin and act on its boards.

The installed Hermes Python runs `hermes_session_delete_snippet.py` against a temporary
HERMES_HOME. The test needs the installed Hermes (marker hermes).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from hermes_runtime import Runtime, python_command, snippet_env

pytestmark = pytest.mark.hermes

SNIPPET = Path(__file__).resolve().parent / "hermes_session_delete_snippet.py"
PLUGIN_DIR = Path(__file__).resolve().parents[1] / "plugin"


def run_snippet(hermes_home: Path, runtime: Runtime) -> dict[str, Any]:
    done = subprocess.run(
        python_command(runtime, str(SNIPPET), str(PLUGIN_DIR), str(runtime.checkout)),
        capture_output=True,
        text=True,
        timeout=180,
        env=snippet_env(hermes_home),
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_hermes_delete_paths_reach_the_plugin(hermes_home: Path, installed_hermes: Runtime) -> None:
    out = run_snippet(hermes_home, installed_hermes)

    assert sorted(out["boards_left"]) == ["arch", "arch-root", "keep"]
    assert [event["reason"] for event in out["events"]] == ["delete", "delete", "delete", "archive"]
    chain = out["events"][2]
    assert chain["deleted_ids"] == ["chain", "chain-root"]
