from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha1
from pathlib import Path


def sha1_hex(data: bytes) -> str:
    return sha1(data).hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def to_posix(path: Path) -> str:
    return path.as_posix()
