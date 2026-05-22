from pathlib import Path

import pytest

from mygit.cli import main
from mygit.repository import find_repo
from mygit.refs import resolve_head
from mygit.checkout import checkout_commit


def test_checkout_restores_old_commit(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    main(["init"])
    file_path = tmp_path / "doc.txt"
    file_path.write_text("v1\n", encoding="utf-8")
    main(["add", "doc.txt"])
    main(["commit", "-m", "first"])

    repo = find_repo(tmp_path)
    first_commit = resolve_head(repo)
    assert first_commit is not None

    file_path.write_text("v2\n", encoding="utf-8")
    main(["add", "doc.txt"])
    main(["commit", "-m", "second"])

    checkout_commit(repo, first_commit)
    assert file_path.read_text(encoding="utf-8") == "v1\n"


def test_checkout_refuses_dirty_repo(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    main(["init"])
    file_path = tmp_path / "doc.txt"
    file_path.write_text("v1\n", encoding="utf-8")
    main(["add", "doc.txt"])
    main(["commit", "-m", "first"])

    repo = find_repo(tmp_path)
    commit_id = resolve_head(repo)
    assert commit_id is not None

    file_path.write_text("dirty\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        checkout_commit(repo, commit_id)
