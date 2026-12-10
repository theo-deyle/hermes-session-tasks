"""Extract one Hermes release tree from the installed checkout, with read-only git commands.

The installed Hermes holds one reader path only. A release tag in the checkout git holds the
other path. `git archive` reads the git objects, needs no network and changes nothing in the
checkout. The tree lands in a folder that the caller owns.
"""

from __future__ import annotations

import io
import os
import subprocess
import tarfile
from pathlib import Path
from typing import IO

# The last release whose hermes_state.SessionDB is the full reader.
SESSION_DB_TAG = "v0.23.2"
# The newest stable release with persistence_assembly. The storage interface starts in v0.23.3.
STORAGE_TAG = "v0.23.4"

# Folders that the session reader never imports. They only make the tree bigger.
EXCLUDED_PATHS = (
    "apps",
    "website",
    "tests",
    "evals",
    "optional-skills",
    "contributors",
    "plugin-catalog",
)
# Git sets these in a hook. They would point a test git call at the project repository.
GIT_LOCATION_VARS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
)
ARCHIVE_TIMEOUT_SECONDS = 120
REV_PARSE_TIMEOUT_SECONDS = 30


class TreeError(RuntimeError):
    """A tag tree cannot be extracted."""


def git_env() -> dict[str, str]:
    """Return an environment for git that never fetches, never locks and never prompts.

    GIT_NO_LAZY_FETCH stops a fetch of missing blobs into the installed partial clone.
    The variables in GIT_LOCATION_VARS are dropped, so git finds its repository from the
    -C folder or the working folder only.
    """
    env = {key: value for key, value in os.environ.items() if key not in GIT_LOCATION_VARS}
    env["GIT_NO_LAZY_FETCH"] = "1"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def unpack(stream: IO[bytes], dest: Path) -> None:
    """Extract a tar stream into dest. The data filter rejects a member outside dest."""
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        archive.extractall(dest, filter="data")


def _tag_exists(checkout: Path, tag: str) -> bool:
    done = subprocess.run(
        [
            "git",
            "-C",
            str(checkout),
            "rev-parse",
            "--verify",
            "--quiet",
            f"refs/tags/{tag}^{{commit}}",
        ],
        capture_output=True,
        text=True,
        timeout=REV_PARSE_TIMEOUT_SECONDS,
        env=git_env(),
        check=False,
    )
    return done.returncode == 0


def extract_tree(checkout: Path, tag: str, dest: Path) -> Path:
    """Extract the tree of one release tag from the checkout git into dest. Return dest."""
    if not _tag_exists(checkout, tag):
        raise TreeError(f"hermes tree: tag {tag} not found in {checkout}")
    pathspecs = [f":!{name}" for name in EXCLUDED_PATHS]
    try:
        done = subprocess.run(
            ["git", "-C", str(checkout), "archive", "--format=tar", tag, "--", ".", *pathspecs],
            capture_output=True,
            timeout=ARCHIVE_TIMEOUT_SECONDS,
            env=git_env(),
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise TreeError(
            f"hermes tree: tag {tag}: archive timed out after {ARCHIVE_TIMEOUT_SECONDS} s"
        ) from error
    if done.returncode != 0:
        lines = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
        last = lines[-1] if lines else "no error text"
        raise TreeError(f"hermes tree: tag {tag}: archive exited {done.returncode}: {last}")
    unpack(io.BytesIO(done.stdout), dest)
    return dest
