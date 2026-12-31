#!/usr/bin/env python3
"""
Generates two publication-grade vector-to-PNG diagnostic figures:
  1. figures/fig1_dimacs_harmonious_bounds.png
  2. figures/fig2_structured_families_hypercubes_cages.png
Uses precision SVG primitives rendered to high-DPI PNG via ImageMagick.
Style check: zero em dashes and zero en dashes in all titles and labels.

Reproducibility note:
  ImageMagick embeds live PNG tEXt timestamp chunks (date:create, date:modify,
  date:timestamp), so regenerated raw PNG bytes differ from archived v1.0.0 PNG
  files solely in those timestamp chunks. Every rendered PNG is structurally
  validated (magic, chunks, CRC32, zlib, scanlines, filter bytes, Pillow
  verify()/load()) and checked for exact (width, height), RGBA mode, and exact
  decoded pixel SHA-256 against the canonical release figures.
"""
import sys

sys.dont_write_bytecode = True

import csv
import io
import math
import os
import secrets
import shutil
import stat
import struct
import subprocess
import tempfile
import unicodedata
import zlib
from pathlib import Path
from typing import Any

_REPO_DIR_RAW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VERIFIER_DIR = os.path.join(_REPO_DIR_RAW, "verifier")
if _VERIFIER_DIR not in sys.path:
    sys.path.insert(0, _VERIFIER_DIR)

from release_io import (
    CANONICAL_FIGURE_META,
    MAX_PNG_BYTES,
    REPO_ROOT,
    collect_protected_inodes,
    decode_strict_utf8_lf,
    parse_strict_int,
    read_cached_repo_bytes,
    read_regular_bytes,
    require,
    require_clean_str,
    resolve_safe_path,
    split_lf_lines,
    validate_png_bytes,
    verify_release_integrity,
)

FIG1_REL = "figures/fig1_dimacs_harmonious_bounds.png"
FIG2_REL = "figures/fig2_structured_families_hypercubes_cages.png"

FIG1_ROWS = [
    ("miles250.col", "miles250.col", 17, 45, 29, 31, "interval", "UB -14 vs greedy (45 to 31); edge LB 29"),
    ("games120.col", "games120.col", 14, 62, 37, 50, "interval", "UB -12 vs greedy (62 to 50); edge LB 37"),
    ("miles500.col", "miles500.col", 39, 83, 49, 70, "interval", "UB -13 vs greedy (83 to 70); edge LB 49"),
    ("anna.col", "anna.col", 72, 72, 72, 72, "prior_exact", "EXACT 72 (prior: Delta+1 = greedy UB; verified)"),
    ("miles750.col", "miles750.col", 65, 104, 81, 99, "interval", "UB -5 vs greedy (104 to 99); DRAT LB 81"),
    ("miles1000.col", "miles1000.col", 87, 118, 98, 115, "interval", "UB -3 vs greedy (118 to 115); DRAT LB 98"),
    ("miles1500.col", "miles1500.col", 107, 126, 126, 126, "drat_exact", "EXACT 126 (DRAT LB matches prior UB)"),
    ("mulsol.i.1", "mulsol.i.1.col", 122, 137, 137, 137, "elem_exact", "EXACT 137 (elem. DRAT LB = prior UB)"),
    ("mulsol.i.2", "mulsol.i.2.col", 157, 172, 172, 172, "elem_exact", "EXACT 172 (elem. DRAT LB = prior UB)"),
    ("mulsol.i.3", "mulsol.i.3.col", 158, 173, 173, 173, "elem_exact", "EXACT 173 (elem. DRAT LB = prior UB)"),
    ("mulsol.i.4", "mulsol.i.4.col", 159, 174, 174, 174, "elem_exact", "EXACT 174 (elem. DRAT LB = prior UB)"),
    ("mulsol.i.5", "mulsol.i.5.col", 160, 175, 175, 175, "elem_exact", "EXACT 175 (elem. DRAT LB = prior UB)"),
]

FIG2_Q_DATA = [
    (3, "Q_3", 8, 7, 7, True, 6),
    (4, "Q_4", 12, 12, 12, True, 9),
    (5, "Q_5", 24, 16, 16, True, 14),
    (6, "Q_6", 32, 22, 23, False, 21),
    (7, "Q_7", 48, 32, 38, False, 31),
]

FIG2_STRUCT_DATA = [
    ("P_5x5, P_7x7 (odd grids)", "P_7xP_7", 14, 14, 14, True, "#059669", "EXACT = 10, 14 (1.00x; settles 2n vs 2n+1)"),
    ("GQ(3,3) (4,8)-cage", "GQ(3_3)_(4_8)_cage", 19, 20, 20, True, "#d97706", "EXACT = 20 (1.05x; q=3 case)"),
    ("Balaban (3,10)-cage", "Balaban_(3_10)_cage", 15, 16, 16, True, "#d97706", "EXACT = 16 (1.07x)"),
    ("McGee (3,7)-cage", "McGee_(3_7)_cage", 9, 10, 10, True, "#d97706", "EXACT = 10 (1.11x)"),
    ("K(7,3) Odd O_4", "K(7_3)_Odd_O4", 13, 13, 14, False, "#0284c7", "[13, 14] (1.00x to 1.08x)"),
    ("C_6xC_6 torus", "C_6xC_6", 13, 13, 14, False, "#0284c7", "[13, 14] (1.00x to 1.08x)"),
    ("C_8xC_8 torus", "C_8xC_8", 17, 17, 18, False, "#0284c7", "[17, 18] (1.00x to 1.06x)"),
    ("C_7xC_7 torus", "C_7xC_7", 15, 17, 17, True, "#7c3aed", "EXACT = 17 (1.13x)"),
    ("C_5xC_5 torus", "C_5xC_5", 11, 13, 13, True, "#7c3aed", "EXACT = 13 (1.18x)"),
    ("J(7,3) Johnson", "J(7_3)", 21, 28, 28, True, "#db2777", "EXACT = 28 (1.33x)"),
    ("J(6,3) Johnson", "J(6_3)", 14, 19, 19, True, "#db2777", "EXACT = 19 (1.36x)"),
    ("J(8,3) Johnson", "J(8_3)", 30, 45, 45, True, "#db2777", "EXACT = 45 (1.50x)"),
]


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def ring(cx: float, cy: float, r_out: float, r_in: float, color: str) -> str:
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_out:.1f}" fill="{color}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r_in:.1f}" fill="#ffffff"/>'
    )


