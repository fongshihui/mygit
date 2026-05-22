from __future__ import annotations

from pathlib import Path

from .repository import Repository


def read_head(repo: Repository) -> str:
    return repo.head_path.read_text(encoding="utf-8").strip()


def current_ref_path(repo: Repository) -> Path | None:
    head = read_head(repo)
    if head.startswith("ref: "):
        return repo.gitdir / head.removeprefix("ref: ")
    return None


def resolve_head(repo: Repository) -> str | None:
    head = read_head(repo)
    if head.startswith("ref: "):
        ref_path = repo.gitdir / head.removeprefix("ref: ")
        value = ref_path.read_text(encoding="utf-8").strip()
        return value or None
    return head or None


def update_head(repo: Repository, commit_id: str) -> None:
    ref_path = current_ref_path(repo)
    if ref_path is not None:
        ref_path.write_text(commit_id + "\n", encoding="utf-8")
        return
    repo.head_path.write_text(commit_id + "\n", encoding="utf-8")


def detach_head(repo: Repository, commit_id: str) -> None:
    repo.head_path.write_text(commit_id + "\n", encoding="utf-8")
