from pathlib import Path

from mygit.cli import main


def test_status_reports_untracked_staged_and_unstaged(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    main(["init"])
    (tmp_path / "note.txt").write_text("one\n", encoding="utf-8")

    main(["status"])
    assert "note.txt" in capsys.readouterr().out

    main(["add", "note.txt"])
    main(["status"])
    staged_output = capsys.readouterr().out
    assert "staged: note.txt" in staged_output

    (tmp_path / "note.txt").write_text("two\n", encoding="utf-8")
    main(["status"])
    unstaged_output = capsys.readouterr().out
    assert "modified: note.txt" in unstaged_output
