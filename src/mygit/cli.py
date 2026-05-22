from __future__ import annotations

import argparse
import os
from pathlib import Path

from .checkout import checkout_commit
from .diffing import diff_cached, diff_working_tree
from .index import add_paths, build_tree_from_index, load_index
from .objects import Commit, parse_commit, parse_tree, read_object, write_commit
from .refs import resolve_head, update_head
from .repository import REPO_DIRNAME, find_repo, init_repo
from .status import get_status
from .utils import utc_now_iso


def cmd_init(_args: argparse.Namespace) -> int:
    repo = init_repo()
    print(f"Initialized empty mygit repository in {repo.gitdir}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    repo = find_repo()
    add_paths(repo, args.paths)
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    repo = find_repo()
    status = get_status(repo)
    print(f"On branch {status.branch}")
    if status.head is None:
        print("No commits yet")
    if not status.staged and not status.unstaged and not status.untracked:
        print("nothing to commit, working tree clean")
        return 0
    if status.staged:
        print("\nChanges to be committed:")
        for path in status.staged:
            print(f"  staged: {path}")
    if status.unstaged:
        print("\nChanges not staged for commit:")
        for path in status.unstaged:
            print(f"  modified: {path}")
    if status.untracked:
        print("\nUntracked files:")
        for path in status.untracked:
            print(f"  {path}")
    return 0


def cmd_commit(args: argparse.Namespace) -> int:
    repo = find_repo()
    index = load_index(repo)
    if not index.entries:
        raise RuntimeError("Nothing to commit")
    tree_id = build_tree_from_index(repo, index)
    parent = resolve_head(repo)
    author = os.environ.get("MYGIT_AUTHOR", "unknown")
    commit_id = write_commit(
        repo,
        Commit(
            tree=tree_id,
            parent=parent,
            author=author,
            timestamp=utc_now_iso(),
            message=args.message,
        ),
    )
    update_head(repo, commit_id)
    print(f"[{commit_id[:7]}] {args.message}")
    return 0


def cmd_log(_args: argparse.Namespace) -> int:
    repo = find_repo()
    commit_id = resolve_head(repo)
    while commit_id:
        object_type, payload = read_object(repo, commit_id)
        if object_type != "commit":
            raise ValueError(f"Object {commit_id} is not a commit")
        commit = parse_commit(payload)
        print(f"commit {commit_id}")
        print(f"Author: {commit.author}")
        print(f"Date:   {commit.timestamp}")
        print()
        print(f"    {commit.message}")
        print()
        commit_id = commit.parent
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    repo = find_repo()
    object_type, payload = read_object(repo, args.object_id)
    if object_type == "commit":
        commit = parse_commit(payload)
        print(f"commit {args.object_id}")
        print(f"tree {commit.tree}")
        if commit.parent:
            print(f"parent {commit.parent}")
        print(f"author {commit.author}")
        print(f"date {commit.timestamp}")
        print()
        print(commit.message)
    elif object_type == "tree":
        tree = parse_tree(payload)
        for entry in tree.entries:
            print(f"{entry.mode} {entry.object_type} {entry.object_id}\t{entry.name}")
    else:
        print(payload.decode("utf-8", errors="replace"))
    return 0


def cmd_cat_file(args: argparse.Namespace) -> int:
    repo = find_repo()
    object_type, payload = read_object(repo, args.object_id)
    print(object_type)
    print(payload.decode("utf-8", errors="replace"))
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    repo = find_repo()
    output = diff_cached(repo) if args.cached else diff_working_tree(repo)
    if output:
        print(output, end="")
    return 0


def cmd_checkout(args: argparse.Namespace) -> int:
    repo = find_repo()
    checkout_commit(repo, args.commit_id)
    print(f"HEAD is now at {args.commit_id[:7]}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mygit", description="Educational Git-like VCS")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize a repository")
    init_parser.set_defaults(func=cmd_init)

    add_parser = subparsers.add_parser("add", help="Add file contents to the index")
    add_parser.add_argument("paths", nargs="+", help="Files or directories to stage")
    add_parser.set_defaults(func=cmd_add)

    status_parser = subparsers.add_parser("status", help="Show working tree status")
    status_parser.set_defaults(func=cmd_status)

    commit_parser = subparsers.add_parser("commit", help="Create a commit")
    commit_parser.add_argument("-m", "--message", required=True, help="Commit message")
    commit_parser.set_defaults(func=cmd_commit)

    log_parser = subparsers.add_parser("log", help="Show commit history")
    log_parser.set_defaults(func=cmd_log)

    show_parser = subparsers.add_parser("show", help="Show an object")
    show_parser.add_argument("object_id", help="Commit or object id")
    show_parser.set_defaults(func=cmd_show)

    cat_file_parser = subparsers.add_parser("cat-file", help="Inspect raw object contents")
    cat_file_parser.add_argument("object_id", help="Object id")
    cat_file_parser.set_defaults(func=cmd_cat_file)

    diff_parser = subparsers.add_parser("diff", help="Show changes")
    diff_parser.add_argument("--cached", action="store_true", help="Diff index against HEAD")
    diff_parser.set_defaults(func=cmd_diff)

    checkout_parser = subparsers.add_parser("checkout", help="Checkout a commit")
    checkout_parser.add_argument("commit_id", help="Commit id")
    checkout_parser.set_defaults(func=cmd_checkout)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