def diamond(cx: float, cy: float, r: float, fill: str, stroke: str = "#334155") -> str:
    pts = f"{cx:.1f},{cy-r:.1f} {cx+r:.1f},{cy:.1f} {cx:.1f},{cy+r:.1f} {cx-r:.1f},{cy:.1f}"
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.0"/>'


def star(sx: float, sy: float, r_out: float = 8.5, r_in: float = 3.8, fill: str = "#d97706") -> str:
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r = r_out if k % 2 == 0 else r_in
        pts.append(f"{sx + r * math.cos(ang):.1f},{sy + r * math.sin(ang):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="#92400e" stroke-width="0.9"/>'


def _verify_svg_hygiene(svg_text: str, label: str) -> None:
    require_clean_str(svg_text, label)
    require("\u2014" not in svg_text, f"{label}: em dash (U+2014) is forbidden")
    require("\u2013" not in svg_text, f"{label}: en dash (U+2013) is forbidden")


def build_fig1_svg() -> str:
    w_px, h_px = 1540, 880
    ml, mr, mt, mb = 165, 385, 135, 90
    pw = w_px - ml - mr
    ph = h_px - mt - mb

    def x_pos(val: float) -> float:
        return ml + (val / 190.0) * pw

    svg = []
    svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" viewBox="0 0 {w_px} {h_px}">')
    svg.append('<defs><style>text { font-family: Helvetica, Arial, sans-serif; }</style></defs>')
    svg.append(f'<rect x="0" y="0" width="{w_px}" height="{h_px}" fill="#ffffff"/>')

    svg.append(f'<text x="{w_px/2}" y="40" text-anchor="middle" font-size="23.5" font-weight="700" fill="#0f172a">Certified Harmonious Chromatic Number Bounds on 12 Second DIMACS Benchmarks</text>')
    svg.append(f'<text x="{w_px/2}" y="66" text-anchor="middle" font-size="14" fill="#475569">Baseline: Araujo et al. (May 2026, arXiv:2605.18634 Table 6: MIP hit limit, GREEDY_MAX UB; Theorem 3 implies Delta+1 LB) vs. SAT + DRAT</text>')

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

    svg.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    row_h = ph / len(FIG1_ROWS)
    for i in range(len(FIG1_ROWS)):
        if i % 2 == 1:
            svg.append(f'<rect x="{ml+0.6:.1f}" y="{mt + i*row_h:.1f}" width="{pw-1.2:.1f}" height="{row_h:.1f}" fill="#f1f5f9"/>')
    for tick in range(0, 191, 20):
        tx = x_pos(tick)
        svg.append(f'<line x1="{tx:.1f}" y1="{mt}" x2="{tx:.1f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{tx:.1f}" y="{mt+ph+24}" text-anchor="middle" font-size="13" fill="#475569">{tick}</text>')
    svg.append(f'<text x="{ml + pw/2}" y="{h_px - 26}" text-anchor="middle" font-size="14.5" font-weight="600" fill="#1e293b">Harmonious Chromatic Number h(G) (Colors)</text>')

    for i, (name, _csv_key, plb, pub, nlb, nub, mode, note) in enumerate(FIG1_ROWS):
        cy = mt + (i + 0.5) * row_h

        svg.append(f'<text x="{ml - 14}" y="{cy + 4.5:.1f}" text-anchor="end" font-size="13.8" font-weight="600" fill="#0f172a">{esc(name)}</text>')

        x_plb = x_pos(plb)
        x_pub = x_pos(pub)
        x_nlb = x_pos(nlb)
        x_nub = x_pos(nub)

        if mode == "interval":
            svg.append(f'<line x1="{x_plb:.1f}" y1="{cy:.1f}" x2="{x_nlb:.1f}" y2="{cy:.1f}" stroke="#cbd5e1" stroke-width="2" stroke-dasharray="3,3"/>')
            svg.append(diamond(x_plb, cy, 5.2, "#94a3b8", "#475569"))

            svg.append(f'<line x1="{x_pub:.1f}" y1="{cy:.1f}" x2="{x_nub + 9:.1f}" y2="{cy:.1f}" stroke="#ef4444" stroke-width="2.5"/>')
            if x_pub - x_nub > 18:
                svg.append(f'<polygon points="{x_nub+8:.1f},{cy:.1f} {x_nub+16:.1f},{cy-4.0:.1f} {x_nub+16:.1f},{cy+4.0:.1f}" fill="#dc2626"/>')

            svg.append(f'<line x1="{x_nlb:.1f}" y1="{cy:.1f}" x2="{x_nub:.1f}" y2="{cy:.1f}" stroke="#7dd3fc" stroke-width="7"/>')
            svg.append(f'<line x1="{x_nlb:.1f}" y1="{cy:.1f}" x2="{x_nub:.1f}" y2="{cy:.1f}" stroke="#0369a1" stroke-width="2"/>')

            svg.append(f'<rect x="{x_nlb-5.2:.1f}" y="{cy-5.2:.1f}" width="10.4" height="10.4" fill="#1d4ed8" rx="1.5"/>')
            svg.append(f'<circle cx="{x_nub:.1f}" cy="{cy:.1f}" r="6.2" fill="#059669"/>')
            svg.append(ring(x_pub, cy, 6.2, 3.0, "#dc2626"))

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
    svg_text = "\n".join(svg)
    _verify_svg_hygiene(svg_text, "fig1 SVG")
    return svg_text


def build_fig2_svg() -> str:
    w_px, h_px = 1600, 830
    svg = []
    svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" viewBox="0 0 {w_px} {h_px}">')
    svg.append(
        '<defs><style>'
        'text { font-family: Helvetica, Arial, sans-serif; }'
        '.halo { paint-order: stroke; stroke: #f8fafc; stroke-width: 4.5px; stroke-linejoin: round; }'
        '</style></defs>'
    )
    svg.append(f'<rect x="0" y="0" width="{w_px}" height="{h_px}" fill="#ffffff"/>')

    svg.append(f'<text x="{w_px/2}" y="40" text-anchor="middle" font-size="23" font-weight="700" fill="#0f172a">Exact and Certified Harmonious Chromatic Number Bounds on Structured Graph Families</text>')
    svg.append(f'<text x="{w_px/2}" y="65" text-anchor="middle" font-size="13.8" fill="#475569">Left: Hypercubes Q_d vs. Lyle (2026) general-construction UB U(d) and edge/degree LBs. Right: Ratio h(G) / k_edge across cages, Johnson, Kneser, odd grids, and tori.</text>')

    lx, ly, lw, lh = 85, 125, 595, 560
    svg.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{lx + lw/2}" y="{ly - 14}" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">A. Hypercubes Q_d (d = 3 to 7)</text>')

    def ly_pos(val: float) -> float:
        return ly + lh - (val / 52.0) * lh

    def lx_pos(d: int) -> float:
        return lx + 65 + (d - 3) * ((lw - 145) / 4.0)

    for yt in range(0, 51, 10):
        yy = ly_pos(yt)
        svg.append(f'<line x1="{lx}" y1="{yy:.1f}" x2="{lx+lw}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="{lx-10}" y="{yy+5:.1f}" text-anchor="end" font-size="12.5" fill="#475569">{yt}</text>')
    svg.append(f'<text x="28" y="{ly + lh/2}" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b" transform="rotate(-90 28 {ly + lh/2})">Harmonious Chromatic Number h(Q_d)</text>')

    band_pts = [
        (lx_pos(5), ly_pos(16)), (lx_pos(6), ly_pos(23)), (lx_pos(7), ly_pos(38)),
        (lx_pos(7), ly_pos(32)), (lx_pos(6), ly_pos(22)), (lx_pos(5), ly_pos(16)),
    ]
    svg.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in band_pts)}" fill="#bae6fd"/>')

    for i in range(len(FIG2_Q_DATA) - 1):
        d1, _k1, pub1, nlb1, nub1, _, elb1 = FIG2_Q_DATA[i]
        d2, _k2, pub2, nlb2, nub2, _, elb2 = FIG2_Q_DATA[i + 1]
        x1, x2 = lx_pos(d1), lx_pos(d2)
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(pub1):.1f}" x2="{x2:.1f}" y2="{ly_pos(pub2):.1f}" stroke="#dc2626" stroke-width="2.5"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(elb1):.1f}" x2="{x2:.1f}" y2="{ly_pos(elb2):.1f}" stroke="#94a3b8" stroke-width="2.0"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(nlb1):.1f}" x2="{x2:.1f}" y2="{ly_pos(nlb2):.1f}" stroke="#1d4ed8" stroke-width="2.4"/>')
        svg.append(f'<line x1="{x1:.1f}" y1="{ly_pos(nub1):.1f}" x2="{x2:.1f}" y2="{ly_pos(nub2):.1f}" stroke="#059669" stroke-width="3.0"/>')

    for d, _csv_k, pub, nlb, nub, exact, elb in FIG2_Q_DATA:
        xx = lx_pos(d)
        svg.append(f'<text x="{xx:.1f}" y="{ly+lh+24}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">Q_{d}</text>')
        svg.append(f'<text x="{xx:.1f}" y="{ly+lh+42}" text-anchor="middle" font-size="11.5" fill="#64748b">{2**d}v, {d*(2**(d-1))}e</text>')

        svg.append(ring(xx, ly_pos(pub), 6.0, 3.0, "#dc2626"))
        if d >= 5:
            svg.append(f'<text class="halo" x="{xx - 10:.1f}" y="{ly_pos(pub) - 9:.1f}" text-anchor="end" font-size="12" font-weight="700" fill="#dc2626">U({d})={pub}</text>')
        elif d == 4:
            svg.append(f'<text class="halo" x="{xx - 10:.1f}" y="{ly_pos(pub) - 11:.1f}" text-anchor="end" font-size="11.8" font-weight="700" fill="#dc2626">U(4)=12</text>')

        svg.append(f'<circle cx="{xx:.1f}" cy="{ly_pos(elb):.1f}" r="3.8" fill="#64748b"/>')

        if exact:
            yy = ly_pos(nub)
            svg.append(star(xx, yy, 8.8, 3.9))
            if d == 3:
                svg.append(f'<text x="{xx + 2:.1f}" y="{yy + 30:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#92400e">EXACT 7</text>')
            elif d == 4:
                svg.append(f'<text x="{xx + 14:.1f}" y="{yy + 18:.1f}" text-anchor="start" font-size="12" font-weight="700" fill="#92400e">EXACT 12</text>')
            else:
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

    rx, ry, rw, rh = 900, 125, 650, 560
    svg.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>')
    svg.append(f'<text x="{rx + rw/2}" y="{ry - 14}" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">B. Structured Families: Ratio h(G) / k_edge</text>')

    def rx_pos(rat: float) -> float:
        return rx + ((rat - 0.96) / 0.80) * rw

    s_row_h = rh / len(FIG2_STRUCT_DATA)
    for i in range(len(FIG2_STRUCT_DATA)):
        if i % 2 == 1:
            svg.append(f'<rect x="{rx+0.6:.1f}" y="{ry + i*s_row_h:.1f}" width="{rw-1.2:.1f}" height="{s_row_h:.1f}" fill="#f1f5f9"/>')

    for rt in [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7]:
        xx = rx_pos(rt)
        stroke = "#0f172a" if abs(rt - 1.0) < 1e-6 else "#e2e8f0"
        sw = "1.5" if abs(rt - 1.0) < 1e-6 else "1"
        svg.append(f'<line x1="{xx:.1f}" y1="{ry}" x2="{xx:.1f}" y2="{ry+rh}" stroke="{stroke}" stroke-width="{sw}"/>')
        svg.append(f'<text x="{xx:.1f}" y="{ry+rh+24}" text-anchor="middle" font-size="12.5" fill="#475569">{rt:.1f}x</text>')
    svg.append(f'<text x="{rx + rw/2}" y="{ry + rh + 54}" text-anchor="middle" font-size="14" font-weight="600" fill="#1e293b">Ratio to Elementary Edge Lower Bound k_edge (1.0x = Tight)</text>')

    for i, (lbl, _csv_k, elb, lb, ub, exact, col, val_txt) in enumerate(FIG2_STRUCT_DATA):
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

    svg.append(f'<text x="{w_px/2}" y="{h_px - 22}" text-anchor="middle" font-size="12.2" fill="#64748b">All 32 explicit harmonious colorings, elementary lower bounds, exact Johnson MIS proofs, and 10 SAT+DRAT certificates verified (0 errors). Even grids omitted from novelty display.</text>')
    svg.append('</svg>')

    svg_text = "\n".join(svg)
    _verify_svg_hygiene(svg_text, "fig2 SVG")
    return svg_text


