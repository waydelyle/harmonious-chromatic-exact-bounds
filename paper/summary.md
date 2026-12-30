# Exact Harmonious Chromatic Numbers and Certified Bounds for Cages, Johnson Graphs, Hypercubes, Square Tori, and Second DIMACS Challenge Benchmarks

**Author:** Wayde Lyle (Independent, Isle of Man; ORCID: `0009-0002-3379-4540`)
**Date:** 2026-12-30
**Target Parameter:** The *harmonious chromatic number* $h(G)$, defined as the minimum number of colors in a proper vertex coloring of $G$ such that every unordered pair of colors appears on at most one edge.

---

## Abstract

We compute machine-verifiable harmonious colorings, exact maximum independent set proofs, elementary degree and edge lower bounds, and SAT/DRAT unsatisfiability certificates across 32 benchmark graphs spanning five families: 12 Second DIMACS Implementation Challenge benchmarks from Araujo et al. (2026, `arXiv:2605.18634`), hypercubes $Q_4$ through $Q_7$, cubic and quartic cages (McGee, $GQ(3,3)$, Balaban 10-cage), Johnson and Kneser graphs ($J(6,3)$, $J(7,3)$, $J(8,3)$, $K(7,3)$), and square grids and tori ($P_4 \times P_4$ through $P_8 \times P_8$, $C_5 \times C_5$ through $C_8 \times C_8$). In total, the archive certifies **22 exact values** and **10 bounded intervals**, backed by 32 standalone-verified coloring witnesses, 27 verified $G^2$-clique certificates, 10 independently reconstructed CNFs with complete DRAT proofs checked through the explicit empty clause, and 3 exact pair-conflict maximum independent set proofs.

Every claim is classified strictly against the accessible literature, distinguishing genuinely new exact values and certified bounds from prior results, immediate consequences of known theorems, elementary lower-bound certificates, and results that remain provisional pending access-gated publications.

---

## 1. Prior Literature, Baselines, and Access Limitations

### 1.1 Directly Verified Literature Baselines

1. **Second DIMACS Implementation Challenge Benchmarks (Araujo et al., May 2026):**
   - **J. Araujo, M. Campelo, B. Martins, and M. C. Santos**, *"Harmonious Colorings: bounds, heuristics and integer-linear formulations"*, `arXiv:2605.18634` (v1, 18 May 2026), **Tables 2, 4, and 6** and **Theorems 1 and 3**.
   - The paper introduces integer-linear formulations (`STD`, `REP`, `AREP`) and greedy heuristics (`GREEDY_MIN`, `GREEDY_MAX`), specifying a **1,800-second** time limit for its small-instance experiments (no separate 3,600-second limit is stated for Table 6).
   - **Table 6** reports 31 DIMACS instances: **10 solved** by `AREP` (`david=83`, `huck=54`, `jean=37`, `myciel3..5`, `queen5_5..8_8`) and **21 reaching the time limit** (`limit`), consisting of **12 target instances** (`anna`, `games120`, `miles250`, `miles500`, `miles750`, `miles1000`, `miles1500`, `mulsol.i.1..5`) plus **9 diameter-2 instances** (`myciel6`, `myciel7`, `queen8_12`, `queen9_9`, `queen10_10`, `queen11_11`, `queen12_12`, `queen13_13`, `queen14_14`) where $h(G) = n$ trivially.
   - Although Table 6 prints no numerical lower-bound column for the 12 timed-out instances, **Theorem 1** (citing Kolay et al.) and **Theorem 3** of `arXiv:2605.18634` explicitly state $\Delta(G) + 1 \le h(G)$ for every graph $G$. In particular, for `anna.col` ($\Delta = 71$), Theorem 3 immediately implies $h(\text{anna}) \ge 72$, which matches Table 6's `GREEDY_MAX` upper bound of $72$.
   - The paper assumes no isolated vertices because adding or removing isolated vertices does not change $h(G)$ for nonempty graphs; our handling of `mulsol.i.1..5`, `miles250`, and `jean` follows the same convention.

