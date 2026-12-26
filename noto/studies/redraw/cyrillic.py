"""SEIHouse Noto redraw: Cyrillic base letters, cursive italics, and SRB/MKD locl forms.

All coordinates are original drawings on Redraw 02's 1000-unit em (X=520, CAP=700,
ASC=744, DESC=-212, OV=11) using pen.py's modulated ribbons and corner softening.
Covers all 82 Cyrillic base atoms needed for Belarusian, Bulgarian, Macedonian,
Russian, Serbian, and Ukrainian (precomposed ЀЁЃЇЌЍЎЙѐёѓїќѝўй compose via letters.py).
"""
from __future__ import annotations

from pen import Style, bar, flip_x, keep, minus, move, oval_d, rect, reflect, ribbon, rotate180, soften, union

X, CAP, ASC, DESC, OV = 520, 700, 744, -212, 11
K = 0.585

# Horizontal anchor overrides (relative to ink/ghost bounds x0..x1) for Cyrillic bases.
CYRILLIC_TOP_ANCHORS = {
    'Г': lambda x0, x1, s, S: x0 + S/2 + 88,
    'г': lambda x0, x1, s, S: (x0 + x1)/2 - 10,
    'Ґ': lambda x0, x1, s, S: x0 + S/2 + 64,
    'ґ': lambda x0, x1, s, S: x0 + s/2 + 54,
    'К': lambda x0, x1, s, S: (x0 + x1)/2 - 14,
    'к': lambda x0, x1, s, S: (x0 + x1)/2 - 10,
    'У': lambda x0, x1, s, S: (x0 + x1)/2 + 16,
    'у': lambda x0, x1, s, S: (x0 + x1)/2 + 12,
    'Є': lambda x0, x1, s, S: (x0 + x1)/2 + 16,
    'є': lambda x0, x1, s, S: (x0 + x1)/2 + 10,
    'Э': lambda x0, x1, s, S: (x0 + x1)/2 - 16,
    'э': lambda x0, x1, s, S: (x0 + x1)/2 - 10,
    'Ъ': lambda x0, x1, s, S: (x0 + x1)/2 + 28,
    'ъ': lambda x0, x1, s, S: (x0 + x1)/2 + 22,
    'Ь': lambda x0, x1, s, S: x0 + S/2 + 96,
    'ь': lambda x0, x1, s, S: x0 + s/2 + 76,
    'Б': lambda x0, x1, s, S: (x0 + x1)/2 - 14,
    'б': lambda x0, x1, s, S: (x0 + x1)/2 - 10,
    'Д': lambda x0, x1, s, S: (x0 + x1)/2 + 14,
    'д': lambda x0, x1, s, S: (x0 + x1)/2 + 8,
    'Л': lambda x0, x1, s, S: (x0 + x1)/2 + 26,
    'л': lambda x0, x1, s, S: (x0 + x1)/2 + 18,
    'Я': lambda x0, x1, s, S: (x0 + x1)/2 + 18,
    'я': lambda x0, x1, s, S: (x0 + x1)/2 + 14,
}


def _arch_d(cl, cr, top, depth=182, lean=.585, down=0):
    px = cl + lean*(cr-cl)
    rx = cr - px
    ysh = top - rx*1.04
    return (f"M{cl} {top-depth} C{cl+26} {top-94} {px-(px-cl)*.52} {top} {px} {top} "
            f"C{px+K*rx} {top} {cr} {ysh+K*rx*1.04} {cr} {ysh} L{cr} {down}")


