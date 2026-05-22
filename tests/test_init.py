from pathlib import Path

from mygit.repository import find_repo, init_repo


def test_init_repo_creates_layout(tmp_path: Path) -> None:
    repo = init_repo(tmp_path)
    nested = tmp_path / "nested"
    nested.mkdir()

    assert repo.gitdir.exists()
    assert repo.objects_dir.exists()
    assert repo.heads_dir.exists()
    assert repo.head_path.read_text(encoding="utf-8").strip() == "ref: refs/heads/main"
    assert find_repo(nested).worktree == tmp_path
