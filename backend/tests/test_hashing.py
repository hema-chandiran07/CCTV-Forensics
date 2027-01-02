import hashlib
import os
from pathlib import Path

from app.core.hashing import StreamHasher, hash_file

# Published test vectors (FIPS 180-4 examples and the well-known empty-input hashes).
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
EMPTY_SHA512 = (
    "cf83e1357eefb8bdf1542850d66d8007d620e4050b5715dc83f4a921d36ce9ce"
    "47d0d13c5d85f2b0ff8318d2877eec2f63b931bd47417a81a538327af927da3e"
)


def test_empty_input_matches_published_vectors() -> None:
    result = StreamHasher().digests()
    assert result.sha256 == EMPTY_SHA256
    assert result.sha512 == EMPTY_SHA512
    assert result.size_bytes == 0


def test_abc_matches_published_vector() -> None:
    hasher = StreamHasher()
    hasher.update(b"abc")
    assert hasher.digests().sha256 == ABC_SHA256


def test_piece_size_does_not_change_the_hash() -> None:
    data = os.urandom(100_000)
    whole = StreamHasher()
    whole.update(data)

    pieces = StreamHasher()
    for start in range(0, len(data), 7):
        pieces.update(data[start : start + 7])

    assert pieces.digests() == whole.digests()


def test_hash_file_matches_hashlib_and_counts_bytes(tmp_path: Path) -> None:
    data = os.urandom(5 * 1024 * 1024 + 123)  # not a multiple of the chunk size
    path = tmp_path / "video.bin"
    path.write_bytes(data)

    result = hash_file(path)

    assert result.sha256 == hashlib.sha256(data).hexdigest()
    assert result.sha512 == hashlib.sha512(data).hexdigest()
    assert result.size_bytes == len(data)


def test_hash_file_with_tiny_chunks_gives_the_same_answer(tmp_path: Path) -> None:
    path = tmp_path / "small.bin"
    path.write_bytes(b"abc")
    assert hash_file(path, chunk_size=1).sha256 == ABC_SHA256


def test_flipping_one_byte_changes_the_hash(tmp_path: Path) -> None:
    data = bytearray(os.urandom(10_000))
    original = tmp_path / "original.bin"
    original.write_bytes(bytes(data))

    data[5_000] ^= 0x01  # flip one bit
    changed = tmp_path / "changed.bin"
    changed.write_bytes(bytes(data))

    assert hash_file(original).sha256 != hash_file(changed).sha256
