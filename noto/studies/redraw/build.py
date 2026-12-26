"""Build and autohint the promoted SEIHouse Noto fonts from letters.py."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import io
import json
import math
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import pathops  # noqa: E402
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString  # noqa: E402
from fontTools.fontBuilder import FontBuilder  # noqa: E402
from fontTools.otlLib.builder import buildStatTable  # noqa: E402
from fontTools.pens.areaPen import AreaPen  # noqa: E402
from fontTools.pens.recordingPen import RecordingPen  # noqa: E402
from fontTools.pens.reverseContourPen import ReverseContourPen  # noqa: E402
from fontTools.pens.t2CharStringPen import T2CharStringPen  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

import letters  # noqa: E402
import spacing  # noqa: E402

UPM = 1000
VERSION = '0.017'
STATUS = 'current'
FAMILY = 'SEIHouse Noto'
WEIGHTS = [dict(name='Light', weight=.86, cls=300), dict(name='Regular', weight=1.0, cls=400),
           dict(name='Medium', weight=1.2, cls=500), dict(name='SemiBold', weight=1.32, cls=600),
           dict(name='Bold', weight=1.46, cls=700)]
# True italics: the same five weights, with italic lowercase forms, condensed and slanted.
ITALICS = [dict(spec, name='Italic' if spec['name'] == 'Regular' else spec['name']+' Italic', italic=True)
           for spec in WEIGHTS]
# Zero-reflow Night grade for Light through SemiBold in upright and italic.
NIGHT_WEIGHTS = ('Light', 'Regular', 'Medium', 'SemiBold')
NIGHTS = [dict(spec, name=f"{spec['name']} Night", grade=letters.NIGHT_GRADE, day_style=spec['name'])
          for spec in WEIGHTS + ITALICS
          if spec['name'].replace(' Italic', '').replace('Italic', 'Regular') in NIGHT_WEIGHTS]


# Alignment zones for CFF rasterisers and Adobe otfautohint.
PRIVATE = dict(BlueValues=[-letters.OV, 0, letters.X, letters.X+letters.OV, letters.CAP, letters.CAP+letters.OV,
                           letters.ASC, letters.ASC+letters.OV],
               OtherBlues=[letters.DESC-letters.OV, letters.DESC], BlueScale=.0375, BlueShift=7, BlueFuzz=0)


def fix_cff_winding(path: pathops.Path) -> pathops.Path:
    """Normalize contours to PostScript winding (CCW outer, CW inner) so CFF stem hinting sees true counters."""
    contours = list(path.contours)
    if not contours:
        return path
    infos = []
    for contour in contours:
        cp = pathops.Path()
        contour.draw(cp.getPen())
        ap = AreaPen()
        cp.draw(ap)
        infos.append((contour, cp, ap.value, cp.bounds))
    out = pathops.Path()
    out_pen = out.getPen()
    for i, (contour, cp, area, bounds) in enumerate(infos):
        depth = 0
        for j, (_, other_cp, _, ob) in enumerate(infos):
            if i != j and ob[0] <= bounds[0] and ob[1] <= bounds[1] and ob[2] >= bounds[2] and ob[3] >= bounds[3]:
                inter = pathops.op(cp, other_cp, pathops.PathOp.INTERSECTION, fix_winding=True)
                if abs(inter.area) > 0.5 * abs(cp.area):
                    depth += 1
        if (area > 0) == (depth % 2 == 0):
            contour.draw(out_pen)
        else:
            rec = RecordingPen()
            contour.draw(rec)
            rev = RecordingPen()
            rec.replay(ReverseContourPen(rev))
            rev.replay(out_pen)
    return out


def autohint_bytes(otf_data: bytes, label: str) -> bytes:
    """Run Adobe's CFF autohinter (otfautohint) in an isolated temp folder and return deterministic OTF bytes."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        src = Path(tmp_dir) / 'in.otf'
        dst = Path(tmp_dir) / 'out.otf'
        src.write_bytes(otf_data)
        try:
            from afdko.otfautohint.__main__ import main as otfautohint_main
            otfautohint_main(['-p', '1', str(src), '-o', str(dst)])
        except ImportError:
            import shutil
            import subprocess
            exe = shutil.which('otfautohint') or str(Path(sys.executable).with_name(
                'otfautohint.exe' if sys.platform == 'win32' else 'otfautohint'))
            subprocess.run([exe, '-p', '1', str(src), '-o', str(dst)], check=True, capture_output=True, text=True)
        if not dst.is_file():
            raise RuntimeError(f'otfautohint produced no output for {label}')
        hinted_raw = dst.read_bytes()
    with TTFont(io.BytesIO(hinted_raw), recalcTimestamp=False) as hinted:
        hinted['head'].created = hinted['head'].modified = 3877200000
        buf = io.BytesIO()
        hinted.save(buf)
        return buf.getvalue()


