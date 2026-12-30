#!/usr/bin/env python3
"""
Generates two publication-grade vector-to-PNG diagnostic figures:
  1. figures/fig1_dimacs_harmonious_bounds.png
  2. figures/fig2_structured_families_hypercubes_cages.png
Uses precision SVG primitives rendered to high-DPI PNG via ImageMagick.
Style check: zero em dashes and zero en dashes in all titles and labels.
"""
import math
import os
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = REPO_ROOT / "figures"


def esc(s):
    return (
        s.replace("&", "&amp;")
         .replace("<", "&lt;")
         .replace(">", "&gt;")
         .replace('"', "&quot;")
    )


def ring(cx, cy, r_out, r_in, color):
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_out:.1f}" fill="{color}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_in:.1f}" fill="#ffffff"/>'
    )


def diamond(cx, cy, r, fill, stroke="#334155"):
    pts = f"{cx:.1f},{cy-r:.1f} {cx+r:.1f},{cy:.1f} {cx:.1f},{cy+r:.1f} {cx-r:.1f},{cy:.1f}"
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.0"/>'


def star(sx, sy, r_out=8.5, r_in=3.8, fill="#d97706"):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_in
        pts.append(f"{sx + r * math.cos(ang):.1f},{sy + r * math.sin(ang):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="#92400e" stroke-width="0.9"/>'


def render_svg_to_png(svg_content, png_path):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as tf:
        tf.write(svg_content)
        svg_path = tf.name
    try:
        subprocess.run(
            ["magick", "-density", "180", "-font", "/System/Library/Fonts/Helvetica.ttc", svg_path, str(png_path)],
            check=True,
        )
    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)