def _verify_figure_data_against_ledger(repo_root: Path, bytes_cache: dict[str, bytes]) -> None:
    raw = read_cached_repo_bytes(repo_root, "data/dead_end_ledger.csv", bytes_cache)
    text = decode_strict_utf8_lf(raw, label="data/dead_end_ledger.csv", require_trailing_lf=True)
    lines = split_lf_lines(text)
    reader = csv.DictReader(lines)
    by_graph: dict[str, dict[str, str]] = {}
    for row in reader:
        g = row.get("graph", "")
        require(bool(g) and g not in by_graph, f"dead_end_ledger.csv: duplicate/empty graph key {g!r}")
        by_graph[g] = row

    for _name, csv_key, plb, pub, nlb, nub, _mode, _note in FIG1_ROWS:
        require(csv_key in by_graph, f"Ledger missing Fig 1 graph {csv_key!r}")
        row = by_graph[csv_key]
        require(
            parse_strict_int(row["prior_implied_lb"], f"{csv_key} prior_implied_lb") == plb
            and parse_strict_int(row["prior_ub"], f"{csv_key} prior_ub") == pub
            and parse_strict_int(row["new_lb"], f"{csv_key} new_lb") == nlb
            and parse_strict_int(row["new_ub"], f"{csv_key} new_ub") == nub,
            f"Fig 1 data mismatch against ledger for {csv_key!r}",
        )

    for d, csv_key, pub, nlb, nub, _exact, elb in FIG2_Q_DATA:
        require(csv_key in by_graph, f"Ledger missing Fig 2 hypercube {csv_key!r}")
        row = by_graph[csv_key]
        require(
            parse_strict_int(row["prior_implied_lb"], f"{csv_key} prior_implied_lb") == elb
            and parse_strict_int(row["new_lb"], f"{csv_key} new_lb") == nlb
            and parse_strict_int(row["new_ub"], f"{csv_key} new_ub") == nub,
            f"Fig 2 hypercube mismatch against ledger for {csv_key!r}",
        )
        if d >= 4:
            require(
                parse_strict_int(row["prior_ub"], f"{csv_key} prior_ub") == pub,
                f"Fig 2 hypercube prior_ub mismatch for {csv_key!r}",
            )

    for _lbl, csv_key, elb, lb, ub, _exact, _col, _txt in FIG2_STRUCT_DATA:
        require(csv_key in by_graph, f"Ledger missing Fig 2 structured graph {csv_key!r}")
        row = by_graph[csv_key]
        require(
            parse_strict_int(row["prior_implied_lb"], f"{csv_key} prior_implied_lb") == elb
            and parse_strict_int(row["new_lb"], f"{csv_key} new_lb") == lb
            and parse_strict_int(row["new_ub"], f"{csv_key} new_ub") == ub,
            f"Fig 2 structured mismatch against ledger for {csv_key!r}",
        )