2. **Generalized Quadrangles and Cages (2024):**
   - **G. Araujo-Pardo, J. J. Montellano-Ballesteros, M. Olsen, and C. Rubio-Montiel**, *"On the harmonious chromatic number of graphs"*, *Bol. Soc. Mat. Mex.* (2024), `arXiv:2206.04822`: proved $h(GQ(2,2)) = 10$ for the Tutte-Coxeter $(3,8)$-cage and noted estimating $h$ for the family of $(q+1,8)$-cages as a possible problem (Section 5). Here we **determine the $q = 3$ case ($GQ(3,3)$)** of that $(q+1,8)$-cage family problem; the general family problem remains open.
   - **M. Buratti, F. Merola, A. Nakic, and C. Rubio-Montiel**, *"Banff designs: difference methods for coloring incidence graphs"*, *Art Discrete Appl. Math.* (2024), `arXiv:2312.05861`: proved $h(L(PG(2,q))) = q^2+q+1$ for Desarguesian projective planes; accordingly we use the Heawood graph ($q=2$) and $L(PG(2,3))$ ($q=3$) strictly as positive validation controls.

3. **General Hypercube Construction (Lyle, 2026):**
   - **W. Lyle**, `oriented-coloring-torus-hypercube` (v1.0.0, 2026), `doi:10.5281/zenodo.25788510` (concept DOI `10.5281/zenodo.25788509`, `https://github.com/waydelyle/oriented-coloring-torus-hypercube`): established a uniform general-purpose harmonious coloring construction for all $d$-dimensional hypercubes $Q_d$ with upper bound $U(d) = 2^s(2^{\lfloor h/2\rfloor} + 2^{\lceil h/2\rceil})$, giving $U(3)=8$ (plus an antipodal merge upper bound $7$), $U(4)=12$, $U(5)=24$, $U(6)=32$, and $U(7)=48$, tabulated alongside the continuous lower bound $\sqrt{d \cdot 2^d}$ (`4.90, 8.00, 12.65, 19.60, 29.93`).
   - In the present work, we credit Lyle (2026, `doi:10.5281/zenodo.25788510`) for $h(Q_4) \le 12$ and for the general upper-bound construction $U(d)$ by the same author, while attributing the integer edge-counting lower bounds $6, 9, 14, 21, 31$ for $Q_3 \dots Q_7$ to this work's own elementary inequality $\binom{k}{2} \ge d \cdot 2^{d-1}$.

4. **Classical Grid and Cube Literature and Survey:**
   - **Z. Miller and D. Pritikin (1991)**, *"The harmonious coloring number of a graph"*, *Discrete Mathematics* 93(2-3), 211-228, `doi:10.1016/0012-365X(91)90257-3`. Indexed extracts indicate that Miller and Pritikin construct harmonious colorings of 2D and 3D grids and $n$-dimensional hypercubes, coloring $P_n \times P_n$ with $2n$ colors for even $n$ and with $2n$ or $2n+1$ colors for odd $n$. Combined with elementary edge counting ($\binom{2n-1}{2} = (2n-1)(n-1) < 2n(n-1)$), this already determines $h(P_n \times P_n) = 2n$ for even $n$ (`n = 4, 6, 8`). Accordingly, **even grids $P_4 \times P_4$, $P_6 \times P_6$, and $P_8 \times P_8$ are excluded from novelty claims** and retained only as verified baseline witnesses, while odd grids $P_5 \times P_5 = 10$ and $P_7 \times P_7 = 14$ settle the $2n$ vs. $2n+1$ choice.
   - **K. Edwards (1997)**, *"The harmonious chromatic number and the achromatic number"*, in *Surveys in Combinatorics, 1997*, London Mathematical Society Lecture Note Series 241, Cambridge University Press, pp. 13-47.