def glyph_name(char):
    return 'space' if char == ' ' else f'u{ord(char):04X}'


def build_features(source, groups, layout, pairs, exceptions, italic=False):
    """Build GDEF, GSUB (ccmp, locl) and GPOS (mark, mkmk, kern) OpenType features."""
    import unicodedata
    marks = layout['marks']
    bases = layout['bases']
    by_kind = {kind: [] for kind in ('top', 'bottom', 'horn', 'ogonek')}
    for ch, info in marks.items():
        by_kind[info['kind']].append((glyph_name(ch), info))

    lines = [
        'languagesystem DFLT dflt;',
        'languagesystem latn dflt;',
        'languagesystem latn ROM;',
        'languagesystem latn MOL;',
        'languagesystem latn TRK;',
        'languagesystem latn AZE;',
        'languagesystem latn HUN;',
        'languagesystem latn MAK;',
        'languagesystem cyrl dflt;',
        'languagesystem cyrl SRB;',
        'languagesystem cyrl MKD;',
        'languagesystem cyrl BGR;',
        'languagesystem grek dflt;',
        'languagesystem grek ELL;',
    ]
    for kind, items in by_kind.items():
        lines.append(f'@{kind.upper()} = [{" ".join(name for name, _ in items)}];')
        for name, info in items:
            ax, ay = info['attach']
            lines.append(f'markClass {name} <anchor {ax} {ay}> @MC_{kind};')

    mark_names = {glyph_name(ch) for ch in marks}
    base_names = [glyph_name(ch) for ch in source if ch not in (' ', '\u00a0') and ch not in marks]
    base_names.extend(layout['extras'])
    lines += [
        'table GDEF {',
        f' GlyphClassDef [{" ".join(base_names)}], , [{" ".join(sorted(mark_names))}], ;',
        '} GDEF;',
    ]

    cmap_map = {ord(ch): glyph_name(ch) for ch in source}
    below_subs, top_subs = [], []
    for code, name in sorted(cmap_map.items()):
        nfd = unicodedata.normalize('NFD', chr(code))
        if len(nfd) == 2 and all(ord(c) in cmap_map for c in nfd):
            b_char, m_char = nfd[0], nfd[1]
            if m_char not in marks:
                continue
            b_name, m_name = cmap_map[ord(b_char)], cmap_map[ord(m_char)]
            if marks[m_char]['kind'] in ('bottom', 'ogonek', 'horn'):
                below_subs.append(f'  sub {b_name} {m_name} by {name};')
            else:
                top_subs.append(f'  sub {b_name} {m_name} by {name};')
                if b_char == 'i':
                    top_subs.append(f'  sub u0131 {m_name} by {name};')
                elif b_char == 'j':
                    top_subs.append(f'  sub u0237 {m_name} by {name};')
    if 0x0067 in cmap_map and 0x0312 in cmap_map and 0x0123 in cmap_map:
        top_subs.append('  sub u0067 u0312 by u0123;')

    stacks = set()
    for code, name in sorted(cmap_map.items()):
        if not 0x1EA0 <= code <= 0x1EF9:
            continue
        chars = unicodedata.normalize('NFD', chr(code))
        if len(chars) != 3:
            continue
        c0, c1, c2 = chars
        candidates = {
            chars,
            c0 + c2 + c1,
            unicodedata.normalize('NFC', c0 + c1) + c2,
            unicodedata.normalize('NFC', c0 + c2) + c1,
        }
        structural = next(m for m in (c1, c2) if m in ('\u0302', '\u0306', '\u031b'))
        tone = next(m for m in (c1, c2) if m != structural)
        candidates.add(unicodedata.normalize('NFC', c0 + structural) + tone)
        for seq in candidates:
            if unicodedata.normalize('NFC', seq) == chr(code) and all(ord(c) in cmap_map for c in seq):
                stacks.add((tuple(cmap_map[ord(c)] for c in seq), name))

    greek_stacks = []
    for target, base_cp, mid_cp in ((0x0390, 0x03B9, 0x03CA), (0x03B0, 0x03C5, 0x03CB)):
        if all(cp in cmap_map for cp in (target, base_cp, mid_cp, 0x0308, 0x0301)):
            greek_stacks.append(f'  sub {cmap_map[base_cp]} u0308 u0301 by {cmap_map[target]};')
            greek_stacks.append(f'  sub {cmap_map[mid_cp]} u0301 by {cmap_map[target]};')

    lines.append('feature ccmp {')
    if below_subs:
        lines.append(' lookup PrecomposedBelow {')
        lines.extend(below_subs)
        lines.append(' } PrecomposedBelow;')
    if top_subs:
        lines.append(' lookup PrecomposedTop {')
        lines.append('  lookupflag UseMarkFilteringSet @TOP;')
        lines.extend(top_subs)
        lines.append(' } PrecomposedTop;')
    if stacks:
        lines.append(' lookup VietnameseStacks {')
        for sequence, name in sorted(stacks, key=lambda row: (-len(row[0]), row[0])):
            lines.append(f'  sub {" ".join(sequence)} by {name};')
        lines.append(' } VietnameseStacks;')
    if greek_stacks:
        lines.append(' lookup GreekDialytikaTonos {')
        lines.extend(greek_stacks)
        lines.append(' } GreekDialytikaTonos;')
    dotless = [
        "  sub u0069' @TOP by u0131;",
        "  sub u006A' @TOP by u0237;",
        "  sub u012F' @TOP by u012F.dotless;",
    ]
    if 0x1ECB in cmap_map and 'i.below.dotless' in layout['extras']:
        dotless.append(f"  sub {cmap_map[0x1ECB]}' @TOP by i.below.dotless;")
    if 0x0456 in cmap_map and 'u0456.dotless' in layout['extras']:
        dotless.append("  sub u0456' @TOP by u0456.dotless;")
    if 0x0458 in cmap_map and 'u0458.dotless' in layout['extras']:
        dotless.append("  sub u0458' @TOP by u0458.dotless;")
    lines += [
        ' lookup Dotless {',
        '  lookupflag UseMarkFilteringSet @TOP;',
        *dotless,
        ' } Dotless;',
        '} ccmp;',
    ]

    srb_subs = []
    if 'u0431.loclSRB' in layout['extras']:
        srb_subs.append('  sub u0431 by u0431.loclSRB;')
    if italic:
        for src_g, dst_g in (('u0433', 'u0433.loclSRB'), ('u0434', 'u0434.loclSRB'),
                             ('u043F', 'u043F.loclSRB'), ('u0442', 'u0442.loclSRB'),
                             ('u0453', 'u0453.loclSRB')):
            if dst_g in layout['extras']:
                srb_subs.append(f'  sub {src_g} by {dst_g};')

    lines += [
        'feature locl {',
        ' script latn;',
        ' language ROM;',
        '  sub u015E by u0218;',
        '  sub u015F by u0219;',
        '  sub u0162 by u021A;',
        '  sub u0163 by u021B;',
        ' language MOL;',
        '  sub u015E by u0218;',
        '  sub u015F by u0219;',
        '  sub u0162 by u021A;',
        '  sub u0163 by u021B;',
    ]
    if srb_subs:
        lines += [
            ' script cyrl;',
            ' language SRB;',
            *srb_subs,
            ' language MKD;',
            *srb_subs,
        ]
    lines.append('} locl;')

    lines.append('feature mark {')
    for key, anchors in bases.items():
        gname = glyph_name(key) if len(key) == 1 else key
        anchor_str = ' '.join(f'<anchor {ax} {ay}> mark @MC_{kind}' for kind, (ax, ay) in anchors.items())
        lines.append(f' pos base {gname} {anchor_str};')
    lines.append('} mark;')

    lines.append('feature mkmk {')
    for kind in ('top', 'bottom'):
        lines += [f' lookup Stack_{kind} {{', f'  lookupflag MarkAttachmentType @{kind.upper()};']
        for name, info in by_kind[kind]:
            sx, sy = info['stack']
            lines.append(f'  pos mark {name} <anchor {sx} {sy}> mark @MC_{kind};')
        lines.append(f' }} Stack_{kind};')
    lines.append('} mkmk;')

    members = {}
    for composite, base in groups.items():
        members.setdefault(base, []).append(composite)
    extra_kern_map = {
        'i': ('u012F.dotless', 'i.below.dotless'),
        'і': ('u0456.dotless',),
        'ј': ('u0458.dotless',),
        'б': ('u0431.loclSRB',),
        'г': ('u0433.loclSRB', 'u0453.loclSRB'),
        'д': ('u0434.loclSRB',),
        'п': ('u043F.loclSRB',),
        'т': ('u0442.loclSRB',),
    }
    kerned = sorted({c for pair in pairs for c in pair} | ({'T', 'Y'} & set(source)))
    for c in kerned:
        mnames = [glyph_name(m) for m in [c, *members.get(c, [])]]
        for extra in extra_kern_map.get(c, ()):
            if extra in layout['extras']:
                mnames.append(extra)
        lines.append(f"@k_{glyph_name(c)} = [{' '.join(mnames)}];")
    has_locale_kern = 'T' in source and 'Y' in source
    if has_locale_kern:
        lines += [
            'lookup kern_hun {',
            ' lookupflag IgnoreMarks;',
            ' pos @k_u0054 @k_u0054 24;',
            ' pos @k_u0054 @k_u0059 18;',
            '} kern_hun;',
            'lookup kern_mak {',
            ' lookupflag IgnoreMarks;',
            ' pos @k_u0054 @k_u0054 24;',
            '} kern_mak;',
        ]
    lines.append('feature kern {')
    lines.append(' lookup kern_dflt {')
    lines.append('  lookupflag IgnoreMarks;')
    lines += [f'  pos {glyph_name(a)} {glyph_name(b)} {v};' for (a, b), v in exceptions.items()]
    lines += [f'  pos @k_{glyph_name(a)} @k_{glyph_name(b)} {v};' for (a, b), v in pairs.items()]
    lines.append(' } kern_dflt;')
    if has_locale_kern:
        lines += [
            ' script latn;',
            ' language HUN;',
            '  lookup kern_hun;',
            ' language MAK;',
            '  lookup kern_mak;',
        ]
    lines.append('} kern;')
    return '\n'.join(lines) + '\n'


