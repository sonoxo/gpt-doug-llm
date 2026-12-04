import json

import pytest

from eden import EdenError

pq = pytest.importorskip("eden.pq")


@pytest.fixture
def keys():
    recipient, signer = pq.generate_recipient(), pq.generate_signer()
    return recipient, signer, pq.public_pair(recipient), pq.public_pair(signer)


def test_roundtrip(keys):
    recipient, signer, public, trusted = keys
    for payload in (b"", b"private\x00data", bytes(range(256))):
        a = pq.seal(public, signer, payload, context="MAX:test")
        b = pq.seal(public, signer, payload, context="MAX:test")
        assert a != b
        assert pq.unseal(recipient, trusted, a, context="MAX:test") == payload


@pytest.mark.parametrize("field", ["ct", "pq_sig", "classical_sig", "suite", "v"])
def test_tampering(keys, field):
    recipient, signer, public, trusted = keys
    obj = json.loads(pq.seal(public, signer, b"message", context="test"))
    if field in {"ct", "pq_sig", "classical_sig"}:
        obj[field] = ("A" if obj[field][0] != "A" else "B") + obj[field][1:]
    else:
        obj[field] = "downgrade"
    with pytest.raises(EdenError):
        pq.unseal(recipient, trusted, json.dumps(obj), context="test")


def test_wrong_identity_and_context(keys):
    recipient, signer, public, trusted = keys
    envelope = pq.seal(public, signer, b"x", context="test")
    for target, sender, ctx in (
        (pq.generate_recipient(), trusted, "test"),
        (recipient, pq.public_pair(pq.generate_signer()), "test"),
        (recipient, trusted, "other"),
        (recipient, (trusted[0], pq.generate_signer()[1].public_key()), "test"),
        (recipient, (pq.generate_signer()[0].public_key(), trusted[1]), "test"),
    ):
        with pytest.raises(EdenError):
            pq.unseal(target, sender, envelope, context=ctx)


def test_artifact_signatures(keys):
    _, signer, _, trusted = keys
    sig = pq.sign_artifact(signer, b"artifact", context="release")
    pq.verify_artifact(trusted, b"artifact", sig, context="release")
    for data, ctx, signatures in (
        (b"modified", "release", sig),
        (b"artifact", "other", sig),
        (b"artifact", "release", (sig[0], bytes(64))),
        (b"artifact", "release", (bytes(3309), sig[1])),
    ):
        with pytest.raises(EdenError):
            pq.verify_artifact(trusted, data, signatures, context=ctx)


def test_invalid_wire(keys):
    recipient, signer, public, trusted = keys
    obj = json.loads(pq.seal(public, signer, b"x", context="test"))
    del obj["classical_sig"]
    for bad in (json.dumps(obj), '{"v":1,"v":1}', "[]", "x" * (2 * pq.MAX_MESSAGE + 1)):
        with pytest.raises(EdenError):
            pq.unseal(recipient, trusted, bad, context="test")


def test_selftest():
    assert pq.selftest()["selftest"] == "passed"
