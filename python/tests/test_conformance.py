import unittest
from pathlib import Path

from xun import XunError, decode, encode

CONFORMANCE_DIR = Path(__file__).resolve().parents[2] / "testdata" / "conformance"


class TestConformance(unittest.TestCase):
    def test_valid_fixtures_round_trip(self):
        files = sorted((CONFORMANCE_DIR / "valid").glob("*.xun"))
        self.assertGreater(len(files), 0)
        for path in files:
            with self.subTest(fixture=path.name):
                src = path.read_text(encoding="utf-8")
                doc = decode(src)
                encoded = encode(doc)
                reparsed = decode(encoded)
                self.assertEqual(reparsed, doc)

    def test_invalid_fixtures_fail(self):
        files = sorted((CONFORMANCE_DIR / "invalid").glob("*.xun"))
        self.assertGreater(len(files), 0)
        for path in files:
            with self.subTest(fixture=path.name):
                src = path.read_text(encoding="utf-8")
                with self.assertRaises(XunError):
                    decode(src)


if __name__ == "__main__":
    unittest.main()
