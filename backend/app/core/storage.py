"""Evidence file storage.

Rules (SRS design decision D4, FR-ING-04 and FR-ING-05):

- the original filename is never used in a path: files are stored as <uuid>.<ext>;
- a file first arrives in a temporary place, then is moved into its final place
  in one atomic step;
- after the move we read the stored copy back and check its hash (write verification);
- the stored file is then made read-only and is never modified again.
"""

import os
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.core.hashing import hash_file

INCOMING_DIR = ".incoming"
_EXTENSION_RE = re.compile(r"[a-z0-9]{1,8}")


class WriteVerificationError(Exception):
    """The stored copy does not hash to the same value as the data we received."""


def safe_extension(filename: str) -> str:
    """Return a harmless lowercase extension taken from a user-supplied filename.

    Anything that is not 1 to 8 letters or digits becomes "bin".
    """
    extension = Path(filename).suffix.lstrip(".").lower()
    return extension if _EXTENSION_RE.fullmatch(extension) else "bin"


class EvidenceStore:
    """A folder that holds evidence files."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def incoming_path(self) -> Path:
        """A fresh, unique path for a file that is still arriving.

        It lives inside the evidence folder, so the final move stays on the same
        disk and can be atomic. The file itself is not created here.
        """
        incoming = self.root / INCOMING_DIR
        incoming.mkdir(parents=True, exist_ok=True)
        return incoming / f"{uuid.uuid4().hex}.part"

    def commit(
        self,
        temp_path: Path,
        evidence_id: uuid.UUID,
        extension: str,
        expected_sha256: str,
        now: datetime | None = None,
    ) -> str:
        """Move a received file into its final place and return its relative path.

        Steps: move, re-read and re-hash, then make read-only. If the re-read hash
        differs from expected_sha256, the stored copy is deleted and an error is raised.
        """
        if not _EXTENSION_RE.fullmatch(extension):
            raise ValueError(f"unsafe file extension: {extension!r}")

        when = now or datetime.now(UTC)
        relative = f"{when:%Y}/{when:%m}/{evidence_id}.{extension}"
        destination = self.root / relative
        if destination.exists():
            raise FileExistsError(f"evidence file already exists: {relative}")

        destination.parent.mkdir(parents=True, exist_ok=True)
        os.replace(temp_path, destination)  # atomic on the same disk

        if hash_file(destination).sha256 != expected_sha256:
            destination.unlink()
            raise WriteVerificationError(f"stored copy does not match received data: {relative}")

        destination.chmod(0o444)
        return relative

    def resolve(self, relative_path: str) -> Path:
        """Turn a stored relative path into a full path, refusing anything outside the root."""
        root = self.root.resolve()
        candidate = (root / relative_path).resolve()
        if not candidate.is_relative_to(root):
            raise ValueError("path is outside the evidence folder")
        return candidate
