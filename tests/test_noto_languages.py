"""Unittest gate wrapping noto/verify/verify_languages.py for SEIHouse Noto."""
import unittest

from noto.verify.verify_languages import verify


class NotoLanguageCompatibilityTests(unittest.TestCase):
    """Audit all 18 SEIHouse Noto faces against CLDR 48 (languages.json) and coverage-ledger.json."""

    def test_cldr_coverage_vietnamese_igbo_and_ledger(self):
        ledger = verify(write_ledger=False)
        self.assertEqual(ledger['summary']['encoded_codepoints'], 491)
        self.assertEqual(ledger['summary']['cldr_locales_nfc_complete'], 114)
        self.assertEqual(ledger['summary']['cldr_locales_main_index_nfc_complete'], 115)
        self.assertEqual(ledger['summary']['cldr_locales_total'], 148)
        self.assertEqual(ledger['scripts']['Latn']['depth'], 'L2')
        self.assertEqual(ledger['scripts']['Cyrl']['depth'], 'L0')
        self.assertEqual(ledger['scripts']['Grek']['depth'], 'L0')


if __name__ == '__main__':
    unittest.main()
