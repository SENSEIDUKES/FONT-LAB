"""SEIHouse Noto redraw: Monotonic Greek base letters.

All coordinates are original drawings on Redraw 02's 1000-unit em (X=520, CAP=700,
ASC=744, DESC=-212, OV=11) using pen.py's modulated ribbons and corner softening.
Covers all 49 Greek base atoms (Α-Ω, α-ω, ς); precomposed tonos and dialytika
forms (Ά-Ώ, ΪΫ, ά-ώ, ϊϋ, ΐΰ) compose via letters.py.
"""
from __future__ import annotations

from pen import Style, bar, flip_x, keep, minus, move, oval_d, rect, ribbon, union

X, CAP, ASC, DESC, OV = 520, 700, 744, -212, 11
K = 0.585

# Horizontal anchor overrides (relative to ink/ghost bounds x0..x1) for Greek bases.
GREEK_TOP_ANCHORS = {
    'α': lambda x0, x1, s, S: (x0 + x1)/2 - 22,
    'ε': lambda x0, x1, s, S: (x0 + x1)/2 + 8,
    'η': lambda x0, x1, s, S: (x0 + x1)/2,
    'ι': lambda x0, x1, s, S: x0 + s/2 + 6,
    'ο': lambda x0, x1, s, S: (x0 + x1)/2,
    'υ': lambda x0, x1, s, S: (x0 + x1)/2,
    'ω': lambda x0, x1, s, S: (x0 + x1)/2,
    'Ι': lambda x0, x1, s, S: (x0 + x1)/2,
    'Υ': lambda x0, x1, s, S: (x0 + x1)/2,
}