5. **Related Companion Repository:**
   - `manuelferrazc/HarmoniousColoring-Graphs` (created **May 2026**, companion dataset `doi:10.5281/zenodo.19967147`) contains random Erdos-Renyi benchmark instances `RAND1` to `RAND4` for branch-and-cut testing, with no DIMACS overlap.

### 1.2 Transparent Disclosure of Unread Access-Gated Sources

Several relevant publications were behind publisher paywalls or anti-bot CAPTCHA gates and were **not** read in full (we did not attempt to bypass any access control or CAPTCHA):

- **Z. Miller and D. Pritikin (1991)**, `doi:10.1016/0012-365X(91)90257-3`: paywalled/access-gated; known only via bibliographic/indexed extracts. Exact theorem numbers for grids and whether Section 4 contains small-cube values for $Q_5, Q_6, Q_7$ could not be confirmed from the full text. Hence $Q_5, Q_6, Q_7$ bounds are flagged as **provisional** pending full-text inspection.
- **Pimenta and Santos (SBPO 2025)**, *"Harmony by Order"*, `doi:10.59254/sbpo-2025-212183`: CAPTCHA-gated on `proceedings.science`; treats greedy heuristics on random, bipartite, galaxy, and benchmark graphs.
- **de Freitas and Santos (SBPO 2026)**, *"Genetic Algorithms for Harmonious Graph Coloring"*, `doi:10.59254/sbpo-2026-232424`: CAPTCHA-gated on `proceedings.science`; tested instances unknown.
- **Cardoso and Santos (SBPO 2026)**, *"A Branch and Cut to Harmonious Coloring"*, `doi:10.59254/sbpo-2026-232528`: CAPTCHA-gated on `proceedings.science`; abstract specifies random graphs (companion data `doi:10.5281/zenodo.19967147`, May 2026, holds `RAND1..RAND4`).
- **Classical paywalled papers:** K. Edwards (1997) survey and Edwards (1997, 1998) papers, Krasikov and Roditty (1994), Lu (1991), and Selvi and Amutha (2021, `doi:10.1088/1757-899X/1012/1/012061`, central graph of a torus network; HTTP 403).

Because the SBPO 2025 and SBPO 2026 genetic algorithm papers could not be read, all upper-bound improvements on DIMACS benchmarks are stated strictly relative to the published `GREEDY_MAX` baseline in `arXiv:2605.18634` Table 6 rather than as global priority claims. Similarly, torus results ($C_5 \times C_5$ to $C_8 \times C_8$) are marked provisional pending direct inspection of the classical survey literature.

---

## 2. Methodology, Encoding Soundness, and Validation Controls

### 2.1 SAT Merge-Pair Encoding and Proof Soundness

Our C++20 solver (`src/harm_sat.cpp`) encodes harmonious $k$-coloring over non-isolated vertices using a verified $G^2$-clique $C$ of size $t$, fixing clique vertices to colors $0, \dots, t-1$. Remaining non-isolated vertices are ordered by descending $G^2$-degree (ties broken by ascending vertex ID) with sound staircase symmetry breaking: the $j$-th free vertex ($j \ge 0$) is restricted to colors $\{0, \dots, \min(k-1, t+j)\}$ excluding colors of its $G^2$-neighbors in $C$.

For every pair $\{u, v\}$ at graph distance at least $3$ whose domains intersect, an indicator literal represents $c(u) = c(v)$ (reusing the choice variable when one endpoint lies in $C$, or allocating a fresh variable linked by ternary clauses $\neg x_{u,c} \vee \neg x_{v,c} \vee s_{u,v}$ when both are free). Whenever two graph edges connect two mergeable pairs $\{u_1, u_2\}$ and $\{v_1, v_2\}$ in either orientation, a binary conflict clause $\neg s_{u_1,u_2} \vee \neg s_{v_1,v_2}$ forbids simultaneous merging. Every valid harmonious $k$-coloring maps to a satisfying assignment after canonical color renaming, and conversely any satisfying assignment yields a valid harmonious coloring; hence UNSAT at $k$ certifies $h(G) \ge k + 1$.