def _norm_key(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower()


def _detect_repo_containment(
    target_path: Path,
    ancestor_path: Path,
    tail_parts: list[str],
    repo_root: Path,
) -> tuple[bool, list[str]]:
    """
    Detect whether target_path lies inside repo_root (or equals repo_root)
    using os.path.samefile ancestor walking plus NFC case-folded comparison.
    """
    # 1. Walk existing ancestors upward via os.path.samefile.
    cur = ancestor_path
    ascended: list[str] = []
    while True:
        try:
            if os.path.samefile(str(cur), str(repo_root)):
                rel_parts = list(reversed(ascended)) + list(tail_parts)
                return True, rel_parts
        except OSError:
            pass
        parent = cur.parent
        if parent == cur:
            break
        ascended.append(cur.name)
        cur = parent

    # 2. Fallback NFC case-folded prefix check.
    norm_repo = _norm_key(str(repo_root)).rstrip("/")
    norm_target = _norm_key(str(target_path)).rstrip("/")
    if norm_target == norm_repo:
        return True, []
    if norm_target.startswith(norm_repo + "/"):
        suffix = norm_target[len(norm_repo) + 1 :]
        return True, [p for p in suffix.split("/") if p]
    return False, []


def _bind_output_dir(
    raw_out_dir: str,
    repo_root: Path,
    selected_rels: list[str],
) -> dict[str, Any]:
    """
    Validate and bind the output directory (or nearest existing ancestor) via
    O_RDONLY | O_DIRECTORY | O_NOFOLLOW + (st_dev, st_ino) BEFORE preflight
    and BEFORE rendering.
    """
    resolved_out = resolve_safe_path(
        raw_out_dir, expect="dir", allow_missing_tail=True, label="--output-dir"
    )

    # Walk up to nearest existing ancestor.
    cur = resolved_out
    tail_rev: list[str] = []
    while not os.path.lexists(str(cur)):
        parent = cur.parent
        require(parent != cur, f"--output-dir: no existing ancestor for {raw_out_dir!r}")
        tail_rev.append(cur.name)
        cur = parent
    tail_parts = list(reversed(tail_rev))
    ancestor_path = cur

    for comp in tail_parts:
        require_clean_str(comp, "--output-dir component")
        require(comp not in (".", "..") and "/" not in comp, f"--output-dir: invalid component {comp!r}")

    # Open nearest existing ancestor via O_RDONLY | O_DIRECTORY | O_NOFOLLOW.
    anc_st = os.lstat(str(ancestor_path))
    require(not stat.S_ISLNK(anc_st.st_mode), f"--output-dir: symlink rejected at {str(ancestor_path)!r}")
    require(stat.S_ISDIR(anc_st.st_mode), f"--output-dir: not a directory: {str(ancestor_path)!r}")

    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        ancestor_fd = os.open(str(ancestor_path), dir_flags)
    except OSError as exc:
        raise ValueError(f"--output-dir: cannot open directory {str(ancestor_path)!r}: {exc}") from exc

    try:
        fst = os.fstat(ancestor_fd)
        require(stat.S_ISDIR(fst.st_mode), f"--output-dir: bound fd is not a directory")
        require(
            (fst.st_dev, fst.st_ino) == (anc_st.st_dev, anc_st.st_ino),
            "--output-dir: directory identity changed during open",
        )

        # Reject any .git segment anywhere in target path.
        for part in resolved_out.parts:
            require(_norm_key(part) != ".git", f"--output-dir: refusing .git path {raw_out_dir!r}")

        in_repo, rel_parts = _detect_repo_containment(resolved_out, ancestor_path, tail_parts, repo_root)
        is_canonical_regen = False

        if in_repo:
            if len(rel_parts) == 1 and _norm_key(rel_parts[0]) == "figures":
                # Explicit canonical regeneration (even via mixed-case / Unicode alias):
                # normalize output directory to exact canonical repo_root/figures.
                is_canonical_regen = True
                canonical_fig_dir = repo_root / "figures"
                os.close(ancestor_fd)
                ancestor_fd = -1
                if os.path.lexists(str(canonical_fig_dir)):
                    c_st = os.lstat(str(canonical_fig_dir))
                    require(
                        not stat.S_ISLNK(c_st.st_mode) and stat.S_ISDIR(c_st.st_mode),
                        "Canonical figures/ directory is invalid",
                    )
                    ancestor_fd = os.open(str(canonical_fig_dir), dir_flags)
                    fst = os.fstat(ancestor_fd)
                    require((fst.st_dev, fst.st_ino) == (c_st.st_dev, c_st.st_ino), "Canonical figures/ changed")
                    ancestor_path = canonical_fig_dir
                    tail_parts = []
                    resolved_out = canonical_fig_dir
                else:
                    r_st = os.lstat(str(repo_root))
                    require(
                        not stat.S_ISLNK(r_st.st_mode) and stat.S_ISDIR(r_st.st_mode),
                        "Repository root is invalid",
                    )
                    ancestor_fd = os.open(str(repo_root), dir_flags)
                    fst = os.fstat(ancestor_fd)
                    require((fst.st_dev, fst.st_ino) == (r_st.st_dev, r_st.st_ino), "Repository root changed")
                    ancestor_path = repo_root
                    tail_parts = ["figures"]
                    resolved_out = canonical_fig_dir
            else:
                raise ValueError(
                    f"--output-dir: refusing non-canonical in-repository output path {raw_out_dir!r}"
                )

        exclude_rels = frozenset(selected_rels) if is_canonical_regen else frozenset()
        protected_inodes = collect_protected_inodes(repo_root, exclude_rels=exclude_rels)

        # If target directory already exists (tail_parts empty), pre-validate any existing targets.
        if not tail_parts:
            existing_names = os.listdir(ancestor_fd)
            target_filenames = [CANONICAL_FIGURE_META[rel]["filename"] for rel in selected_rels]
            target_norms = {_norm_key(fn): fn for fn in target_filenames}
            for entry in existing_names:
                norm_e = _norm_key(entry)
                if norm_e not in target_norms:
                    continue
                canonical_fn = target_norms[norm_e]
                st_entry = os.lstat(entry, dir_fd=ancestor_fd)
                require(
                    not stat.S_ISLNK(st_entry.st_mode),
                    f"--output-dir: refusing symlink destination {entry!r}",
                )
                require(
                    stat.S_ISREG(st_entry.st_mode),
                    f"--output-dir: refusing non-regular destination {entry!r}",
                )
                require(
                    (st_entry.st_dev, st_entry.st_ino) not in protected_inodes,
                    f"--output-dir: refusing hardlink to protected repository file at {entry!r}",
                )
                require(
                    entry == canonical_fn,
                    f"--output-dir: refusing non-canonical case/Unicode alias entry {entry!r} "
                    f"(expected {canonical_fn!r})",
                )

        return {
            "ancestor_fd": ancestor_fd,
            "ancestor_id": (fst.st_dev, fst.st_ino),
            "ancestor_path": ancestor_path,
            "tail_parts": tail_parts,
            "resolved_out": resolved_out,
            "is_canonical_regen": is_canonical_regen,
            "protected_inodes": protected_inodes,
        }
    except Exception:
        if ancestor_fd >= 0:
            os.close(ancestor_fd)
        raise


def _render_svg_to_png_bytes(svg_content: str, rel_key: str) -> bytes:
    magick_bin = shutil.which("magick")
    require(bool(magick_bin), "ImageMagick 'magick' binary is required to render figures")
    meta = CANONICAL_FIGURE_META[rel_key]

    with tempfile.TemporaryDirectory(prefix="harm_fig_render_") as td:
        svg_path = os.path.join(td, "figure.svg")
        png_path = os.path.join(td, meta["filename"])
        with open(svg_path, "wb") as f:
            f.write(svg_content.encode("utf-8"))
        proc = subprocess.run(
            [str(magick_bin), "-density", "180", "-font", "/System/Library/Fonts/Helvetica.ttc", svg_path, png_path],
            capture_output=True,
            text=True,
        )
        require(proc.returncode == 0, f"magick failed for {rel_key}: {proc.stderr} {proc.stdout}")
        raw = read_regular_bytes(png_path, max_bytes=MAX_PNG_BYTES, label=rel_key)
        validate_png_bytes(
            raw,
            max_bytes=MAX_PNG_BYTES,
            expected_size=meta["size"],
            expected_mode=meta["mode"],
            expected_pixel_sha256=meta["pixel_sha256"],
            require_pillow=True,
            label=rel_key,
        )
        return raw


def _publish_atomic_dir_fd(
    binding: dict[str, Any],
    rendered: list[tuple[str, bytes]],
) -> list[Path]:
    """
    Create missing tail subdirectories and publish validated PNG bytes atomically
    via dir_fd-relative mkdir/open(O_NOFOLLOW) + O_EXCL staging + os.replace.
    """
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    cur_fd = binding["ancestor_fd"]
    binding["ancestor_fd"] = -1  # Ownership transferred here.
    protected_inodes: set[tuple[int, int]] = binding["protected_inodes"]

    try:
        fst = os.fstat(cur_fd)
        require(
            (fst.st_dev, fst.st_ino) == binding["ancestor_id"],
            "Output ancestor directory identity changed before publish",
        )

        for comp in binding["tail_parts"]:
            try:
                os.mkdir(comp, 0o755, dir_fd=cur_fd)
            except FileExistsError:
                pass
            st_sub = os.lstat(comp, dir_fd=cur_fd)
            require(
                not stat.S_ISLNK(st_sub.st_mode) and stat.S_ISDIR(st_sub.st_mode),
                f"Output subdirectory component {comp!r} is not a real directory",
            )
            nxt_fd = os.open(comp, dir_flags, dir_fd=cur_fd)
            os.close(cur_fd)
            cur_fd = nxt_fd

        published_paths: list[Path] = []
        for canonical_name, png_bytes in rendered:
            # Re-verify destination right before publish.
            try:
                st_dst = os.lstat(canonical_name, dir_fd=cur_fd)
            except FileNotFoundError:
                st_dst = None
            if st_dst is not None:
                require(not stat.S_ISLNK(st_dst.st_mode), f"Refusing symlink target {canonical_name!r}")
                require(stat.S_ISREG(st_dst.st_mode), f"Refusing non-regular target {canonical_name!r}")
                require(
                    (st_dst.st_dev, st_dst.st_ino) not in protected_inodes,
                    f"Refusing hardlink to protected repository file at {canonical_name!r}",
                )

            # Stage exclusively via O_CREAT | O_EXCL | O_NOFOLLOW inside cur_fd.
            tmp_name = ""
            tmp_fd = -1
            open_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
            for _attempt in range(16):
                cand = f".tmp_{canonical_name}.{secrets.token_hex(8)}"
                try:
                    tmp_fd = os.open(cand, open_flags, 0o644, dir_fd=cur_fd)
                    tmp_name = cand
                    break
                except FileExistsError:
                    continue
            require(tmp_fd >= 0 and bool(tmp_name), f"Failed to allocate exclusive staging file for {canonical_name!r}")

            try:
                view = memoryview(png_bytes)
                written = 0
                while written < len(view):
                    n_wr = os.write(tmp_fd, view[written:])
                    require(n_wr > 0, f"Short write while staging {canonical_name!r}")
                    written += n_wr
                os.fsync(tmp_fd)
                os.close(tmp_fd)
                tmp_fd = -1
                os.replace(tmp_name, canonical_name, src_dir_fd=cur_fd, dst_dir_fd=cur_fd)
                tmp_name = ""
            finally:
                if tmp_fd >= 0:
                    os.close(tmp_fd)
                if tmp_name:
                    try:
                        os.unlink(tmp_name, dir_fd=cur_fd)
                    except OSError:
                        pass

            published_paths.append(binding["resolved_out"] / canonical_name)
        return published_paths
    finally:
        if cur_fd >= 0:
            os.close(cur_fd)


def run_generate(
    *,
    repo_root: Path,
    raw_out_dir: str,
    figure_choice: str = "all",
    check_only: bool = False,
) -> list[Path]:
    require(figure_choice in ("all", "fig1", "fig2"), f"Invalid --figure option: {figure_choice!r}")
    selected_rels = [FIG1_REL, FIG2_REL] if figure_choice == "all" else [
        FIG1_REL if figure_choice == "fig1" else FIG2_REL
    ]

    # 1. Bind and validate output directory BEFORE preflight and BEFORE rendering.
    binding = _bind_output_dir(raw_out_dir, repo_root, selected_rels)
    try:
        # 2. Preflight verification using single-read bytes_cache.
        bytes_cache: dict[str, bytes] = {}
        allow_missing = (
            frozenset(selected_rels)
            if (binding["is_canonical_regen"] and not check_only)
            else frozenset()
        )
        verify_release_integrity(
            repo_root,
            bytes_cache,
            allow_missing_rels=allow_missing,
            require_pillow=True,
        )
        _verify_figure_data_against_ledger(repo_root, bytes_cache)

        # Build SVGs and check hygiene before any rendering.
        svg_plan: list[tuple[str, str]] = []
        if FIG1_REL in selected_rels:
            svg_plan.append((FIG1_REL, build_fig1_svg()))
        if FIG2_REL in selected_rels:
            svg_plan.append((FIG2_REL, build_fig2_svg()))

        if check_only:
            print(
                f"[PASS] Figure generator preflight passed (0 files written; "
                f"target={binding['resolved_out']})."
            )
            return []

        # 3. Render and fully validate ALL requested figures BEFORE publishing any file.
        rendered: list[tuple[str, bytes]] = []
        for rel_key, svg_text in svg_plan:
            png_bytes = _render_svg_to_png_bytes(svg_text, rel_key)
            rendered.append((CANONICAL_FIGURE_META[rel_key]["filename"], png_bytes))

        # 4. Publish atomically via bound dir_fd.
        published = _publish_atomic_dir_fd(binding, rendered)
        for p in published:
            print("Generated", p)
        return published
    finally:
        if binding["ancestor_fd"] >= 0:
            os.close(binding["ancestor_fd"])


def _make_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def _expect_raises(fn, label: str) -> None:
    raised = False
    try:
        fn()
    except ValueError:
        raised = True
    require(raised, f"Selftest expected ValueError for: {label}")


def run_selftest() -> None:
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_rgb = _make_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    idat_rgb = _make_chunk(b"IDAT", zlib.compress(b"\x00\x10\x20\x30"))
    iend = _make_chunk(b"IEND", b"")
    valid_rgb = sig + ihdr_rgb + idat_rgb + iend
    validate_png_bytes(valid_rgb, require_pillow=True, label="selftest valid RGB")

    # 1. PNG negative battery
    _expect_raises(lambda: validate_png_bytes(b"NOTPNG" + valid_rgb[8:]), "bad PNG magic")
    bad_ctype = struct.pack(">I", 0) + b"1234" + struct.pack(">I", zlib.crc32(b"1234") & 0xFFFFFFFF)
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + bad_ctype + idat_rgb + iend), "bad chunk type syntax")
    bad_crc = valid_rgb[:-1] + bytes([valid_rgb[-1] ^ 0xFF])
    _expect_raises(lambda: validate_png_bytes(bad_crc), "CRC32 mismatch")
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + ihdr_rgb + idat_rgb + iend), "duplicate IHDR")
    unk_crit = _make_chunk(b"AbCd", b"")
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + unk_crit + idat_rgb + iend), "unknown critical chunk")

    # PLTE forbidden on grayscale (0 and 4)
    ihdr_gray = _make_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    plte_1 = _make_chunk(b"PLTE", b"\x00\x00\x00")
    idat_gray = _make_chunk(b"IDAT", zlib.compress(b"\x00\x7f"))
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_gray + plte_1 + idat_gray + iend), "PLTE on grayscale")

    # PLTE oversized on indexed 1-bit (max 3 * 2 = 6 bytes)
    ihdr_idx1 = _make_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 1, 3, 0, 0, 0))
    plte_3 = _make_chunk(b"PLTE", b"\x00\x00\x00\x11\x11\x11\x22\x22\x22")
    idat_idx1 = _make_chunk(b"IDAT", zlib.compress(b"\x00\x00"))
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_idx1 + plte_3 + idat_idx1 + iend), "PLTE oversize indexed")

    # Palette index out of bounds on indexed 8-bit with 1-entry PLTE
    ihdr_idx8 = _make_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 3, 0, 0, 0))
    idat_idx8_oob = _make_chunk(b"IDAT", zlib.compress(b"\x00\x05"))
    _expect_raises(
        lambda: validate_png_bytes(sig + ihdr_idx8 + plte_1 + idat_idx8_oob + iend, require_pillow=True),
        "palette index out of bounds",
    )

    # Non-contiguous IDAT
    text_chunk = _make_chunk(b"tEXt", b"k\x00v")
    raw_z = zlib.compress(b"\x00\x10\x20\x30")
    idat_a = _make_chunk(b"IDAT", raw_z[:4])
    idat_b = _make_chunk(b"IDAT", raw_z[4:])
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + idat_a + text_chunk + idat_b + iend), "non-contiguous IDAT")

    # Trailing unused_data in zlib stream
    idat_extra_z = _make_chunk(b"IDAT", raw_z + b"JUNK")
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + idat_extra_z + iend), "zlib unused_data")

    # Bad filter byte
    idat_bad_filt = _make_chunk(b"IDAT", zlib.compress(b"\x09\x10\x20\x30"))
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + idat_bad_filt + iend), "invalid filter byte")

    # Non-empty IEND & trailing bytes after IEND & size cap
    bad_iend = _make_chunk(b"IEND", b"\x00")
    _expect_raises(lambda: validate_png_bytes(sig + ihdr_rgb + idat_rgb + bad_iend), "non-empty IEND")
    _expect_raises(lambda: validate_png_bytes(valid_rgb + b"\x00"), "trailing bytes after IEND")
    _expect_raises(lambda: validate_png_bytes(valid_rgb, max_bytes=32), "PNG size cap exceeded")

    # 2. Output containment, alias safety, hardlink rejection, zero writes on error
    with tempfile.TemporaryDirectory(prefix="harm_fig_selftest_") as td:
        # Non-canonical in-repo paths must be rejected BEFORE any write
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=str(REPO_ROOT / "data"), check_only=True),
            "in-repo non-canonical data/",
        )
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=str(REPO_ROOT / ".git"), check_only=True),
            "in-repo .git/",
        )
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=str(REPO_ROOT / "figures" / "sub"), check_only=True),
            "in-repo figures/sub",
        )

        # Symlink output dir rejected
        real_out = os.path.join(td, "real_out")
        os.mkdir(real_out)
        sym_out = os.path.join(td, "sym_out")
        os.symlink(real_out, sym_out)
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=sym_out, check_only=True),
            "symlink --output-dir",
        )

        # Hardlink target pointing to a protected repository file rejected with ZERO modification
        hl_dir = os.path.join(td, "hl_out")
        os.mkdir(hl_dir)
        hl_target = os.path.join(hl_dir, CANONICAL_FIGURE_META[FIG1_REL]["filename"])
        os.link(str(REPO_ROOT / "README.md"), hl_target)
        readme_before = (REPO_ROOT / "README.md").read_bytes()
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=hl_dir, figure_choice="fig1"),
            "hardlink to protected repo file",
        )
        require((REPO_ROOT / "README.md").read_bytes() == readme_before, "README.md was modified!")

        # FIFO target inside output dir rejected without blocking
        fifo_dir = os.path.join(td, "fifo_out")
        os.mkdir(fifo_dir)
        os.mkfifo(os.path.join(fifo_dir, CANONICAL_FIGURE_META[FIG1_REL]["filename"]))
        _expect_raises(
            lambda: run_generate(repo_root=REPO_ROOT, raw_out_dir=fifo_dir, figure_choice="fig1"),
            "FIFO target in output dir",
        )

        # Check-only on canonical repo figures/ succeeds and writes nothing
        run_generate(repo_root=REPO_ROOT, raw_out_dir=str(REPO_ROOT / "figures"), check_only=True)

        # External output generation succeeds into a newly created nested directory
        ext_out = os.path.join(td, "fresh_nested", "figs")
        published = run_generate(repo_root=REPO_ROOT, raw_out_dir=ext_out, figure_choice="fig1")
        require(len(published) == 1 and published[0].exists(), "Expected fig1 published externally")

    print("[PASS] generate_figures.py selftest passed.")