def draw_greek(sh, composed_meta):
    """Populate all 24 Greek capitals and 25 Greek lowercase atoms."""
    lc, uc = sh.lc, sh.uc
    s, h, hv = lc.thick, lc.thin, sh.heavy
    S, uh = uc.thick, uc.thin
    top, bot = X+OV-h/2, -OV+h/2
    utop, ubot = CAP+OV-uh/2, -OV+uh/2
    ft, fb = CAP-uh/2, uh/2
    uc_cross = uh*(.47 - .08*hv)
    N, B = 74, 40
    UN, UB = 88, 50
    g = sh.glyphs
    put = sh.put

    def copy_homoglyph(grk, latn):
        g[grk] = g[latn]
        if latn in sh.ghosts:
            sh.ghosts[grk] = sh.ghosts[latn]

    # ---------------------------------------------------------------- Greek capitals (24 atoms)
    for grk, latn in [('Α', 'A'), ('Β', 'B'), ('Ε', 'E'), ('Ζ', 'Z'), ('Η', 'H'),
                      ('Κ', 'K'), ('Μ', 'M'), ('Ν', 'N'), ('Ο', 'O'), ('Ρ', 'P'),
                      ('Τ', 'T'), ('Υ', 'Y'), ('Χ', 'X')]:
        copy_homoglyph(grk, latn)

    # Ι (U+0399): clean serifless sans-serif Greek Iota.
    put('Ι', rect(0, 0, S, CAP), UN, UN, uc)

    # Γ (U+0393)
    put('Γ', [rect(0, 0, S, CAP), rect(S/2, CAP-uh, 412, CAP)], UN, 14, uc)

    # Δ (U+0394)
    dw = 648
    delta_u = union(
        bar((42, 0), (dw/2, CAP+8), uh+6, 'h', 'h'),
        bar((dw-42, 0), (dw/2, CAP+8), S, 'h', 'h'),
        rect(24, 0, dw-24, uh),
    )
    put('Δ', keep(delta_u, y0=0, y1=CAP), 12, 12, uc)

    # Θ (U+0398)
    ow = 706
    theta_o = ribbon(oval_d(S/2+1, ubot, ow-S/2-1, utop, K), uc, {1: 1.03, 3: 1.03})
    put('Θ', [theta_o, rect(S/2, CAP/2-uc_cross, ow-S/2, CAP/2+uc_cross)], UB, UB, uc)

    # Λ (U+039B)
    lam_u = union(bar((42, 0), (dw/2, CAP+8), uh+6, 'h', 'h'),
                  bar((dw-42, 0), (dw/2, CAP+8), S, 'h', 'h'))
    put('Λ', keep(lam_u, y0=0, y1=CAP), 10, 10, uc)

    # Ξ (U+039E)
    put('Ξ', [rect(0, CAP-uh, 468, CAP), rect(46, 354-uc_cross, 422, 354+uc_cross),
              rect(0, 0, 468, uh)], 42, 42, uc)

    # Π (U+03A0)
    pw_u = 560
    put('Π', [rect(0, 0, S, CAP), rect(pw_u-S, 0, pw_u, CAP), rect(0, CAP-uh, pw_u, CAP)], UN, UN, uc)

    # Σ (U+03A3)
    sig_u = union(
        rect(0, CAP-uh, 504, CAP),
        rect(0, 0, 514, uh),
        bar((34, CAP+10), (312, 354), S-2, 'h', 'perp'),
        bar((312, 354), (30, -10), S-2, 'perp', 'h'),
    )
    put('Σ', keep(sig_u, y0=0, y1=CAP), 40, 34, uc)

    # Φ (U+03A6)
    phi_st = uc.but(thick=S*.88, thin=uh*.88)
    phi_w = 696 + 16*hv
    phi_oval = ribbon(oval_d(phi_st.thick/2, 108+phi_st.thin/2, phi_w-phi_st.thick/2, 592-phi_st.thin/2, K),
                      phi_st, {1: 1.0, 3: 1.0})
    put('Φ', [rect(phi_w/2-S/2, 0, phi_w/2+S/2, CAP), phi_oval], 36, 36, uc)

    # Ψ (U+03A8)
    psi_w = 656
    psi_cup = ribbon(
        f"M{S/2} 620 L{S/2} 428 C{S/2} 252 146 184 {psi_w/2} 184 "
        f"C{psi_w-146} 184 {psi_w-S/2} 252 {psi_w-S/2} 428 L{psi_w-S/2} 620",
        uc, {0: .94, 2: .94, 4: .94}
    )
    put('Ψ', [rect(psi_w/2-S/2, 0, psi_w/2+S/2, CAP), psi_cup], 28, 28, uc)

    # Ω (U+03A9)
    om_w = 708 + 14*hv
    om_cx = om_w / 2
    om_arch = ribbon(
        f"M228 {fb} C112 114 {S/2+2} 248 {S/2+2} 388 C{S/2+2} 574 152 {utop} {om_cx} {utop} "
        f"C{om_w-152} {utop} {om_w-S/2-2} 574 {om_w-S/2-2} 388 C{om_w-S/2-2} 248 {om_w-112} 114 {om_w-228} {fb}",
        uc, {0: .88, 1: 1.02, 2: 1.0, 3: 1.02, 4: .88}
    )
    put('Ω', [keep(om_arch, y0=0), rect(8, 0, 246, uh), rect(om_w-246, 0, om_w-8, uh)], 30, 30, uc)

    # ---------------------------------------------------------------- Greek lowercase (25 atoms)
    copy_homoglyph('ο', 'o')

    # α (U+03B1): fluid cursive Greek alpha — round bowl crossing smoothly into a right tail.
    al_w = 456 + 14*hv
    al_bowl = ribbon(
        f"M{al_w-16} 478 C{al_w-56} 354 {al_w-102} 180 {al_w-148} 88 "
        f"C{al_w-196} {bot} 228 {bot} 180 {bot} C88 {bot} {s/2} 112 {s/2} {X/2} "
        f"C{s/2} 410 96 {top} 198 {top} C306 {top} 364 416 402 252 "
        f"C434 114 452 54 484 {bot+2} C496 {bot+2} 510 42 522 50",
        lc, {0: .88, 1: .92, 3: 1.0, 5: .96, 6: .94, 7: .92}
    )
    put('α', keep(al_bowl, y1=X+OV), B, 26)

    # β (U+03B2): descender-to-ascender left stem + double rounded bowls.
    bm_l = 320 - 8*hv
    bm_s = .88 - .24*hv
    beta_top = ASC + OV - h/2
    beta_s = lc.but(thick=s*.94, thin=h*.92)
    bs = beta_s.thick
    beta_stem = ribbon(
        f"M{bs/2} {DESC} L{bs/2} 556 C{bs/2} 676 106 {beta_top} 214 {beta_top} "
        f"C312 {beta_top} {376+10*hv} 680 {376+10*hv} 596 C{376+10*hv} 510 318 446 218 {bm_l+108}",
        beta_s, {2: .98, 4: bm_s}
    )
    beta_low = ribbon(
        f"M172 {bm_l+108} L228 {bm_l+108} C352 {bm_l+108} {424+12*hv} 362 {424+12*hv} 224 "
        f"C{424+12*hv} 86 346 {bot} 224 {bot} C144 {bot} 86 44 {bs/2} 118",
        beta_s, {0: bm_s, 1: bm_s, 2: 1.0 - .08*hv, 4: .60}
    )
    put('β', [beta_stem, beta_low], N-10, 36)

    # γ (U+03B3): fluid Greek gamma crossing into a slender descending stem/teardrop.
    gl_s = .84 - .12*hv
    g_bot = DESC + h*.44
    g_hw = 76 + 12*hv
    gam_l = ribbon(
        f"M38 544 C104 374 186 184 244 64 C296 -34 {244+g_hw} -86 {244+g_hw} -126 "
        f"C{244+g_hw} -168 {244+g_hw*.58} {g_bot} 244 {g_bot}",
        lc, {0: .96, 1: .90, 2: gl_s, 3: gl_s}
    )
    gam_r = ribbon(
        f"M244 {g_bot} C{244-g_hw*.58} {g_bot} {244-g_hw} -168 {244-g_hw} -126 "
        f"C{244-g_hw} -86 192 -34 244 64 C306 184 388 374 450 544",
        lc, {0: gl_s, 1: gl_s, 2: .88, 3: .94}
    )
    put('γ', keep(union(gam_l, gam_r), y1=X), 18, 18)

    # δ (U+03B4): round bowl + curving upper S-hook above x-height.
    dw_l = 496
    del_bowl = ribbon(oval_d(s/2+1, bot, dw_l-s/2-1, top-24, K), lc, {1: 1.0, 3: 1.0})
    del_hook = ribbon(
        f"M{dw_l/2+12} {top-42} C168 526 106 582 106 648 C106 710 174 {ASC+OV-h/2} 266 {ASC+OV-h/2} "
        f"C344 {ASC+OV-h/2} 402 714 448 674",
        lc, {0: .72, 1: .90, 2: .96, 3: .94}
    )
    put('δ', [del_bowl, del_hook], B, B)

    # ε (U+03B5): soft rounded open Greek epsilon.
    me_l = .88 - .18*hv
    ym_l = 274 - 4*hv
    eps_l = union(
        ribbon(f"M56 446 C100 490 156 {top} 224 {top} C312 {top} {368+10*hv} 458 {368+10*hv} 392 "
               f"C{368+10*hv} 324 312 {ym_l} 214 {ym_l} L168 {ym_l}", lc, {0: 1.02, 3: me_l, 4: me_l}),
        ribbon(f"M168 {ym_l} L222 {ym_l} C332 {ym_l} {396+12*hv} 224 {396+12*hv} 146 "
               f"C{396+12*hv} 62 320 {bot} 212 {bot} C138 {bot} 80 44 30 96", lc, {0: me_l, 1: me_l, 4: 1.02}),
    )
    eps_l = minus(minus(eps_l, rect(-150, 380, 62, 640)), rect(-150, -100, 42, 160))
    put('ε', flip_x(eps_l, 220), B, 26)

    # ζ (U+03B6): top hook + sweeping open S-curve into a descending right tail.
    zeta_top = ribbon(
        f"M84 686 C128 656 174 646 244 646 C310 646 364 662 406 688", lc, {0: .92, 1: .92, 2: .94}
    )
    zeta_body = ribbon(
        f"M358 666 C236 592 {s/2+4} 422 {s/2+4} 236 C{s/2+4} 84 102 {bot} 234 {bot} "
        f"C318 {bot} 384 -20 384 -98 C384 -166 332 {DESC+h/2} 252 {DESC+h/2} C216 {DESC+h/2} 184 -168 158 -154",
        lc, {0: .82, 1: .98, 2: .94, 3: .94, 4: .96}
    )
    put('ζ', [zeta_top, zeta_body], 34, 28)

    # η (U+03B7): n-arch with descending right stem.
    nw_g = 366 + s
    rc_g = nw_g - s/2
    eta_arch = ribbon(
        f"M{s/2+3} {top-182} C{s/2+29} {top-94} {s/2+3+(nw_g-s)*.28} {top} {s/2+3+(nw_g-s)*.585} {top} "
        f"C{s/2+3+(nw_g-s)*.585+K*(rc_g-(s/2+3+(nw_g-s)*.585))} {top} {rc_g} "
        f"{top-(rc_g-(s/2+3+(nw_g-s)*.585))*1.04+K*(rc_g-(s/2+3+(nw_g-s)*.585))*1.04} {rc_g} "
        f"{top-(rc_g-(s/2+3+(nw_g-s)*.585))*1.04} L{rc_g} {DESC}",
        lc, {0: .54}
    )
    put('η', [rect(0, 0, s, X), eta_arch], N, N-6)

    # θ (U+03B8): tall ascender oval + clean middle horizontal bar.
    th_w = 508 + 10*hv
    th_st = lc.but(thick=s*.94, thin=h*.92)
    th_oval = ribbon(oval_d(th_st.thick/2+1, bot, th_w-th_st.thick/2-1, ASC+OV-th_st.thin/2, K),
                     th_st, {1: 1.0, 3: 1.0})
    put('θ', [th_oval, rect(th_st.thick/2, 366-h*.44, th_w-th_st.thick/2, 366+h*.44)], B, B)

    # ι (U+03B9): compact x-height stem with subtle hooked foot (dotless).
    put('ι', ribbon(
        f"M{s/2} {X} L{s/2} 118 C{s/2} 46 {s/2+40} {h/2-2} {s/2+102} {h/2-2} "
        f"C{s/2+124} {h/2-2} {s/2+144} 38 {s/2+160} 44", lc, {3: 1.0}
    ), N, 20)

    # κ (U+03BA): x-height stem + calligraphic curved arms.
    kap_up = ribbon(f"M{s/2} 188 C154 276 248 456 392 {top}", lc, {0: .76, 1: .94})
    kap_dn = ribbon(f"M168 286 C254 218 320 82 404 {bot+10}", lc, {0: .82, 1: .96})
    put('κ', [rect(0, 0, s, X), kap_up, kap_dn], N, 14)

    # λ (U+03BB): ascender-height sweeping right diagonal + branching left leg.
    lam_r = ribbon(
        f"M84 712 C124 {ASC+OV-h/2} 174 {ASC+OV-h/2} 212 692 C250 666 284 554 434 20 L446 -12",
        lc, {0: .90, 1: .94, 2: .98, 3: .96}
    )
    lam_l = bar((252, 412), (42, -16), h+6, 'perp', 'h')
    put('λ', keep(union(lam_r, lam_l), y0=0), 16, 16)

    # μ (U+03BC): harmonized with µ (U+00B5).
    copy_homoglyph('μ', 'µ')

    # ν (U+03BD): fluid Greek nu — straight left diagonal meeting a graceful curved right arm.
    nu_r = ribbon(
        f"M222 {bot+8} C324 140 398 328 416 532", lc, {0: .82, 1: .94}
    )
    nu_l = bar((46, X+12), (222, -14), s-2, 'h', 'h')
    put('ν', keep(union(nu_l, nu_r), y0=-OV, y1=X), 18, 22)

    # ξ (U+03BE): top bar + middle curved step + baseline bowl into descending tail.
    xi_s = lc.but(thick=s*.88, thin=h*.84)
    xh = xi_s.thin
    xi_top = rect(36, ASC-xh, 398, ASC)
    xi_mid = ribbon(
        f"M238 {ASC-xh/2} C134 654 88 600 88 532 C88 454 148 414 252 414 L344 414",
        xi_s, {0: .82, 1: .94, 2: .90}
    )
    xi_low = ribbon(
        f"M244 414 C118 414 {xi_s.thick/2+4} 336 {xi_s.thick/2+4} 210 C{xi_s.thick/2+4} 78 106 {bot} 234 {bot} "
        f"C318 {bot} 384 -20 384 -98 C384 -166 332 {DESC+xh/2} 252 {DESC+xh/2} C216 {DESC+xh/2} 184 -168 158 -154",
        xi_s, {0: .84, 1: .96, 2: .94, 3: .94, 4: .96}
    )
    put('ξ', [xi_top, xi_mid, xi_low], 30, 26)

    # π (U+03C0): overhanging top bar + left stem + slightly footed right stem.
    pi_r = ribbon(
        f"M384 {X-h/2} L384 114 C384 48 418 {h/2-2} 472 {h/2-2} C492 {h/2-2} 508 38 520 44",
        lc, {3: .98}
    )
    put('π', [rect(0, X-h, 514, X), rect(94, 0, 94+s, X), pi_r], 18, 18)

    # ρ (U+03C1): round bowl flowing smoothly into a left descender stem.
    rw_g = 494
    rho_bowl = ribbon(oval_d(s/2+1, bot, rw_g-s/2-1, top, K), lc, {1: 1.0, 3: 1.0})
    put('ρ', [rect(0, DESC, s, X/2+24), rho_bowl], N-6, B)

    # σ (U+03C3): round bowl + horizontal right flag at top.
    sig_w = 508
    sig_o = ribbon(oval_d(s/2+1, bot, sig_w-s/2-1, top, K), lc, {1: 1.0, 3: 1.0})
    put('σ', [sig_o, rect(sig_w/2, X-h, sig_w+58, X)], B, 22)

    # ς (U+03C2): final sigma — open c-body curling down into a descender tail.
    fsig = ribbon(
        f"M422 416 C384 472 326 {top} 258 {top} C134 {top} {s/2+2} 404 {s/2+2} {X/2+12} "
        f"C{s/2+2} 112 114 {bot+6} 236 {bot+6} C324 {bot+6} 386 -20 386 -98 "
        f"C386 -166 334 {DESC+h/2} 254 {DESC+h/2} C218 {DESC+h/2} 186 -168 160 -154",
        lc, {0: 1.0, 3: .94, 4: .94, 5: .96}
    )
    fsig = minus(fsig, rect(412, 340, 620, 620))
    put('ς', fsig, B, 24)

    # τ (U+03C4): horizontal bar + central stem with subtle curved foot.
    tau_w = 398
    tau_stem = ribbon(
        f"M{tau_w/2} {X-h/2} L{tau_w/2} 112 C{tau_w/2} 48 {tau_w/2+38} {h/2-2} {tau_w/2+94} {h/2-2} "
        f"C{tau_w/2+114} {h/2-2} {tau_w/2+130} 38 {tau_w/2+142} 44",
        lc, {3: .96}
    )
    put('τ', [rect(0, X-h, tau_w, X), tau_stem], 16, 16)

    # υ (U+03C5): soft open curved Greek upsilon.
    ups_l = ribbon(
        f"M14 434 C42 486 78 {top} 118 {top} C166 {top} 174 440 174 374 L174 214 "
        f"C174 94 226 {bot} 310 {bot} C392 {bot} 454 94 454 232 C454 356 436 456 402 518",
        lc, {0: .92, 2: .94, 4: 1.0, 6: .94}
    )
    put('υ', keep(ups_l, y1=X+OV), 20, 26)

    # φ (U+03C6): broad horizontal oval pierced by a centered descender stem.
    phi_ls = lc.but(thick=s*.84, thin=h*.84)
    phi_lw = 584 + 16*hv
    phi_loval = ribbon(oval_d(phi_ls.thick/2, bot, phi_lw-phi_ls.thick/2, top, K), phi_ls, {1: 1.0, 3: 1.0})
    put('φ', [rect(phi_lw/2-s/2, DESC, phi_lw/2+s/2, X), phi_loval], 34, 34)

    # χ (U+03C7): descender-spanning Greek chi.
    chi_1 = bar((42, X), (434, DESC), s-2, 'h', 'h')
    chi_2 = bar((426, X), (34, DESC), h+5, 'h', 'h')
    put('χ', [chi_1, chi_2], 14, 14)

    # ψ (U+03C8): deep U-cup pierced by tall vertical stem (ASC-36..DESC).
    psi_lw = 556 + 14*hv
    psi_lcup = ribbon(
        f"M{s/2} {X} L{s/2} 226 C{s/2} 90 128 {bot} {psi_lw/2} {bot} "
        f"C{psi_lw-128} {bot} {psi_lw-s/2} 90 {psi_lw-s/2} 226 L{psi_lw-s/2} {X}",
        lc.but(thick=s*.92, thin=h*.92), {0: .94, 2: .96, 4: .94}
    )
    put('ψ', [rect(psi_lw/2-s/2, DESC, psi_lw/2+s/2, ASC-36), psi_lcup], 28, 28)

    # ω (U+03C9): double-bowl rounded Greek omega.
    om_ls = lc.but(thick=s*.88, thin=h*.88)
    os = om_ls.thick
    om_lw = 664 + 18*hv
    om_mid = om_lw / 2
    om_left = ribbon(
        f"M122 504 C56 436 {os/2} 336 {os/2} 224 C{os/2} 88 76 {bot} 174 {bot} "
        f"C260 {bot} {om_mid-2} 84 {om_mid-2} 220 L{om_mid-2} 344",
        om_ls, {0: .92, 2: 1.0, 3: .88, 4: .86}
    )
    om_right = flip_x(om_left, om_mid)
    put('ω', [om_left, om_right], 28, 28)
