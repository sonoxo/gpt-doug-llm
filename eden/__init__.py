"""EDEN v1: bounded, local authenticated message encryption."""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

SUITE = "AES-256-GCM+HKDF-SHA256"
MAX_MESSAGE = 1024 * 1024
MAX_ENVELOPE = 2 * MAX_MESSAGE
_FIELDS = {"v", "suite", "kid", "salt", "nonce", "ct"}


class EdenError(ValueError):
    """Malformed or unauthenticated EDEN data."""


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii")


def _decode(value: str, size: int | None = None) -> bytes:
    if not isinstance(value, str):
        raise EdenError("invalid encoding")
    try:
        raw = base64.b64decode(value, altchars=b"-_", validate=True)
    except (ValueError, binascii.Error) as exc:
        raise EdenError("invalid encoding") from exc
    if _encode(raw) != value or (size is not None and len(raw) != size):
        raise EdenError("invalid encoding")
    return raw


def _check_key(key: bytes) -> None:
    if not isinstance(key, bytes) or len(key) != 32:
        raise EdenError("a random 32-byte master key is required")


def generate_key() -> bytes:
    return os.urandom(32)


def export_key(key: bytes) -> str:
    _check_key(key)
    return _encode(key)


def import_key(value: str) -> bytes:
    return _decode(value, 32)


def key_id(key: bytes) -> str:
    _check_key(key)
    return hashlib.sha256(b"EDEN/v1/key-id\x00" + key).hexdigest()


def _context(context: str) -> bytes:
    if not isinstance(context, str):
        raise EdenError("context must be text")
    try:
        raw = context.encode("utf-8")
    except UnicodeError as exc:
        raise EdenError("invalid context") from exc
    if not 1 <= len(raw) <= 1024:
        raise EdenError("context must be 1 to 1024 UTF-8 bytes")
    return raw


def _canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _derive(key: bytes, salt: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt,
                info=b"GPT-DOUG-LLM/MAX/EDEN/v1/message").derive(key)


def _aad(header: dict, context: bytes) -> bytes:
    return b"EDEN/v1\x00" + _canonical(header) + b"\x00" + context


def seal(key: bytes, plaintext: bytes, *, context: str) -> str:
    _check_key(key)
    bound = _context(context)
    if not isinstance(plaintext, bytes) or len(plaintext) > MAX_MESSAGE:
        raise EdenError("message must be bytes, at most 1 MiB")
    salt, nonce = os.urandom(32), os.urandom(12)
    header = {"v": 1, "suite": SUITE, "kid": key_id(key),
              "salt": _encode(salt), "nonce": _encode(nonce)}
    ciphertext = AESGCM(_derive(key, salt)).encrypt(nonce, plaintext, _aad(header, bound))
    return _canonical({**header, "ct": _encode(ciphertext)}).decode("ascii")


def _unique(pairs: list) -> dict:
    result = {}
    for name, value in pairs:
        if name in result:
            raise EdenError("duplicate field")
        result[name] = value
    return result


def unseal(key: bytes, envelope: str, *, context: str) -> bytes:
    _check_key(key)
    bound = _context(context)
    try:
        if not isinstance(envelope, str) or len(envelope) > MAX_ENVELOPE:
            raise EdenError("invalid envelope")
        obj = json.loads(envelope, object_pairs_hook=_unique)
        if not isinstance(obj, dict) or set(obj) != _FIELDS:
            raise EdenError("invalid envelope")
        if type(obj["v"]) is not int or obj["v"] != 1 or obj["suite"] != SUITE:
            raise EdenError("unsupported envelope")
        if obj["kid"] != key_id(key):
            raise EdenError("wrong key")
        salt, nonce = _decode(obj["salt"], 32), _decode(obj["nonce"], 12)
        ciphertext = _decode(obj["ct"])
        if not 16 <= len(ciphertext) <= MAX_MESSAGE + 16:
            raise EdenError("invalid ciphertext")
        header = {k: obj[k] for k in _FIELDS if k != "ct"}
        return AESGCM(_derive(key, salt)).decrypt(nonce, ciphertext, _aad(header, bound))
    except (ValueError, TypeError, RecursionError, InvalidTag) as exc:
        raise EdenError("EDEN authentication failed") from exc


def rotate(old_key: bytes, new_key: bytes, envelope: str, *, context: str) -> str:
    _check_key(new_key)
    if old_key == new_key:
        raise EdenError("rotation requires a different key")
    return seal(new_key, unseal(old_key, envelope, context=context), context=context)
