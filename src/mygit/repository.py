from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REPO_DIRNAME = ".mygit"


@dataclass(frozen=True)
class Repository:
    # worktree: the directory containing the user-visible files (the "checkout")
    # gitdir: the internal metadata directory (like Git's .git; here it's .mygit)
    worktree: Path
    gitdir: Path

    @property
    def objects_dir(self) -> Path:
        # Stores content-addressed objects (blobs/trees/commits) by hash.
        return self.gitdir / "objects"

    @property
    def refs_dir(self) -> Path:
        # Stores named references that point to object IDs (branches/tags/etc.).
        return self.gitdir / "refs"

    @property
    def heads_dir(self) -> Path:
        # Branch refs live here, e.g. refs/heads/main.
        return self.refs_dir / "heads"

    @property
    def index_path(self) -> Path:
        # Staging area / index file.
        return self.gitdir / "index"

    @property
    def head_path(self) -> Path:
        # Points to the current branch ref (or a detached object ID).
        return self.gitdir / "HEAD"

    @property
    def config_path(self) -> Path:
        # Repository-level configuration.
        return self.gitdir / "config"

    def relpath(self, path: Path) -> str:
        # Normalize an absolute path to a worktree-relative POSIX path string.
        return path.resolve().relative_to(self.worktree).as_posix()

    def abspath(self, relative_path: str) -> Path:
        # Convert a stored worktree-relative path back into an absolute path.
        return self.worktree / Path(relative_path)


def find_repo(start: Path | None = None) -> Repository:
    # Walk up from `start` (or CWD) until we find a directory containing .mygit.
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        gitdir = candidate / REPO_DIRNAME
        if gitdir.is_dir():
            return Repository(worktree=candidate, gitdir=gitdir)
    raise FileNotFoundError("Not inside a mygit repository")


def init_repo(path: Path | None = None) -> Repository:
    # Initialize a new repository by creating the on-disk .mygit structure.
    worktree = (path or Path.cwd()).resolve()
    gitdir = worktree / REPO_DIRNAME
    if gitdir.exists():
        raise FileExistsError(f"Repository already initialized at {gitdir}")

    (gitdir / "objects").mkdir(parents=True)
    (gitdir / "refs" / "heads").mkdir(parents=True)
    # Default branch is `main`; HEAD points to that branch ref.
    (gitdir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (gitdir / "refs" / "heads" / "main").write_text("", encoding="utf-8")
    # Index is tracked as JSON in this implementation.
    (gitdir / "index").write_text(
        json.dumps({"version": 1, "entries": {}}, indent=2) + "\n",
        encoding="utf-8",
    )
    # Minimal config for repository format.
    (gitdir / "config").write_text(
        json.dumps({"repositoryformatversion": 1}, indent=2) + "\n",
        encoding="utf-8",
    )
    return Repository(worktree=worktree, gitdir=gitdir)


def load_config(repo: Repository) -> dict:
    if not repo.config_path.exists():
        return {"repositoryformatversion": 1}
    data = json.loads(repo.config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid repository config: expected a JSON object")
    data.setdefault("repositoryformatversion", 1)
    return data


def save_config(repo: Repository, config: dict) -> None:
    repo.config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
