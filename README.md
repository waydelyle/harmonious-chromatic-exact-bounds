# Exact Harmonious Chromatic Numbers and Certified Bounds for Cages, Johnson Graphs, Hypercubes, Square Tori, and Second DIMACS Challenge Benchmarks

Machine-verifiable harmonious coloring witnesses, $G^2$-clique lower bounds, exact pair-conflict maximum independent set proofs, and SAT/DRAT unsatisfiability certificates for the **harmonious chromatic number** $h(G)$ across 32 benchmark graphs (22 exact values and 10 certified intervals).

A **harmonious $k$-coloring** of a graph $G = (V, E)$ is a proper vertex coloring $c : V \to \{0, \dots, k-1\}$ such that every unordered pair of colors $\{c(u), c(v)\}$ appears on at most one edge $uv \in E$. The harmonious chromatic number $h(G)$ is the smallest such $k$.

---

## Summary of Certified Bounds

Full methodological details, prior-art attribution, DRAT proof accounting, and transparent disclosure of unread access-gated literature are provided in [`paper/summary.md`](paper/summary.md) and [`data/dead_end_ledger.csv`](data/dead_end_ledger.csv).

### 1. Second DIMACS Challenge Benchmarks (`arXiv:2605.18634` Table 6)

Araujo et al. (May 2026, `arXiv:2605.18634`, Tables 4 and 6; 1,800 s small-instance limit) solved 10 of 31 DIMACS graphs with `AREP` MIP and reached the time limit on 21 (12 nontrivial instances plus 9 diameter-2 instances). Table 6 prints no numerical lower-bound column, though Theorem 3 of `arXiv:2605.18634` implies $\Delta(G) + 1 \le h(G)$.

| Graph | $n$ | $m$ | Implied Prior LB ($\Delta+1$) | Prior `GREEDY_MAX` UB | Certified LB | Verified UB | Summary |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `anna.col` | 138 | 493 | 72 | 72 | **72** | **72** | Immediate consequence of `arXiv:2605.18634` Theorem 3 + Table 6 (verified 72-clique + witness) |
| `mulsol.i.1.col` | 197 | 3925 | 122 | 137 | **137** | **137** | **EXACT**: elementary DRAT LB matching prior UB |
| `mulsol.i.2.col` | 188 | 3885 | 157 | 172 | **172** | **172** | **EXACT**: elementary DRAT LB matching prior UB |
| `mulsol.i.3.col` | 184 | 3916 | 158 | 173 | **173** | **173** | **EXACT**: elementary DRAT LB matching prior UB |
| `mulsol.i.4.col` | 185 | 3946 | 159 | 174 | **174** | **174** | **EXACT**: elementary DRAT LB matching prior UB |
| `mulsol.i.5.col` | 186 | 3973 | 160 | 175 | **175** | **175** | **EXACT**: elementary DRAT LB matching prior UB |
| `miles1500.col` | 128 | 5198 | 107 | 126 | **126** | **126** | **EXACT**: nontrivial DRAT LB ($k=125$) matching prior UB |
| `miles1000.col` | 128 | 3216 | 87 | 118 | **98** | **115** | UB -3 vs. `GREEDY_MAX`; DRAT LB 98 ($k=97$) |
| `miles750.col` | 128 | 2113 | 65 | 104 | **81** | **99** | UB -5 vs. `GREEDY_MAX`; DRAT LB 81 ($k=80$) |
| `miles500.col` | 128 | 1170 | 39 | 83 | **49** | **70** | UB -13 vs. `GREEDY_MAX`; elementary edge LB 49 |
| `miles250.col` | 128 | 387 | 17 | 45 | **29** | **31** | UB -14 vs. `GREEDY_MAX`; elementary edge LB 29 |
| `games120.col` | 120 | 638 | 14 | 62 | **37** | **50** | UB -12 vs. `GREEDY_MAX`; elementary edge LB 37 |

![Certified Harmonious Chromatic Number Bounds on 12 Second DIMACS Benchmarks](figures/fig1_dimacs_harmonious_bounds.png)

### 2. Structured Graph Families

