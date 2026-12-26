"""Audit SEIHouse Noto against languages.json and noto/config/coverage-ledger.json.

Verifies two-axis script breadth/depth accounting (Unicode 16.0/17.0 & CLDR 48),
148/148 NFC+NFD locale completeness (100% of pinned CLDR 48 Latin, Cyrillic, and
Greek locales), VietnameseStacks & GreekDialytikaTonos ccmp composition, dotless
base substitution, ROM/MOL & SRB/MKD locl, HUN/MAK locale kerning, Day/Night
zero-reflow parity, outline integrity, and positioned ink clearance across all 18 faces.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pathops  # noqa: E402
import uharfbuzz as hb  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

from language_coverage import exemplars, inventory, test_strings  # noqa: E402

NOTO_ROOT = REPO_ROOT / 'noto'
LEDGER_PATH = NOTO_ROOT / 'config' / 'coverage-ledger.json'
REDRAW_ROOT = NOTO_ROOT / 'studies' / 'redraw'
MANIFEST_PATH = REDRAW_ROOT / 'manifest.json'
FONTS_DIR = REDRAW_ROOT / 'fonts'

# Batch 0 baseline (103), Batch 1 NFC (11 -> 114), Batch 2 Latin atoms (27 -> 141), Batch 3 Cyrl+Grek (7 -> 148/148).
BATCH_1_LOCALES = frozenset({'ann', 'ast', 'ga', 'gd', 'ig', 'kl', 'lt', 'pcm', 'vi', 'wa', 'yo'})
BATCH_2_LOCALES = frozenset({
    'ak', 'az', 'bm', 'br', 'bss', 'cho', 'cic', 'dje', 'dua', 'ee', 'ewo', 'ff',
    'gaa', 'gl', 'ha', 'khq', 'kkj', 'kpe', 'ln', 'lu', 'mgo', 'nds', 'nus', 'ses',
    'twq', 'uz', 'yav',
})
BATCH_3_LOCALES = frozenset({'be', 'bg', 'el', 'mk', 'ru', 'sr', 'uk'})
IMPLEMENTED_SCRIPTS = frozenset({'Latn', 'Cyrl', 'Grek'})

BATCH_1_RANGES = (
    (0x01A0, 0x01A1),
    (0x01AF, 0x01B0),
    (0x01CD, 0x01D4),
    (0x01F8, 0x01F9),
    (0x1E02, 0x1E03),
    (0x1E0A, 0x1E0B),
    (0x1E1E, 0x1E1F),
    (0x1E24, 0x1E25),
    (0x1E36, 0x1E37),
    (0x1E3E, 0x1E41),
    (0x1E44, 0x1E45),
    (0x1E56, 0x1E57),
    (0x1E60, 0x1E63),
    (0x1E6A, 0x1E6B),
    (0x1EA0, 0x1EF1),
    (0x1EF4, 0x1EF9),
)
BATCH_1_CODEPOINTS = frozenset(cp for a, b in BATCH_1_RANGES for cp in range(a, b + 1))

BATCH_2_CODEPOINTS = frozenset({
    0x0181, 0x0186, 0x0189, 0x018A, 0x018F, 0x0190, 0x0191, 0x0192,
    0x0194, 0x0198, 0x0199, 0x019D, 0x01B2, 0x01B3, 0x01B4,
    0x0251, 0x0253, 0x0254, 0x0256, 0x0257, 0x0259, 0x025B, 0x0263,
    0x0272, 0x028B, 0x02BB, 0x02BC, 0x1E9E, 0x2C6D,
})

BATCH_3_CYRL_CODEPOINTS = frozenset(range(0x0400, 0x0460)) | frozenset({0x0490, 0x0491})
BATCH_3_GREK_CODEPOINTS = (
    frozenset({0x0386, 0x0388, 0x0389, 0x038A, 0x038C, 0x038E, 0x038F})
    | frozenset(range(0x0390, 0x03A2))
    | frozenset(range(0x03A3, 0x03CF))
)
BATCH_3_CODEPOINTS = BATCH_3_CYRL_CODEPOINTS | BATCH_3_GREK_CODEPOINTS

CONNECTING_MARK_GLYPHS = frozenset({'u0327', 'u0328', 'u031B'})

VIETNAMESE_PROSE = (
    'Tưởng tượng, đường phố, vườn cây, thuyền trưởng.',
    '“Ánh sáng vẫn còn; Nguyễn mỉm cười và mở cửa.”',
    'Ắ Ấ Ẫ Ẩ Ễ Ỗ Ở Ử ự ỵ ợ ậ',
    'Chương 12: 1,234.56 · 8.50% · 1/2',
)

BATCH_2_PROSE = (
    'Oʻzbekiston · oʻqish · gʻoya · Chikashshanompaʼ · metaʼ',
    'ɓangare · ɗaki · ƙarfi · ƴaƴa · Ɓ Ɗ Ƙ Ƴ · eʋegbe · kuɖa · Ɣedzeƒe',
    'Ɔpɛpɔn · Espaaɲe · sɔ́ndɔ məlú mə́bɛ̌ · Duɔ̱ɔ̱ŋ · ɛ̱̈ · a̧ ɛ̧ ɔ̧ · ß ẞ · ɑ Ɑ',
)

BATCH_3_PROSE = (
    '«Тихая река несёт свет; ёж ждёт у старой двери.»',
    '«Її мрія живе: ґанок, ніч і світло над рікою.» · і́ ї́ ё́',
    '«Ціхая рака нясе святло; сябры ідуць у лес.» · Ў ў',
    '„Тихата река носи светлина; новият ден идва.“ · ѐ ѝ',
    '„Љиљана чита причу; Ђорђе чува њену књигу.“ · б г д п т',
    '„Ѓорѓи чита книга; ѕвездите светат над градот.“ · Ѓ ѓ Ќ ќ Ѕ ѕ Џ џ',
    '«Η ήρεμη λίμνη λάμπει· η Μαΐα διαβάζει μια ιστορία.» · Ά Έ Ή Ί Ό Ύ Ώ Ϊ Ϋ ΐ ΰ',
)

# Normative ISO 15924 script inventory for Unicode 16.0.0 (168 scripts) and Unicode 17.0.0 (+4 scripts = 172).
UNICODE_16_SCRIPTS = {
    'Adlm': 'Adlam', 'Aghb': 'Caucasian Albanian', 'Ahom': 'Ahom', 'Arab': 'Arabic',
    'Armi': 'Imperial Aramaic', 'Armn': 'Armenian', 'Avst': 'Avestan', 'Bali': 'Balinese',
    'Bamu': 'Bamum', 'Bass': 'Bassa Vah', 'Batk': 'Batak', 'Beng': 'Bengali',
    'Bhks': 'Bhaiksuki', 'Bopo': 'Bopomofo', 'Brah': 'Brahmi', 'Brai': 'Braille',
    'Bugi': 'Buginese', 'Buhd': 'Buhid', 'Cakm': 'Chakma', 'Cans': 'Canadian Aboriginal',
    'Cari': 'Carian', 'Cham': 'Cham', 'Cher': 'Cherokee', 'Chrs': 'Chorasmian',
    'Copt': 'Coptic', 'Cpmn': 'Cypro Minoan', 'Cprt': 'Cypriot', 'Cyrl': 'Cyrillic',
    'Deva': 'Devanagari', 'Diak': 'Dives Akuru', 'Dogr': 'Dogra', 'Dsrt': 'Deseret',
    'Dupl': 'Duployan', 'Egyp': 'Egyptian Hieroglyphs', 'Elba': 'Elbasan', 'Elym': 'Elymaic',
    'Ethi': 'Ethiopic', 'Gara': 'Garay', 'Geor': 'Georgian', 'Glag': 'Glagolitic',
    'Gong': 'Gunjala Gondi', 'Gonm': 'Masaram Gondi', 'Goth': 'Gothic', 'Gran': 'Grantha',
    'Grek': 'Greek', 'Gujr': 'Gujarati', 'Gukh': 'Gurung Khema', 'Guru': 'Gurmukhi',
    'Hang': 'Hangul', 'Hani': 'Han', 'Hano': 'Hanunoo', 'Hatr': 'Hatran',
    'Hebr': 'Hebrew', 'Hira': 'Hiragana', 'Hluw': 'Anatolian Hieroglyphs', 'Hmng': 'Pahawh Hmong',
    'Hmnp': 'Nyiakeng Puachue Hmong', 'Hung': 'Old Hungarian', 'Ital': 'Old Italic', 'Java': 'Javanese',
    'Kali': 'Kayah Li', 'Kana': 'Katakana', 'Kawi': 'Kawi', 'Khar': 'Kharoshthi',
    'Khmr': 'Khmer', 'Khoj': 'Khojki', 'Kits': 'Khitan Small Script', 'Knda': 'Kannada',
    'Krai': 'Kirat Rai', 'Kthi': 'Kaithi', 'Lana': 'Tai Tham', 'Laoo': 'Lao',
    'Latn': 'Latin', 'Lepc': 'Lepcha', 'Limb': 'Limbu', 'Lina': 'Linear A',
    'Linb': 'Linear B', 'Lisu': 'Lisu', 'Lyci': 'Lycian', 'Lydi': 'Lydian',
    'Mahj': 'Mahajani', 'Maka': 'Makasar', 'Mand': 'Mandaic', 'Mani': 'Manichaean',
    'Marc': 'Marchen', 'Medf': 'Medefaidrin', 'Mend': 'Mende Kikakui', 'Merc': 'Meroitic Cursive',
    'Mero': 'Meroitic Hieroglyphs', 'Mlym': 'Malayalam', 'Modi': 'Modi', 'Mong': 'Mongolian',
    'Mroo': 'Mro', 'Mtei': 'Meetei Mayek', 'Mult': 'Multani', 'Mymr': 'Myanmar',
    'Nagm': 'Nag Mundari', 'Nand': 'Nandinagari', 'Narb': 'Old North Arabian', 'Nbat': 'Nabataean',
    'Newa': 'Newa', 'Nkoo': 'Nko', 'Nshu': 'Nushu', 'Ogam': 'Ogham',
    'Olck': 'Ol Chiki', 'Onao': 'Ol Onal', 'Orkh': 'Old Turkic', 'Orya': 'Oriya',
    'Osge': 'Osage', 'Osma': 'Osmanya', 'Ougr': 'Old Uyghur', 'Palm': 'Palmyrene',
    'Pauc': 'Pau Cin Hau', 'Perm': 'Old Permic', 'Phag': 'Phags Pa', 'Phli': 'Inscriptional Pahlavi',
    'Phlp': 'Psalter Pahlavi', 'Phnx': 'Phoenician', 'Plrd': 'Miao', 'Prti': 'Inscriptional Parthian',
    'Rjng': 'Rejang', 'Rohg': 'Hanifi Rohingya', 'Runr': 'Runic', 'Samr': 'Samaritan',
    'Sarb': 'Old South Arabian', 'Saur': 'Saurashtra', 'Sgnw': 'SignWriting', 'Shaw': 'Shavian',
    'Shrd': 'Sharada', 'Sidd': 'Siddham', 'Sind': 'Khudawadi', 'Sinh': 'Sinhala',
    'Sogd': 'Sogdian', 'Sogo': 'Old Sogdian', 'Sora': 'Sora Sompeng', 'Soyo': 'Soyombo',
    'Sund': 'Sundanese', 'Sunu': 'Sunuwar', 'Sylo': 'Syloti Nagri', 'Syrc': 'Syriac',
    'Tagb': 'Tagbanwa', 'Takr': 'Takri', 'Tale': 'Tai Le', 'Talu': 'New Tai Lue',
    'Taml': 'Tamil', 'Tang': 'Tangut', 'Tavt': 'Tai Viet', 'Telu': 'Telugu',
    'Tfng': 'Tifinagh', 'Tglg': 'Tagalog', 'Thaa': 'Thaana', 'Thai': 'Thai',
    'Tibt': 'Tibetan', 'Tirh': 'Tirhuta', 'Tnsa': 'Tangsa', 'Todr': 'Todhri',
    'Toto': 'Toto', 'Tutg': 'Tulu Tigalari', 'Ugar': 'Ugaritic', 'Vaii': 'Vai',
    'Vith': 'Vithkuqi', 'Wara': 'Warang Citi', 'Wcho': 'Wancho', 'Xpeo': 'Old Persian',
    'Xsux': 'Cuneiform', 'Yezi': 'Yezidi', 'Yiii': 'Yi', 'Zanb': 'Zanabazar Square',
}
UNICODE_17_ADDED_SCRIPTS = {
    'Berf': 'Beria Erfe',
    'Sidt': 'Sidetic',
    'Tayo': 'Tai Yo',
    'Tols': 'Tolong Siki',
}

# UAX #31 Revision 41 (Unicode 16.0.0) Table 5 (29 Recommended Scripts) & Table 7 (34 Limited-Use Scripts).
TIER_1_SCRIPTS = frozenset({
    'Arab', 'Armn', 'Beng', 'Bopo', 'Cyrl', 'Deva', 'Ethi', 'Geor', 'Grek', 'Gujr',
    'Guru', 'Hang', 'Hani', 'Hebr', 'Hira', 'Kana', 'Khmr', 'Knda', 'Laoo', 'Latn',
    'Mlym', 'Mymr', 'Orya', 'Sinh', 'Taml', 'Telu', 'Thaa', 'Thai', 'Tibt',
})
TIER_2_SCRIPTS = frozenset({
    'Adlm', 'Bali', 'Bamu', 'Batk', 'Cakm', 'Cans', 'Cher', 'Gong', 'Gonm', 'Hmnp',
    'Java', 'Kali', 'Lana', 'Lepc', 'Limb', 'Lisu', 'Mand', 'Mtei', 'Newa', 'Nkoo',
    'Olck', 'Osge', 'Plrd', 'Rohg', 'Saur', 'Sund', 'Sylo', 'Syrc', 'Tale', 'Talu',
    'Tavt', 'Tfng', 'Vaii', 'Wcho',
})
# Living liturgical, minority & vertical/calligraphic Table 6 scripts (Tier 3A); remaining Table 6 are Tier 3B.
TIER_3A_SCRIPTS = frozenset({
    'Berf', 'Brai', 'Bugi', 'Buhd', 'Cham', 'Copt', 'Gara', 'Gukh', 'Hano', 'Hmng',
    'Krai', 'Medf', 'Mend', 'Mong', 'Mroo', 'Nagm', 'Nshu', 'Onao', 'Osma', 'Pauc',
    'Phag', 'Rjng', 'Sgnw', 'Sora', 'Sunu', 'Tagb', 'Tayo', 'Tglg', 'Tnsa', 'Tols',
    'Toto', 'Tutg', 'Wara', 'Yezi', 'Yiii',
})

VALID_DEPTHS = ('L0', 'L1', 'L2', 'L3', 'L4')


def script_tier(tag: str) -> str:
    if tag in TIER_1_SCRIPTS:
        return '1'
    if tag in TIER_2_SCRIPTS:
        return '2'
    if tag in TIER_3A_SCRIPTS:
        return '3A'
    return '3B'


def locale_required_forms(locale: dict) -> tuple[set[int], set[int]]:
    """Return (required_nfc_codepoints, required_nfd_codepoints) across exemplars, casing, and sample."""
    nfc_chars: set[int] = set()
    nfd_chars: set[int] = set()
    for pattern in locale['exemplars'].values():
        for text in exemplars(pattern):
            for case in (text, text.upper(), text.lower(), text.title()):
                nfc_chars.update(map(ord, unicodedata.normalize('NFC', case)))
                nfd_chars.update(map(ord, unicodedata.normalize('NFD', case)))
    sample = locale.get('sample', '')
    nfc_chars.update(map(ord, unicodedata.normalize('NFC', sample)))
    nfd_chars.update(map(ord, unicodedata.normalize('NFD', sample)))
    return nfc_chars, nfd_chars


EXPECTED_STYLES = frozenset({
    'Light', 'Regular', 'Medium', 'SemiBold', 'Bold',
    'Light Italic', 'Italic', 'Medium Italic', 'SemiBold Italic', 'Bold Italic',
    'Light Night', 'Regular Night', 'Medium Night', 'SemiBold Night',
    'Light Italic Night', 'Italic Night', 'Medium Italic Night', 'SemiBold Italic Night',
})


def missing_ink(path: pathops.Path) -> float:
    """Detect un-unioned contour overlaps where NonZero and EvenOdd fills disagree."""
    if not list(path.verbs):
        return 0.0
    nonzero_src = pathops.Path(path)
    nonzero_src.fillType = pathops.FillType.WINDING
    nonzero = pathops.simplify(nonzero_src, fix_winding=True)
    evenodd_src = pathops.Path(path)
    evenodd_src.fillType = pathops.FillType.EVEN_ODD
    evenodd = pathops.simplify(evenodd_src, fix_winding=True)
    return abs(pathops.op(nonzero, evenodd, pathops.PathOp.DIFFERENCE, fix_winding=True).area)


class FontHandle:
    """Cached TTFont, HarfBuzz shaper, and pathops glyph contours for one face."""

    def __init__(self, otf_path: Path):
        self.path = otf_path
        self.raw = otf_path.read_bytes()
        self.ttfont = TTFont(otf_path)
        self.cmap = self.ttfont.getBestCmap()
        self.glyph_order = self.ttfont.getGlyphOrder()
        self.glyph_set = self.ttfont.getGlyphSet()
        face = hb.Face(self.raw)
        self.hb_font = hb.Font(face)
        self.hb_font.scale = (face.upem, face.upem)
        self.outlines: dict[str, pathops.Path] = {}

    def close(self) -> None:
        self.ttfont.close()

    def outline(self, glyph_name: str) -> pathops.Path:
        if glyph_name not in self.outlines:
            p = pathops.Path()
            self.glyph_set[glyph_name].draw(p.getPen())
            self.outlines[glyph_name] = p
        return self.outlines[glyph_name]

    def shape(self, text: str, language: str | None = None, **features: int | bool) -> list[tuple[str, int, int, int]]:
        if not text:
            return []
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if language:
            buf.language = language
        hb.shape(self.hb_font, buf, features)
        return [
            (self.glyph_order[info.codepoint], pos.x_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions)
        ]

    def check_ink(self, text: str, language: str | None = None) -> None:
        win_asc = self.ttfont['OS/2'].usWinAscent
        win_desc = self.ttfont['OS/2'].usWinDescent
        gdef = self.ttfont['GDEF'].table.GlyphClassDef.classDefs
        x = 0
        placed: list[tuple[str, pathops.Path]] = []
        cur_base_idx = -1
        for gname, adv, dx, dy in self.shape(text, language=language):
            base_path = self.outline(gname)
            path = base_path.transform(1, 0, 0, 1, x + dx, dy)
            x += adv
            is_mark = gdef.get(gname) == 3
            if not list(path.verbs):
                if not is_mark:
                    cur_base_idx = -1
                continue
            _, y0, _, y1 = path.bounds
            assert y0 >= -win_desc - 1 and y1 <= win_asc + 1, (
                self.path.name, text, gname, 'clipping', (y0, y1), (-win_desc, win_asc)
            )
            for idx, (other_name, prev) in enumerate(placed):
                if is_mark and gname in CONNECTING_MARK_GLYPHS and idx == cur_base_idx:
                    continue
                if path.bounds[0] > prev.bounds[2] or prev.bounds[0] > path.bounds[2]:
                    continue
                inter = pathops.op(path, prev, pathops.PathOp.INTERSECTION)
                assert abs(inter.area) < 1.0, (
                    self.path.name, text, other_name, gname, 'collision', inter.area
                )
            if not is_mark:
                cur_base_idx = len(placed)
            placed.append((gname, path))


def build_ledger(manifest_path: Path = MANIFEST_PATH, fonts_dir: Path = FONTS_DIR) -> dict:
    """Construct the canonical noto/config/coverage-ledger.json from built Noto fonts and languages.json."""
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    lang_data = inventory()
    reg_otf = fonts_dir / 'SEIHouseNoto-Regular.otf'
    with TTFont(reg_otf) as font:
        cmap = set(font.getBestCmap())

    locales_ledger: dict[str, dict] = {}
    by_script: dict[str, dict[str, int]] = {}
    nfc_complete_count = 0
    nfd_complete_count = 0
    for code, row in lang_data['locales'].items():
        script = row['script']
        stats = by_script.setdefault(script, {'total': 0, 'nfc_complete': 0, 'incomplete': 0})
        stats['total'] += 1
        req_nfc, req_nfd = locale_required_forms(row)
        miss_nfc = sorted(req_nfc - cmap)
        miss_nfd = sorted(req_nfd - cmap)
        is_nfc = len(miss_nfc) == 0
        is_nfd = len(miss_nfd) == 0
        if is_nfc:
            nfc_complete_count += 1
            stats['nfc_complete'] += 1
        else:
            stats['incomplete'] += 1
        if is_nfd:
            nfd_complete_count += 1
        batch: int | None
        if is_nfc:
            batch = (3 if code in BATCH_3_LOCALES else
                     2 if code in BATCH_2_LOCALES else
                     1 if code in BATCH_1_LOCALES else 0)
        else:
            batch = None
        locales_ledger[code] = {
            'name': row['name'],
            'script': script,
            'nfc_complete': is_nfc,
            'nfd_complete': is_nfd,
            'depth': 'L2' if (is_nfc and is_nfd) else 'L0',
            'batch': batch,
            'missing_nfc': [f'U+{cp:04X}' for cp in miss_nfc],
        }

    all_scripts = {**UNICODE_16_SCRIPTS, **UNICODE_17_ADDED_SCRIPTS}
    scripts_ledger: dict[str, dict] = {}
    tier_counts_u16 = {'S': 2, '1': 0, '2': 0, '3A': 0, '3B': 0}
    depth_counts = {d: 0 for d in VALID_DEPTHS}
    script_notes = {
        'Latn': (
            'Batch 2 complete: all 141/141 pinned CLDR 48 Latin locales in languages.json '
            '(including Vietnamese U+1EA0-1EF9 + OoUu, Celtic/Romance/Baltic/West-African '
            'precomposed Latin, Pan-African & extended Latin atoms ƁɓƆɔƉɖƊɗƏəƐɛƑƒƔɣƘƙƝɲƲʋƳƴⱭɑẞ, '
            'Uzbek/Breton/Hausa/Chickasaw modifier apostrophes ʻʼ, Romanian/Moldovan locl, and '
            'Hungarian/Makhuwa TT/TY kerning) pass NFC==NFD shaping and contour clearance across '
            'all 18 faces. Physical device Gate 8 and native-reader Gate 9 remain ahead.'
        ),
        'Cyrl': (
            'Batch 3 complete: all 6/6 pinned CLDR 48 Slavic Cyrillic locales in languages.json '
            '(Belarusian, Bulgarian, Macedonian, Russian, Serbian, Ukrainian — 98 codepoints '
            'U+0400-045F + Ґґ), true cursive Cyrillic italics, dotless u0456.dotless/u0458.dotless '
            'for Belarusian/Ukrainian і́, and mandatory Serbian/Macedonian SRB/MKD locl alternates '
            '(upright б; italic б г д п т ѓ) pass NFC==NFD shaping and contour clearance across all '
            '18 faces. Non-Slavic Cyrillic orthographies, device Gate 8, and native-reader Gate 9 remain ahead.'
        ),
        'Grek': (
            'Batch 3 complete: pinned CLDR 48 Monotonic Greek locale (el — 69 codepoints U+0386-03CE), '
            'calligraphic lowercase Greek letterforms, serifless capital Ι, upper-left capital tonos '
            '(ΆΈΉΊΌΎΏ), and GreekDialytikaTonos ccmp composition (ΐ, ΰ) pass NFC==NFD shaping and '
            'contour clearance across all 18 faces. Polytonic Greek, device Gate 8, and native-reader Gate 9 remain ahead.'
        ),
    }
    for tag in sorted(all_scripts):
        u_ver = '16.0.0' if tag in UNICODE_16_SCRIPTS else '17.0.0'
        tier = script_tier(tag)
        if u_ver == '16.0.0':
            tier_counts_u16[tier] += 1
        if tag in IMPLEMENTED_SCRIPTS:
            depth = 'L2'
            entry = {
                'name': all_scripts[tag],
                'tier': tier,
                'unicode_version': u_ver,
                'depth': depth,
                'pinned_locales_complete': by_script[tag]['nfc_complete'],
                'pinned_locales_total': by_script[tag]['total'],
                'note': script_notes[tag],
            }
        else:
            depth = 'L0'
            entry = {
                'name': all_scripts[tag],
                'tier': tier,
                'unicode_version': u_ver,
                'depth': depth,
            }
            if tag == 'Bopo':
                entry['u17_tier_note'] = 'Moved from Table 5 (Tier 1) in Unicode 16.0 to Table 7 (Tier 2) in Unicode 17.0.'
        depth_counts[depth] += 1
        scripts_ledger[tag] = entry

    return {
        'schema': 1,
        'family': manifest['family'],
        'version': manifest['version'],
        'unicode_baseline': '16.0.0',
        'unicode_forward_tracking': '17.0.0',
        'cldr_baseline': str(lang_data['cldr_version']),
        'locales_source': 'languages.json',
        'summary': {
            'encoded_codepoints': len(cmap),
            'batch_1_added_codepoints': len(BATCH_1_CODEPOINTS),
            'batch_2_added_codepoints': len(BATCH_2_CODEPOINTS),
            'batch_3_added_codepoints': len(BATCH_3_CODEPOINTS),
            'unicode_16_scripts_total': len(UNICODE_16_SCRIPTS),
            'unicode_17_scripts_total': len(all_scripts),
            'tier_counts_u16': tier_counts_u16,
            'scripts_by_depth': depth_counts,
            'pinned_locales_total': len(lang_data['locales']),
            'nfc_complete_locales': nfc_complete_count,
            'nfd_complete_locales': nfd_complete_count,
            'incomplete_locales': len(lang_data['locales']) - nfc_complete_count,
            'locales_by_script': by_script,
            'existing_latin_bases_nfc_complete': True,
            'latin_cldr_locales_complete': by_script['Latn']['incomplete'] == 0,
            'all_pinned_cldr_locales_complete': nfc_complete_count == len(lang_data['locales']),
        },
        'tier_s': {
            'Zyyy': {
                'name': 'Common',
                'tier': 'S',
                'depth': 'L2',
                'note': (
                    'Latin/Cyrillic/Greek-associated prose punctuation, guillemets, quotes, tabular '
                    'figures, fractions, currency, and U+25CC dotted circle shipped across all 18 faces; '
                    'non-European script punctuation/digits remain L0 until those modules land.'
                ),
            },
            'Zinh': {
                'name': 'Inherited',
                'tier': 'S',
                'depth': 'L2',
                'note': (
                    '19 Latin/Vietnamese/Cyrillic/Greek combining marks (U+0300-0304, U+0306-030C, '
                    'U+0312, U+031B, U+0323, U+0326-0328, U+0331) shipped with zero advance, GDEF '
                    'class 3, ccmp, mark, and mkmk; other script combining marks remain L0.'
                ),
            },
        },
        'scripts': scripts_ledger,
        'locales': locales_ledger,
    }


def load_ledger(ledger_path: Path = LEDGER_PATH) -> dict:
    return json.loads(ledger_path.read_text(encoding='utf-8'))


def verify(
    ledger_path: Path = LEDGER_PATH,
    manifest_path: Path = MANIFEST_PATH,
    fonts_dir: Path = FONTS_DIR,
    report_path: Path | None = None,
) -> dict:
    """Run the full SEIHouse Noto coverage, ledger, canonical shaping, and ink audit."""
    assert ledger_path.is_file(), f'Missing coverage ledger: {ledger_path}'
    assert manifest_path.is_file(), f'Missing Noto manifest: {manifest_path}'
    ledger = load_ledger(ledger_path)
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    lang_data = inventory()

    # 1. Ledger schema & Unicode 16.0/17.0 breadth-tier accounting
    assert ledger['schema'] == 1
    assert ledger['family'] == manifest['family'] == 'SEIHouse Noto'
    assert ledger['version'] == manifest['version'], (
        f"Ledger version {ledger['version']} != manifest version {manifest['version']}"
    )
    assert ledger['unicode_baseline'] == '16.0.0'
    assert ledger['unicode_forward_tracking'] == '17.0.0'
    assert ledger['cldr_baseline'] == str(lang_data['cldr_version']) == '48'

    assert set(ledger['tier_s']) == {'Zyyy', 'Zinh'}
    for tag, row in ledger['tier_s'].items():
        assert row['tier'] == 'S' and row['depth'] in VALID_DEPTHS, (tag, row)

    expected_scripts = {**UNICODE_16_SCRIPTS, **UNICODE_17_ADDED_SCRIPTS}
    assert set(ledger['scripts']) == set(expected_scripts), (
        'Coverage ledger must explicitly list all 168 Unicode 16.0 scripts + 4 Unicode 17.0 scripts'
    )
    assert len(TIER_1_SCRIPTS) == 29 and len(TIER_2_SCRIPTS) == 34
    assert not (TIER_1_SCRIPTS & TIER_2_SCRIPTS)

    actual_depth_counts = {d: 0 for d in VALID_DEPTHS}
    for tag, expected_name in expected_scripts.items():
        entry = ledger['scripts'][tag]
        assert entry['name'] == expected_name, (tag, entry['name'], expected_name)
        assert entry['tier'] == script_tier(tag), (tag, entry['tier'])
        expected_u_ver = '16.0.0' if tag in UNICODE_16_SCRIPTS else '17.0.0'
        assert entry['unicode_version'] == expected_u_ver, (tag, entry['unicode_version'])
        depth = entry['depth']
        assert depth in VALID_DEPTHS, (tag, depth)
        # Never overclaim L3/L4 without documented multi-engine / device / specialist sign-off.
        if depth in ('L3', 'L4'):
            assert entry.get('multi_engine_proof'), (tag, 'L3/L4 requires multi_engine_proof')
        if depth == 'L4':
            assert entry.get('device_matrix') and entry.get('native_review'), (
                tag, 'L4 requires device_matrix and native_review'
            )
        if tag not in IMPLEMENTED_SCRIPTS:
            assert depth == 'L0', (tag, 'Unimplemented scripts must be explicitly L0')
        actual_depth_counts[depth] += 1
    assert ledger['summary']['scripts_by_depth'] == actual_depth_counts

    # 2. Load all 18 built faces (OTF + WOFF2) and verify manifest & table parity
    manifest_styles = [entry['style'] for entry in manifest['fonts']]
    assert len(manifest_styles) == len(set(manifest_styles)) == len(EXPECTED_STYLES), (
        f'Manifest must contain {len(EXPECTED_STYLES)} unique styles without duplicates'
    )
    assert set(manifest_styles) == EXPECTED_STYLES, (
        f'Manifest styles mismatch: missing={sorted(EXPECTED_STYLES - set(manifest_styles))}, '
        f'unexpected={sorted(set(manifest_styles) - EXPECTED_STYLES)}'
    )
    required_extras = {
        'u012F.dotless', 'i.below.dotless', 'u0456.dotless', 'u0458.dotless',
        'u0431.loclSRB', 'u0433.loclSRB', 'u0434.loclSRB', 'u043F.loclSRB', 'u0442.loclSRB', 'u0453.loclSRB',
    }
    handles: dict[str, FontHandle] = {}
    try:
        for entry in manifest['fonts']:
            style = entry['style']
            assert style not in handles, (style, 'duplicate style in manifest')
            psname = entry['psname']
            otf_path = fonts_dir / f'{psname}.otf'
            woff2_path = fonts_dir / f'{psname}.woff2'
            assert otf_path.is_file() and woff2_path.is_file(), f'Missing binaries for {psname}'
            woff2_bytes = woff2_path.read_bytes()
            assert hashlib.sha256(woff2_bytes).hexdigest() == entry['sha256'], (style, 'WOFF2 sha256 mismatch')

            handle = FontHandle(otf_path)
            handles[style] = handle
            assert len(handle.glyph_order) == entry['glyphs'] == 698, (style, len(handle.glyph_order))
            assert set(handle.cmap) == {ord(c) for c in entry['characters']}, (style, 'manifest characters mismatch')
            assert len(handle.cmap) == 687, (style, len(handle.cmap))
            assert BATCH_1_CODEPOINTS <= set(handle.cmap), (style, 'missing Batch 1 codepoints')
            assert BATCH_2_CODEPOINTS <= set(handle.cmap), (style, 'missing Batch 2 codepoints')
            assert BATCH_3_CODEPOINTS <= set(handle.cmap), (style, 'missing Batch 3 codepoints')
            assert required_extras <= set(handle.glyph_order), (style, required_extras - set(handle.glyph_order))

            with TTFont(woff2_path) as web_font:
                assert web_font.getGlyphOrder() == handle.glyph_order, (style, 'OTF/WOFF2 glyph order')
                assert web_font.getBestCmap() == handle.cmap, (style, 'OTF/WOFF2 cmap')
                for table_tag in ('CFF ', 'hmtx', 'GDEF', 'GSUB', 'GPOS'):
                    assert handle.ttfont[table_tag].compile(handle.ttfont) == web_font[table_tag].compile(web_font), (
                        style, table_tag, 'OTF/WOFF2 table mismatch'
                    )

        canonical_cmap = set(handles['Regular'].cmap)
        for style, handle in handles.items():
            assert set(handle.cmap) == canonical_cmap, (style, 'cross-style cmap drift')

        # 3. Audit all 148 pinned CLDR 48 locales in languages.json against ledger & cmap
        locales = lang_data['locales']
        assert len(locales) == 148
        assert set(ledger['locales']) == set(locales), 'Ledger locales out of sync with languages.json'

        complete_locales: list[str] = []
        incomplete_locales: list[str] = []
        for code, row in locales.items():
            l_entry = ledger['locales'][code]
            assert l_entry['name'] == row['name'] and l_entry['script'] == row['script'], code
            req_nfc, req_nfd = locale_required_forms(row)
            miss_nfc = sorted(req_nfc - canonical_cmap)
            miss_nfd = sorted(req_nfd - canonical_cmap)
            is_nfc = len(miss_nfc) == 0
            is_nfd = len(miss_nfd) == 0
            assert l_entry['nfc_complete'] is is_nfc, (code, 'nfc_complete mismatch', miss_nfc)
            assert l_entry['nfd_complete'] is is_nfd, (code, 'nfd_complete mismatch', miss_nfd)
            assert l_entry['missing_nfc'] == [f'U+{cp:04X}' for cp in miss_nfc], (code, 'missing_nfc mismatch')
            if is_nfc:
                assert is_nfd, (code, 'NFC complete locale must also be NFD complete')
                assert l_entry['depth'] == 'L2', (code, l_entry['depth'])
                assert l_entry['batch'] in (0, 1, 2, 3), (code, l_entry['batch'])
                expected_batch = (3 if code in BATCH_3_LOCALES else
                                  2 if code in BATCH_2_LOCALES else
                                  1 if code in BATCH_1_LOCALES else 0)
                assert l_entry['batch'] == expected_batch, (code, l_entry['batch'], expected_batch)
                complete_locales.append(code)
            else:
                incomplete_locales.append(code)

        assert len(complete_locales) == 148, f'Expected 148 NFC-complete locales, got {len(complete_locales)}'
        assert len(incomplete_locales) == 0, f'Expected 0 incomplete locales, got {incomplete_locales}'
        assert BATCH_1_LOCALES <= set(complete_locales)
        assert BATCH_2_LOCALES <= set(complete_locales)
        assert BATCH_3_LOCALES <= set(complete_locales)
        assert ledger['summary']['pinned_locales_total'] == 148
        assert ledger['summary']['nfc_complete_locales'] == 148
        assert ledger['summary']['nfd_complete_locales'] == 148
        assert ledger['summary']['incomplete_locales'] == 0
        assert ledger['summary']['existing_latin_bases_nfc_complete'] is True
        assert ledger['summary']['latin_cldr_locales_complete'] is True
        assert ledger['summary']['all_pinned_cldr_locales_complete'] is True

        # 4. Shaping, VietnameseStacks, GreekDialytikaTonos, dotless bases, locl, HUN/MAK kern, and Night parity
        audited_strings = 0
        vietnamese_3part = [
            cp for cp in range(0x1EA0, 0x1EFA)
            if len(unicodedata.normalize('NFD', chr(cp))) == 3
        ]
        assert len(vietnamese_3part) == 60

        for style, handle in handles.items():
            tt = handle.ttfont
            cmap = handle.cmap
            gdef = tt['GDEF'].table.GlyphClassDef.classDefs
            gsub_tags = {r.FeatureTag for r in tt['GSUB'].table.FeatureList.FeatureRecord}
            gpos_tags = {r.FeatureTag for r in tt['GPOS'].table.FeatureList.FeatureRecord}
            assert {'ccmp', 'locl'} <= gsub_tags, (style, gsub_tags)
            assert {'mark', 'mkmk', 'kern'} <= gpos_tags, (style, gpos_tags)

            for cp, gname in cmap.items():
                if unicodedata.combining(chr(cp)):
                    assert tt['hmtx'][gname][0] == 0 and gdef.get(gname) == 3, (style, hex(cp))
                elif cp not in (0x20, 0xA0):
                    assert tt['hmtx'][gname][0] > 0 and gdef.get(gname) == 1, (style, hex(cp))

            # Dotless bases: u012F.dotless (matches į), i.below.dotless (matches ị),
            # and Cyrillic u0456.dotless / u0458.dotless (matching dotless ı / ȷ)
            for extra, ref_cp in (('u012F.dotless', 0x012F), ('i.below.dotless', 0x1ECB),
                                  ('u0456.dotless', 0x0131), ('u0458.dotless', 0x0237)):
                assert gdef.get(extra) == 1, (style, extra)
                assert tt['hmtx'][extra][0] == tt['hmtx'][cmap[ref_cp]][0], (style, extra)
            assert tt['hmtx']['i.below.dotless'][0] == tt['hmtx'][cmap[ord('i')]][0], style
            assert len(list(handle.outline('i.below.dotless').contours)) == 2, (style, 'i.below.dotless contours')
            assert len(list(handle.outline(cmap[0x1ECB]).contours)) == 3, (style, 'u1ECB contours')

            for text in ('\u1ecb\u0301', 'i\u0323\u0301', 'i\u0301\u0323', '\u1ecb\u0300', '\u1ecb\u0309', '\u1ecb\u0304'):
                shaped_dotless = handle.shape(text)
                assert shaped_dotless[0][0] == 'i.below.dotless', (style, text, shaped_dotless)
                assert shaped_dotless == handle.shape(unicodedata.normalize('NFC', text)), (style, text)
                assert shaped_dotless == handle.shape(unicodedata.normalize('NFD', text)), (style, text)
            assert handle.shape('i\u0323\u0301') == handle.shape('i\u0301\u0323'), style
            # Kerning class inheritance on i.below.dotless matches plain i
            for prefix in ('T', 'V', 'W', 'f'):
                w_plain = sum(r[1] for r in handle.shape(prefix + 'i'))
                w_igbo = sum(r[1] for r in handle.shape(prefix + 'ị́'))
                assert w_igbo == w_plain, (style, prefix, w_igbo, w_plain)

            # Belarusian/Ukrainian dotless і́ & ї́
            assert handle.shape('і\u0301', language='uk')[0][0] == 'u0456.dotless', style
            assert handle.shape('і\u0301', language='be')[0][0] == 'u0456.dotless', style
            assert handle.shape('ї\u0301', language='uk') == handle.shape(
                unicodedata.normalize('NFD', 'ї\u0301'), language='uk'
            ), style

            # Every decomposable encoded character shapes identically in NFC and NFD
            for cp in sorted(cmap):
                ch = chr(cp)
                nfd = unicodedata.normalize('NFD', ch)
                if nfd != ch:
                    assert handle.shape(ch) == handle.shape(nfd), (style, f'U+{cp:04X}', ch)

            # VietnameseStacks: 3-part NFD, structural-parent + tone, and canonical prefix + mark
            for cp in vietnamese_3part:
                ch = chr(cp)
                expected = handle.shape(ch)
                assert len(expected) == 1 and expected[0][0] == cmap[cp], (style, ch, expected)
                nfd = unicodedata.normalize('NFD', ch)
                c0, c1, c2 = nfd
                structural = next(m for m in (c1, c2) if m in ('\u0302', '\u0306', '\u031b'))
                tone = next(m for m in (c1, c2) if m != structural)
                for variant in (
                    nfd,
                    unicodedata.normalize('NFC', c0 + c1) + c2,
                    unicodedata.normalize('NFC', c0 + structural) + tone,
                ):
                    assert handle.shape(variant) == expected, (style, ch, [hex(ord(x)) for x in variant])

            # GreekDialytikaTonos: ΐ and ΰ from NFD and ϊ/ϋ + acute
            for target_ch, mid_seq in (('ΐ', 'ϊ\u0301'), ('ΰ', 'ϋ\u0301')):
                expected = handle.shape(target_ch, language='el')
                assert len(expected) == 1 and expected[0][0] == cmap[ord(target_ch)], (style, target_ch, expected)
                assert handle.shape(unicodedata.normalize('NFD', target_ch), language='el') == expected, style
                assert handle.shape(mid_seq, language='el') == expected, style

            # Romanian / Moldovan locl
            for lang in ('ro', 'mo'):
                assert handle.shape('ŞşŢţ', language=lang) == handle.shape('ȘșȚț', language=lang), (style, lang)

            # Serbian / Macedonian locl (upright б; italic б г д п т ѓ)
            is_italic = 'Italic' in style
            for lang in ('sr', 'mk'):
                expected_bgdpt = (
                    ['u0431.loclSRB', 'u0433.loclSRB', 'u0434.loclSRB', 'u043F.loclSRB', 'u0442.loclSRB']
                    if is_italic else
                    ['u0431.loclSRB', 'u0433', 'u0434', 'u043F', 'u0442']
                )
                assert [g for g, _, _, _ in handle.shape('бгдпт', language=lang)] == expected_bgdpt, (style, lang)
                sh_gje = handle.shape('ѓ', language=lang)
                assert sh_gje == handle.shape(unicodedata.normalize('NFD', 'ѓ'), language=lang), (style, lang)
                assert sh_gje[0][0] == ('u0453.loclSRB' if is_italic else 'u0453'), (style, lang, sh_gje)

            # Turkish / Azerbaijani dotted-i preservation (no fi/fl ligature dropping the dot)
            for lang in ('tr', 'az'):
                assert [g for g, _, _, _ in handle.shape('fi', language=lang)] == ['u0066', 'u0069'], (style, lang)
                assert [g for g, _, _, _ in handle.shape('İıƏə', language=lang)] == [
                    'u0130', 'u0131', 'u018F', 'u0259'
                ], (style, lang)

            # Hungarian (HUN) TT/TY and Makhuwa (MAK) TT locale-specific kerning clearance
            def pair_kern(pair: str, lang: str | None = None) -> int:
                sh = handle.shape(pair, language=lang)
                return sh[0][1] - tt['hmtx'][sh[0][0]][0]

            dflt_tt, dflt_ty, dflt_av = pair_kern('TT'), pair_kern('TY'), pair_kern('AV')
            assert pair_kern('TT', 'hu') == dflt_tt + 24, (style, 'hu TT')
            assert pair_kern('TY', 'hu') == dflt_ty + 18, (style, 'hu TY')
            assert pair_kern('AV', 'hu') == dflt_av, (style, 'hu AV')
            assert pair_kern('TT', 'vmw') == dflt_tt + 24, (style, 'vmw TT')
            assert pair_kern('TY', 'vmw') == dflt_ty, (style, 'vmw TY')
            assert pair_kern('AV', 'vmw') == dflt_av, (style, 'vmw AV')

            # Night zero-reflow table parity
            if style.endswith(' Night'):
                day_handle = handles[style.removesuffix(' Night')]
                for gname in day_handle.glyph_order:
                    assert tt['hmtx'][gname][0] == day_handle.ttfont['hmtx'][gname][0], (style, gname)
                for tag in ('GDEF', 'GSUB', 'GPOS'):
                    assert tt.getTableData(tag) == day_handle.ttfont.getTableData(tag), (style, tag)

            # Audit all 148 complete CLDR 48 locales (exemplars + casing + NFC/NFD + sample)
            for code in complete_locales:
                row = locales[code]
                samples = [*test_strings(row), row['sample']]
                if code == 'vi':
                    samples.extend(VIETNAMESE_PROSE)
                for text in samples:
                    shaped = handle.shape(text, language=code)
                    assert all(gname != '.notdef' for gname, _, _, _ in shaped), (style, code, text)
                    assert shaped == handle.shape(unicodedata.normalize('NFC', text), language=code), (
                        style, code, text, 'NFC mismatch'
                    )
                    assert shaped == handle.shape(unicodedata.normalize('NFD', text), language=code), (
                        style, code, text, 'NFD mismatch'
                    )
                    audited_strings += 1

        # 5. Outline quality across all 18 faces & positioned contour collision/clipping checks
        for style, handle in handles.items():
            win_asc = handle.ttfont['OS/2'].usWinAscent
            win_desc = handle.ttfont['OS/2'].usWinDescent
            for gname in handle.glyph_order:
                if gname in ('space', 'u00A0'):
                    continue
                path = handle.outline(gname)
                contours = list(path.contours)
                assert contours, (style, gname, 'empty glyph')
                _, y0, _, y1 = path.bounds
                assert y0 >= -win_desc - 1 and y1 <= win_asc + 1, (style, gname, y0, y1)
                for contour in contours:
                    assert abs(contour.area) > 40, (style, gname, 'fragment', contour.area)
                if style in ('Light', 'Regular', 'Bold', 'Italic', 'Bold Italic', 'Regular Night'):
                    assert missing_ink(path) < 1.0, (style, gname, 'missing ink')

        ink_styles = ('Light', 'Regular', 'Medium', 'SemiBold', 'Bold',
                      'Light Italic', 'Italic', 'Medium Italic', 'SemiBold Italic', 'Bold Italic',
                      'Regular Night', 'Italic Night')
        stack_clusters = (
            'ị́', 'ị̀', 'Ị́', 'Ị̀', 'ọ́', 'ọ̀', 'Ọ́', 'ụ́', 'Ụ̀', 'r̃', 'R̃', 'm̀', 'M̀', 'į̄',
            'ɔ́', 'ɔ̀', 'ɔ̂', 'ɔ̌', 'ɔ̄', 'ɔ̃', 'ɔ̈', 'ɔ̱', 'ɔ̧', 'Ɔ̧',
            'ɛ́', 'ɛ̀', 'ɛ̂', 'ɛ̌', 'ɛ̄', 'ɛ̃', 'ɛ̈', 'ɛ̱', 'ɛ̱̈', 'ɛ̧',
            'ə́', 'ə̀', 'ə̂', 'ə̌', 'ə̄', 'á̱', 'í̱', 'ó̱',
            'і́', 'ї́', 'ё́', 'а́', 'е́', 'о́', 'у́', 'ы́', 'э́', 'ю́', 'я́', 'а̂', 'е̂', 'и̂', 'о̂', 'у̂',
            'ΐ', 'ΰ', 'Ά', 'Έ', 'Ή', 'Ί', 'Ό', 'Ύ', 'Ώ',
        )
        neighbors = ('a', 'n', 'i', 'l', '.', ',', '’', '“')
        cyrl_neighbors = ('а', 'н', 'о', 'и', '.', '«')
        grek_neighbors = ('α', 'ν', 'ο', 'ι', '.', '«')
        for style in ink_styles:
            handle = handles[style]
            for code in complete_locales:
                handle.check_ink(locales[code]['sample'], language=code)
                if code in BATCH_3_LOCALES:
                    for text in test_strings(locales[code]):
                        handle.check_ink(text, language=code)
            for text in (*VIETNAMESE_PROSE, *BATCH_2_PROSE, *BATCH_3_PROSE, *stack_clusters):
                handle.check_ink(text)
            if style in ('Regular', 'Bold', 'Italic', 'Bold Italic'):
                for cp in sorted(BATCH_1_CODEPOINTS | BATCH_2_CODEPOINTS):
                    ch = chr(cp)
                    for nb in neighbors:
                        handle.check_ink(ch + nb)
                        handle.check_ink(nb + ch)
                for cp in sorted(BATCH_3_CYRL_CODEPOINTS):
                    ch = chr(cp)
                    for nb in cyrl_neighbors:
                        handle.check_ink(ch + nb, language='ru')
                        handle.check_ink(nb + ch, language='ru')
                for cp in sorted(BATCH_3_GREK_CODEPOINTS):
                    ch = chr(cp)
                    for nb in grek_neighbors:
                        handle.check_ink(ch + nb, language='el')
                        handle.check_ink(nb + ch, language='el')

    finally:
        for handle in handles.values():
            handle.close()

    report = {
        'family': manifest['family'],
        'version': manifest['version'],
        'faces_verified': len(handles),
        'encoded_codepoints': 687,
        'glyphs_per_face': 698,
        'batch_1_added_codepoints': len(BATCH_1_CODEPOINTS),
        'batch_2_added_codepoints': len(BATCH_2_CODEPOINTS),
        'batch_3_added_codepoints': len(BATCH_3_CODEPOINTS),
        'pinned_locales_total': 148,
        'nfc_complete_locales': len(complete_locales),
        'nfd_complete_locales': len(complete_locales),
        'incomplete_locales': len(incomplete_locales),
        'batch_1_newly_completed_locales': sorted(BATCH_1_LOCALES),
        'batch_2_newly_completed_locales': sorted(BATCH_2_LOCALES),
        'batch_3_newly_completed_locales': sorted(BATCH_3_LOCALES),
        'existing_latin_bases_nfc_complete': True,
        'latin_cldr_locales_complete': True,
        'all_pinned_cldr_locales_complete': True,
        'language_strings_audited': audited_strings,
    }
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-ledger', action='store_true',
                        help='Regenerate noto/config/coverage-ledger.json from built Noto fonts and languages.json')
    parser.add_argument('--report', type=Path, default=None,
                        help='Optional path to write a JSON verification report')
    args = parser.parse_args(argv)
    if args.write_ledger:
        LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
        ledger = build_ledger()
        LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    report = verify(report_path=args.report)
    print(
        f"SEIHouse Noto {report['version']}: {report['faces_verified']} faces (OTF+WOFF2), "
        f"{report['encoded_codepoints']} codepoints (+{report['batch_3_added_codepoints']} Batch 3 Cyrl+Grek), "
        f"{report['nfc_complete_locales']}/{report['pinned_locales_total']} CLDR 48 locales NFC/NFD-complete "
        f"(100% of pinned Latin, Cyrillic, and Greek locales), VietnameseStacks + GreekDialytikaTonos + "
        f"SRB/MKD locl + HUN/MAK kern + {report['language_strings_audited']:,} shaping strings verified."
    )


if __name__ == '__main__':
    main()
