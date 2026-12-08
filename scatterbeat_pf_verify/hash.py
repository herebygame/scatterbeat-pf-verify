from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: str | Path, *, chunk_size: int = 1 << 20) -> str:
    """Return lowercase hex SHA-256 of file bytes (uncompressed on disk)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def verify_sha256(path: str | Path, expected: str) -> None:
    expected_norm = expected.strip().lower()
    if len(expected_norm) != 64 or any(c not in "0123456789abcdef" for c in expected_norm):
        raise ValueError(f"invalid expected sha256: {expected!r}")
    actual = sha256_file(path)
    if actual != expected_norm:
        raise HashMismatchError(path, expected_norm, actual)


class HashMismatchError(Exception):
    def __init__(self, path: str | Path, expected: str, actual: str) -> None:
        self.path = Path(path)
        self.expected = expected
        self.actual = actual
        super().__init__(
            f"sha256 mismatch for {self.path.name}: expected {expected}, got {actual}"
        )
