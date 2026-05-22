from __future__ import annotations

from dataclasses import dataclass

from .ignore import is_ignored
from .index import Index, load_index
from .objects import Blob, blob_payload, object_id_for, parse_commit, parse_tree, read_object
from .refs import resolve_head
from .repository import REPO_DIRNAME, Repository


@dataclass(frozen=True)
class StatusResult:
    branch: str
    head: str | None
    staged: list[str]
    unstaged: list[str]
    untracked: list[str]


def _head_snapshot(repo: Repository) -> dict[str, str]:
    head = resolve_head(repo)
    if not head:
        return {}
    return flatten_tree(repo, parse_commit(read_object(repo, head)[1]).tree)


def flatten_tree(repo: Repository, tree_id: str, prefix: str = "") -> dict[str, str]:
    result: dict[str, str] = {}
    tree = parse_tree(read_object(repo, tree_id)[1])
    for entry in tree.entries:
        path = f"{prefix}{entry.name}"
        if entry.object_type == "blob":
            result[path] = entry.object_id
        else:
            result.update(flatten_tree(repo, entry.object_id, path + "/"))
    return result


def working_tree_snapshot(repo: Repository, index: Index) -> tuple[dict[str, str], list[str]]:
    tracked: dict[str, str] = {}
    untracked: list[str] = []
    for path in sorted(repo.worktree.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(repo.worktree)
        if relative.parts and relative.parts[0] == REPO_DIRNAME:
            continue
        if is_ignored(repo, relative):
            continue
        rel_text = relative.as_posix()
        if rel_text in index.entries:
            object_id = object_id_for("blob", blob_payload(Blob(path.read_bytes())))
            tracked[rel_text] = object_id
        else:
            untracked.append(rel_text)
    return tracked, untracked


def get_status(repo: Repository) -> StatusResult:
    index = load_index(repo)
    head = resolve_head(repo)
    head_snapshot = _head_snapshot(repo)
    staged = sorted(
        path
        for path, entry in index.entries.items()
        if head_snapshot.get(path) != entry.object_id
    )
    tracked_snapshot, untracked = working_tree_snapshot(repo, index)
    unstaged: list[str] = []
    for path, entry in sorted(index.entries.items()):
        file_path = repo.abspath(path)
        if not file_path.exists():
            unstaged.append(path)
            continue
        current_object_id = tracked_snapshot.get(path)
        if current_object_id != entry.object_id:
            unstaged.append(path)
    return StatusResult(
        branch="main",
        head=head,
        staged=staged,
        unstaged=sorted(unstaged),
        untracked=sorted(untracked),
    )
