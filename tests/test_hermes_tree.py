"""Tests for the Hermes release tree extraction. Two tests need the installed Hermes (marker hermes)."""

from __future__ import annotations

import io
import subprocess
import tarfile
from pathlib import Path

import pytest
from hermes_runtime import Runtime
from hermes_tree import SESSION_DB_TAG, STORAGE_TAG, TreeError, extract_tree, git_env, unpack

TEST_TAG = "v1"
GIT_IDENTITY = ("-c", "user.name=test", "-c", "user.email=test@example.invalid")


def run_git(cwd: Path, *argv: str) -> str:
    done = subprocess.run(
        ["git", *argv],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
        env=git_env(),
    )
    return done.stdout


@pytest.fixture
def tagged_repo(tmp_path: Path) -> Path:
    """A tiny git repo with a.txt and apps/x.txt, tagged v1."""
    repo = tmp_path / "repo"
    (repo / "apps").mkdir(parents=True)
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    (repo / "apps" / "x.txt").write_text("x\n", encoding="utf-8")
    run_git(repo, "init", "--quiet")
    run_git(repo, "add", "a.txt", "apps/x.txt")
    run_git(repo, *GIT_IDENTITY, "commit", "--quiet", "-m", "first")
    run_git(repo, "tag", TEST_TAG)
    return repo


def test_git_env_drops_the_variables_that_point_git_at_another_repository(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    names = ["GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY"]
    for name in names:
        monkeypatch.setenv(name, "/project/.git")

    env = git_env()

    assert [name for name in names if name in env] == []


def test_unpack_rejects_a_member_that_leaves_the_target_folder(tmp_path: Path) -> None:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        payload = b"escape"
        member = tarfile.TarInfo("../escape")
        member.size = len(payload)
        archive.addfile(member, io.BytesIO(payload))
    buffer.seek(0)
    dest = tmp_path / "dest"
    dest.mkdir()

    with pytest.raises(tarfile.FilterError):
        unpack(buffer, dest)

    assert not (tmp_path / "escape").exists()


def test_extract_tree_writes_the_files_and_leaves_out_the_excluded_folders(
    tagged_repo: Path, tmp_path: Path
) -> None:
    dest = tmp_path / "tree"
    dest.mkdir()

    result = extract_tree(tagged_repo, TEST_TAG, dest)

    assert result == dest
    assert (dest / "a.txt").read_text(encoding="utf-8") == "a\n"
    assert not (dest / "apps").exists()


def test_extract_tree_names_the_tag_when_the_tag_does_not_exist(
    tagged_repo: Path, tmp_path: Path
) -> None:
    with pytest.raises(TreeError, match="v9.9.9"):
        extract_tree(tagged_repo, "v9.9.9", tmp_path / "tree")


@pytest.mark.hermes
def test_the_two_tags_give_the_two_reader_paths(installed_hermes: Runtime, tmp_path: Path) -> None:
    storage = tmp_path / "storage"
    session_db = tmp_path / "session-db"
    storage.mkdir()
    session_db.mkdir()

    extract_tree(installed_hermes.checkout, STORAGE_TAG, storage)
    extract_tree(installed_hermes.checkout, SESSION_DB_TAG, session_db)

    assert (storage / "persistence_assembly.py").is_file()
    assert (session_db / "hermes_state.py").is_file()
    assert not (session_db / "persistence_assembly.py").exists()


def checkout_state(checkout: Path) -> tuple[str, str, list[str]]:
    """Return git status, HEAD and the sorted pack file names of the checkout."""
    status = run_git(checkout, "status", "--porcelain")
    head = run_git(checkout, "rev-parse", "HEAD").strip()
    git_dir = Path(run_git(checkout, "rev-parse", "--absolute-git-dir").strip())
    packs = sorted(path.name for path in (git_dir / "objects" / "pack").iterdir())
    return status, head, packs


@pytest.mark.hermes
def test_extracting_a_tree_leaves_the_installed_checkout_unchanged(
    installed_hermes: Runtime, tmp_path: Path
) -> None:
    before = checkout_state(installed_hermes.checkout)

    for tag in (SESSION_DB_TAG, STORAGE_TAG):
        dest = tmp_path / tag
        dest.mkdir()
        extract_tree(installed_hermes.checkout, tag, dest)
    after = checkout_state(installed_hermes.checkout)

    assert after == before
