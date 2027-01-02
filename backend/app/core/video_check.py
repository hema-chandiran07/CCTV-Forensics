"""Check that an uploaded file really is a video we can work with.

Two independent checks (FR-ING-02):

1. File signature: the first bytes must look like a known video container.
   The filename and the browser's Content-Type are never trusted.
2. ffprobe: FFmpeg must be able to open the file and find a video stream
   with a duration greater than zero.

ffprobe is started with an argument list (no shell), no stdin, a time limit, and only the
plain "file" protocol, so an uploaded playlist cannot make it fetch URLs (NFR-SEC-03).
"""

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

FFPROBE_TIMEOUT_SECONDS = 30
_SIGNATURE_BYTES = 16


class InvalidVideoError(Exception):
    """The file is not an acceptable video. The message is safe to show to the user."""


class FFprobeNotFoundError(RuntimeError):
    """ffprobe is not installed on the server (a setup problem, not a bad upload)."""


@dataclass(frozen=True)
class VideoInfo:
    container: str  # from the file signature: "mp4", "avi" or "mkv"
    codec: str
    width: int
    height: int
    duration_s: float


def detect_container(path: Path) -> str | None:
    """Look at the first bytes and name the container, or return None if unknown."""
    with path.open("rb") as f:
        head = f.read(_SIGNATURE_BYTES)

    if head[4:8] == b"ftyp":
        return "mp4"  # MP4, M4V, 3GP and modern QuickTime
    if head[4:8] in (b"moov", b"mdat", b"wide", b"free", b"skip"):
        return "mp4"  # older QuickTime files that start with an atom other than ftyp
    if head[0:4] == b"RIFF" and head[8:12] == b"AVI ":
        return "avi"
    if head[0:4] == b"\x1a\x45\xdf\xa3":
        return "mkv"  # Matroska and WebM
    return None


def probe_video(path: Path, container: str) -> VideoInfo:
    """Ask ffprobe to open the file and describe its first video stream."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        raise FFprobeNotFoundError("ffprobe is not installed")

    command = [
        ffprobe,
        "-v", "error",
        "-protocol_whitelist", "file",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        "-i", str(path.resolve()),
    ]  # fmt: skip
    try:
        completed = subprocess.run(  # noqa: S603 - fixed program, argument list, no shell
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=FFPROBE_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise InvalidVideoError("The video took too long to analyse.") from None

    if completed.returncode != 0:
        raise InvalidVideoError("FFmpeg could not read this file as a video.")

    try:
        report = json.loads(completed.stdout)
    except json.JSONDecodeError:
        raise InvalidVideoError("FFmpeg could not read this file as a video.") from None

    video = next((s for s in report.get("streams", []) if s.get("codec_type") == "video"), None)
    if video is None:
        raise InvalidVideoError("The file has no video stream.")

    try:
        duration = float(report.get("format", {}).get("duration") or video.get("duration") or 0)
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        raise InvalidVideoError("The video has no duration.")

    return VideoInfo(
        container=container,
        codec=str(video.get("codec_name", "unknown")),
        width=int(video.get("width", 0)),
        height=int(video.get("height", 0)),
        duration_s=duration,
    )


def validate_video(path: Path) -> VideoInfo:
    """Run both checks. Raises InvalidVideoError if the file is not an acceptable video."""
    container = detect_container(path)
    if container is None:
        raise InvalidVideoError("This file is not a supported video format (MP4, MOV, AVI, MKV).")
    return probe_video(path, container)
