from pathlib import Path

from mygit.cli import main
from mygit.objects import parse_commit, read_object
from mygit.refs import resolve_head
from mygit.repository import find_repo


def test_add_and_commit_round_trip(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    main(["init"])
    (tmp_path / "hello.txt").write_text("hello\n", encoding="utf-8")

    main(["add", "hello.txt"])
    main(["commit", "-m", "first commit"])

    repo = find_repo(tmp_path)
    head = resolve_head(repo)
    assert head is not None
    object_type, payload = read_object(repo, head)
    assert object_type == "commit"
    commit = parse_commit(payload)
    assert commit.message == "first commit"

    main(["log"])
    out = capsys.readouterr().out
    assert "first commit" in out
