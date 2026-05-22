from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path

from .repository import Repository


def load_ignore_patterns(repo: Repository) -> list[str]:
    ignore_path = repo.worktree / ".mygitignore"
    if not ignore_path.exists():
        return []
    patterns: list[str] = []
    for line in ignore_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            patterns.append(stripped)
    return patterns


def is_ignored(repo: Repository, relative_path: Path) -> bool:
    path_text = relative_path.as_posix()
    for pattern in load_ignore_patterns(repo):
        if fnmatch(path_text, pattern) or fnmatch(relative_path.name, pattern):
            return True
    return False