def draw_cyrillic(sh, composed_meta):
    """Populate Cyrillic capitals, lowercase, cursive italics, dotless bases, and SRB/MKD locl extras."""
    lc, uc = sh.lc, sh.uc
    s, h, hv = lc.thick, lc.thin, sh.heavy
    S, uh = uc.thick, uc.thin
    top, bot = X+OV-h/2, -OV+h/2
    utop, ubot = CAP+OV-uh/2, -OV+uh/2
    ft, fb = CAP-uh/2, uh/2
    l_ft, l_fb = X-h/2, h/2
    uc_cross = uh*(.47 - .08*hv)
    lc_cross = h*(.46 - .08*hv)
    N, B = 74, 40
    UN, UB = 88, 50
    g = sh.glyphs
    put = sh.put

    # Italic exit-stroke helper matching letters.cursive().
    foot = h/2-6
    short = 1 - .5*hv
    bend, reach, flick = foot + 1.12*s, .8*s*short, .54*s*short

    def exit_tail(cx):
        return (f" C{cx} {foot+.5*(bend-foot)} {cx+.45*reach} {foot} {cx+reach} {foot} "
                f"C{cx+reach+.44*flick} {foot} {cx+reach+.78*flick} {foot+.06*s} {cx+reach+flick} {foot+.16*s}")

    def exit_stem(cx, y):
        return ribbon(f"M{cx} {y} L{cx} {bend}" + exit_tail(cx), lc, {3: .9})

    def copy_homoglyph(cyrl, latn):
        g[cyrl] = g[latn]
        if latn in sh.ghosts:
            sh.ghosts[cyrl] = sh.ghosts[latn]

    # ---------------------------------------------------------------- Cyrillic capitals (41 atoms)
    for cyrl, latn in [('А', 'A'), ('В', 'B'), ('Е', 'E'), ('І', 'I'), ('Ј', 'J'),
                       ('К', 'K'), ('М', 'M'), ('Н', 'H'), ('О', 'O'), ('Р', 'P'),
                       ('С', 'C'), ('Ѕ', 'S'), ('Т', 'T'), ('Х', 'X')]:
        copy_homoglyph(cyrl, latn)

    # Б (U+0411)
    bm_u = 408 - 6*hv
    bm_s = .94 - .22*hv
    b_bowl_u = ribbon(
        f"M{S/2} {bm_u} L306 {bm_u} C448 {bm_u} {522+10*hv} 342 {522+10*hv} 214 "
        f"C{522+10*hv} 96 444 {fb} 302 {fb} L{S/2} {fb}",
        uc, {0: bm_s, 1: bm_s, 2: 1.02 - .08*hv}
    )
    put('Б', [rect(0, 0, S, CAP), rect(S/2, CAP-uh, 466, CAP), b_bowl_u], UN, 38, uc)

    # Г (U+0413) & Ґ (U+0490)
    put('Г', [rect(0, 0, S, CAP), rect(S/2, CAP-uh, 412, CAP)], UN, 14, uc)
    put('Ґ', [rect(0, 0, S, CAP), rect(S/2, CAP-uh, 424, CAP), rect(424-S*.88, CAP-uh, 424, CAP+74)], UN, 18, uc)

    # Д (U+0414): curved left leg + right stem + baseline shelf + two descender feet.
    df = S*.90
    de_left = ribbon(
        f"M176 {ft} C176 472 152 212 96 52 L96 {fb}", uc, {0: .96, 1: .98}
    )
    put('Д', [de_left, rect(176-S/2, CAP-uh, 560, CAP), rect(560-S, 0, 560, CAP),
              rect(0, 0, 646, uh), rect(0, -124, df, uh), rect(646-df, -124, 646, uh)], 22, 22, uc)

    # Ђ (U+0402): Serbian Dje — T-bar, stem, arch curving into a descender hook.
    dje_arch = ribbon(
        f"M{192+S/2} 418 L296 418 C438 418 522 356 522 238 L522 -46 "
        f"C522 -136 462 {DESC+uh/2} 376 {DESC+uh/2} C336 {DESC+uh/2} 302 -164 276 -148",
        uc, {0: .92, 2: 1.0, 4: 1.04}
    )
    put('Ђ', [rect(0, CAP-uh, 476, CAP), rect(192, 0, 192+S, CAP), dje_arch], 18, 36, uc)

    # Є (U+0404): Ukrainian Ye.
    C_d = (f"M606 548 C552 630 470 {utop} 378 {utop} C186 {utop} {S/2+1} 546 {S/2+1} {CAP/2} "
           f"C{S/2+1} 154 186 {ubot} 380 {ubot} C474 28 554 76 614 152")
    C_raw = minus(minus(ribbon(C_d, uc, {0: 1.05, 4: 1.05}), rect(598, CAP/2, 900, 900)),
                  rect(606, -100, 900, CAP/2))
    put('Є', [C_raw, rect(S/2, CAP/2-uc_cross, 486, CAP/2+uc_cross)], UB, 34, uc)

    # Ж (U+0416): Zhe — central stem + symmetric upper/lower diagonal legs.
    zhe_s = S - 4
    zhe_cx = 406
    zhe_r = union(
        bar((zhe_cx, 358), (748, CAP), uh+4, 'perp', 'h'),
        bar((zhe_cx+58, 398), (776, 0), zhe_s, 'perp', 'h'),
    )
    zhe_l = flip_x(zhe_r, zhe_cx)
    put('Ж', [rect(zhe_cx-zhe_s/2, 0, zhe_cx+zhe_s/2, CAP), zhe_r, zhe_l], 16, 16, uc)

    # З (U+0417): Ze — open double bowl matching 3/Ɛ.
    mz_u = .90 - .18*hv
    yz_u = 374 - 6*hv
    ze_u = union(
        ribbon(f"M64 600 C124 656 202 {utop} 296 {utop} C414 {utop} {486+14*hv} 620 {486+14*hv} 532 "
               f"C{486+14*hv} 444 414 {yz_u} 282 {yz_u} L224 {yz_u}", uc, {0: 1.04, 3: mz_u, 4: mz_u}),
        ribbon(f"M224 {yz_u} L294 {yz_u} C438 {yz_u} {522+16*hv} 308 {522+16*hv} 202 "
               f"C{522+16*hv} 86 424 {ubot} 280 {ubot} C180 {ubot} 102 58 34 126", uc, {0: mz_u, 1: mz_u, 4: 1.04}),
    )
    ze_u = minus(minus(ze_u, rect(-160, 520, 74, 820)), rect(-160, -120, 48, 210))
    put('З', ze_u, 32, UB, uc)

    # И (U+0418): mirror of N.
    iw_u = 594
    i_cyrl_u = union(rect(0, 0, S-6, CAP), rect(iw_u-S+6, 0, iw_u, CAP),
                     bar((50, -12), (iw_u-50, CAP+12), S+2, 'h', 'h'))
    put('И', keep(i_cyrl_u, y0=0, y1=CAP), UN-2, UN-2, uc)

    # Л (U+041B): curved left leg + top bar + right stem.
    el_leg_u = ribbon(
        f"M192 {ft} C192 438 164 134 94 24 C68 -4 38 -2 8 2", uc, {0: .96, 1: .98, 2: .94}
    )
    el_leg_u = keep(el_leg_u, y0=0, y1=CAP, x0=16)
    put('Л', [el_leg_u, rect(192-S/2, CAP-uh, 554, CAP), rect(554-S, 0, 554, CAP)], 16, UN, uc)

    # Љ (U+0409): Lje — Л fused with Ь bowl on shared stem.
    lje_s = S - 4
    lje_leg = keep(ribbon(
        f"M176 {ft} C176 440 152 138 92 22 C66 -18 32 -24 0 -20", uc.but(thick=lje_s), {0: .96, 1: .98, 2: .94}
    ), y0=0, y1=CAP, x0=24)
    lje_sx = 416
    lje_bowl = ribbon(
        f"M{lje_sx+lje_s/2} {bm_u-10} L{lje_sx+176} {bm_u-10} C{lje_sx+298} {bm_u-10} {lje_sx+362+10*hv} 336 "
        f"{lje_sx+362+10*hv} 206 C{lje_sx+362+10*hv} 86 {lje_sx+294} {fb} {lje_sx+174} {fb} L{lje_sx+lje_s/2} {fb}",
        uc.but(thick=lje_s), {0: bm_s, 1: bm_s, 2: 1.0 - .08*hv}
    )
    put('Љ', [lje_leg, rect(172-lje_s/2, CAP-uh, lje_sx+lje_s, CAP),
              rect(lje_sx, 0, lje_sx+lje_s, CAP), lje_bowl], 14, 34, uc)

    # Њ (U+040A): Nje — Н fused with Ь bowl.
    nje_s = S - 4
    nje_sx = 392
    nje_bowl = ribbon(
        f"M{nje_sx+nje_s/2} {bm_u-10} L{nje_sx+176} {bm_u-10} C{nje_sx+298} {bm_u-10} {nje_sx+362+10*hv} 336 "
        f"{nje_sx+362+10*hv} 206 C{nje_sx+362+10*hv} 86 {nje_sx+294} {fb} {nje_sx+174} {fb} L{nje_sx+nje_s/2} {fb}",
        uc.but(thick=nje_s), {0: bm_s, 1: bm_s, 2: 1.0 - .08*hv}
    )
    put('Њ', [rect(0, 0, nje_s, CAP), rect(nje_s/2, 362-uc_cross, nje_sx+nje_s/2, 362+uc_cross),
              rect(nje_sx, 0, nje_sx+nje_s, CAP), nje_bowl], UN-6, 34, uc)

    # П (U+041F)
    pw_u = 560
    put('П', [rect(0, 0, S, CAP), rect(pw_u-S, 0, pw_u, CAP), rect(0, CAP-uh, pw_u, CAP)], UN, UN, uc)

    # Ћ (U+040B): Serbian Tshe — T-bar + stem + capital n-arch to baseline.
    tshe_arch = ribbon(
        f"M{178+S/2} 418 L286 418 C432 418 514 352 514 226 L514 0", uc, {0: .92, 2: 1.0}
    )
    put('Ћ', [rect(0, CAP-uh, 464, CAP), rect(178, 0, 178+S, CAP), tshe_arch], 18, UN-14, uc)

    # У (U+0423): Cyrillic U — sweeping diagonal + curved baseline tail.
    u_tail_u = ribbon(
        f"M552 {CAP+16} L274 112 C232 24 186 {ubot} 106 {ubot} C68 {ubot} 36 22 10 38",
        uc, {0: .94, 1: .94, 3: 1.02}
    )
    put('У', [bar((44, CAP), (294, 184), S-1, 'h', 'perp'), keep(u_tail_u, y1=CAP)], 10, 12, uc)

    # Ф (U+0424): Ef — central stem + broad horizontal oval.
    ef_st = uc.but(thick=S*.88, thin=uh*.88)
    ef_w = 696 + 16*hv
    ef_oval = ribbon(oval_d(ef_st.thick/2, 108+ef_st.thin/2, ef_w-ef_st.thick/2, 592-ef_st.thin/2, K), ef_st,
                     {1: 1.0, 3: 1.0})
    put('Ф', [rect(ef_w/2-S/2, 0, ef_w/2+S/2, CAP), ef_oval], 36, 36, uc)

    # Ц (U+0426)
    put('Ц', [rect(0, 0, S, CAP), rect(pw_u-S, 0, pw_u, CAP),
              rect(0, 0, pw_u+74, uh), rect(pw_u+74-df, -124, pw_u+74, uh)], UN, 24, uc)

    # Ч (U+0427)
    che_u = ribbon(
        f"M{S/2} {CAP} L{S/2} 450 C{S/2} 318 118 264 256 264 C354 264 426 290 {504-S/2} 336",
        uc, {2: .96, 3: .76}
    )
    put('Ч', [che_u, rect(504-S, 0, 504, CAP)], UN-10, UN, uc)

    # Џ (U+040F): Dzhe — U/square frame + centered descender tail.
    put('Џ', [rect(0, 0, S, CAP), rect(pw_u-S, 0, pw_u, CAP),
              rect(0, 0, pw_u, uh), rect(pw_u/2-df/2, -124, pw_u/2+df/2, uh)], UN, UN, uc)

    # Ш (U+0428) & Щ (U+0429)
    sh_s = S - 8
    sh_w = 788 + 16*hv
    sha_parts = [
        rect(0, 0, sh_s, CAP),
        rect(sh_w/2-sh_s/2, 0, sh_w/2+sh_s/2, CAP),
        rect(sh_w-sh_s, 0, sh_w, CAP),
        rect(0, 0, sh_w, uh),
    ]
    put('Ш', sha_parts, UN-6, UN-6, uc)
    put('Щ', [*sha_parts, rect(sh_w-sh_s, 0, sh_w+72, uh), rect(sh_w+72-df, -124, sh_w+72, uh)], UN-6, 24, uc)

    # Ь (U+042C), Ъ (U+042A), Ы (U+042B)
    soft_bowl_u = ribbon(
        f"M{S/2} {bm_u-8} L264 {bm_u-8} C404 {bm_u-8} {476+10*hv} 338 {476+10*hv} 206 "
        f"C{476+10*hv} 86 398 {fb} 260 {fb} L{S/2} {fb}",
        uc, {0: bm_s, 1: bm_s, 2: 1.02 - .08*hv}
    )
    put('Ь', [rect(0, 0, S, CAP), soft_bowl_u], UN, 36, uc)
    put('Ъ', [rect(0, CAP-uh, 148+S, CAP), rect(148, 0, 148+S, CAP), move(soft_bowl_u, 148)], 22, 36, uc)
    yeru_s = S - 4
    yeru_bowl = ribbon(
        f"M{yeru_s/2} {bm_u-8} L246 {bm_u-8} C376 {bm_u-8} {442+10*hv} 336 {442+10*hv} 206 "
        f"C{442+10*hv} 86 372 {fb} 244 {fb} L{yeru_s/2} {fb}",
        uc.but(thick=yeru_s), {0: bm_s, 1: bm_s, 2: 1.0 - .08*hv}
    )
    yeru_rx = 556 + 14*hv
    put('Ы', [rect(0, 0, yeru_s, CAP), yeru_bowl, rect(yeru_rx, 0, yeru_rx+yeru_s, CAP)], UN-6, UN-6, uc)

    # Э (U+042D): reflected C + middle bar.
    put('Э', [flip_x(C_raw, 305), rect(134, CAP/2-uc_cross, 610-S/2, CAP/2+uc_cross)], 34, UB, uc)

    # Ю (U+042E): stem + bridge + compact O.
    yu_s = S - 6
    yu_o_l, yu_o_r = 228 + 12*hv, 742 + 24*hv
    yu_oval = ribbon(oval_d(yu_o_l+yu_s/2, ubot, yu_o_r-yu_s/2, utop, K), uc.but(thick=yu_s), {1: 1.02, 3: 1.02})
    put('Ю', [rect(0, 0, yu_s, CAP), rect(yu_s/2, 350-uc_cross, yu_o_l+yu_s/2, 350+uc_cross), yu_oval], UN-6, UB-4, uc)

    # Я (U+042F): reflected R.
    ya_rb = 322
    ya_bowl = ribbon(
        f"M{S/2} {ft} L300 {ft} C440 {ft} 514 602 514 492 C514 384 440 {ya_rb} 300 {ya_rb} L{S/2} {ya_rb}",
        uc, {2: 1.02}
    )
    ya_raw = union(rect(0, 0, S, CAP), ya_bowl, bar((306, ya_rb+10), (536, 0), S, 'perp', 'h'))
    put('Я', flip_x(ya_raw, 268), 14, UN, uc)

    # ---------------------------------------------------------------- Cyrillic lowercase (41 atoms)
    for cyrl, latn in [('а', 'a'), ('е', 'e'), ('і', 'i'), ('ј', 'j'), ('о', 'o'),
                       ('р', 'p'), ('с', 'c'), ('ѕ', 's'), ('х', 'x'), ('у', 'y')]:
        copy_homoglyph(cyrl, latn)

    # Dotless Cyrillic і and ј for ccmp Dotless before @TOP (Belarusian/Ukrainian і́ etc.)
    sh.extras['u0456.dotless'] = g['ı']
    composed_meta['u0456.dotless'] = ('і', 'dotless', 0)
    sh.extras['u0458.dotless'] = g['ȷ']
    composed_meta['u0458.dotless'] = ('ј', 'dotless', 0)

    # Shared lowercase bowls & strokes
    bw = 494
    o_w = 508
    # б (U+0431): round lower bowl + rising S-neck to ascender height; plus SRB/MKD upright/italic alternate.
    be_bowl = ribbon(oval_d(s/2+1, bot, o_w-s/2-1, top-24, K), lc, {1: 1.0, 3: 1.0})
    be_neck = ribbon(
        f"M{s/2+2} 252 C{s/2+2} 476 74 606 206 648 C306 678 408 688 474 736",
        lc, {0: .94, 1: .92, 2: .92}
    )
    put('б', [be_bowl, be_neck], B, B)

    # Serbian/Macedonian б (u0431.loclSRB): upright angled top hook; italic graceful delta-like hook.
    if sh.italic:
        be_srb_neck = ribbon(
            f"M{o_w/2-22} {top-12} C{o_w/2-78} 588 122 652 178 708 C222 750 326 750 404 716",
            lc, {0: .76, 1: .94, 2: .92}
        )
    else:
        be_srb_neck = ribbon(
            f"M{o_w-s/2-24} 388 C{o_w-s/2-10} 546 392 656 266 716 C204 744 134 742 74 714",
            lc, {0: .78, 1: .96, 2: .94}
        )
    be_srb_p = soften(union(be_bowl, be_srb_neck), lc)
    bx0, _, bx1, _ = be_srb_p.bounds
    lsb_b, rsb_b = B*sh.tight, B*sh.tight
    sh.extras['u0431.loclSRB'] = (round(bx1-bx0+lsb_b+rsb_b), move(be_srb_p, lsb_b-bx0))
    composed_meta['u0431.loclSRB'] = ('б', 'locl', 0)

    # в (U+0432): lowercase double bowl.
    vm_l = 278 - 6*hv
    vm_s = .88 - .28*hv
    ve_s = lc.but(thick=s*.94, thin=h*.92)
    vs = ve_s.thick
    v_ft, v_fb = X - ve_s.thin/2, ve_s.thin/2
    put('в', [
        rect(0, 0, vs, X),
        ribbon(f"M{vs/2} {v_ft} L232 {v_ft} C334 {v_ft} {396+12*hv} 460 {396+12*hv} 390 "
               f"C{396+12*hv} 322 336 {vm_l} 236 {vm_l} L{vs/2} {vm_l}",
               ve_s, {2: .96 - .12*hv, 3: vm_s, 4: vm_s}),
        ribbon(f"M{vs/2} {vm_l} L250 {vm_l} C364 {vm_l} {430+12*hv} 234 {430+12*hv} 150 "
               f"C{430+12*hv} 68 360 {v_fb} 246 {v_fb} L{vs/2} {v_fb}",
               ve_s, {0: vm_s, 1: vm_s, 2: .98 - .10*hv})
    ], N, 36)

    # г (U+0433) & ґ (U+0491) + SRB/MKD italic г/ѓ
    if sh.italic:
        # Classic Russian cursive s-wave г with open bends that never pinch at Bold.
        ghe_it = union(
            ribbon(f"M38 410 C82 478 142 {top} 214 {top} C284 {top} 326 462 326 392 "
                   f"C326 326 270 282 194 242", lc, {0: .94, 2: .94, 3: .94}),
            ribbon(f"M194 242 C116 200 66 154 66 94 C66 28 118 {bot} 198 {bot} "
                   f"C256 {bot} 302 18 338 66", lc, {0: .94, 1: .94, 3: .94}),
        )
        put('г', ghe_it, 24, 22)
    else:
        put('г', [rect(0, 0, s, X), rect(s/2, X-h, 318, X)], N, 12)

    put('ґ', [rect(0, 0, s, X), rect(s/2, X-h, 326, X), rect(326-s*.86, X-h, 326, X+66)], N, 16)

    # u0433.loclSRB: curved italic i-stem with horizontal overbar above x-height.
    ghe_srb_bar_y = X + 52
    ghe_srb_bar_h = h*.72
    ghe_srb_stem = exit_stem(s/2+60, X)
    ghe_srb_p = soften(union(ghe_srb_stem, rect(0, ghe_srb_bar_y, 248, ghe_srb_bar_y+ghe_srb_bar_h)), lc)
    gx0, _, gx1, _ = ghe_srb_p.bounds
    lsb_g, rsb_g = 36*sh.tight, 32*sh.tight
    ghe_srb_adv = round(gx1-gx0+lsb_g+rsb_g)
    ghe_srb_placed = move(ghe_srb_p, lsb_g-gx0)
    sh.extras['u0433.loclSRB'] = (ghe_srb_adv, ghe_srb_placed)
    composed_meta['u0433.loclSRB'] = ('г', 'locl', 0)

    # u0453.loclSRB: Serbian/Macedonian italic ѓ (г.loclSRB + acute above overbar).
    acute_srb = ribbon("M-26 6 L40 112", Style(70*sh.weight, 70*sh.weight, soft=lc.soft), {0: .6, 1: 1.0})
    gs_x0, _, gs_x1, gs_y1 = ghe_srb_placed.bounds
    acute_placed = soften(move(acute_srb, (gs_x0+gs_x1)/2, gs_y1 + 26), lc)
    sh.extras['u0453.loclSRB'] = (ghe_srb_adv, union(ghe_srb_placed, acute_placed))
    composed_meta['u0453.loclSRB'] = ('г', 'locl', 0)

    # д (U+0434) + SRB/MKD italic д (g-like)
    d_bowl_d = reflect(
        f"M{s/2+3} {top-150} C{s/2+34} {top-58} 150 {top} 258 {top} "
        f"C380 {top} {bw-s/2} 406 {bw-s/2} {X/2} C{bw-s/2} 114 380 {bot} 258 {bot} "
        f"C150 {bot} {s/2+34} {bot+58} {s/2+3} {bot+150}", bw/2)
    d_bowl_p = ribbon(d_bowl_d, lc, {0: .52, 2: 1.02 - .06*hv, 4: .52})
    rc_d = bw - s/2

    if sh.italic:
        # Classic Russian cursive ∂-like д: round bowl + curving ascender looping gently leftward.
        de_it_bowl = ribbon(oval_d(s/2+1, bot, o_w-s/2-1, top-14, K), lc, {1: 1.0, 3: 1.0})
        de_it_asc = ribbon(
            f"M{o_w-s/2-4} 274 C{o_w-s/2-4} 496 426 646 286 716 C214 750 132 746 72 710",
            lc, {0: .94, 1: .94, 2: .94}
        )
        put('д', [de_it_bowl, de_it_asc], B, B)
    else:
        dlf = s*.88
        de_l_leg = ribbon(f"M148 {l_ft} C148 352 128 164 80 42 L80 {l_fb}", lc, {0: .94, 1: .96})
        put('д', [de_l_leg, rect(148-s/2, X-h, 456, X), rect(456-s, 0, 456, X),
                  rect(0, 0, 526, h), rect(0, -104, dlf, h), rect(526-dlf, -104, 526, h)], 20, 20)

    # u0434.loclSRB: Serbian/Macedonian italic д — single-storey bowl + descender hook (g-like).
    de_srb_stem = ribbon(
        f"M{rc_d} {X} L{rc_d} -66 C{rc_d} -144 {rc_d-58} {DESC+h/2} {rc_d-126} {DESC+h/2} "
        f"C{rc_d-152} {DESC+h/2} {rc_d-172} -168 {rc_d-192} -158", lc, {3: .96}
    )
    de_srb_p = soften(union(d_bowl_p, de_srb_stem), lc)
    dx0, _, dx1, _ = de_srb_p.bounds
    lsb_d, rsb_d = B*sh.tight, N*sh.tight
    sh.extras['u0434.loclSRB'] = (round(dx1-dx0+lsb_d+rsb_d), move(de_srb_p, lsb_d-dx0))
    composed_meta['u0434.loclSRB'] = ('д', 'locl', 0)

    # ђ (U+0452): Serbian lowercase dje — barred ascender stem + arch + descender hook.
    nw_l = 366 + s
    rc_n = nw_l - s/2
    dje_l_arch = ribbon(
        _arch_d(s/2+3, rc_n, top, depth=222 if sh.italic else 182, down=-70)
        + f" C{rc_n} -144 {rc_n-42} {DESC+h/2} {rc_n-114} {DESC+h/2} C{rc_n-140} {DESC+h/2} {rc_n-162} -170 {rc_n-182} -160",
        lc, {0: .54, 5: 1.05}
    )
    put('ђ', [rect(0, 0, s, ASC), rect(-48, 608, 250, 608+h*.8), dje_l_arch], N, N-6, ref=(0, nw_l))

    # є (U+0454): Ukrainian lowercase ye.
    c_raw = ribbon(
        f"M440 392 C402 458 340 {top} 270 {top} C140 {top} {s/2} 400 {s/2} {X/2} "
        f"C{s/2} 120 140 {bot} 272 {bot} C344 {bot} 406 60 448 122", lc, {0: 1.06, 4: 1.06}
    )
    c_raw = minus(minus(c_raw, rect(424, X/2, 700, 700)), rect(432, -100, 700, X/2))
    put('є', [c_raw, rect(s/2, X/2-lc_cross, 366, X/2+lc_cross)], B, 30)

    # ж (U+0436): lowercase zhe.
    zl_s = s - 4
    zl_cx = 314
    zl_r = union(
        bar((zl_cx, 266), (576, X), h+3, 'perp', 'h'),
        bar((zl_cx+42, 296), (596, 0), zl_s, 'perp', 'h'),
    )
    put('ж', [rect(zl_cx-zl_s/2, 0, zl_cx+zl_s/2, X), zl_r, flip_x(zl_r, zl_cx)], 14, 14)

    # з (U+0437): lowercase ze.
    mz_l = .90 - .18*hv
    yz_l = 274 - 4*hv
    ze_l = union(
        ribbon(f"M56 446 C100 490 156 {top} 224 {top} C312 {top} {368+10*hv} 458 {368+10*hv} 392 "
               f"C{368+10*hv} 324 312 {yz_l} 214 {yz_l} L168 {yz_l}", lc, {0: 1.04, 3: mz_l, 4: mz_l}),
        ribbon(f"M168 {yz_l} L222 {yz_l} C332 {yz_l} {396+12*hv} 224 {396+12*hv} 146 "
               f"C{396+12*hv} 62 320 {bot} 212 {bot} C138 {bot} 80 44 30 96", lc, {0: mz_l, 1: mz_l, 4: 1.04}),
    )
    ze_l = minus(minus(ze_l, rect(-150, 380, 62, 640)), rect(-150, -100, 42, 160))
    put('з', ze_l, 28, B)

    # и (U+0438): upright mirror-N at x-height; italic cursive u.
    if sh.italic:
        copy_homoglyph('и', 'u')
    else:
        iw_l = 456
        i_cyrl_l = union(rect(0, 0, s-4, X), rect(iw_l-s+4, 0, iw_l, X),
                         bar((44, -10), (iw_l-44, X+10), s, 'h', 'h'))
        put('и', keep(i_cyrl_l, y0=0, y1=X), N-2, N-2)

    # к (U+043A): x-height k (matches ĸ).
    put('к', [rect(0, 0, s, X), bar((s/2, 150), (384, X), h+5, 'perp', 'h'),
              bar((196, 322), (406, 0), s, 'perp', 'h')], N, 10)

    # л (U+043B)
    el_leg_l = keep(ribbon(
        f"M158 {l_ft} C158 326 136 106 82 22 C60 -4 34 -2 6 2", lc, {0: .94, 1: .96, 2: .94}
    ), y0=0, y1=X, x0=16)
    if sh.italic:
        put('л', [el_leg_l, rect(158-s/2, X-h, 434, X), exit_stem(434-s/2, X)], 14, N,
            ghost=[el_leg_l, rect(158-s/2, X-h, 434, X), rect(434-s, 0, 434, X)])
    else:
        put('л', [el_leg_l, rect(158-s/2, X-h, 434, X), rect(434-s, 0, 434, X)], 14, N)

    # љ (U+0459) & њ (U+045A)
    ls_l = s - 4
    lm_b = 316 - 6*hv
    lm_s = .92 - .22*hv
    lje_leg_l = keep(ribbon(
        f"M144 {l_ft} C144 328 124 108 74 22 C54 -4 30 -2 4 2", lc.but(thick=ls_l), {0: .94, 1: .96, 2: .94}
    ), y0=0, y1=X, x0=12)
    lje_lsx = 342
    lje_lbowl = ribbon(
        f"M{lje_lsx+ls_l/2} {lm_b} L{lje_lsx+142} {lm_b} C{lje_lsx+238} {lm_b} {lje_lsx+288+10*hv} 260 "
        f"{lje_lsx+288+10*hv} 158 C{lje_lsx+288+10*hv} 62 {lje_lsx+234} {l_fb} {lje_lsx+140} {l_fb} L{lje_lsx+ls_l/2} {l_fb}",
        lc.but(thick=ls_l), {0: lm_s, 1: lm_s, 2: .98 - .08*hv}
    )
    put('љ', [lje_leg_l, rect(144-ls_l/2, X-h, lje_lsx+ls_l, X),
              rect(lje_lsx, 0, lje_lsx+ls_l, X), lje_lbowl], 12, 30)

    nje_lsx = 328
    nje_lbowl = ribbon(
        f"M{nje_lsx+ls_l/2} {lm_b} L{nje_lsx+142} {lm_b} C{nje_lsx+238} {lm_b} {nje_lsx+288+10*hv} 260 "
        f"{nje_lsx+288+10*hv} 158 C{nje_lsx+288+10*hv} 62 {nje_lsx+234} {l_fb} {nje_lsx+140} {l_fb} L{nje_lsx+ls_l/2} {l_fb}",
        lc.but(thick=ls_l), {0: lm_s, 1: lm_s, 2: .98 - .08*hv}
    )
    put('њ', [rect(0, 0, ls_l, X), rect(ls_l/2, 266-lc_cross, nje_lsx+ls_l/2, 266+lc_cross),
              rect(nje_lsx, 0, nje_lsx+ls_l, X), nje_lbowl], N-6, 30)

    # м (U+043C)
    mw_l = 588 + 12*hv
    em_s = s - 6
    em_l = union(rect(0, 0, em_s, X), rect(mw_l-em_s, 0, mw_l, X),
                 bar((44, X+10), (mw_l/2, -4), em_s+2, 'h', 'h'),
                 bar((mw_l-44, X+10), (mw_l/2, -4), h+2, 'h', 'h'))
    em_l = keep(em_l, y0=0, y1=X)
    if sh.italic:
        em_it = union(keep(union(rect(0, 0, em_s, X),
                                 bar((44, X+10), (mw_l/2, -4), em_s+2, 'h', 'h'),
                                 bar((mw_l-44, X+10), (mw_l/2, -4), h+2, 'h', 'h')), y0=0, y1=X),
                      ribbon(f"M{mw_l-em_s/2} {X} L{mw_l-em_s/2} {bend}" + exit_tail(mw_l-em_s/2),
                             lc.but(thick=em_s), {3: .9}))
        put('м', em_it, N-4, N-4, ghost=em_l)
    else:
        put('м', em_l, N-4, N-4)

    # н (U+043D)
    hw_l = 446
    put('н', [rect(0, 0, s, X), rect(hw_l-s, 0, hw_l, X), rect(s/2, 266-lc_cross, hw_l-s/2, 266+lc_cross)], N, N)

    # п (U+043F) + u043F.loclSRB (italic cursive u with overbar)
    if sh.italic:
        copy_homoglyph('п', 'n')
    else:
        put('п', [rect(0, 0, s, X), rect(hw_l-s, 0, hw_l, X), rect(0, X-h, hw_l, X)], N, N)

    # Build u043F.loclSRB from italic u + horizontal overbar.
    pe_srb_base = g['u'][1]
    px0, _, px1, _ = (sh.ghosts['u'] if 'u' in sh.ghosts else pe_srb_base).bounds
    pe_bar = soften(rect(px0+12, X+52, px1-12, X+52+h*.72), lc)
    sh.extras['u043F.loclSRB'] = (g['u'][0], union(pe_srb_base, pe_bar))
    composed_meta['u043F.loclSRB'] = ('п', 'locl', 0)

    # т (U+0442) + u0442.loclSRB (italic cursive ш with overbar)
    if sh.italic:
        copy_homoglyph('т', 'm')
    else:
        tw_l = 428
        put('т', [rect(tw_l/2-s/2, 0, tw_l/2+s/2, X), rect(0, X-h, tw_l, X)], 16, 16)

    # ћ (U+045B): Serbian lowercase tshe — barred h.
    if sh.italic:
        tshe_g = [rect(0, 0, s, ASC), rect(-48, 608, 250, 608+h*.8),
                  ribbon(_arch_d(s/2+3, nw_l-s/2, top, 222), lc, {0: .54})]
        tshe_it = [rect(0, 0, s, ASC), rect(-48, 608, 250, 608+h*.8),
                   ribbon(_arch_d(s/2+3, nw_l-s/2, top, 222, down=bend) + exit_tail(nw_l-s/2), lc, {0: .54, 5: .9})]
        put('ћ', tshe_it, N, N-6, ref=(0, nw_l), ghost=tshe_g)
    else:
        put('ћ', [rect(0, 0, s, ASC), rect(-48, 608, 250, 608+h*.8),
                  ribbon(_arch_d(s/2+3, nw_l-s/2, top), lc, {0: .54})], N, N-6, ref=(0, nw_l))

    # ф (U+0444): vertical stem DESC..ASC + broad horizontal x-height oval.
    ef_ls = lc.but(thick=s*.84, thin=h*.84)
    ef_lw = 620 + 18*hv
    ef_loval = ribbon(oval_d(ef_ls.thick/2, bot, ef_lw-ef_ls.thick/2, top, K), ef_ls, {1: 1.0, 3: 1.0})
    put('ф', [rect(ef_lw/2-s/2, DESC, ef_lw/2+s/2, ASC), ef_loval], 34, 34)

    # ш (U+0448), щ (U+0449), ц (U+0446), џ (U+045F)
    dlf = s*.88
    if sh.italic:
        # Cursive ш: inverted italic m (two u-cups + exit stem).
        mw_i = 318
        cup1 = rotate180(ribbon(_arch_d(s/2+3, mw_i+s/2, top, 222, lean=.57), lc, {0: .54}), (mw_i+s)/2, X/2)
        cup2 = move(cup1, mw_i)
        sha_rx = 2*mw_i + s
        sha_ghost = [cup1, cup2, rect(sha_rx-s, 0, sha_rx, X)]
        sha_it = [cup1, cup2, exit_stem(sha_rx-s/2, X)]
        put('ш', sha_it, N-6, N, ghost=sha_ghost)

        # Cursive щ & ц: cursive ш / u base with clean right descender tail.
        tail_x = sha_rx - s/2
        shcha_tail = ribbon(
            f"M{tail_x} {X} L{tail_x} 36 C{tail_x} -48 {tail_x+38} -114 {tail_x+92} -114 "
            f"C{tail_x+116} -114 {tail_x+134} -96 {tail_x+146} -76",
            lc, {3: .94}
        )
        put('щ', [cup1, cup2, shcha_tail], N-6, 20, ref=(0, sha_rx+56))

        u_cup = rotate180(ribbon(_arch_d(s/2+3, nw_l-s/2, top, 222), lc, {0: .54}), nw_l/2, X/2)
        tx = nw_l - s/2
        tse_tail = ribbon(
            f"M{tx} {X} L{tx} 36 C{tx} -48 {tx+38} -114 {tx+92} -114 "
            f"C{tx+116} -114 {tx+134} -96 {tx+146} -76",
            lc, {3: .94}
        )
        put('ц', [u_cup, tse_tail], N-6, 20, ref=(0, nw_l+56))
    else:
        shl_s = s - 8
        shl_w = 640 + 18*hv
        shal_parts = [
            rect(0, 0, shl_s, X),
            rect(shl_w/2-shl_s/2, 0, shl_w/2+shl_s/2, X),
            rect(shl_w-shl_s, 0, shl_w, X),
            rect(0, 0, shl_w, h),
        ]
        put('ш', shal_parts, N-6, N-6)
        put('щ', [*shal_parts, rect(shl_w-shl_s, 0, shl_w+60, h), rect(shl_w+60-dlf, -104, shl_w+60, h)], N-6, 20)
        put('ц', [rect(0, 0, s, X), rect(hw_l-s, 0, hw_l, X),
                  rect(0, 0, hw_l+60, h), rect(hw_l+60-dlf, -104, hw_l+60, h)], N, 20)

    # u0442.loclSRB: Serbian/Macedonian italic т — cursive ш with horizontal overbar above x-height.
    te_srb_base = g['ш'][1]
    tx0, _, tx1, _ = (sh.ghosts['ш'] if 'ш' in sh.ghosts else te_srb_base).bounds
    te_bar = soften(rect(tx0+16, X+52, tx1-16, X+52+h*.72), lc)
    sh.extras['u0442.loclSRB'] = (g['ш'][0], union(te_srb_base, te_bar))
    composed_meta['u0442.loclSRB'] = ('т', 'locl', 0)

    # џ (U+045F)
    put('џ', [rect(0, 0, s, X), rect(hw_l-s, 0, hw_l, X),
              rect(0, 0, hw_l, h), rect(hw_l/2-dlf/2, -104, hw_l/2+dlf/2, h)], N, N)

    # ч (U+0447)
    che_l = ribbon(
        f"M{s/2} {X} L{s/2} 336 C{s/2} 226 98 188 210 188 C292 188 348 210 {416-s/2} 248",
        lc, {2: .94, 3: .76}
    )
    if sh.italic:
        put('ч', [che_l, exit_stem(416-s/2, X)], N-10, N, ghost=[che_l, rect(416-s, 0, 416, X)])
    else:
        put('ч', [che_l, rect(416-s, 0, 416, X)], N-10, N)

    # ь (U+044C), ъ (U+044A), ы (U+044B)
    soft_bowl_l = ribbon(
        f"M{s/2} {lm_b} L210 {lm_b} C326 {lm_b} {384+10*hv} 264 {384+10*hv} 158 "
        f"C{384+10*hv} 62 320 {l_fb} 206 {l_fb} L{s/2} {l_fb}",
        lc, {0: lm_s, 1: lm_s, 2: .98 - .08*hv}
    )
    put('ь', [rect(0, 0, s, X), soft_bowl_l], N, 32)
    put('ъ', [rect(0, X-h, 126+s, X), rect(126, 0, 126+s, X), move(soft_bowl_l, 126)], 18, 32)
    yl_s = s - 4
    yl_bowl = ribbon(
        f"M{yl_s/2} {lm_b} L196 {lm_b} C302 {lm_b} {356+10*hv} 262 {356+10*hv} 158 "
        f"C{356+10*hv} 62 298 {l_fb} 194 {l_fb} L{yl_s/2} {l_fb}",
        lc.but(thick=yl_s), {0: lm_s, 1: lm_s, 2: .96 - .08*hv}
    )
    yl_rx = 456 + 14*hv
    if sh.italic:
        put('ы', [rect(0, 0, yl_s, X), yl_bowl,
                  ribbon(f"M{yl_rx+yl_s/2} {X} L{yl_rx+yl_s/2} {bend}" + exit_tail(yl_rx+yl_s/2),
                         lc.but(thick=yl_s), {3: .9})],
            N-6, N-4, ghost=[rect(0, 0, yl_s, X), yl_bowl, rect(yl_rx, 0, yl_rx+yl_s, X)])
    else:
        put('ы', [rect(0, 0, yl_s, X), yl_bowl, rect(yl_rx, 0, yl_rx+yl_s, X)], N-6, N-4)

    # э (U+044D): reflected c + horizontal crossbar.
    put('э', [flip_x(c_raw, 220), rect(76, X/2-lc_cross, 440-s/2, X/2+lc_cross)], 30, B)

    # ю (U+044E): stem + bridge + compact o.
    yul_s = s - 6
    yul_ol, yul_or = 186 + 12*hv, 614 + 22*hv
    yul_oval = ribbon(oval_d(yul_ol+yul_s/2, bot, yul_or-yul_s/2, top, K), lc.but(thick=yul_s), {1: 1.0, 3: 1.0})
    put('ю', [rect(0, 0, yul_s, X), rect(yul_s/2, X/2-lc_cross, yul_ol+yul_s/2, X/2+lc_cross), yul_oval], N-6, B-2)

    # я (U+044F): lowercase reflected R.
    ya_lb = 236
    ya_lbowl = ribbon(
        f"M{s/2} {l_ft} L216 {l_ft} C324 {l_ft} 382 444 382 362 C382 282 324 {ya_lb} 216 {ya_lb} L{s/2} {ya_lb}",
        lc, {2: 1.0}
    )
    ya_lraw = union(rect(0, 0, s, X), ya_lbowl, bar((220, ya_lb+10), (402, 0), s, 'perp', 'h'))
    ya_lflip = flip_x(ya_lraw, 201)
    if sh.italic:
        ya_lit = union(flip_x(union(ya_lbowl, bar((220, ya_lb+10), (402, 0), s, 'perp', 'h')), 201),
                       exit_stem(402-s/2, X))
        put('я', ya_lit, 12, N, ghost=ya_lflip)
    else:
        put('я', ya_lflip, 12, N)
