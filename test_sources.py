import unittest
from sources import clean_html, normalized_iso

class Tests(unittest.TestCase):
    def test_clean_html(self):
        self.assertEqual(clean_html("<p>Hello <strong>world</strong></p>"), "Hello world")
    def test_date(self):
        self.assertTrue(normalized_iso("Mon, 17 Aug 2026 10:00:00 +0000").startswith("2026-08-17T10:00:00"))

if __name__ == "__main__":
    unittest.main()