### 2.2 Positive and Negative Controls

- **Positive controls reproduced exactly:**
  - `david.col` ($h = 83$; solved locally in 0.017 s; Araujo et al. reported 1.714 s for `AREP` MIP on their hardware).
  - `huck.col` ($h = 54$; solved locally in 0.017 s; Araujo et al. reported 9.426 s for `AREP` MIP on their hardware).
  - `jean.col` ($h = 37$; solved locally in 0.020 s; Araujo et al. reported 21.455 s for `AREP` MIP on their hardware).
  - Note: these timings come from different hardware, solvers, and stopping conditions and are reported purely as separate timing observations rather than controlled hardware-matched speedup ratios.
  - `myciel3.col` ($h = 11$), `queen5_5.col` ($h = 25$), `Heawood` ($h = 7$), `PG(2,3)` ($h = 13$), `Tutte-Coxeter` ($h = 10$), and `Q_3` ($h = 7$, via the elementary regular degree-sum bound $6 \lfloor 5/3 \rfloor = 6 < 8$ plus the explicit antipodal-merge 7-coloring merging vertices `0` and `7`).
- **Hostile negative controls (6/6 rejected in `verifier/verify_all.py`):**
  - Corrupted `Q_3` coloring with an improper edge `(0, 1)`.
  - Proper $G^2$-coloring of `Q_3` using 6 colors that violates global edge-pair uniqueness.
  - Incomplete `Q_3` witness missing a vertex.
  - Out-of-range color assignment on `Q_3`.
  - Forged immediate empty-clause DRAT proof on `Q_4` ($k = 11$).
  - Forged non-RUP unit clause `+91` DRAT proof on `Q_4` ($k = 11$).

---

## 3. Certified Results

In the tables below, $n = |V(G)|$ and $m = |E(G)|$.

### 3.1 Second DIMACS Implementation Challenge Benchmarks (`arXiv:2605.18634` Table 6)

For all 12 nontrivial timed-out DIMACS instances in `arXiv:2605.18634` Table 6 (where Table 6 prints no numerical LB column, while Theorem 3 implies $\Delta(G)+1 \le h(G)$):

| Graph | $n$ | $m$ | Implied Prior LB ($\Delta+1$) | Prior `GREEDY_MAX` UB | Certified LB | Verified UB | Classification & Proof Method |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `anna.col` | 138 | 493 | 72 | 72 | **72** | **72** | **Prior consequence** (Theorem 3 $\Delta+1 = 72$ = Table 6 UB; verified 72-clique + 72-coloring) |
| `mulsol.i.1.col` | 197 | 3925 | 122 | 137 | **137** | **137** | **EXACT** (elementary DRAT LB matching prior UB; 138 nonisolated vertices) |
| `mulsol.i.2.col` | 188 | 3885 | 157 | 172 | **172** | **172** | **EXACT** (elementary DRAT LB matching prior UB; 173 nonisolated vertices) |
| `mulsol.i.3.col` | 184 | 3916 | 158 | 173 | **173** | **173** | **EXACT** (elementary DRAT LB matching prior UB; 174 nonisolated vertices) |
| `mulsol.i.4.col` | 185 | 3946 | 159 | 174 | **174** | **174** | **EXACT** (elementary DRAT LB matching prior UB; 175 nonisolated vertices) |
| `mulsol.i.5.col` | 186 | 3973 | 160 | 175 | **175** | **175** | **EXACT** (elementary DRAT LB matching prior UB; 176 nonisolated vertices) |
| `miles1500.col` | 128 | 5198 | 107 | 126 | **126** | **126** | **EXACT** (nontrivial DRAT LB at $k=125$ matching prior UB) |
| `miles1000.col` | 128 | 3216 | 87 | 118 | **98** | **115** | **UB -3 vs. greedy** (`118 -> 115`), **DRAT LB 98** ($k=97$) |
| `miles750.col` | 128 | 2113 | 65 | 104 | **81** | **99** | **UB -5 vs. greedy** (`104 -> 99`), **DRAT LB 81** ($k=80$) |
| `miles500.col` | 128 | 1170 | 39 | 83 | **49** | **70** | **UB -13 vs. greedy** (`83 -> 70`), elementary edge LB 49 |
| `miles250.col` | 128 | 387 | 17 | 45 | **29** | **31** | **UB -14 vs. greedy** (`45 -> 31`), within 2 of elementary edge LB 29 |
| `games120.col` | 120 | 638 | 14 | 62 | **37** | **50** | **UB -12 vs. greedy** (`62 -> 50`), elementary edge LB 37 |