def make_fig1():
    # (name, delta_plus_1_lb, prior_greedy_ub, new_lb, new_ub, mode, right_note)
    # mode: "interval", "prior_exact", "elem_exact", "drat_exact"
    rows = [
        ("miles250.col",   17,  45,  29,  31, "interval",    "UB -14 vs greedy (45 to 31); edge LB 29"),
        ("games120.col",   14,  62,  37,  50, "interval",    "UB -12 vs greedy (62 to 50); edge LB 37"),
        ("miles500.col",   39,  83,  49,  70, "interval",    "UB -13 vs greedy (83 to 70); edge LB 49"),
        ("anna.col",       72,  72,  72,  72, "prior_exact", "EXACT 72 (prior: Delta+1 = greedy UB; verified)"),
        ("miles750.col",   65, 104,  81,  99, "interval",    "UB -5 vs greedy (104 to 99); DRAT LB 81"),
        ("miles1000.col",  87, 118,  98, 115, "interval",    "UB -3 vs greedy (118 to 115); DRAT LB 98"),
        ("miles1500.col", 107, 126, 126, 126, "drat_exact",  "EXACT 126 (DRAT LB matches prior UB)"),
        ("mulsol.i.1",    122, 137, 137, 137, "elem_exact",  "EXACT 137 (elem. DRAT LB = prior UB)"),
        ("mulsol.i.2",    157, 172, 172, 172, "elem_exact",  "EXACT 172 (elem. DRAT LB = prior UB)"),
        ("mulsol.i.3",    158, 173, 173, 173, "elem_exact",  "EXACT 173 (elem. DRAT LB = prior UB)"),
        ("mulsol.i.4",    159, 174, 174, 174, "elem_exact",  "EXACT 174 (elem. DRAT LB = prior UB)"),
        ("mulsol.i.5",    160, 175, 175, 175, "elem_exact",  "EXACT 175 (elem. DRAT LB = prior UB)"),
    ]

    W, H = 1540, 880
    ml, mr, mt, mb = 165, 385, 135, 90
    pw = W - ml - mr
    ph = H - mt - mb

    def x_pos(val):
        return ml + (val / 190.0) * pw

    svg = []
    svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    svg.append('<defs><style>text { font-family: Helvetica, Arial, sans-serif; }</style></defs>')
    svg.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>')

    svg.append(f'<text x="{W/2}" y="40" text-anchor="middle" font-size="23.5" font-weight="700" fill="#0f172a">Certified Harmonious Chromatic Number Bounds on 12 Second DIMACS Benchmarks</text>')
    svg.append(f'<text x="{W/2}" y="66" text-anchor="middle" font-size="14" fill="#475569">Baseline: Araujo et al. (May 2026, arXiv:2605.18634 Table 6: MIP hit limit, GREEDY_MAX UB; Theorem 3 implies Delta+1 LB) vs. SAT + DRAT</text>')

    # Legend bar (two compact rows for zero crowding)
    ly1 = 96
    ly2 = 118
    svg.append(diamond(185, ly1, 5.8, "#94a3b8", "#475569"))
    svg.append(f'<text x="198" y="{ly1+4.5}" font-size="12.5" fill="#334155">Implied Prior LB (Delta+1, Thm 3)</text>')

    svg.append(ring(455, ly1, 6.2, 3.1, "#dc2626"))
    svg.append(f'<text x="469" y="{ly1+4.5}" font-size="12.5" fill="#334155">Prior GREEDY_MAX UB (Table 6)</text>')

    svg.append(f'<rect x="705" y="{ly1-5.5}" width="11" height="11" fill="#1d4ed8" rx="1.8"/>')
    svg.append(f'<text x="723" y="{ly1+4.5}" font-size="12.5" fill="#334155">Certified LB (DRAT / Edge)</text>')

    svg.append(f'<circle cx="935" cy="{ly1}" r="6.2" fill="#059669"/>')
    svg.append(f'<text x="949" y="{ly1+4.5}" font-size="12.5" fill="#334155">Verified UB (SAT Improvement vs Greedy)</text>')

    svg.append(star(270, ly2, 7.6, 3.3))
    svg.append(f'<text x="285" y="{ly2+4.5}" font-size="12.5" font-weight="600" fill="#92400e">DRAT LB Matches Prior UB (Exact)</text>')

    svg.append(f'<circle cx="555" cy="{ly2}" r="6.2" fill="#64748b" stroke="#0f172a" stroke-width="1.2"/>')
    svg.append(f'<text x="569" y="{ly2+4.5}" font-size="12.5" font-weight="600" fill="#334155">Prior Consequence Verified (anna: Delta+1 = Table 6 UB = 72)</text>')

    # Plot frame, zebra stripes, then vertical grid lines so grid runs continuously
    svg.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    row_h = ph / len(rows)
    for i in range(len(rows)):
        if i % 2 == 1:
            svg.append(f'<rect x="{ml+0.6:.1f}" y="{mt + i*row_h:.1f}" width="{pw-1.2:.1f}" height="{row_h:.1f}" fill="#f1f5f9"/>')
    for tick in range(0, 191, 20):
        tx = x_pos(tick)
        svg.append(f'<line x1="{tx:.1f}" y1="{mt}" x2="{tx:.1f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{tx:.1f}" y="{mt+ph+24}" text-anchor="middle" font-size="13" fill="#475569">{tick}</text>')
    svg.append(f'<text x="{ml + pw/2}" y="{H - 26}" text-anchor="middle" font-size="14.5" font-weight="600" fill="#1e293b">Harmonious Chromatic Number h(G) (Colors)</text>')

    for i, (name, plb, pub, nlb, nub, mode, note) in enumerate(rows):
        cy = mt + (i + 0.5) * row_h

        svg.append(f'<text x="{ml - 14}" y="{cy + 4.5:.1f}" text-anchor="end" font-size="13.8" font-weight="600" fill="#0f172a">{esc(name)}</text>')

        x_plb = x_pos(plb)
        x_pub = x_pos(pub)
        x_nlb = x_pos(nlb)
        x_nub = x_pos(nub)

        if mode == "interval":
            # Light connector from implied Delta+1 LB to new LB
            svg.append(f'<line x1="{x_plb:.1f}" y1="{cy:.1f}" x2="{x_nlb:.1f}" y2="{cy:.1f}" stroke="#cbd5e1" stroke-width="2" stroke-dasharray="3,3"/>')
            svg.append(diamond(x_plb, cy, 5.2, "#94a3b8", "#475569"))

            # Red improvement connector from prior greedy UB to new UB
            svg.append(f'<line x1="{x_pub:.1f}" y1="{cy:.1f}" x2="{x_nub + 9:.1f}" y2="{cy:.1f}" stroke="#ef4444" stroke-width="2.5"/>')
            if x_pub - x_nub > 18:
                svg.append(f'<polygon points="{x_nub+8:.1f},{cy:.1f} {x_nub+16:.1f},{cy-4.0:.1f} {x_nub+16:.1f},{cy+4.0:.1f}" fill="#dc2626"/>')

            # Certified interval bar
            svg.append(f'<line x1="{x_nlb:.1f}" y1="{cy:.1f}" x2="{x_nub:.1f}" y2="{cy:.1f}" stroke="#7dd3fc" stroke-width="7"/>')
            svg.append(f'<line x1="{x_nlb:.1f}" y1="{cy:.1f}" x2="{x_nub:.1f}" y2="{cy:.1f}" stroke="#0369a1" stroke-width="2"/>')

            # Markers
            svg.append(f'<rect x="{x_nlb-5.2:.1f}" y="{cy-5.2:.1f}" width="10.4" height="10.4" fill="#1d4ed8" rx="1.5"/>')
            svg.append(f'<circle cx="{x_nub:.1f}" cy="{cy:.1f}" r="6.2" fill="#059669"/>')
            svg.append(ring(x_pub, cy, 6.2, 3.0, "#dc2626"))

            # Non-overlapping numeric labels
            svg.append(f'<text x="{x_plb:.1f}" y="{cy + 18:.1f}" text-anchor="middle" font-size="10.8" font-weight="600" fill="#64748b">{plb}</text>')
            lb_dx = -9 if (x_nub - x_nlb) < 22 else 0
            ub_dx = 9 if (x_nub - x_nlb) < 22 else (-9 if (x_pub - x_nub) < 22 else 0)
            pub_dx = 11 if (x_pub - x_nub) < 22 else 0
            svg.append(f'<text x="{x_nlb + lb_dx:.1f}" y="{cy - 10.5:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1d4ed8">{nlb}</text>')
            svg.append(f'<text x="{x_nub + ub_dx:.1f}" y="{cy - 10.5:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#047857">{nub}</text>')
            svg.append(f'<text x="{x_pub + pub_dx:.1f}" y="{cy - 10.5:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#dc2626">{pub}</text>')

            svg.append(f'<text x="{ml + pw + 16}" y="{cy + 4.5:.1f}" font-size="12.2" font-weight="600" fill="#0f172a">{esc(note)}</text>')

        elif mode == "prior_exact":
            svg.append(f'<circle cx="{x_nub:.1f}" cy="{cy:.1f}" r="10.5" fill="#e2e8f0"/>')
            svg.append(f'<circle cx="{x_nub:.1f}" cy="{cy:.1f}" r="6.5" fill="#64748b" stroke="#0f172a" stroke-width="1.3"/>')
            svg.append(f'<text x="{x_nub:.1f}" y="{cy - 13:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#334155">72 (prior)</text>')
            svg.append(f'<text x="{ml + pw + 16}" y="{cy + 4.5:.1f}" font-size="12.2" font-weight="600" fill="#475569">{esc(note)}</text>')

        else:
            # DRAT LB closes gap from implied Delta+1 LB up to prior greedy UB
            svg.append(f'<line x1="{x_plb:.1f}" y1="{cy:.1f}" x2="{x_nub:.1f}" y2="{cy:.1f}" stroke="#cbd5e1" stroke-width="2" stroke-dasharray="3,3"/>')
            svg.append(diamond(x_plb, cy, 5.2, "#94a3b8", "#475569"))
            svg.append(f'<text x="{x_plb:.1f}" y="{cy + 18:.1f}" text-anchor="middle" font-size="10.8" font-weight="600" fill="#64748b">{plb}</text>')
            halo = "#fef3c7" if mode == "drat_exact" else "#fef9c3"
            svg.append(f'<circle cx="{x_nub:.1f}" cy="{cy:.1f}" r="10.5" fill="{halo}"/>')
            svg.append(star(x_nub, cy, 8.4, 3.7))
            svg.append(f'<text x="{x_nub:.1f}" y="{cy - 13:.1f}" text-anchor="middle" font-size="11.8" font-weight="700" fill="#92400e">{nub} (EXACT)</text>')
            weight = "700" if mode == "drat_exact" else "600"
            svg.append(f'<text x="{ml + pw + 16}" y="{cy + 4.5:.1f}" font-size="12.2" font-weight="{weight}" fill="#92400e">{esc(note)}</text>')

    svg.append('</svg>')
    png_path = FIG_DIR / "fig1_dimacs_harmonious_bounds.png"
    render_svg_to_png("\n".join(svg), png_path)
    print("Generated", png_path)


