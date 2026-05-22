from __future__ import annotations

from pathlib import Path

from .index import Index, IndexEntry, load_index, save_index
from .objects import parse_commit, read_object
from .refs import detach_head, resolve_head
from .repository import Repository
from .status import flatten_tree, get_status


def checkout_commit(repo: Repository, commit_id: str) -> None:
    status = get_status(repo)
    if status.staged or status.unstaged:
        raise RuntimeError("Cannot checkout with staged or unstaged changes")

    object_type, payload = read_object(repo, commit_id)
    if object_type != "commit":
        raise ValueError(f"Object {commit_id} is not a commit")

    target_snapshot = flatten_tree(repo, parse_commit(payload).tree)
    current_head = resolve_head(repo)
    current_snapshot = {}
    if current_head:
        current_snapshot = flatten_tree(repo, parse_commit(read_object(repo, current_head)[1]).tree)

    for path in sorted(set(current_snapshot) - set(target_snapshot)):
        file_path = repo.abspath(path)
        if file_path.exists():
            file_path.unlink()
            _prune_empty_parents(file_path.parent, repo.worktree)

    for path, object_id in sorted(target_snapshot.items()):
        file_path = repo.abspath(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(read_object(repo, object_id)[1])

    index = Index(
        entries={
            path: IndexEntry(
                path=path,
                object_id=object_id,
                size=repo.abspath(path).stat().st_size,
                mtime_ns=repo.abspath(path).stat().st_mtime_ns,
            )
            for path, object_id in target_snapshot.items()
        }
    )
    save_index(repo, index)
    detach_head(repo, commit_id)


def _prune_empty_parents(path: Path, stop: Path) -> None:
    current = path
    while current != stop and current.exists() and not any(current.iterdir()):
        current.rmdir()
        current = current.parent
