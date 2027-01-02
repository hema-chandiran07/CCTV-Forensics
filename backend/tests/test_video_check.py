import os
import shutil
import subprocess
from pathlib import Path

import pytest

from app.core.video_check import InvalidVideoError, detect_container, validate_video

needs_ffmpeg = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="ffmpeg and ffprobe are not installed",
)


def test_ffmpeg_is_installed_when_running_in_ci() -> None:
    """Without this, a CI runner missing FFmpeg would silently skip the tests below."""
    if os.environ.get("CI"):
        assert shutil.which("ffprobe") is not None, "CI must install FFmpeg"


def _ffmpeg(*args: str) -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    subprocess.run([ffmpeg, "-v", "error", "-y", *args], check=True)  # noqa: S603


@pytest.fixture(scope="session")
def sample_mp4(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A real 1-second, 64x64 video made by FFmpeg."""
    path = tmp_path_factory.mktemp("video") / "sample.mp4"
    _ffmpeg(
        "-f",
        "lavfi",
        "-i",
        "testsrc=size=64x64:rate=10:duration=1",
        "-pix_fmt",
        "yuv420p",
        str(path),
    )
    return path


# --- file signature (no FFmpeg needed) -------------------------------------------------


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00", "mp4"),
        (b"\x00\x00\x00\x08wide\x00\x00\x00\x00mdat", "mp4"),
        (b"RIFF\x24\x10\x00\x00AVI LIST\x00\x00", "avi"),
        (b"\x1a\x45\xdf\xa3\x01\x00\x00\x00\x00\x00\x00\x1f", "mkv"),
        (b"just some text pretending to be a video", None),
        (b"RIFF\x24\x10\x00\x00WAVEfmt ", None),  # a WAV audio file is RIFF too, but not AVI
        (b"", None),
        (b"ftyp", None),  # too short to mean anything
    ],
)
def test_detect_container(tmp_path: Path, header: bytes, expected: str | None) -> None:
    path = tmp_path / "upload.bin"
    path.write_bytes(header)
    assert detect_container(path) == expected


def test_a_text_file_renamed_to_mp4_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "video.mp4"
    path.write_text("this is not a video at all")
    with pytest.raises(InvalidVideoError, match="not a supported video format"):
        validate_video(path)


def test_an_empty_file_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "empty.mp4"
    path.write_bytes(b"")
    with pytest.raises(InvalidVideoError):
        validate_video(path)


# --- ffprobe (needs FFmpeg) -------------------------------------------------------------


@needs_ffmpeg
def test_a_real_video_is_accepted_and_described(sample_mp4: Path) -> None:
    info = validate_video(sample_mp4)
    assert info.container == "mp4"
    assert info.codec == "h264"
    assert (info.width, info.height) == (64, 64)
    assert info.duration_s == pytest.approx(1.0, abs=0.2)


@needs_ffmpeg
def test_a_truncated_video_is_rejected(sample_mp4: Path, tmp_path: Path) -> None:
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(sample_mp4.read_bytes()[:200])  # valid header, missing the rest
    with pytest.raises(InvalidVideoError):
        validate_video(broken)


@needs_ffmpeg
def test_header_followed_by_garbage_is_rejected(tmp_path: Path) -> None:
    fake = tmp_path / "fake.mp4"
    fake.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00" + b"\xde\xad\xbe\xef" * 500)
    with pytest.raises(InvalidVideoError):
        validate_video(fake)


@needs_ffmpeg
def test_audio_only_file_is_rejected(tmp_path: Path) -> None:
    audio = tmp_path / "audio.m4a"
    _ffmpeg("-f", "lavfi", "-i", "sine=duration=1", str(audio))
    with pytest.raises(InvalidVideoError, match="no video stream"):
        validate_video(audio)
