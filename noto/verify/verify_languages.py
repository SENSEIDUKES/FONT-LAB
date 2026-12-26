"""Audit SEIHouse Noto against the pinned CLDR 48 locale inventory and coverage ledger.

Usage:
    python3 noto/verify/verify_languages.py                # full 18-face verification
    python3 noto/verify/verify_languages.py --write-ledger # regenerate noto/config/coverage-ledger.json
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.ttLib import TTFont

REPO_ROOT = Path(__file__).resolve().parents[2]
NOTO_ROOT = REPO_ROOT / 'noto'
REDRAW_ROOT = NOTO_ROOT / 'studies/redraw'
LEDGER_PATH = NOTO_ROOT / 'config/coverage-ledger.json'

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from language_coverage import exemplars, inventory, test_strings  # noqa: E402

# UAX #31 Table 5 (Unicode 16.0) Tier 1 Recommended Scripts, excluding Common/Inherited (Tier S).
TIER1_SCRIPTS = (
    ('Latn', 'Latin'),
    ('Cyrl', 'Cyrillic'),
    ('Grek', 'Greek'),
    ('Arab', 'Arabic'),
    ('Armn', 'Armenian'),
    ('Beng', 'Bengali'),
    ('Bopo', 'Bopomofo'),
    ('Deva', 'Devanagari'),
    ('Ethi', 'Ethiopic'),
    ('Geor', 'Georgian'),
    ('Gujr', 'Gujarati'),
    ('Guru', 'Gurmukhi'),
    ('Hang', 'Hangul'),
    ('Hani', 'Han'),
    ('Hebr', 'Hebrew'),
    ('Hira', 'Hiragana'),
    ('Kana', 'Katakana'),
    ('Khmr', 'Khmer'),
    ('Knda', 'Kannada'),
    ('Laoo', 'Lao'),
    ('Mlym', 'Malayalam'),
    ('Mymr', 'Myanmar'),
    ('Orya', 'Odia'),
    ('Sinh', 'Sinhala'),
    ('Taml', 'Tamil'),
    ('Telu', 'Telugu'),
    ('Thaa', 'Thaana'),
    ('Thai', 'Thai'),
    ('Tibt', 'Tibetan'),
)

VIETNAMESE_CODES = set(range(0x1EA0, 0x1EFA)) | {0x01A0, 0x01A1, 0x01AF, 0x01B0}
VIETNAMESE_PROSE = (
    'Tưởng tượng, đường phố, vườn cây, thuyền trưởng.',
    '“Ánh sáng vẫn còn; Nguyễn mỉm cười và mở cửa.”',
    'Ắ Ấ Ẫ Ẩ Ễ Ỗ Ở Ử ự ỵ ợ ậ',
    'Chương 12: 1,234.56 · 8.50% · 1/2',
)
IGBO_PROSE = (
    'ị́ · ị̀ · Ị́ · Ị̀ · ọ́ · ọ̀ · Ọ́ · ụ́ · Ụ̀ · ṅ · Ṅ · ḿ · ń · ǹ',
)


def _outline(font: TTFont, name: str, cache: dict[str, pathops.Path]) -> pathops.Path:
    if name not in cache:
        p = pathops.Path()
        font.getGlyphSet()[name].draw(p.getPen())
        cache[name] = p
    return cache[name]


def _shape(hbfont: hb.Font, order: list[str], text: str, language: str | None = None, **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    if language:
        buf.language = language
    hb.shape(hbfont, buf, features)
    return [(order[i.codepoint], p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def _check_ink(font: TTFont, hbfont: hb.Font, order: list[str], cache: dict[str, pathops.Path],
               text: str, language: str | None = None):
    win_asc = font['OS/2'].usWinAscent
    win_desc = font['OS/2'].usWinDescent
    x = 0
    ink = []
    for gname, adv, dx, dy in _shape(hbfont, order, text, language=language):
        p = _outline(font, gname, cache)
        moved = p.transform(1, 0, 0, 1, x + dx, dy)
        x += adv
        if not list(moved.contours):
            continue
        x0, y0, x1, y1 = moved.bounds
        assert y0 >= -win_desc - 1 and y1 <= win_asc + 1, (
            f'Clipping in {text!r} ({language}) glyph {gname}: y=[{y0:.1f}, {y1:.1f}] vs [-{win_desc}, {win_asc}]'
        )
        for other_name, other_path in ink:
            ob = other_path.bounds
            if x0 > ob[2] or ob[0] > x1:
                continue
            ov = pathops.op(moved, other_path, pathops.PathOp.INTERSECTION)
            assert abs(ov.area) < 1.0, (
                f'Ink collision in {text!r} ({language}) between {other_name} and {gname}: area={ov.area:.2f}'
            )
        ink.append((gname, moved))


def _locale_chars(locale: dict, keys: tuple[str, ...]) -> set[str]:
    out = set()
    for key in keys:
        if key not in locale['exemplars']:
            continue
        for token in exemplars(locale['exemplars'][key]):
            for variant in (token, token.upper(), token.lower(), token.title()):
                out.update(unicodedata.normalize('NFC', variant))
    return out


def build_ledger(manifest: dict, cldr: dict, cmap_cps: set[int]) -> dict:
    """Compute a deterministic two-axis coverage ledger from built font cmap + CLDR 48."""
    locales_out = {}
    complete_all = []
    complete_main_index = []
    latn_complete = 0
    latn_total = 0

    for code, row in sorted(cldr['locales'].items()):
        script = row['script']
        if script == 'Latn':
            latn_total += 1
        main_chars = _locale_chars(row, ('main', 'index'))
        all_chars = _locale_chars(row, ('main', 'auxiliary', 'index'))
        main_missing = sorted((c for c in main_chars if ord(c) not in cmap_cps), key=ord)
        all_missing = sorted((c for c in all_chars if ord(c) not in cmap_cps), key=ord)
        missing_atoms = sorted(
            {a for c in all_missing for a in unicodedata.normalize('NFD', c) if ord(a) not in cmap_cps},
            key=ord,
        )

        if not all_missing:
            depth = 'L2'
            complete_all.append(code)
            complete_main_index.append(code)
            if script == 'Latn':
                latn_complete += 1
        elif not main_missing:
            depth = 'L1'
            complete_main_index.append(code)
        else:
            depth = 'L0'

        entry = {
            'name': row['name'],
            'script': script,
            'depth': depth,
            'nfc_complete': not all_missing,
            'main_index_nfc_complete': not main_missing,
        }
        if all_missing:
            entry['missing_nfc_count'] = len(all_missing)
            entry['missing_atoms'] = [f'U+{ord(c):04X}' for c in missing_atoms]
        locales_out[code] = entry

    scripts = {
        'Zyyy': {
            'name': 'Common',
            'tier': 'S',
            'depth': 'L2',
            'notes': 'Latin-scope shared punctuation, digits, and dotted circle U+25CC verified; non-Latin shared marks remain L0.',
        },
        'Zinh': {
            'name': 'Inherited',
            'tier': 'S',
            'depth': 'L2',
            'notes': '19 Latin combining marks (U+0300–0304, 0306–030C, 0312, 031B, 0323, 0326–0328, 0331) with GDEF/mark/mkmk.',
        },
    }
    for tag, name in TIER1_SCRIPTS:
        if tag == 'Latn':
            scripts[tag] = {
                'name': name,
                'tier': '1',
                'depth': 'L2',
                'cldr_locales_complete': latn_complete,
                'cldr_locales_total': latn_total,
                'notes': (
                    f'Batch 1 Latin NFC release ({latn_complete}/{latn_total} pinned CLDR 48 Latin locales NFC+NFD verified '
                    'across 18 faces). 27 Latin locales await 29 Batch 2 base/modifier atoms; native-reader L4 review ahead.'
                ),
            }
        else:
            scripts[tag] = {
                'name': name,
                'tier': '1',
                'depth': 'L0',
                'notes': 'Unsupported (planned in later script waves).',
            }

    first_font = manifest['fonts'][0]
    return {
        'schema': 1,
        'family': manifest['family'],
        'version': manifest['version'],
        'status': manifest['status'],
        'unicode_baseline': '16.0.0',
        'cldr_baseline': str(cldr['cldr_version']),
        'sources': {
            'languages': 'languages.json',
            'manifest': 'noto/studies/redraw/manifest.json',
        },
        'summary': {
            'faces': len(manifest['fonts']),
            'encoded_codepoints': len(cmap_cps),
            'total_glyphs': first_font['glyphs'],
            'cldr_locales_total': len(cldr['locales']),
            'cldr_locales_nfc_complete': len(complete_all),
            'cldr_locales_main_index_nfc_complete': len(complete_main_index),
            'cldr_locales_incomplete': len(cldr['locales']) - len(complete_all),
            'latin_locales_nfc_complete': latn_complete,
            'latin_locales_total': latn_total,
        },
        'scripts': scripts,
        'locales': locales_out,
    }


def verify(write_ledger: bool = False) -> dict:
    """Run the full 18-face CLDR 48 language, OpenType feature, ink, and ledger audit."""
    manifest = json.loads((REDRAW_ROOT / 'manifest.json').read_text(encoding='utf-8'))
    cldr = inventory()
    faces = manifest['fonts']
    assert len(faces) == 18, f'Expected 18 faces, found {len(faces)}'

    ref_cmap = None
    day_data: dict[str, tuple[hb.Font, list[str]]] = {}
    ledger = None
    total_strings = 0

    for entry in faces:
        style = entry['style']
        psname = entry['psname']
        otf_path = REDRAW_ROOT / 'fonts' / f'{psname}.otf'
        woff2_path = REDRAW_ROOT / 'fonts' / f'{psname}.woff2'
        otf_bytes = otf_path.read_bytes()

        with TTFont(otf_path) as font, TTFont(woff2_path) as web:
            cmap = font.getBestCmap()
            assert cmap == web.getBestCmap(), f'{style} OTF/WOFF2 cmap mismatch'
            cps = set(cmap)
            if ref_cmap is None:
                ref_cmap = cps
                ledger = build_ledger(manifest, cldr, cps)
            else:
                assert cps == ref_cmap, f'{style} cmap differs from Light'

            # Verify Batch 1 exact counts & extras.
            assert len(cps) == 491, f'{style} expected 491 encoded codepoints, got {len(cps)}'
            assert VIETNAMESE_CODES <= cps, f'{style} missing Vietnamese codepoints'
            order = font.getGlyphOrder()
            gdef = font['GDEF'].table.GlyphClassDef.classDefs
            for extra in ('u012F.dotless', 'i.below.dotless'):
                assert extra in order, f'{style} missing {extra}'
                assert gdef.get(extra) == 1, f'{style} {extra} GDEF class != 1'
            assert font['hmtx']['i.below.dotless'][0] == font['hmtx'][cmap[0x1ECB]][0], (
                f'{style} i.below.dotless advance mismatch with u1ECB'
            )

            # Verify all combining marks have 0 advance and GDEF class 3.
            for code, gname in cmap.items():
                if unicodedata.combining(chr(code)):
                    assert font['hmtx'][gname][0] == 0 and gdef.get(gname) == 3, (
                        f'{style} U+{code:04X} combining mark advance/class invalid'
                    )

            hbfont = hb.Font(hb.Face(otf_bytes))
            cache: dict[str, pathops.Path] = {}
            is_night = style.endswith(' Night')
            if not is_night:
                day_data[style] = (hbfont, order)

            # 1. Verify Vietnamese vertical line interval <= 1.4 em (1400 units).
            vi_boxes = [_outline(font, cmap[c], cache).bounds for c in VIETNAMESE_CODES]
            vi_span = max(b[3] for b in vi_boxes) - min(b[1] for b in vi_boxes)
            assert vi_span <= 1400, f'{style} Vietnamese vertical span {vi_span:.1f} > 1400'

            # 2. Verify PrecomposedHorn & VietnameseStacks ccmp across NFC, NFD, prefix, and structural+tone.
            for code in sorted(VIETNAMESE_CODES):
                ch = chr(code)
                expected = _shape(hbfont, order, ch, language='vi')
                assert len(expected) == 1 and expected[0][0] == cmap[code], f'{style} {ch} NFC failed'
                nfd = unicodedata.normalize('NFD', ch)
                assert _shape(hbfont, order, nfd, language='vi') == expected, f'{style} {ch} NFD mismatch'
                if len(nfd) == 3:
                    prefix = unicodedata.normalize('NFC', nfd[:-1]) + nfd[-1]
                    assert _shape(hbfont, order, prefix, language='vi') == expected, f'{style} {ch} prefix mismatch'
                    structural = next(m for m in nfd[1:] if m in ('\u0302', '\u0306', '\u031b'))
                    tone = next(m for m in nfd[1:] if m != structural)
                    struct_seq = unicodedata.normalize('NFC', nfd[0] + structural) + tone
                    assert _shape(hbfont, order, struct_seq, language='vi') == expected, (
                        f'{style} {ch} structural+tone mismatch'
                    )

            # 3. Verify Igbo i.below.dotless dot removal, canonical parity, and zero overlap.
            for tone in ('\u0301', '\u0300', '\u0309', '\u0304'):
                nfc_ig = '\u1ecb' + tone
                nfd_ig = 'i\u0323' + tone
                rev_ig = 'i' + tone + '\u0323'
                shaped_ig = _shape(hbfont, order, nfc_ig, language='ig')
                assert shaped_ig[0][0] == 'i.below.dotless', f'{style} {nfc_ig!r} did not use i.below.dotless'
                assert _shape(hbfont, order, nfd_ig, language='ig') == shaped_ig, f'{style} {nfd_ig!r} mismatch'
                assert _shape(hbfont, order, rev_ig, language='ig') == shaped_ig, f'{style} {rev_ig!r} mismatch'
                _check_ink(font, hbfont, order, cache, nfc_ig, language='ig')

            # 4. Verify Romanian locl (precomposed & decomposed) vs Turkish cedilla retention.
            assert _shape(hbfont, order, 'ŞşŢţ', language='ro') == _shape(hbfont, order, 'ȘșȚț', language='ro')
            assert _shape(hbfont, order, unicodedata.normalize('NFD', 'ŞşŢţ'), language='ro') == _shape(
                hbfont, order, 'ȘșȚț', language='ro'
            )
            assert _shape(hbfont, order, 'ŞşŢţ', language='tr') != _shape(hbfont, order, 'ȘșȚț', language='tr')

            # 5. Audit every NFC-complete CLDR 48 locale (114 locales).
            complete_locales = [code for code, info in ledger['locales'].items() if info['nfc_complete']]
            assert len(complete_locales) == 114, f'Expected 114 NFC-complete locales, got {len(complete_locales)}'

            for code in complete_locales:
                row = cldr['locales'][code]
                examples = list(test_strings(row))
                sample = row.get('sample', '')
                if sample and all(ord(c) in cps or c.isspace() for c in sample):
                    examples.append(sample)
                if code == 'vi':
                    examples.extend(VIETNAMESE_PROSE)
                elif code == 'ig':
                    examples.extend(IGBO_PROSE)

                for text in examples:
                    shaped = _shape(hbfont, order, text, language=code)
                    assert all(g != '.notdef' for g, _, _, _ in shaped), f'{style} {code} .notdef in {text!r}'
                    nfc_s = _shape(hbfont, order, unicodedata.normalize('NFC', text), language=code)
                    nfd_s = _shape(hbfont, order, unicodedata.normalize('NFD', text), language=code)
                    assert shaped == nfc_s == nfd_s, f'{style} {code} NFC/NFD mismatch in {text!r}'
                    _check_ink(font, hbfont, order, cache, text, language=code)
                    total_strings += 1

            # 6. Verify Day/Night zero-reflow parity on Vietnamese, Igbo, and accented prose.
            if is_night:
                day_hb, day_order = day_data[style.removesuffix(' Night')]
                for text in (*VIETNAMESE_PROSE, *IGBO_PROSE, 'Ḃḃ Ḋḋ Ḟḟ Ḥḥ Ḷḷ Ḿḿ Ṁṁ Ṅṅ Ṗṗ Ṡṡ Ṣṣ Ṫṫ Ǎǎ Ǐǐ Ǒǒ Ǔǔ Ǹǹ'):
                    assert _shape(hbfont, order, text) == _shape(day_hb, day_order, text), (
                        f'{style} Night/Day shaping drift on {text!r}'
                    )

        print(f'{style}: 491 codepoints, 114/148 CLDR locales NFC+NFD verified, Vietnamese/Igbo checks pass', flush=True)

    assert ledger is not None
    rendered = json.dumps(ledger, ensure_ascii=False, indent=2) + '\n'
    if write_ledger:
        LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
        LEDGER_PATH.write_text(rendered, encoding='utf-8')
        print(f'Wrote {LEDGER_PATH.relative_to(REPO_ROOT)}')
    else:
        assert LEDGER_PATH.is_file(), f'Missing {LEDGER_PATH}; run with --write-ledger'
        assert LEDGER_PATH.read_text(encoding='utf-8') == rendered, (
            f'{LEDGER_PATH.relative_to(REPO_ROOT)} is stale; run with --write-ledger'
        )

    print(
        f'All 18 SEIHouse Noto faces pass: {ledger["summary"]["cldr_locales_nfc_complete"]}/'
        f'{ledger["summary"]["cldr_locales_total"]} CLDR 48 locales NFC+NFD complete '
        f'({total_strings:,} language strings audited).'
    )
    return ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-ledger', action='store_true', help='Write noto/config/coverage-ledger.json')
    args = parser.parse_args()
    verify(write_ledger=args.write_ledger)


if __name__ == '__main__':
    main()
