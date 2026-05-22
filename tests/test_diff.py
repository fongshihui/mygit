from pathlib import Path

from mygit.cli import main


def test_diff_and_cached_diff_show_content_changes(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    main(["init"])
    (tmp_path / "story.txt").write_text("a\n", encoding="utf-8")
    main(["add", "story.txt"])
    main(["commit", "-m", "base"])

    (tmp_path / "story.txt").write_text("b\n", encoding="utf-8")
    main(["diff"])
    diff_output = capsys.readouterr().out
    assert "-a" in diff_output
    assert "+b" in diff_output

    main(["add", "story.txt"])
    main(["diff", "--cached"])
    cached_output = capsys.readouterr().out
    assert "-a" in cached_output
    assert "+b" in cached_output