**Note on `mulsol.i.1..5` vs. `miles1500`:** After removing isolated vertices (`59, 15, 10, 10, 10` respectively), the five `mulsol` graphs have `138, 173, 174, 175, 176` nonisolated vertices, which is exactly one more than the prior `GREEDY_MAX` upper bound. Certifying optimality therefore reduces to ruling out two simultaneous vertex merges (14 CNF variables, 51 clauses, 6 additions to root conflict / 15 full additions each), making those five lower-bound certificates elementary. In contrast, `miles1500` ($k=125$) requires a nontrivial refutation (603 variables, 66,346 clauses, 89,858 additions to root conflict / 90,054 full additions). Upper bounds for all six instances match Table 6 of `arXiv:2605.18634`; our contribution on these six instances is the certified lower bound.

![Certified Harmonious Chromatic Number Bounds on 12 Second DIMACS Benchmarks](../figures/fig1_dimacs_harmonious_bounds.png)

### 3.2 Hypercubes $Q_d$

For any $r$-regular graph on $n$ vertices, every color class $V_i$ in a harmonious $k$-coloring is an independent set whose $r|V_i|$ incident edges must touch distinct colors among the remaining $k-1$ colors, giving the classical regular degree-sum pigeonhole bound $n \le k \lfloor (k-1)/r \rfloor$.

We compare against the uniform general-construction upper bound $U(d)$ from Lyle (2026, `doi:10.5281/zenodo.25788510`, concept `10.5281/zenodo.25788509`) and our own integer edge-counting lower bounds $k_{\text{edge}} = \min\{k : \binom{k}{2} \ge d \cdot 2^{d-1}\}$ (`6, 9, 14, 21, 31` for $Q_3 \dots Q_7$). Because the full text of Miller and Pritikin (1991, Section 4) was access-gated and unread, results for $Q_5, Q_6, Q_7$ are marked provisional.

| Hypercube | $n$ | $m$ | Edge LB (this work) | Prior General UB $U(d)$ (Lyle 2026) | Certified LB | Verified UB | Classification & Certification |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| $Q_4 = C_4 \times C_4$ | 16 | 32 | 9 | 12 | **12** | **12** | **EXACT** (new DRAT LB 12 at $k=11$ matching prior UB 12 from Lyle 2026) |
| $Q_5$ | 32 | 80 | 14 | 24 | **16** | **16** | **EXACT (provisional)** (UB `24 -> 16` vs. general construction; LB `14 -> 16` via $15\lfloor 14/5\rfloor = 30 < 32$) |
| $Q_6$ | 64 | 192 | 21 | 32 | **22** | **23** | **Bounded interval (provisional)** (UB `32 -> 23` vs. general construction; LB `21 -> 22` via $21\lfloor 20/6\rfloor = 63 < 64$) |
| $Q_7$ | 128 | 448 | 31 | 48 | **32** | **38** | **Bounded interval (provisional)** (UB `48 -> 38` vs. general construction; LB `31 -> 32` via $31\lfloor 30/7\rfloor = 124 < 128$) |