- **Hypercubes $Q_4 \dots Q_7$** (compared against the general construction $U(d)$ by the same author in Lyle 2026, `doi:10.5281/zenodo.25788510`, and this work's integer edge lower bounds $9, 14, 21, 31$; $Q_5 \dots Q_7$ provisional pending full text of Miller & Pritikin 1991 Section 4):
  - $h(Q_4) = 12$ (DRAT LB 12 at $k=11$ matching prior UB 12 from Lyle 2026)
  - $h(Q_5) = 16$ (degree pigeonhole LB 16 + verified 16-coloring; improves general UB 24)
  - $22 \le h(Q_6) \le 23$ (improves general UB 32)
  - $32 \le h(Q_7) \le 38$ (improves general UB 48)
- **Cages:**
  - `McGee` $(3,7)$-cage: $h = 10$ (EXACT)
  - `GQ(3,3)` $(4,8)$-cage: $h = 20$ (EXACT; determines the $q = 3$ case of the $(q+1, 8)$-cage family problem of Araujo-Pardo et al. 2024, `arXiv:2206.04822`; the general family problem remains open)
  - `Balaban` $(3,10)$-cage: $h = 16$ (EXACT)
- **Johnson and Kneser Graphs** (exact pair-conflict MIS proofs for $\alpha(J(n,3)^2) = 2$):
  - $h(J(6,3)) = 19$, $h(J(7,3)) = 28$, $h(J(8,3)) = 45$ (all EXACT)
  - $13 \le h(K(7,3)) \le 14$
- **Odd Square Grids** (settling the $2n$ vs. $2n+1$ choice left by Miller & Pritikin 1991; even grids $P_4 \times P_4 = 8$, $P_6 \times P_6 = 12$, $P_8 \times P_8 = 16$ are anticipated by Miller & Pritikin 1991 + edge counting and included only as verified baseline witnesses):
  - $h(P_5 \times P_5) = 10$, $h(P_7 \times P_7) = 14$ (EXACT)
- **Square Tori** (provisional pending unread classical survey full texts):
  - $h(C_5 \times C_5) = 13$, $h(C_7 \times C_7) = 17$ (EXACT)
  - $13 \le h(C_6 \times C_6) \le 14$, $17 \le h(C_8 \times C_8) \le 18$

![Exact and Certified Harmonious Chromatic Number Bounds on Structured Graph Families](figures/fig2_structured_families_hypercubes_cages.png)

---

## Quick-Start Verification

Requires Python 3 and a C++20 compiler (`clang++` or `g++`). No external Python libraries are needed for verification.

```bash
# 1. Verify file integrity of all archived artifacts
shasum -a 256 -c SHA256SUMS.txt

# 2. Run the complete standalone verification suite:
#    - 32/32 explicit harmonious coloring witnesses
#    - 27/27 G^2-clique certificates
#    - All regular degree-sum pigeonhole and edge-count lower bounds
#    - 10/10 independent CNF reconstructions + full DRAT proof checks through empty clause
#    - 3/3 exact Johnson pair-conflict MIS proofs (J(6,3), J(7,3), J(8,3))
#    - 6/6 hostile negative controls (improper, non-harmonious, missing/range, forged DRAT)
python3 verifier/verify_all.py
```

To regenerate the two figures (requires ImageMagick `magick`):

```bash
python3 figures/generate_figures.py
```

---

## Repository Structure

```text
.
├── README.md
├── LICENSE
├── .zenodo.json
├── SHA256SUMS.txt
├── paper/
│   └── summary.md                  # Full report, tables, DRAT accounting, and literature disclosure
├── data/
│   ├── dead_end_ledger.csv         # Complete ledger of controls, bounds, and solver timeouts
│   └── dimacs/                     # 22 Second DIMACS .col graph instances
├── witnesses/                      # 32 verified harmonious coloring witnesses (.wit)
├── certificates/
│   ├── cliques/                    # 27 verified G^2-clique lower-bound certificates (.clq)
│   └── drat/                       # 10 CNF + 10 DRAT UNSAT proofs (plain and .gz)
├── verifier/
│   ├── verify_all.py               # Master standalone verification runner
│   ├── verify_harmonious.py        # Independent zero-shared-code witness verifier
│   ├── verify_johnson_mis.py       # Exact Tomita MCS pair-conflict MIS verifier
│   └── verify_drat.cpp             # Standalone C++20 DRAT checker (RUP + RAT + deletion)
├── src/
│   └── harm_sat.cpp                # C++20 SAT encoder / driver used to find witnesses & DRAT proofs
└── figures/
    ├── generate_figures.py         # Vector SVG-to-PNG figure generator
    ├── fig1_dimacs_harmonious_bounds.png
    └── fig2_structured_families_hypercubes_cages.png
```

---

## Literature Coverage & Access Limitations

- **Verified directly:** Araujo et al. (2026, `arXiv:2605.18634` v1), Araujo-Pardo et al. (2024, `arXiv:2206.04822`), Buratti et al. (2024, `arXiv:2312.05861`), Lyle (2026, `doi:10.5281/zenodo.25788510`, concept `10.5281/zenodo.25788509`), and companion dataset `doi:10.5281/zenodo.19967147` (May 2026).
- **Cited but unread in full due to paywalls or CAPTCHA gates:** Miller & Pritikin (1991, `doi:10.1016/0012-365X(91)90257-3`, known via indexed extracts), Edwards (1997) survey (*The harmonious chromatic number and the achromatic number*), Pimenta & Santos (SBPO 2025, `doi:10.59254/sbpo-2025-212183`), de Freitas & Santos (SBPO 2026, `doi:10.59254/sbpo-2026-232424`), Cardoso & Santos (SBPO 2026, `doi:10.59254/sbpo-2026-232528`), and Selvi & Amutha (2021, `doi:10.1088/1757-899X/1012/1/012061`). See [`paper/summary.md`](paper/summary.md) Section 1.2 for full details.

---

## Citation

If you use these witnesses, certificates, or verifiers, please cite:

- Wayde Lyle (2026). *Exact Harmonious Chromatic Numbers and Certified Bounds for Cages, Johnson Graphs, Hypercubes, Square Tori, and Second DIMACS Challenge Benchmarks*. ORCID: `0009-0002-3379-4540`.
- Related prior hypercube construction: Wayde Lyle (2026). `oriented-coloring-torus-hypercube`, `doi:10.5281/zenodo.25788510` (concept `doi:10.5281/zenodo.25788509`).