def build_font(spec, out_dir=None, day_cache=None):
    italic = spec.get('italic', False)
    grade = spec.get('grade', 0)
    day_style = spec.get('day_style')
    day_data = None
    if grade and day_style:
        if day_cache is not None and day_style in day_cache:
            day_source, day_groups, day_ghosts, day_layout, day_pairs, day_exceptions, day_fea = day_cache[day_style]
        else:
            day_spec = next(s for s in WEIGHTS + ITALICS if s['name'] == day_style)
            day_italic = day_spec.get('italic', False)
            day_source, day_groups, day_ghosts, day_layout = letters.draw(
                day_spec['weight'], day_spec.get('tilt', 0.0), italic=day_italic, with_layout=True)
            day_pairs, day_exceptions = spacing.kerning(day_source, day_groups, ghosts=day_ghosts)
            day_fea = build_features(day_source, day_groups, day_layout, day_pairs, day_exceptions, italic=day_italic)
            if day_cache is not None:
                day_cache[day_style] = (day_source, day_groups, day_ghosts, day_layout, day_pairs, day_exceptions, day_fea)
        day_data = (day_source, day_groups, day_ghosts, day_layout)
    source, groups, ghosts, layout = letters.draw(
        spec['weight'], spec.get('tilt', 0.0), italic=italic, grade=grade, day=day_data, with_layout=True)
    box = pathops.Path()
    pen = box.getPen()
    for pts in ([(90, 0), (510, 0), (510, 700), (90, 700)], [(160, 70), (160, 630), (440, 630), (440, 70)]):
        pen.moveTo(pts[0]); [pen.lineTo(p) for p in pts[1:]]; pen.closePath()
    glyphs = {'.notdef': (600, box)}
    cmap = {}
    for char, (width, path) in source.items():
        cmap[ord(char)] = glyph_name(char)
        glyphs[glyph_name(char)] = (width, path)
    for gname, (width, path) in layout['extras'].items():
        glyphs[gname] = (width, path)
    if 'space' not in glyphs:
        glyphs['space'] = (248, pathops.Path()); cmap[32] = 'space'
    order = list(glyphs)
    metrics, charstrings = {}, {}
    for name, (width, path) in glyphs.items():
        path = fix_cff_winding(path)
        pen = T2CharStringPen(width, None)
        path.draw(pen)
        charstrings[name] = pen.getCharString(private=None, globalSubrs=None)
        metrics[name] = (width, round(path.bounds[0]) if list(path.verbs) else 0)
    style = spec['name']
    psname = f"SEIHouseNoto-{style.replace(' ', '')}"
    fb = FontBuilder(UPM, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=960, descent=-260)
    ribbi = style in ('Regular', 'Bold', 'Italic', 'Bold Italic')
    weight_name = style.removesuffix(' Night').replace(' Italic', '').replace('Italic', 'Regular')
    suffix = ' Night' if grade else ''
    legacy_family = FAMILY if ribbi else (
        f'{FAMILY} Night' if grade and weight_name == 'Regular' else f'{FAMILY} {weight_name}{suffix}')
    fb.setupNameTable(dict(
        familyName=legacy_family,
        styleName=style if ribbi else ('Italic' if italic else 'Regular'),
        **({} if ribbi else dict(typographicFamily=FAMILY, typographicSubfamily=style)), uniqueFontIdentifier=f'{psname}-{VERSION}',
        fullName=f'{FAMILY} {style}', psName=psname, version='Version '+VERSION,
        copyright='Original drawings for SEIHouse Productions LLC, 2026.',
        description='Current Latin, Cyrillic, and Greek release for SEIHouse Noto, autohinted for screen reading. Wider script coverage remains ahead.'))
    fb.setupOS2(version=4, sTypoAscender=960, sTypoDescender=-260, sTypoLineGap=0, usWinAscent=1180,
                usWinDescent=420, sxHeight=letters.X, sCapHeight=letters.CAP, usWeightClass=spec['cls'], fsType=0,
                fsSelection=(0xC0 if weight_name != 'Bold' and not italic else 0xA0 if weight_name == 'Bold' else 0x80) | (0x01 if italic else 0),
                achVendID='SEIH')
    fb.setupPost(italicAngle=-letters.SLANT if italic else 0, underlinePosition=-120, underlineThickness=60)
    if italic:
        fb.font['hhea'].caretSlopeRise = 1000
        fb.font['hhea'].caretSlopeRun = round(1000*math.tan(math.radians(letters.SLANT)))
    fb.font['head'].fontRevision = float(VERSION)
    fb.font['OS/2'].recalcUnicodeRanges(fb.font)
    fb.font['OS/2'].recalcCodePageRanges(fb.font)
    axes = [dict(tag='wght', name='Weight', values=[dict(value=spec['cls'], name=weight_name, flags=(0x2 if weight_name == 'Regular' else 0))])]
    if grade:
        axes.append(dict(tag='GRAD', name='Grade', values=[dict(value=grade, name='Night')]))
    axes.append(dict(tag='ital', name='Italic', values=[dict(value=1, name='Italic')] if italic else
                     [dict(value=0, name='Roman', flags=0x2, linkedValue=1)]))
    buildStatTable(fb.font, axes, elidedFallbackName=2)
    sh_ref = letters.Sheet(spec['weight'], spec.get('tilt', 0.0), italic=italic, grade=grade)
    wide = sh_ref.wide * (letters.CONDENSE if italic else 1)
    std_vw = round(sh_ref.lc.thick * wide)
    std_hw = round(sh_ref.lc.thin)
    stem_v = sorted({std_vw, round(sh_ref.fig.thick * wide), round(sh_ref.uc.thick * wide)})
    stem_h = sorted({round(sh_ref.lc.thin * (.89 - .20 * sh_ref.heavy)), std_hw, round(sh_ref.uc.thin)})
    private = dict(PRIVATE, StdVW=std_vw, StdHW=std_hw, StemSnapV=stem_v, StemSnapH=stem_h)
    fb.setupCFF(psname, dict(FullName=f'{FAMILY} {style}', FamilyName=FAMILY, Weight=weight_name,
                             **(dict(ItalicAngle=-letters.SLANT) if italic else {})), charstrings, private)
    if grade and day_style:
        pairs, exceptions, fea_text = day_pairs, day_exceptions, day_fea
    else:
        pairs, exceptions = spacing.kerning(source, groups, ghosts=ghosts)
        fea_text = build_features(source, groups, layout, pairs, exceptions, italic=italic)
        if day_cache is not None:
            day_cache[spec['name']] = (source, groups, ghosts, layout, pairs, exceptions, fea_text)
    addOpenTypeFeaturesFromString(fb.font, fea_text)
    fb.font['head'].macStyle = (1 if weight_name == 'Bold' else 0) | (2 if italic else 0)
    fb.font['head'].created = fb.font['head'].modified = 3877200000
    out = Path(out_dir or ROOT/'fonts')
    out.mkdir(parents=True, exist_ok=True)
    raw_buf = io.BytesIO()
    fb.save(raw_buf)
    otf_bytes = autohint_bytes(raw_buf.getvalue(), psname)
    with TTFont(io.BytesIO(otf_bytes), recalcTimestamp=False) as hinted:
        hinted.flavor = 'woff2'
        woff2_buf = io.BytesIO()
        hinted.save(woff2_buf)
    woff2_bytes = woff2_buf.getvalue()
    (out/f'{psname}.otf').write_bytes(otf_bytes)
    (out/f'{psname}.woff2').write_bytes(woff2_bytes)
    return dict(style=style, psname=psname, glyphs=len(order), kerning_pairs=len(pairs)+len(exceptions), characters=''.join(source),
                hinted=True, sha256=hashlib.sha256(woff2_bytes).hexdigest())


