from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .ignore import is_ignored
from .objects import Tree, TreeEntry, write_blob, write_tree
from .repository import REPO_DIRNAME, Repository


@dataclass(frozen=True)
class IndexEntry:
    path: str
    object_id: str
    size: int
    mtime_ns: int
    mode: str = "100644"


@dataclass
class Index:
    entries: dict[str, IndexEntry]


def load_index(repo: Repository) -> Index:
    data = json.loads(repo.index_path.read_text(encoding="utf-8"))
    entries = {
        path: IndexEntry(
            path=path,
            object_id=value["object_id"],
            size=value["size"],
            mtime_ns=value["mtime_ns"],
            mode=value.get("mode", "100644"),
        )
        for path, value in data["entries"].items()
    }
    return Index(entries=entries)


def save_index(repo: Repository, index: Index) -> None:
    serialized = {
        "version": 1,
        "entries": {
            path: {
                "object_id": entry.object_id,
                "size": entry.size,
                "mtime_ns": entry.mtime_ns,
                "mode": entry.mode,
            }
            for path, entry in sorted(index.entries.items())
        },
    }
    repo.index_path.write_text(json.dumps(serialized, indent=2) + "\n", encoding="utf-8")


def iter_worktree_files(repo: Repository, paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    files: list[Path] = []
    roots = paths or [repo.worktree]
    for root in roots:
        candidate = (repo.worktree / root).resolve() if not root.is_absolute() else root.resolve()
        if not candidate.exists():
            raise FileNotFoundError(f"Path does not exist: {candidate}")
        if candidate.is_dir():
            for path in sorted(candidate.rglob("*")):
                if path.is_file() and path not in seen:
                    relative = path.relative_to(repo.worktree)
                    if relative.parts and relative.parts[0] == REPO_DIRNAME:
                        continue
                    if is_ignored(repo, relative):
                        continue
                    seen.add(path)
                    files.append(path)
        else:
            relative = candidate.relative_to(repo.worktree)
            if relative.parts and relative.parts[0] == REPO_DIRNAME:
                continue
            if is_ignored(repo, relative):
                continue
            if candidate not in seen:
                seen.add(candidate)
                files.append(candidate)
    return files


def add_paths(repo: Repository, raw_paths: list[str]) -> None:
    index = load_index(repo)
    paths = [Path(path) for path in raw_paths]
    for file_path in iter_worktree_files(repo, paths):
        stat = file_path.stat()
        relative = repo.relpath(file_path)
        object_id = write_blob(repo, file_path.read_bytes())
        index.entries[relative] = IndexEntry(
            path=relative,
            object_id=object_id,
            size=stat.st_size,
            mtime_ns=stat.st_mtime_ns,
        )
    save_index(repo, index)


def snapshot_from_index(index: Index) -> dict[str, str]:
    return {path: entry.object_id for path, entry in index.entries.items()}


def build_tree_from_index(repo: Repository, index: Index) -> str:
    tree_data: dict[str, dict] = {}
    for path, entry in index.entries.items():
        parts = path.split("/")
        node = tree_data
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = entry
    return _write_tree_node(repo, tree_data)


def _write_tree_node(repo: Repository, node: dict[str, object]) -> str:
    entries: list[TreeEntry] = []
    for name in sorted(node):
        value = node[name]
        if isinstance(value, IndexEntry):
            entries.append(
                TreeEntry(
                    name=name,
                    mode=value.mode,
                    object_id=value.object_id,
                    object_type="blob",
                )
            )
        else:
            object_id = _write_tree_node(repo, value)
            entries.append(
                TreeEntry(
                    name=name,
                    mode="40000",
                    object_id=object_id,
                    object_type="tree",
                )
            )
    return write_tree(repo, Tree(entries=entries))
