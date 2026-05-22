from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .repository import Repository
from .utils import sha1_hex

# Supported object kinds stored in the object database.
ObjectType = Literal["blob", "tree", "commit"]


@dataclass(frozen=True)
class TreeEntry:
    # A single entry inside a tree object (similar to a directory listing).
    name: str
    mode: str
    object_id: str
    object_type: ObjectType


@dataclass(frozen=True)
class Blob:
    # File contents (stored as raw bytes).
    data: bytes


@dataclass(frozen=True)
class Tree:
    # Directory snapshot: a set of named entries pointing to other objects.
    entries: list[TreeEntry]


@dataclass(frozen=True)
class Commit:
    # Commit metadata; points at a tree and optionally a parent commit.
    tree: str
    parent: str | None
    author: str
    timestamp: str
    message: str


def serialize_object(object_type: ObjectType, payload: bytes) -> bytes:
    # On-disk format is a simple "type\\n<payload>" byte sequence.
    return object_type.encode("utf-8") + b"\n" + payload


def blob_payload(blob: Blob) -> bytes:
    # Blob payload is the file bytes.
    return blob.data


def tree_payload(tree: Tree) -> bytes:
    # Tree payload is a deterministic JSON encoding of entries sorted by name.
    entries = [
        {
            "name": entry.name,
            "mode": entry.mode,
            "object_id": entry.object_id,
            "object_type": entry.object_type,
        }
        for entry in sorted(tree.entries, key=lambda item: item.name)
    ]
    return json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")


def commit_payload(commit: Commit) -> bytes:
    # Commit payload is a deterministic JSON encoding of commit fields.
    payload = {
        "tree": commit.tree,
        "parent": commit.parent,
        "author": commit.author,
        "timestamp": commit.timestamp,
        "message": commit.message,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def object_id_for(object_type: ObjectType, payload: bytes) -> str:
    # Object ID is the SHA-1 of the serialized bytes (type + payload).
    return sha1_hex(serialize_object(object_type, payload))


def object_path(repo: Repository, object_id: str) -> Path:
    # Fan-out storage: objects/ab/cdef... (first 2 hex chars as directory).
    return repo.objects_dir / object_id[:2] / object_id[2:]


def write_object(repo: Repository, object_type: ObjectType, payload: bytes) -> str:
    # Content-addressed write: compute ID from content, then write if missing.
    object_id = object_id_for(object_type, payload)
    path = object_path(repo, object_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(serialize_object(object_type, payload))
    return object_id


def read_object(repo: Repository, object_id: str) -> tuple[ObjectType, bytes]:
    # Read and split the "type\\n<payload>" format back into components.
    raw = object_path(repo, object_id).read_bytes()
    header, payload = raw.split(b"\n", 1)
    object_type = header.decode("utf-8")
    if object_type not in {"blob", "tree", "commit"}:
        raise ValueError(f"Unknown object type: {object_type}")
    return object_type, payload


def write_blob(repo: Repository, data: bytes) -> str:
    # Convenience wrapper for writing blob objects.
    return write_object(repo, "blob", blob_payload(Blob(data=data)))


def write_tree(repo: Repository, tree: Tree) -> str:
    # Convenience wrapper for writing tree objects.
    return write_object(repo, "tree", tree_payload(tree))


def write_commit(repo: Repository, commit: Commit) -> str:
    # Convenience wrapper for writing commit objects.
    return write_object(repo, "commit", commit_payload(commit))


def parse_tree(payload: bytes) -> Tree:
    # Decode a tree payload (JSON) into a Tree instance.
    entries = json.loads(payload.decode("utf-8"))
    return Tree(
        entries=[
            TreeEntry(
                name=entry["name"],
                mode=entry["mode"],
                object_id=entry["object_id"],
                object_type=entry["object_type"],
            )
            for entry in entries
        ]
    )


def parse_commit(payload: bytes) -> Commit:
    # Decode a commit payload (JSON) into a Commit instance.
    data = json.loads(payload.decode("utf-8"))
    return Commit(
        tree=data["tree"],
        parent=data.get("parent"),
        author=data["author"],
        timestamp=data["timestamp"],
        message=data["message"],
    )
