from pathlib import Path

from mygit.cli import main
from mygit.refs import resolve_head
from mygit.repository import find_repo


def test_push_to_local_remote_path(tmp_path: Path, monkeypatch) -> None:
    local = tmp_path / "local"
    remote = tmp_path / "remote"
    local.mkdir()
    remote.mkdir()

    monkeypatch.chdir(local)
    main(["init"])
    (local / "hello.txt").write_text("hello\n", encoding="utf-8")
    main(["add", "hello.txt"])
    main(["commit", "-m", "c1"])

    local_repo = find_repo(local)
    head = resolve_head(local_repo)
    assert head is not None

    main(["remote", "add", "origin", str(remote)])
    main(["push", "origin", "main"])

    remote_repo = find_repo(remote)
    assert resolve_head(remote_repo) == head
