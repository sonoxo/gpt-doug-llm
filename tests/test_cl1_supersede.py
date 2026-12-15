import unittest

from cl1_supersede import demo, parse, summarize


class TestSupersede(unittest.TestCase):
    def test_demo(self):
        result = summarize(demo())
        self.assertEqual(result["review_required"], 1)
        self.assertFalse(result["automatic_promotion"])
        self.assertFalse(result["records"][0]["evidence_verified"])
        self.assertEqual(result["records"][1]["decision"], "INSUFFICIENT_SEPARATION")

    def test_regression(self):
        data = demo()
        data[0]["candidate_samples"][0]["regressions"] = 1
        self.assertEqual(summarize(data)["records"][0]["decision"], "REJECT_SECURITY_OR_REGRESSION")

    def test_unstable(self):
        data = demo()
        data[0]["candidate_samples"][0]["quality"] = .9
        self.assertEqual(summarize(data)["records"][0]["decision"], "REJECT_UNSTABLE")

    def test_invalid(self):
        data = demo()
        data[0]["candidate_samples"][0]["quality"] = True
        with self.assertRaises(ValueError):
            summarize(data)
        with self.assertRaises(ValueError):
            summarize(demo()+demo())
        with self.assertRaises(ValueError):
            parse(b'{"a":1,"a":2}')

    def test_no_comparison_duplicate(self):
        data = demo()
        data[1]["candidate_sha256"] = data[0]["candidate_sha256"]
        with self.assertRaises(ValueError):
            summarize(data)
