"""No scanned file names a fixed Hermes path. The tests find Hermes through its launcher (ENV-01)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCANNED = (
    ROOT / "tests",
    ROOT / "scripts",
    ROOT / ".github" / "workflows" / "ci.yml",
    ROOT / "CONTRIBUTING.md",
)
TEXT_SUFFIXES = (".py", ".sh", ".ps1", ".mjs", ".js", ".md", ".yml", ".yaml", ".txt", ".toml")
THIS_FILE = Path(__file__).resolve()
FORBIDDEN = (
    re.compile(r"hermes-agent/venv"),
    re.compile(r"""["']venv["']\s*/\s*["']bin["']"""),
    re.compile(r"HERMES_AGENT_REPO"),
    re.compile(r"""["']\.hermes["']\s*/\s*["']hermes-agent["']"""),
)
KNOWN_BAD_SAMPLES = (
    "python = home / 'hermes-agent/venv/bin/python'",
    'python = root / "venv" / "bin" / "python"',
    'repo = os.environ.get("HERMES_AGENT_REPO")',
    "repo = Path.home() / '.hermes' / 'hermes-agent'",
)
GOOD_SAMPLE = "runtime = installed()"


def scanned_files() -> list[Path]:
    found: list[Path] = []
    for entry in SCANNED:
        candidates = sorted(entry.rglob("*")) if entry.is_dir() else [entry]
        for path in candidates:
            if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
                continue
            if path.resolve() == THIS_FILE:
                continue
            found.append(path)
    return found


def findings() -> list[str]:
    found: list[str] = []
    for path in scanned_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            for pattern in FORBIDDEN:
                if pattern.search(line):
                    found.append(f"{path.relative_to(ROOT)}:{number}: {pattern.pattern}")
    return found


def test_the_patterns_catch_each_old_form() -> None:
    for pattern, sample in zip(FORBIDDEN, KNOWN_BAD_SAMPLES, strict=True):
        assert pattern.search(sample) is not None, sample

    assert all(pattern.search(GOOD_SAMPLE) is None for pattern in FORBIDDEN)


def test_no_file_names_a_fixed_hermes_path() -> None:
    assert findings() == []
