import pytest

from app.custody.signing import (
    SIGNATURE_LENGTH,
    CustodySigner,
    InvalidSigningKeyError,
    generate_seed_b64,
    verify_signature,
)

HASH = "ab" * 32


def test_signature_is_64_bytes_and_verifies() -> None:
    signer = CustodySigner(generate_seed_b64())
    sig = signer.sign(HASH)
    assert len(sig) == SIGNATURE_LENGTH
    assert verify_signature(signer.public_key, HASH, sig)


def test_same_seed_gives_same_key_id_and_signature() -> None:
    seed = generate_seed_b64()
    a, b = CustodySigner(seed), CustodySigner(seed)
    assert a.key_id == b.key_id
    assert a.sign(HASH) == b.sign(HASH)


def test_different_seeds_give_different_key_ids() -> None:
    a = CustodySigner(generate_seed_b64())
    b = CustodySigner(generate_seed_b64())
    assert a.key_id != b.key_id


def test_signature_fails_for_a_different_hash() -> None:
    signer = CustodySigner(generate_seed_b64())
    sig = signer.sign(HASH)
    assert not verify_signature(signer.public_key, "cd" * 32, sig)


def test_signature_fails_under_a_different_key() -> None:
    sig = CustodySigner(generate_seed_b64()).sign(HASH)
    other = CustodySigner(generate_seed_b64())
    assert not verify_signature(other.public_key, HASH, sig)


def test_flipped_signature_byte_fails() -> None:
    signer = CustodySigner(generate_seed_b64())
    sig = bytearray(signer.sign(HASH))
    sig[0] ^= 1
    assert not verify_signature(signer.public_key, HASH, bytes(sig))


@pytest.mark.parametrize("bad", ["", "not base64!!", "AAAA"])
def test_bad_keys_are_rejected(bad: str) -> None:
    with pytest.raises(InvalidSigningKeyError):
        CustodySigner(bad)


def test_key_id_is_16_hex_chars() -> None:
    kid = CustodySigner(generate_seed_b64()).key_id
    assert len(kid) == 16
    int(kid, 16)