def make_fig2():
    W, H = 1600, 830
    svg = []
    svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    svg.append(
        '<defs><style>'
        'text { font-family: Helvetica, Arial, sans-serif; }'
        '.halo { paint-order: stroke; stroke: #f8fafc; stroke-width: 4.5px; stroke-linejoin: round; }'
        '</style></defs>'
    )
    svg.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>')

    svg.append(f'<text x="{W/2}" y="40" text-anchor="middle" font-size="23" font-weight="700" fill="#0f172a">Exact and Certified Harmonious Chromatic Number Bounds on Structured Graph Families</text>')
    svg.append(f'<text x="{W/2}" y="65" text-anchor="middle" font-size="13.8" fill="#475569">Left: Hypercubes Q_d vs. Lyle (2026) general-construction UB U(d) and edge/degree LBs. Right: Ratio h(G) / k_edge across cages, Johnson, Kneser, odd grids, and tori.</text>')

    # ================= LEFT PANEL: HYPERCUBES =================
    lx, ly, lw, lh = 85, 125, 595, 560
    svg.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{lx + lw/2}" y="{ly - 14}" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">A. Hypercubes Q_d (d = 3 to 7)</text>')

    def ly_pos(val):
        return ly + lh - (val / 52.0) * lh

    def lx_pos(d):
        return lx + 65 + (d - 3) * ((lw - 145) / 4.0)

    for yt in range(0, 51, 10):
        yy = ly_pos(yt)
        svg.append(f'<line x1="{lx}" y1="{yy:.1f}" x2="{lx+lw}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{lx-10}" y="{yy+5:.1f}" text-anchor="end" font-size="12.5" fill="#475569">{yt}</text>')
    svg.append(f'<text x="28" y="{ly + lh/2}" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b" transform="rotate(-90 28 {ly + lh/2})">Harmonious Chromatic Number h(Q_d)</text>')

    q_data = [
        (3,  8,  7,  7, True,   6),
        (4, 12, 12, 12, True,   9),
        (5, 24, 16, 16, True,  14),
        (6, 32, 22, 23, False, 21),
        (7, 48, 32, 38, False, 31),
    ]

    # Shaded uncertainty band for Q5->Q6->Q7
    band_pts = [
        (lx_pos(5), ly_pos(16)), (lx_pos(6), ly_pos(23)), (lx_pos(7), ly_pos(38)),
        (lx_pos(7), ly_pos(32)), (lx_pos(6), ly_pos(22)), (lx_pos(5), ly_pos(16)),
    ]
    svg.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in band_pts)}" fill="#bae6fd"/>')

    # Draw line segments explicitly
    for i in range(len(q_data) - 1):
        d1, pub1, nlb1, nub1, _, elb1 = q_data[i]
        d2, pub2, nlb2, nub2, _, elb2 = q_data[i + 1]
        x1, x2 = lx_pos(d1), lx_pos(d2)
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(pub1):.1f}" x2="{x2:.1f}" y2="{ly_pos(pub2):.1f}" stroke="#dc2626" stroke-width="2.5"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(elb1):.1f}" x2="{x2:.1f}" y2="{ly_pos(elb2):.1f}" stroke="#94a3b8" stroke-width="2.0"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(nlb1):.1f}" x2="{x2:.1f}" y2="{ly_pos(nlb2):.1f}" stroke="#1d4ed8" stroke-width="2.4"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(nub1):.1f}" x2="{x2:.1f}" y2="{ly_pos(nub2):.1f}" stroke="#059669" stroke-width="3.0"/>')

    for d, pub, nlb, nub, exact, elb in q_data:
        xx = lx_pos(d)
        svg.append(f'<text x="{xx:.1f}" y="{ly+lh+24}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Q_{d}</text>')
        svg.append(f'<text x="{xx:.1f}" y="{ly+lh+42}" text-anchor="middle" font-size="11.5" fill="#64748b">{2**d}v, {d*(2**(d-1))}e</text>')

        # Prior UB red ring
        svg.append(ring(xx, ly_pos(pub), 6.0, 3.0, "#dc2626"))
        if d >= 5:
            svg.append(f'<text class="halo" x="{xx - 10:.1f}" y="{ly_pos(pub) - 9:.1f}" text-anchor="end" font-size="12" font-weight="700" fill="#dc2626">U({d})={pub}</text>')
        elif d == 4:
            svg.append(f'<text class="halo" x="{xx - 10:.1f}" y="{ly_pos(pub) - 11:.1f}" text-anchor="end" font-size="11.8" font-weight="700" fill="#dc2626">U(4)=12</text>')

        # Edge LB gray dot
        svg.append(f'<circle cx="{xx:.1f}" cy="{ly_pos(elb):.1f}" r="3.8" fill="#64748b"/>')

        if exact:
            yy = ly_pos(nub)
            svg.append(star(xx, yy, 8.8, 3.9))
            if d == 3:
                svg.append(f'<text x="{xx + 2:.1f}" y="{yy + 30:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">EXACT 7</text>')
            elif d == 4:
                svg.append(f'<text x="{xx + 14:.1f}" y="{yy + 18:.1f}" text-anchor="start" font-size="12" font-weight="700" fill="#92400e">EXACT 12</text>')
            else:  # d == 5
                svg.append(f'<text x="{xx + 12:.1f}" y="{yy + 24:.1f}" text-anchor="start" font-size="12" font-weight="700" fill="#92400e">EXACT 16</text>')
        else:
            svg.append(f'<circle cx="{xx:.1f}" cy="{ly_pos(nub):.1f}" r="6.2" fill="#059669"/>')
            svg.append(f'<rect x="{xx-5:.1f}" y="{ly_pos(nlb)-5:.1f}" width="10" height="10" fill="#1d4ed8" rx="1.5"/>')
            if d == 6:
                svg.append(f'<text class="halo" x="{xx - 10:.1f}" y="{ly_pos(nub) - 10:.1f}" text-anchor="end" font-size="12" font-weight="700" fill="#047857">UB 23 (-9)</text>')
                svg.append(f'<text class="halo" x="{xx + 11:.1f}" y="{ly_pos(nlb) + 18:.1f}" text-anchor="start" font-size="11.5" font-weight="700" fill="#1d4ed8">LB 22</text>')
            else:
                svg.append(f'<text class="halo" x="{xx + 10:.1f}" y="{ly_pos(nub) + 4:.1f}" text-anchor="start" font-size="12" font-weight="700" fill="#047857">UB 38 (-10)</text>')
                svg.append(f'<text class="halo" x="{xx + 10:.1f}" y="{ly_pos(nlb) + 5:.1f}" text-anchor="start" font-size="11.5" font-weight="700" fill="#1d4ed8">LB 32</text>')

    # Left panel legend box
    svg.append(f'<rect x="{lx + 16}" y="{ly + 16}" width="278" height="118" fill="#ffffff" stroke="#cbd5e1" rx="6"/>')
    svg.append(f'<line x1="{lx+28}" y1="{ly+38}" x2="{lx+58}" y2="{ly+38}" stroke="#dc2626" stroke-width="2.5"/>')
    svg.append(ring(lx + 43, ly + 38, 4.5, 2.1, "#dc2626"))
    svg.append(f'<text x="{lx+68}" y="{ly+42}" font-size="11.8" fill="#334155">Lyle (2026) general UB U(d)</text>')

    svg.append(f'<line x1="{lx+28}" y1="{ly+63}" x2="{lx+58}" y2="{ly+63}" stroke="#059669" stroke-width="3"/>')
    svg.append(f'<circle cx="{lx+43}" cy="{ly+63}" r="4.5" fill="#059669"/>')
    svg.append(f'<text x="{lx+68}" y="{ly+67}" font-size="11.8" fill="#334155">Verified UB (SAT witness)</text>')

    svg.append(f'<line x1="{lx+28}" y1="{ly+88}" x2="{lx+58}" y2="{ly+88}" stroke="#1d4ed8" stroke-width="2.4"/>')
    svg.append(f'<rect x="{lx+39}" y="{ly+84}" width="8" height="8" fill="#1d4ed8"/>')
    svg.append(f'<text x="{lx+68}" y="{ly+92}" font-size="11.8" fill="#334155">Certified LB (DRAT / degree)</text>')

    svg.append(f'<line x1="{lx+28}" y1="{ly+113}" x2="{lx+58}" y2="{ly+113}" stroke="#94a3b8" stroke-width="2"/>')
    svg.append(f'<circle cx="{lx+43}" cy="{ly+113}" r="3.5" fill="#64748b"/>')
    svg.append(f'<text x="{lx+68}" y="{ly+117}" font-size="11.8" fill="#334155">Edge lower bound k_edge (this work)</text>')

    # ================= RIGHT PANEL: STRUCTURED FAMILIES RATIO =================
    rx, ry, rw, rh = 900, 125, 650, 560
    svg.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{rx + rw/2}" y="{ry - 14}" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">B. Structured Families: Ratio h(G) / k_edge</text>')

    # Note: Even grids P_4, P_6, P_8 are anticipated by Miller & Pritikin (1991) and omitted from novelty display
    struct = [
        ("P_5x5, P_7x7 (odd grids)", 14, 14, 14, True,  "#059669", "EXACT = 10, 14 (1.00x; settles 2n vs 2n+1)"),
        ("GQ(3,3) (4,8)-cage",       19, 20, 20, True,  "#d97706", "EXACT = 20 (1.05x; q=3 case)"),
        ("Balaban (3,10)-cage",      15, 16, 16, True,  "#d97706", "EXACT = 16 (1.07x)"),
        ("McGee (3,7)-cage",          9, 10, 10, True,  "#d97706", "EXACT = 10 (1.11x)"),
        ("K(7,3) Odd O_4",           13, 13, 14, False, "#0284c7", "[13, 14] (1.00x to 1.08x)"),
        ("C_6xC_6 torus",            13, 13, 14, False, "#0284c7", "[13, 14] (1.00x to 1.08x)"),
        ("C_8xC_8 torus",            17, 17, 18, False, "#0284c7", "[17, 18] (1.00x to 1.06x)"),
        ("C_7xC_7 torus",            15, 17, 17, True,  "#7c3aed", "EXACT = 17 (1.13x)"),
        ("C_5xC_5 torus",            11, 13, 13, True,  "#7c3aed", "EXACT = 13 (1.18x)"),
        ("J(7,3) Johnson",           21, 28, 28, True,  "#db2777", "EXACT = 28 (1.33x)"),
        ("J(6,3) Johnson",           14, 19, 19, True,  "#db2777", "EXACT = 19 (1.36x)"),
        ("J(8,3) Johnson",           30, 45, 45, True,  "#db2777", "EXACT = 45 (1.50x)"),
    ]

    # X axis: 0.96 to 1.76 so right-most labels have ample room
    def rx_pos(rat):
        return rx + ((rat - 0.96) / 0.80) * rw

    s_row_h = rh / len(struct)
    for i in range(len(struct)):
        if i % 2 == 1:
            svg.append(f'<rect x="{rx+0.6:.1f}" y="{ry + i*s_row_h:.1f}" width="{rw-1.2:.1f}" height="{s_row_h:.1f}" fill="#f1f5f9"/>')

    for rt in [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7]:
        xx = rx_pos(rt)
        stroke = "#0f172a" if abs(rt - 1.0) < 1e-6 else "#e2e8f0"
        sw = "1.5" if abs(rt - 1.0) < 1e-6 else "1"
        svg.append(f'<line x1="{xx:.1f}" y1="{ry}" x2="{xx:.1f}" y2="{ry+rh}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xx:.1f}" y="{ry+rh+24}" text-anchor="middle" font-size="12.5" fill="#475569">{rt:.1f}x</text>')
    svg.append(f'<text x="{rx + rw/2}" y="{ry + rh + 54}" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">Ratio to Elementary Edge Lower Bound k_edge (1.0x = Tight)</text>')

    for i, (lbl, elb, lb, ub, exact, col, val_txt) in enumerate(struct):
        cy = ry + (i + 0.5) * s_row_h
        svg.append(f'<text x="{rx - 12}" y="{cy + 4.5:.1f}" text-anchor="end" font-size="12.6" font-weight="600" fill="#0f172a">{esc(lbl)}</text>')

        x_lo = rx_pos(lb / elb)
        x_hi = rx_pos(ub / elb)
        x_one = rx_pos(1.0)

        if exact:
            bar_w = max(3.0, x_hi - x_one)
            svg.append(f'<rect x="{x_one:.1f}" y="{cy - 8:.1f}" width="{bar_w:.1f}" height="16" fill="{col}" rx="3"/>')
            svg.append(f'<circle cx="{x_hi:.1f}" cy="{cy:.1f}" r="5.5" fill="{col}"/>')
            svg.append(f'<text x="{x_hi + 10:.1f}" y="{cy + 4.5:.1f}" font-size="11.8" font-weight="700" fill="#1e293b">{esc(val_txt)}</text>')
        else:
            svg.append(f'<line x1="{x_lo:.1f}" y1="{cy:.1f}" x2="{x_hi:.1f}" y2="{cy:.1f}" stroke="#7dd3fc" stroke-width="8"/>')
            svg.append(f'<line x1="{x_lo:.1f}" y1="{cy:.1f}" x2="{x_hi:.1f}" y2="{cy:.1f}" stroke="#0284c7" stroke-width="2.2"/>')
            svg.append(f'<rect x="{x_lo-4.5:.1f}" y="{cy-4.5:.1f}" width="9" height="9" fill="#1d4ed8" rx="1"/>')
            svg.append(f'<circle cx="{x_hi:.1f}" cy="{cy:.1f}" r="5.5" fill="#059669"/>')
            svg.append(f'<text x="{x_hi + 10:.1f}" y="{cy + 4.5:.1f}" font-size="11.8" font-weight="600" fill="#0369a1">{esc(val_txt)}</text>')

    svg.append(f'<text x="{W/2}" y="{H - 22}" text-anchor="middle" font-size="12.2" fill="#64748b">All 32 explicit harmonious colorings, elementary lower bounds, exact Johnson MIS proofs, and 10 SAT+DRAT certificates verified (0 errors). Even grids omitted from novelty display.</text>')
    svg.append('</svg>')

    png_path = FIG_DIR / "fig2_structured_families_hypercubes_cages.png"
    render_svg_to_png("\n".join(svg), png_path)
    print("Generated", png_path)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
