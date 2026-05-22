from __future__ import annotations

from difflib import unified_diff

from .index import load_index
from .objects import read_object
from .refs import resolve_head
from .repository import Repository
from .status import flatten_tree
from .objects import parse_commit


def _text_or_placeholder(data: bytes) -> list[str]:
    try:
        return data.decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        return ["<binary data>\n"]


def diff_working_tree(repo: Repository) -> str:
    index = load_index(repo)
    chunks: list[str] = []
    for path, entry in sorted(index.entries.items()):
        file_path = repo.abspath(path)
        if not file_path.exists():
            continue
        _, old_payload = read_object(repo, entry.object_id)
        old_lines = _text_or_placeholder(old_payload)
        new_lines = _text_or_placeholder(file_path.read_bytes())
        if old_lines != new_lines:
            chunks.extend(
                unified_diff(
                    old_lines,
                    new_lines,
                    fromfile=f"a/{path}",
                    tofile=f"b/{path}",
                )
            )
    return "".join(chunks)


def diff_cached(repo: Repository) -> str:
    index = load_index(repo)
    head = resolve_head(repo)
    head_snapshot = {}
    if head:
        head_snapshot = flatten_tree(repo, parse_commit(read_object(repo, head)[1]).tree)
    chunks: list[str] = []
    for path, entry in sorted(index.entries.items()):
        previous_id = head_snapshot.get(path)
        previous_lines = []
        if previous_id:
            previous_lines = _text_or_placeholder(read_object(repo, previous_id)[1])
        current_lines = _text_or_placeholder(read_object(repo, entry.object_id)[1])
        if previous_lines != current_lines:
            chunks.extend(
                unified_diff(
                    previous_lines,
                    current_lines,
                    fromfile=f"a/{path}",
                    tofile=f"b/{path}",
                )
            )
    return "".join(chunks)
