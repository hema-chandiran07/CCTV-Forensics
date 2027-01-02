"""Streaming SHA-256 / SHA-512 hashing.

Evidence files can be several GB, so we never read a whole file into memory.
Bytes are fed in small pieces and the digests are read at the end.
"""

import hashlib
from dataclasses import dataclass
from pathlib import Path

CHUNK_SIZE = 1024 * 1024  # 1 MiB


@dataclass(frozen=True)
class Digests:
    """The result of hashing: both digests as lowercase hex, plus the byte count."""

    sha256: str
    sha512: str
    size_bytes: int


class StreamHasher:
    """Hash data that arrives in pieces (for example, during an upload)."""

    def __init__(self) -> None:
        self._sha256 = hashlib.sha256()
        self._sha512 = hashlib.sha512()
        self._size = 0

    def update(self, chunk: bytes) -> None:
        self._sha256.update(chunk)
        self._sha512.update(chunk)
        self._size += len(chunk)

    def digests(self) -> Digests:
        return Digests(
            sha256=self._sha256.hexdigest(),
            sha512=self._sha512.hexdigest(),
            size_bytes=self._size,
        )


def hash_file(path: Path, chunk_size: int = CHUNK_SIZE) -> Digests:
    """Read a file from disk piece by piece and return its digests."""
    hasher = StreamHasher()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.digests()
