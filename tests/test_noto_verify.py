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
        self.assertEqual(report['encoded_codepoints'], 687)
        self.assertEqual(report['glyphs_per_face'], 698)
        self.assertEqual(report['batch_1_added_codepoints'], 126)
        self.assertEqual(report['batch_2_added_codepoints'], 29)
        self.assertEqual(report['batch_3_added_codepoints'], 167)
        self.assertEqual(report['pinned_locales_total'], 148)
        self.assertEqual(report['nfc_complete_locales'], 148)
        self.assertEqual(report['nfd_complete_locales'], 148)
        self.assertEqual(report['incomplete_locales'], 0)
        self.assertTrue(report['existing_latin_bases_nfc_complete'])
        self.assertTrue(report['latin_cldr_locales_complete'])
        self.assertTrue(report['all_pinned_cldr_locales_complete'])

    def test_verify_rejects_overclaimed_depth_omitted_script_or_false_locale_status(self):
        base = load_ledger(LEDGER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / 'bad-ledger.json'

            # 1. Overclaiming L4 without device_matrix / native_review must fail.
            overclaimed = copy.deepcopy(base)
            overclaimed['scripts']['Latn']['depth'] = 'L4'
            overclaimed['summary']['scripts_by_depth']['L2'] = 2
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

            # 3. Claiming an unimplemented script (e.g. Arabic) is L2 or misreporting a locale fails.
            false_script = copy.deepcopy(base)
            false_script['scripts']['Arab']['depth'] = 'L2'
            false_script['summary']['scripts_by_depth']['L2'] = 4
            false_script['summary']['scripts_by_depth']['L0'] -= 1
            bad_path.write_text(json.dumps(false_script), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(ledger_path=bad_path)

            false_locale = copy.deepcopy(base)
            false_locale['locales']['ru']['nfc_complete'] = False
            bad_path.write_text(json.dumps(false_locale), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(ledger_path=bad_path)

            # 4. Replacing one style with a duplicate valid style in manifest.json must fail.
            from noto.verify import MANIFEST_PATH
            bad_manifest = copy.deepcopy(json.loads(MANIFEST_PATH.read_text(encoding='utf-8')))
            reg_night = next(f for f in bad_manifest['fonts'] if f['style'] == 'Regular Night')
            for i, f in enumerate(bad_manifest['fonts']):
                if f['style'] == 'Light Night':
                    bad_manifest['fonts'][i] = copy.deepcopy(reg_night)
                    break
            bad_manifest_path = Path(tmp) / 'bad-manifest.json'
            bad_manifest_path.write_text(json.dumps(bad_manifest), encoding='utf-8')
            with self.assertRaises(AssertionError):
                verify(manifest_path=bad_manifest_path)

    def test_missing_ink_detects_same_winding_overlaps(self):
        import pathops
        from noto.verify.coverage import missing_ink

        overlapping = pathops.Path()
        pen = overlapping.getPen()
        for x0 in (0, 5):
            pen.moveTo((x0, 0))
            pen.lineTo((x0 + 10, 0))
            pen.lineTo((x0 + 10, 10))
            pen.lineTo((x0, 10))
            pen.closePath()
        self.assertAlmostEqual(missing_ink(overlapping), 50.0, delta=0.1)

        clean = pathops.simplify(overlapping, fix_winding=True)
        self.assertAlmostEqual(missing_ink(clean), 0.0, delta=0.01)


if __name__ == '__main__':
    unittest.main()