def glyph_proof(psname='SEIHouseNoto-Regular', columns=12):
    """Draw every encoded glyph from the built font, with baseline and x-height guides."""
    from fontTools.pens.svgPathPen import SVGPathPen
    with TTFont(ROOT/'fonts'/f'{psname}.otf') as font:
        cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
        codes = [c for c in sorted(cmap) if c not in (0x20, 0xA0)]
        rows = -(-len(codes)//columns)
        cell_w, cell_h = 100, 132
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{columns*cell_w+24}" height="{rows*cell_h+56}" '
                 f'viewBox="0 0 {columns*cell_w+24} {rows*cell_h+56}">',
                 '<rect width="100%" height="100%" fill="#fffcf6"/>',
                 f'<text x="12" y="28" font-family="sans-serif" font-size="16" fill="#273b35">'
                 f'SEIHouse Noto Redraw 02 {psname.split("-")[1]}: every encoded glyph ({len(codes)})</text>']
        for i, code in enumerate(codes):
            x, y = (i % columns)*cell_w+12, (i//columns)*cell_h+48
            pen = SVGPathPen(glyphs)
            glyphs[cmap[code]].draw(pen)
            advance = font['hmtx'][cmap[code]][0]
            offset = (cell_w-8-advance*.08)/2
            parts += [f'<path d="M{x} {y+84} h{cell_w-8} M{x} {y+84-letters.X*.08:.1f} h{cell_w-8}" stroke="#e2e4d8" fill="none"/>',
                      f'<path d="{pen.getCommands()}" transform="translate({x+offset:.1f} {y+84}) scale(.08 -.08)" fill="#273b35"/>',
                      f'<text x="{x}" y="{y+116}" font-family="sans-serif" font-size="9" fill="#65736a">U+{code:04X}</text>']
        parts.append('</svg>')
        (ROOT/'proofs').mkdir(exist_ok=True)
        (ROOT/'proofs'/('redraw-glyphs.svg' if psname.endswith('-Regular') else 'redraw-glyphs-italic.svg')).write_text('\n'.join(parts)+'\n', encoding='utf-8')


def sync_page(characters):
    """Tell the comparison page exactly which characters the fonts hold."""
    import re
    page = (ROOT/'index.html').read_text(encoding='utf-8')
    literal = json.dumps(''.join(sorted(set(characters) - {'\u00a0'})), ensure_ascii=False)
    page, count = re.subn(r'/\*CHARSET\*/.*?/\*END\*/', lambda m: f'/*CHARSET*/{literal}/*END*/', page, flags=re.S)
    if count != 1:
        raise ValueError('index.html has no single CHARSET marker')
    (ROOT/'index.html').write_text(page, encoding='utf-8')


def _build_group(args):
    specs, out_dir = args
    day_cache = {}
    return [build_font(spec, out_dir=out_dir, day_cache=day_cache) for spec in specs]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build and autohint SEIHouse Noto Redraw 02 fonts.')
    parser.add_argument('--out-dir', type=Path, default=None,
                        help='Write built OTF/WOFF2 faces and reports.json to a custom directory.')
    args = parser.parse_args()
    out_dir = args.out_dir
    target_dir = (out_dir or ROOT/'fonts').resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    night_by_day = {spec['day_style']: spec for spec in NIGHTS}
    with tempfile.TemporaryDirectory(prefix='.noto-build-', dir=target_dir.parent) as stage_name:
        stage_dir = Path(stage_name)
        tasks = [([spec] + ([night_by_day[spec['name']]] if spec['name'] in night_by_day else []), stage_dir)
                 for spec in WEIGHTS + ITALICS]
        workers = min(len(tasks), os.cpu_count() or 1)
        if workers > 1:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                by_style = {r['style']: r for chunk in pool.map(_build_group, tasks) for r in chunk}
        else:
            by_style = {r['style']: r for chunk in map(_build_group, tasks) for r in chunk}
        reports = [by_style[spec['name']] for spec in WEIGHTS + ITALICS + NIGHTS]
        for report in reports:
            for ext in ('.otf', '.woff2'):
                os.replace(stage_dir/f"{report['psname']}{ext}", target_dir/f"{report['psname']}{ext}")
    summary = [{k: r[k] for k in ('style', 'glyphs', 'kerning_pairs', 'sha256')} for r in reports]
    if out_dir is None:
        (ROOT/'manifest.json').write_text(json.dumps(dict(
            family=FAMILY, version=VERSION, status=STATUS, hinted=True, foundation='Balanced (Study B)',
            metrics=dict(unitsPerEm=UPM, xHeight=letters.X, capHeight=letters.CAP, ascender=letters.ASC, descender=letters.DESC),
            fonts=reports), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        sync_page(reports[0]['characters'])
        glyph_proof()
        glyph_proof('SEIHouseNoto-Italic')
    else:
        (out_dir/'reports.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))