def main(argv: list[str]) -> int:
    repo_root = REPO_ROOT
    raw_out_dir: str | None = None
    figure_choice = "all"
    check_only = False
    selftest = False

    idx = 1
    while idx < len(argv):
        arg = argv[idx]
        if arg == "--selftest":
            selftest = True
            idx += 1
        elif arg == "--check-only":
            check_only = True
            idx += 1
        elif arg in ("-o", "--output-dir"):
            require(idx + 1 < len(argv), f"{arg} requires a path argument")
            raw_out_dir = argv[idx + 1]
            idx += 2
        elif arg.startswith("--output-dir="):
            raw_out_dir = arg.split("=", 1)[1]
            idx += 1
        elif arg == "--repo-root":
            require(idx + 1 < len(argv), "--repo-root requires a path argument")
            repo_root = resolve_safe_path(argv[idx + 1], expect="dir", label="--repo-root")
            idx += 2
        elif arg.startswith("--repo-root="):
            repo_root = resolve_safe_path(arg.split("=", 1)[1], expect="dir", label="--repo-root")
            idx += 1
        elif arg == "--figure":
            require(idx + 1 < len(argv), "--figure requires all|fig1|fig2")
            figure_choice = argv[idx + 1]
            idx += 2
        elif arg.startswith("--figure="):
            figure_choice = arg.split("=", 1)[1]
            idx += 1
        else:
            print(f"Unknown argument: {arg}")
            print(
                "Usage: generate_figures.py [--output-dir <dir> | -o <dir>] "
                "[--figure all|fig1|fig2] [--repo-root <path>] [--check-only] [--selftest]"
            )
            return 2

    if selftest:
        run_selftest()
        return 0

    effective_out = str(repo_root / "figures") if raw_out_dir is None else raw_out_dir
    run_generate(
        repo_root=repo_root,
        raw_out_dir=effective_out,
        figure_choice=figure_choice,
        check_only=check_only,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
