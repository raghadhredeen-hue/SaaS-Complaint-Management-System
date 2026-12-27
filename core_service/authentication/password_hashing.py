"""Password hashing with scrypt from the standard library (FR-25, FR-27).

The stored value carries its own parameters and salt:
`scrypt$<n>$<r>$<p>$<salt base64>$<hash base64>`, so the cost can be raised
later without breaking existing hashes.
"""

import base64
import hashlib
import hmac
import secrets

_SCRYPT_COST = 2**14
_SCRYPT_BLOCK_SIZE = 8
_SCRYPT_PARALLELISM = 1
_HASH_LENGTH = 32


def _scrypt(password: str, salt: bytes, cost: int, block_size: int, parallelism: int) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=cost, r=block_size, p=parallelism, dklen=_HASH_LENGTH,
        maxmem=128 * cost * block_size * 2,
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = _scrypt(password, salt, _SCRYPT_COST, _SCRYPT_BLOCK_SIZE, _SCRYPT_PARALLELISM)
    encode = lambda raw: base64.b64encode(raw).decode("ascii")  # noqa: E731
    return f"scrypt${_SCRYPT_COST}${_SCRYPT_BLOCK_SIZE}${_SCRYPT_PARALLELISM}${encode(salt)}${encode(derived)}"


def password_matches(password: str, stored_hash: str) -> bool:
    try:
        algorithm, cost, block_size, parallelism, salt, expected = stored_hash.split("$")
    except ValueError:
        return False
    if algorithm != "scrypt":
        return False
    derived = _scrypt(password, base64.b64decode(salt), int(cost), int(block_size), int(parallelism))
    return hmac.compare_digest(derived, base64.b64decode(expected))