### 3.3 Cages, Johnson Graphs, Kneser Graph, Odd Grids, and Tori

| Graph | Family | $n$ | $m$ | Edge LB | Certified LB | Verified UB | Classification & Certification Method |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `McGee` $(3,7)$-cage | Cubic cage | 24 | 36 | 9 | **10** | **10** | **EXACT** ($9\lfloor 8/3\rfloor = 18 < 24$ + verified SAT witness) |
| `GQ(3,3)` $(4,8)$-cage | Quartic cage | 80 | 160 | 19 | **20** | **20** | **EXACT** (determines $q=3$ case of `arXiv:2206.04822` $(q+1,8)$-cage family problem; $19\lfloor 18/4\rfloor = 76 < 80$) |
| `Balaban` $(3,10)$-cage | Cubic cage | 70 | 105 | 15 | **16** | **16** | **EXACT** ($15\lfloor 14/3\rfloor = 60 < 70$ + verified SAT witness) |
| $K(7,3) = O_4$ | Kneser | 35 | 70 | 13 | **13** | **14** | Tight gap-1 interval (edge LB 13; $k=13$ timed out at 60 s) |
| $J(6,3)$ | Johnson | 20 | 90 | 14 | **19** | **19** | **EXACT** (DRAT UNSAT at $k=18$ + exact pair-conflict MIS = 1) |
| $J(7,3)$ | Johnson | 35 | 210 | 21 | **28** | **28** | **EXACT** ($\alpha(G^2)=2$, exact MIS = 7 on 70v pair-conflict graph) |
| $J(8,3)$ | Johnson | 56 | 420 | 30 | **45** | **45** | **EXACT** ($\alpha(G^2)=2$, exact MIS = 11 on 280v pair-conflict graph, 308,721 nodes) |
| $P_5 \times P_5$ | Odd grid | 25 | 40 | 10 | **10** | **10** | **EXACT** (settles $2n$ vs. $2n+1$ odd-grid choice from Miller & Pritikin 1991) |
| $P_7 \times P_7$ | Odd grid | 49 | 84 | 14 | **14** | **14** | **EXACT** (settles $2n$ vs. $2n+1$ odd-grid choice from Miller & Pritikin 1991) |
| $C_5 \times C_5$ | Torus | 25 | 50 | 11 | **13** | **13** | **EXACT (provisional)** ($12\lfloor 11/4\rfloor = 24 < 25$ + verified witness) |
| $C_6 \times C_6$ | Torus | 36 | 72 | 13 | **13** | **14** | Tight gap-1 interval (provisional; $k=13$ timed out at 60 s) |
| $C_7 \times C_7$ | Torus | 49 | 98 | 15 | **17** | **17** | **EXACT (provisional)** ($16\lfloor 15/4\rfloor = 48 < 49$ + verified witness) |
| $C_8 \times C_8$ | Torus | 64 | 128 | 17 | **17** | **18** | Tight gap-1 interval (provisional; $16\lfloor 15/4\rfloor = 48 < 64$; $k=17$ timed out at 30 s) |

**Baseline-only even grids (not claimed novel):** Verified constructive witnesses for $P_4 \times P_4$ ($h = 8$), $P_6 \times P_6$ ($h = 12$), and $P_8 \times P_8$ ($h = 16$) are included in `witnesses/` strictly as baseline verifications; these even-$n$ exact values are anticipated by Miller and Pritikin (1991) combined with elementary edge counting.

![Exact and Certified Harmonious Chromatic Number Bounds on Structured Graph Families](../figures/fig2_structured_families_hypercubes_cages.png)

---

## 4. Complete DRAT Proof Accounting and Independent Verification

