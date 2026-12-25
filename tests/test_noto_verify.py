"""Unit tests for noto.verify and noto/config/coverage-ledger.json."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from noto.verify import LEDGER_PATH, build_ledger, load_ledger, verify


class NotoVerifyTests(unittest.TestCase):
    def test_checked_in_coverage_ledger_matches_generated_ledger_and_passes_verify(self):
        checked_in = load_ledger()
        generated = build_ledger()
        self.assertEqual(checked_in, generated)
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / 'noto-verify.json'
            report = verify(report_path=report_path)
            self.assertEqual(json.loads(report_path.read_text(encoding='utf-8')), report)
        self.assertEqual(report['faces_verified'], 18)
        self.assertEqual(report['encoded_codepoints'], 491)
        self.assertEqual(report['glyphs_per_face'], 494)
        self.assertEqual(report['batch_1_added_codepoints'], 126)
        self.assertEqual(report['pinned_locales_total'], 148)
        self.assertEqual(report['nfc_complete_locales'], 114)
        self.assertEqual(report['nfd_complete_locales'], 114)
        self.assertEqual(report['incomplete_locales'], 34)
        self.assertTrue(report['existing_latin_bases_nfc_complete'])

    def test_verify_rejects_overclaimed_depth_omitted_script_or_false_locale_status(self):
        base = load_ledger(LEDGER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / 'bad-ledger.json'

            # 1. Overclaiming L4 without device_matrix / native_review must fail.
            overclaimed = copy.deepcopy(base)
            overclaimed['scripts']['Latn']['depth'] = 'L4'
            overclaimed['summary']['scripts_by_depth']['L2'] = 0
            overclaimed['summary']['scripts_by_depth']['L4'] = 1
            bad_path.write_text(json.dumps(overclaimed), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(ledger_path=bad_path)

            # 2. Silently omitting an unsupported Unicode script must fail.
            omitted = copy.deepcopy(base)
            del omitted['scripts']['Arab']
            bad_path.write_text(json.dumps(omitted), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(ledger_path=bad_path)

            # 3. Claiming an incomplete locale (e.g. Hausa) is NFC-complete must fail.
            false_locale = copy.deepcopy(base)
            false_locale['locales']['ha']['nfc_complete'] = True
            bad_path.write_text(json.dumps(false_locale), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(ledger_path=bad_path)


if __name__ == '__main__':
    unittest.main()
