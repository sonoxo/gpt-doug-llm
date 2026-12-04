import json

import pytest

pytest.importorskip("cryptography")

from eden import EdenError, MAX_MESSAGE, export_key, generate_key, import_key, rotate, seal, unseal  # noqa: E402


def test_round_trip_and_randomization():
    key = generate_key()
    assert import_key(export_key(key)) == key
    for data in (b"", b"private\x00message", bytes(range(256))):
        a = seal(key, data, context="MAX:memory")
        b = seal(key, data, context="MAX:memory")
        assert a != b
        assert unseal(key, a, context="MAX:memory") == data


def test_wrong_context_and_key():
    key = generate_key()
    envelope = seal(key, b"secret", context="agent-A")
    with pytest.raises(EdenError):
        unseal(key, envelope, context="agent-B")
    with pytest.raises(EdenError):
        unseal(generate_key(), envelope, context="agent-A")


@pytest.mark.parametrize("field", ["ct", "nonce", "salt", "kid", "suite", "v"])
def test_tamper(field):
    key = generate_key()
    obj = json.loads(seal(key, b"secret", context="test"))
    if field in {"ct", "nonce", "salt"}:
        obj[field] = ("A" if obj[field][0] != "A" else "B") + obj[field][1:]
    else:
        obj[field] = "invalid"
    with pytest.raises(EdenError):
        unseal(key, json.dumps(obj), context="test")


def test_rotation():
    old, new = generate_key(), generate_key()
    original = seal(old, b"payload", context="test")
    rotated = rotate(old, new, original, context="test")
    assert unseal(new, rotated, context="test") == b"payload"
    with pytest.raises(EdenError):
        unseal(old, rotated, context="test")
    with pytest.raises(EdenError):
        rotate(old, old, original, context="test")


def test_malformed_and_bounds():
    key = generate_key()
    for bad in ("", "[]", '{"v":1,"v":1}', '{"v":true}', "x" * (2 * MAX_MESSAGE + 1)):
        with pytest.raises(EdenError):
            unseal(key, bad, context="test")
    with pytest.raises(EdenError):
        seal(key, b"x" * (MAX_MESSAGE + 1), context="test")
    with pytest.raises(EdenError):
        seal(key, b"x", context="")
    with pytest.raises(EdenError):
        import_key("not a key")


def test_status_no_secrets(capsys):
    from eden.cli import main

    assert main(["status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["automatic_encryption"] is False