Our standalone C++20 verifier (`verifier/verify_drat.cpp`) checks every clause addition and deletion through the explicit empty clause `0` to EOF, reporting both:
1. **Additions to first root-propagation conflict:** the step at which top-level unit propagation first reaches a contradiction.
2. **Full proof additions (through empty clause):** the total number of added clauses in the complete DRAT proof file including the explicit empty clause.

All 10 archived CNF/DRAT pairs pass exact from-scratch CNF clause-set reconstruction (`extra = 0, missing = 0`) and complete pure-RUP DRAT verification (`RAT = 0`):

| Graph | Tested $k$ | CNF Vars | CNF Clauses | Additions to Root Conflict | Full Proof Additions | Proof Deletions | RAT Steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Q_4` | 11 | 91 | 437 | 14,831 | 14,849 | 14,315 | 0 |
| `J(6,3)` | 18 | 62 | 219 | 618 | 632 | 323 | 0 |
| `mulsol.i.1.col` | 136 | 14 | 51 | 6 | 15 | 0 | 0 |
| `mulsol.i.2.col` | 171 | 14 | 51 | 6 | 15 | 0 | 0 |
| `mulsol.i.3.col` | 172 | 14 | 51 | 6 | 15 | 0 | 0 |
| `mulsol.i.4.col` | 173 | 14 | 51 | 6 | 15 | 0 | 0 |
| `mulsol.i.5.col` | 174 | 14 | 51 | 6 | 15 | 0 | 0 |
| `miles1500.col` | 125 | 603 | 66,346 | 89,858 | 90,054 | 96,220 | 0 |
| `miles1000.col` | 97 | 2,349 | 1,014,137 | 168,237 | 168,602 | 161,755 | 0 |
| `miles750.col` | 80 | 3,861 | 814,189 | 481,093 | 481,441 | 599,435 | 0 |

### Vertex Ordering Conventions for Reproducibility

Witness files store zero-based vertex IDs and colors. Structured graphs use these exact deterministic vertex bijections (implemented from scratch in `verifier/verify_harmonious.py`):
- **Hypercubes $Q_d$:** integers $0 \dots 2^d - 1$, adjacent when binary representations differ in one bit.
- **Grids $P_a \times P_b$ and Tori $C_a \times C_b$:** row-major index $i \cdot b + j$.
- **Johnson $J(n, 3)$ and Kneser $K(7, 3)$:** **colexicographic order** (ascending integer bitmask of 3-element subsets of $\{0, \dots, n-1\}$). Note that lexicographic combination ordering differs from bitmask order for $J(7,3)$, $J(8,3)$, and $K(7,3)$.
- **McGee $(3,7)$-cage:** 24-cycle plus LCF notation `[12, 7, -7]` repeated 8 times.
- **Balaban $(3,10)$-cage:** 70-cycle plus the standard 70-entry Balaban LCF code beginning `-9, -25, -19, 29, 13, 35, ...`.
- **$GQ(3,3)$ $(4,8)$-cage:** vertices `0..39` are the 40 projective points in $\mathbb{F}_3^4$ with first nonzero coordinate $1$ sorted lexicographically; vertices `40..79` are the 40 totally isotropic 2-spaces of the standard symplectic form $x_0 y_1 - x_1 y_0 + x_2 y_3 - x_3 y_2 \equiv 0 \pmod 3$, sorted lexicographically as 4-point tuples.

---

## 5. Dead Ends and Open Gaps

All remaining open intervals and solver timeouts are logged in `data/dead_end_ledger.csv`: `miles250` ($k \in \{29, 30\}$), `miles500` ($k \in [50, 69]$), `miles750` ($k \in [81, 98]$), `miles1000` ($k \in [98, 114]$), `games120` ($k \in [38, 49]$), $Q_6$ ($k = 22$), $Q_7$ ($k \in [32, 37]$), $K(7,3)$ ($k = 13$), $C_6 \times C_6$ ($k = 13$), $C_8 \times C_8$ ($k = 17$), and $P_9 \times P_9$ ($k = 18$).
