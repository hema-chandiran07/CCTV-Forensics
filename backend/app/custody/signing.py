"""Ed25519 signing for custody entries and checkpoints (SRS E.4)."""

import base64
import binascii
import hashlib
import secrets

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

SEED_LENGTH = 32
SIGNATURE_LENGTH = 64


class InvalidSigningKeyError(ValueError):
    """The configured signing key is missing or malformed."""


def generate_seed_b64() -> str:
    """A fresh random 32-byte seed, base64-encoded, for the .env file."""
    return base64.b64encode(secrets.token_bytes(SEED_LENGTH)).decode("ascii")


def key_id_for(public_key: Ed25519PublicKey) -> str:
    """Short public fingerprint: first 16 hex chars of SHA-256 of the raw public key."""
    raw = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(raw).hexdigest()[:16]


class CustodySigner:
    """Signs the 32 raw bytes of an entry hash. Holds the private key in memory only."""

    def __init__(self, seed_b64: str) -> None:
        try:
            seed = base64.b64decode(seed_b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise InvalidSigningKeyError("Signing key is not valid base64.") from exc
        if len(seed) != SEED_LENGTH:
            raise InvalidSigningKeyError(f"Signing key must be {SEED_LENGTH} bytes.")
        self._private = Ed25519PrivateKey.from_private_bytes(seed)
        self.public_key = self._private.public_key()
        self.key_id = key_id_for(self.public_key)

    def sign(self, entry_hash_hex: str) -> bytes:
        return self._private.sign(bytes.fromhex(entry_hash_hex))


def verify_signature(public_key: Ed25519PublicKey, entry_hash_hex: str, signature: bytes) -> bool:
    try:
        public_key.verify(signature, bytes.fromhex(entry_hash_hex))
    except InvalidSignature:
        return False
    return True


if __name__ == "__main__":
    print(generate_seed_b64())
