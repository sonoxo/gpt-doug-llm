"""EDEN AEGIS: operator-controlled PQ message protection and release verification."""
from __future__ import annotations

import hashlib
import json
import re

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA87PrivateKey, MLDSA87PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey, MLKEM1024PublicKey
from cryptography.hazmat.primitives.hpke import AEAD, KDF, KEM, Suite

PROFILE = "EDEN-AEGIS-PQ/1"
SUITE = "ML-KEM-1024/HKDF-SHA512/AES-256-GCM/ML-DSA-87"
MAX_MESSAGE = 1024 * 1024
RELEASE_CONTEXT = b"EDEN-AEGIS/1/release"
MESSAGE_CONTEXT = b"EDEN-AEGIS/1/message"
KINDS = frozenset({"os-image", "llm-weights", "rsi-checkpoint", "si-research", "quantum-research"})
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


class Rejected(ValueError):
    """Protection or verification failed."""


def _token(s):
    if not isinstance(s, str) or not TOKEN.fullmatch(s):
        raise Rejected("invalid artifact identity")
    return s


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _identity(kind, artifact, release):
    if not isinstance(kind, str) or kind not in KINDS:
        raise Rejected("unsupported artifact kind")
    return {"profile": PROFILE, "kind": kind, "artifact": _token(artifact), "release": _token(release)}


def _suite():
    return Suite(KEM.MLKEM1024, KDF.HKDF_SHA512, AEAD.AES_256_GCM)


def _message_info(kind, artifact, release):
    return MESSAGE_CONTEXT + b"\x00" + _json(_identity(kind, artifact, release))


def seal(recipient, signer, payload, *, kind, artifact, release):
    """Protect one explicitly supplied message. No filesystem or network I/O."""
    if not isinstance(recipient, MLKEM1024PublicKey) or not isinstance(signer, MLDSA87PrivateKey):
        raise Rejected("pinned recipient and authorized signing key required")
    if not isinstance(payload, bytes) or len(payload) > MAX_MESSAGE:
        raise Rejected("payload must be bytes, at most 1 MiB")
    info = _message_info(kind, artifact, release)
    ciphertext = _suite().encrypt(payload, recipient, info=info)
    signature = signer.sign(info + b"\x00" + ciphertext, context=MESSAGE_CONTEXT)
    return ciphertext, signature


def open_message(recipient, trusted_signer, ciphertext, signature, *, kind, artifact, release):
    """Authenticate sender and context before decrypting; no algorithm fallback."""
    if not isinstance(recipient, MLKEM1024PrivateKey) or not isinstance(trusted_signer, MLDSA87PublicKey):
        raise Rejected("recipient secret and pinned verification key required")
    overhead = KEM.MLKEM1024.enc_length() + 16
    if not isinstance(ciphertext, bytes) or not overhead <= len(ciphertext) <= MAX_MESSAGE + overhead:
        raise Rejected("invalid ciphertext")
    if not isinstance(signature, bytes) or len(signature) != 4627:
        raise Rejected("invalid signature")
    info = _message_info(kind, artifact, release)
    try:
        trusted_signer.verify(signature, info + b"\x00" + ciphertext, context=MESSAGE_CONTEXT)
        return _suite().decrypt(ciphertext, recipient, info=info)
    except (InvalidSignature, InvalidTag, ValueError) as exc:
        raise Rejected("message authentication failed") from exc


def manifest(stream, *, kind, artifact, release):
    """Hash a caller-owned binary stream from its current position."""
    metadata = _identity(kind, artifact, release)
    h = hashlib.sha512()
    size = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not isinstance(chunk, bytes):
            raise Rejected("binary stream required")
        if not chunk:
            break
        h.update(chunk)
        size += len(chunk)
    return _json({**metadata, "hash": "SHA-512", "digest": h.hexdigest(), "size": size})


def sign_release(signer, stream, *, kind, artifact, release):
    if not isinstance(signer, MLDSA87PrivateKey):
        raise Rejected("authorized ML-DSA-87 private key required")
    body = manifest(stream, kind=kind, artifact=artifact, release=release)
    return signer.sign(body, context=RELEASE_CONTEXT)


def verify_release(trusted_signer, stream, signature, *, kind, artifact, release):
    """Verify exact supplied bytes; caller must load the same immutable artifact."""
    if not isinstance(trusted_signer, MLDSA87PublicKey):
        raise Rejected("pinned ML-DSA-87 public key required")
    if not isinstance(signature, bytes) or len(signature) != 4627:
        raise Rejected("invalid release signature")
    body = manifest(stream, kind=kind, artifact=artifact, release=release)
    try:
        trusted_signer.verify(signature, body, context=RELEASE_CONTEXT)
    except (InvalidSignature, ValueError) as exc:
        raise Rejected("release verification failed") from exc
    return json.loads(body)


def selftest():
    """Ephemeral keys and synthetic bytes only. Does not touch user files."""
    from io import BytesIO

    recipient, signer = MLKEM1024PrivateKey.generate(), MLDSA87PrivateKey.generate()
    trusted = signer.public_key()
    metadata = dict(kind="rsi-checkpoint", artifact="synthetic-demo", release="v1")
    payload = b"AEGIS synthetic training artifact"
    ct, sig = seal(recipient.public_key(), signer, payload, **metadata)
    if open_message(recipient, trusted, ct, sig, **metadata) != payload:
        raise Rejected("roundtrip failed")
    for bad in (ct[:-1] + bytes([ct[-1] ^ 1]),):
        try:
            open_message(recipient, trusted, bad, sig, **metadata)
        except Rejected:
            pass
        else:
            raise Rejected("tamper test failed")
    release_sig = sign_release(signer, BytesIO(payload), **metadata)
    verify_release(trusted, BytesIO(payload), release_sig, **metadata)
    try:
        verify_release(trusted, BytesIO(payload + b"x"), release_sig, **metadata)
    except Rejected:
        pass
    else:
        raise Rejected("manifest tamper test failed")
    return {"profile": PROFILE, "suite": SUITE, "selftest": "passed",
            "synthetic": True, "os_encryption_active": False, "automatic_promotion": False}
