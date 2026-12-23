import unittest
from io import BytesIO

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA87PrivateKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey

from eden_aegis import Rejected, MAX_MESSAGE, open_message, seal, selftest, sign_release, verify_release


class TestAegis(unittest.TestCase):
    def setUp(self):
        self.recipient = MLKEM1024PrivateKey.generate()
        self.signer = MLDSA87PrivateKey.generate()
        self.meta = dict(kind="llm-weights", artifact="test", release="v1")

    def test_selftest(self):
        self.assertEqual(selftest()["selftest"], "passed")

    def test_message(self):
        data = b"model"
        a, sig = seal(self.recipient.public_key(), self.signer, data, **self.meta)
        b, _ = seal(self.recipient.public_key(), self.signer, data, **self.meta)
        self.assertNotEqual(a, b)
        self.assertEqual(open_message(self.recipient, self.signer.public_key(), a, sig, **self.meta), data)
        for recipient, signer, ct, signature, metadata in [
            (MLKEM1024PrivateKey.generate(), self.signer.public_key(), a, sig, self.meta),
            (self.recipient, MLDSA87PrivateKey.generate().public_key(), a, sig, self.meta),
            (self.recipient, self.signer.public_key(), a[:-1]+bytes([a[-1]^1]), sig, self.meta),
            (self.recipient, self.signer.public_key(), a, bytes(4627), self.meta),
            (self.recipient, self.signer.public_key(), a, sig, {**self.meta, "release":"v2"}),
        ]:
            with self.assertRaises(Rejected):
                open_message(recipient, signer, ct, signature, **metadata)

    def test_manifest(self):
        data = b"model" * 300000
        signature = sign_release(self.signer, BytesIO(data), **self.meta)
        trusted = self.signer.public_key()
        self.assertEqual(verify_release(trusted, BytesIO(data), signature, **self.meta)["size"], len(data))
        for value, meta in [(data+b"!", self.meta), (data, {**self.meta,"kind":"os-image"}),
                            (data, {**self.meta,"release":"v2"})]:
            with self.assertRaises(Rejected):
                verify_release(trusted, BytesIO(value), signature, **meta)

    def test_bounds_and_context(self):
        with self.assertRaises(Rejected):
            seal(self.recipient.public_key(), self.signer, b"x"*(MAX_MESSAGE+1), **self.meta)
        with self.assertRaises(Rejected):
            seal(self.recipient.public_key(), self.signer, b"x", **{**self.meta,"artifact":"../bad"})
