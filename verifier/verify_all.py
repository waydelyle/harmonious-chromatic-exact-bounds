#!/usr/bin/env python3
"""
Master standalone verification suite for harmonious chromatic number witnesses,
elementary lower bounds, G^2-clique certificates, SAT CNF soundness, DRAT UNSAT proofs,
exact Johnson pair-conflict MIS proofs, and hostile negative controls.

All paths are resolved relative to the repository root; compiled binaries are placed
in a temporary directory and cleaned up automatically.
"""
import gzip
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from verify_harmonious import build_named_graph_scratch, verify_coloring_dict, verify_witness
from verify_johnson_mis import run_all_johnson_checks

REPO_ROOT = Path(__file__).resolve().parent.parent


def resolve_spec(spec):
    if spec.startswith("dimacs:"):
        rel = spec[7:]
        return f"dimacs:{REPO_ROOT / rel}"
    return spec


def compute_g2_scratch(n, edges):
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    g2 = [set(adj[u]) for u in range(n)]
    for u in range(n):
        for v in adj[u]:
            g2[u].update(adj[v])
        g2[u].discard(u)
    return adj, g2


def verify_clique_file(spec, clique_path):
    n, edges = build_named_graph_scratch(resolve_spec(spec))
    _, g2 = compute_g2_scratch(n, edges)
    verts = []
    with open(clique_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("size"):
                continue
            verts.append(int(line))
    assert len(verts) == len(set(verts)), f"Duplicate vertex in clique {clique_path}"
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            u, v = verts[i], verts[j]
            if v not in g2[u]:
                raise AssertionError(f"NOT A G^2 CLIQUE in {spec}: ({u},{v}) have dist >= 3")
    return len(verts)


def verify_regular_pigeonhole(spec, lb):
    n, edges = build_named_graph_scratch(resolve_spec(spec))
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    r = deg[0]
    assert all(d == r for d in deg), f"{spec} is not regular!"
    k_test = lb - 1
    max_class = (k_test - 1) // r
    max_covered = k_test * max_class
    assert max_covered < n, f"Pigeonhole fails for {spec} at k={k_test}: {max_covered} >= {n}"
    return n, r, max_covered


def verify_edge_lb(spec, lb):
    n, edges = build_named_graph_scratch(resolve_spec(spec))
    m = len(edges)
    k_test = lb - 1
    cap = k_test * (k_test - 1) // 2
    assert cap < m, f"Edge LB fails for {spec} at k={k_test}: C({k_test},2)={cap} >= {m}"
    return m, cap


def verify_cnf_soundness_and_drat(spec, k, clique_path, cnf_path, drat_path, verify_drat_bin):
    """
    Independently reconstructs the exact sound harmonious k-coloring CNF in Python
    (from scratch, zero shared C++ code) using the verified G^2 clique and staircase
    symmetry breaking, checks exact clause-set equality against cnf_path, and then
    invokes verify_drat_bin to verify the complete DRAT UNSAT proof through the explicit
    empty clause to EOF.
    """
    n, edges = build_named_graph_scratch(resolve_spec(spec))
    adj, g2 = compute_g2_scratch(n, edges)

    clique = []
    with open(clique_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("size"):
                continue
            clique.append(int(line))
    clique.sort()
    r = len(clique)
    for i in range(r):
        for j in range(i + 1, r):
            assert clique[j] in g2[clique[i]], f"Invalid G^2 clique for {spec}"

    fixed = {v: i for i, v in enumerate(clique)}
    deg2 = [len(g2[v]) for v in range(n)]
    free = [v for v in range(n) if v not in fixed and len(adj[v]) > 0]
    free.sort(key=lambda v: (-deg2[v], v))

    allowed = {}
    xvar = {}
    next_var = 1
    for idx, v in enumerate(free):
        max_c = min(k - 1, r + idx)
        av = []
        for c in range(max_c + 1):
            if c < r and clique[c] in g2[v]:
                continue
            av.append(c)
            xvar[(v, c)] = next_var
            next_var += 1
        assert av, f"Empty allowed colors for v={v}"
        allowed[v] = av

    same_lit = {}
    merge_pairs = []
    for u in range(n):
        if not adj[u]:
            continue
        for v in range(u + 1, n):
            if not adj[v]:
                continue
            if v in g2[u]:
                continue
            if u in fixed and v in fixed:
                continue
            elif u in fixed:
                lit = xvar.get((v, fixed[u]), 0)
                if lit:
                    same_lit[(u, v)] = lit
                    merge_pairs.append((u, v))
            elif v in fixed:
                lit = xvar.get((u, fixed[v]), 0)
                if lit:
                    same_lit[(u, v)] = lit
                    merge_pairs.append((u, v))
            else:
                if any((v, c) in xvar for c in allowed[u]):
                    same_lit[(u, v)] = -1
                    merge_pairs.append((u, v))

    conflicts = set()
    pair_used = set()
    for (u1, u2) in merge_pairs:
        for v1 in adj[u1]:
            for v2 in adj[u2]:
                if v1 == v2 or v1 == u2 or v2 == u1:
                    continue
                p2 = (v1, v2) if v1 < v2 else (v2, v1)
                if p2 not in same_lit:
                    continue
                p1 = (u1, u2)
                if p1 < p2:
                    conflicts.add((p1, p2))
                    pair_used.add(p1)
                    pair_used.add(p2)

    allocated_s = []
    for p in merge_pairs:
        if same_lit[p] == -1 and p in pair_used:
            same_lit[p] = next_var
            next_var += 1
            allocated_s.append(p)

    expected = set()
    for v in free:
        expected.add(tuple(sorted(xvar[(v, c)] for c in allowed[v])))
    for i in range(len(free)):
        u = free[i]
        for j in range(i + 1, len(free)):
            v = free[j]
            if v in g2[u]:
                for c in allowed[u]:
                    if (v, c) in xvar:
                        expected.add(tuple(sorted((-xvar[(u, c)], -xvar[(v, c)]))))
    for (u, v) in allocated_s:
        sv = same_lit[(u, v)]
        for c in allowed[u]:
            if (v, c) in xvar:
                expected.add(tuple(sorted((-xvar[(u, c)], -xvar[(v, c)], sv))))
    for (p1, p2) in conflicts:
        expected.add(tuple(sorted((-same_lit[p1], -same_lit[p2]))))

    cnf_open_path = cnf_path if cnf_path.exists() else Path(str(cnf_path) + ".gz")
    drat_open_path = drat_path if drat_path.exists() else Path(str(drat_path) + ".gz")
    opener = gzip.open if str(cnf_open_path).endswith(".gz") else open
    actual = set()
    with opener(cnf_open_path, "rt") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("c") or line.startswith("p"):
                continue
            lits = [int(x) for x in line.split() if x != "0"]
            actual.add(tuple(sorted(lits)))

    if actual != expected:
        diff1 = len(actual - expected)
        diff2 = len(expected - actual)
        raise AssertionError(
            f"CNF MISMATCH for {spec} k={k}: extra_in_file={diff1}, missing_from_file={diff2}"
        )

    tmp_files = []
    run_cnf = str(cnf_open_path)
    run_drat = str(drat_open_path)
    try:
        if run_cnf.endswith(".gz"):
            tf = tempfile.NamedTemporaryFile(delete=False, suffix=".cnf")
            with gzip.open(run_cnf, "rb") as gz:
                tf.write(gz.read())
            tf.close()
            run_cnf = tf.name
            tmp_files.append(run_cnf)
        if run_drat.endswith(".gz"):
            tf = tempfile.NamedTemporaryFile(delete=False, suffix=".drat")
            with gzip.open(run_drat, "rb") as gz:
                tf.write(gz.read())
            tf.close()
            run_drat = tf.name
            tmp_files.append(run_drat)
        proc = subprocess.run(
            [verify_drat_bin, run_cnf, run_drat],
            capture_output=True, text=True,
        )
    finally:
        for p in tmp_files:
            if os.path.exists(p):
                os.remove(p)
    if proc.returncode != 0:
        raise AssertionError(f"DRAT CHECK FAILED for {spec} k={k}: {proc.stderr} {proc.stdout}")
    return next_var - 1, len(actual), proc.stdout.strip()


def run_negative_controls(verify_drat_bin, tmp_dir):
    print("\n=================================================================")
    print("STEP 6: HOSTILE NEGATIVE CONTROLS (MUST ALL BE REJECTED)")
    print("=================================================================")

    # Control 1: Improper edge on Q_3 (vertices 0 and 1 both colored 1)
    bad_proper = {0: 1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 0}
    ok, msg = verify_coloring_dict("Q3", bad_proper, declared_n=8, declared_k=7)
    assert not ok and "IMPROPER EDGE" in msg, f"Expected improper edge rejection, got: {ok}, {msg}"
    print(f"  [PASS] Rejected improper edge on Q_3: {msg}")

    # Control 2: Valid proper G^2-coloring of Q_3 using 6 colors (violates global edge-pair uniqueness)
    # In Q_3, antipodal pairs are (0,7), (1,6), (2,5), (3,4). Merging (0,7)->0 and (1,6)->1
    # leaves every G^2-neighbor distinct, but edges (0,1) and (6,7) repeat pair {0,1}.
    bad_harm = {0: 0, 7: 0, 1: 1, 6: 1, 2: 2, 3: 3, 4: 4, 5: 5}
    ok, msg = verify_coloring_dict("Q3", bad_harm, declared_n=8, declared_k=6)
    assert not ok and "HARMONIOUS VIOLATION" in msg, f"Expected harmonious rejection, got: {ok}, {msg}"
    print(f"  [PASS] Rejected non-harmonious proper G^2-coloring of Q_3: {msg}")

    # Control 3: Missing vertex
    bad_missing = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}
    ok, msg = verify_coloring_dict("Q3", bad_missing, declared_n=8, declared_k=7)
    assert not ok, f"Expected incomplete coloring rejection, got: {ok}, {msg}"
    print(f"  [PASS] Rejected incomplete witness on Q_3: {msg}")

    # Control 4: Out-of-range color
    bad_range = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}
    ok, msg = verify_coloring_dict("Q3", bad_range, declared_n=8, declared_k=7)
    assert not ok, f"Expected out-of-range color rejection, got: {ok}, {msg}"
    print(f"  [PASS] Rejected out-of-range color on Q_3: {msg}")

    # Control 5: Forged immediate empty-clause DRAT proof on Q_4 (k=11)
    forged_drat = Path(tmp_dir) / "forged_empty.drat"
    forged_drat.write_text("0\n")
    q4_cnf = REPO_ROOT / "certificates" / "drat" / "Q_4_k11.cnf"
    proc = subprocess.run([verify_drat_bin, str(q4_cnf), str(forged_drat)], capture_output=True, text=True)
    assert proc.returncode != 0 and "DRAT FAILURE" in proc.stderr, (
        f"Expected forged empty-clause rejection, got rc={proc.returncode}, stderr={proc.stderr}"
    )
    print(f"  [PASS] Rejected forged empty-clause DRAT proof on Q_4: {proc.stderr.strip()}")

    # Control 6: Forged non-RUP unit clause on Q_4 (k=11)
    forged_unit = Path(tmp_dir) / "forged_unit.drat"
    forged_unit.write_text("91 0\n0\n")
    proc = subprocess.run([verify_drat_bin, str(q4_cnf), str(forged_unit)], capture_output=True, text=True)
    assert proc.returncode != 0 and "DRAT FAILURE" in proc.stderr, (
        f"Expected forged unit-clause rejection, got rc={proc.returncode}, stderr={proc.stderr}"
    )
    print(f"  [PASS] Rejected forged unit-clause DRAT proof on Q_4: {proc.stderr.strip()}")


def build_verify_drat(tmp_dir):
    cxx = shutil.which("clang++") or shutil.which("g++")
    assert cxx, "C++20 compiler (clang++ or g++) is required to build verify_drat"
    src = REPO_ROOT / "verifier" / "verify_drat.cpp"
    out_bin = str(Path(tmp_dir) / "verify_drat")
    subprocess.run([cxx, "-O3", "-std=c++20", str(src), "-o", out_bin], check=True)
    return out_bin


def main():
    with tempfile.TemporaryDirectory(prefix="harm_verify_") as tmp_dir:
        verify_drat_bin = build_verify_drat(tmp_dir)

        print("=================================================================")
        print("STEP 1: INDEPENDENT WITNESS VERIFICATION (ALL 32 WITNESSES)")
        print("=================================================================")
        witness_checks = [
            # 12 DIMACS benchmarks from arXiv:2605.18634 (May 2026) Table 6
            ("dimacs:data/dimacs/anna.col", "witnesses/anna.wit", 72),
            ("dimacs:data/dimacs/mulsol.i.1.col", "witnesses/mulsol.i.1.wit", 137),
            ("dimacs:data/dimacs/mulsol.i.2.col", "witnesses/mulsol.i.2.wit", 172),
            ("dimacs:data/dimacs/mulsol.i.3.col", "witnesses/mulsol.i.3.wit", 173),
            ("dimacs:data/dimacs/mulsol.i.4.col", "witnesses/mulsol.i.4.wit", 174),
            ("dimacs:data/dimacs/mulsol.i.5.col", "witnesses/mulsol.i.5.wit", 175),
            ("dimacs:data/dimacs/miles1500.col", "witnesses/miles1500.wit", 126),
            ("dimacs:data/dimacs/miles1000.col", "witnesses/miles1000.wit", 115),
            ("dimacs:data/dimacs/miles750.col", "witnesses/miles750.wit", 99),
            ("dimacs:data/dimacs/miles500.col", "witnesses/miles500.wit", 70),
            ("dimacs:data/dimacs/miles250.col", "witnesses/miles250.wit", 31),
            ("dimacs:data/dimacs/games120.col", "witnesses/games120.wit", 50),
            # Hypercubes
            ("Q4", "witnesses/Q4.wit", 12),
            ("Q5", "witnesses/Q5.wit", 16),
            ("Q6", "witnesses/Q6.wit", 23),
            ("Q7", "witnesses/Q7.wit", 38),
            # Cages
            ("mcgee", "witnesses/mcgee.wit", 10),
            ("gq3_3", "witnesses/gq3_3.wit", 20),
            ("balaban10", "witnesses/balaban10.wit", 16),
            # Kneser & Johnson
            ("K7_3", "witnesses/K7_3.wit", 14),
            ("J6_3", "witnesses/J6_3.wit", 19),
            ("J7_3", "witnesses/J7_3.wit", 28),
            ("J8_3", "witnesses/J8_3.wit", 45),
            # Grids & Tori
            ("P4x4", "witnesses/P4x4.wit", 8),
            ("P5x5", "witnesses/P5x5.wit", 10),
            ("P6x6", "witnesses/P6x6.wit", 12),
            ("P7x7", "witnesses/P7x7.wit", 14),
            ("P8x8", "witnesses/P8x8.wit", 16),
            ("C5x5", "witnesses/C5x5.wit", 13),
            ("C6x6", "witnesses/C6x6.wit", 14),
            ("C7x7", "witnesses/C7x7.wit", 17),
            ("C8x8", "witnesses/C8x8.wit", 18),
        ]
        for spec, rel_path, expected_k in witness_checks:
            ok, msg = verify_witness(resolve_spec(spec), str(REPO_ROOT / rel_path))
            assert ok, f"WITNESS FAILED: {spec} -> {msg}"
            assert f"declared k={expected_k}" in msg, f"k mismatch on {spec}: {msg}"
            print("  [PASS]", msg)

        print("\n=================================================================")
        print("STEP 2: ALL 27 G^2-CLIQUE CERTIFICATES")
        print("=================================================================")
        clique_checks = [
            ("dimacs:data/dimacs/anna.col", "certificates/cliques/anna.clq"),
            ("dimacs:data/dimacs/games120.col", "certificates/cliques/games120.clq"),
            ("dimacs:data/dimacs/miles250.col", "certificates/cliques/miles250.clq"),
            ("dimacs:data/dimacs/miles500.col", "certificates/cliques/miles500.clq"),
            ("dimacs:data/dimacs/miles750.col", "certificates/cliques/miles750.clq"),
            ("dimacs:data/dimacs/miles1000.col", "certificates/cliques/miles1000.clq"),
            ("dimacs:data/dimacs/miles1500.col", "certificates/cliques/miles1500.clq"),
            ("dimacs:data/dimacs/mulsol.i.1.col", "certificates/cliques/mulsol.i.1.clq"),
            ("dimacs:data/dimacs/mulsol.i.2.col", "certificates/cliques/mulsol.i.2.clq"),
            ("dimacs:data/dimacs/mulsol.i.3.col", "certificates/cliques/mulsol.i.3.clq"),
            ("dimacs:data/dimacs/mulsol.i.4.col", "certificates/cliques/mulsol.i.4.clq"),
            ("dimacs:data/dimacs/mulsol.i.5.col", "certificates/cliques/mulsol.i.5.clq"),
            ("Q4", "certificates/cliques/Q4.clq"),
            ("Q5", "certificates/cliques/Q5.clq"),
            ("Q6", "certificates/cliques/Q6.clq"),
            ("Q7", "certificates/cliques/Q7.clq"),
            ("mcgee", "certificates/cliques/mcgee.clq"),
            ("gq3_3", "certificates/cliques/gq3_3.clq"),
            ("balaban10", "certificates/cliques/balaban10.clq"),
            ("K7_3", "certificates/cliques/K7_3.clq"),
            ("J6_3", "certificates/cliques/J6_3.clq"),
            ("J7_3", "certificates/cliques/J7_3.clq"),
            ("P4x4", "certificates/cliques/P4x4.clq"),
            ("P5x5", "certificates/cliques/P5x5.clq"),
            ("P6x6", "certificates/cliques/P6x6.clq"),
            ("C5x5", "certificates/cliques/C5x5.clq"),
            ("C6x6", "certificates/cliques/C6x6.clq"),
        ]
        for spec, rel_clq in clique_checks:
            sz = verify_clique_file(spec, REPO_ROOT / rel_clq)
            print(f"  [PASS] {spec:35s} G^2 clique size = {sz}")

        print("\n=================================================================")
        print("STEP 3: ELEMENTARY LOWER-BOUND CERTIFICATES (DEGREE & EDGE)")
        print("=================================================================")
        for spec, lb in [
            ("Q3", 7), ("Q5", 16), ("Q6", 22), ("Q7", 32),
            ("mcgee", 10), ("gq3_3", 20), ("balaban10", 16),
            ("C5x5", 13), ("C7x7", 17), ("C8x8", 17),
        ]:
            n, r, max_cov = verify_regular_pigeonhole(spec, lb)
            print(f"  [PASS] {spec:10s}: {r}-regular on {n}v; at k={lb-1}, max covered={max_cov} < {n} => h >= {lb}")

        for spec, lb in [
            ("P4x4", 8), ("P5x5", 10), ("P6x6", 12), ("P7x7", 14), ("P8x8", 16),
            ("K7_3", 13), ("C6x6", 13),
            ("dimacs:data/dimacs/miles250.col", 29),
            ("dimacs:data/dimacs/miles500.col", 49),
            ("dimacs:data/dimacs/games120.col", 37),
        ]:
            m, cap = verify_edge_lb(spec, lb)
            print(f"  [PASS] {spec:32s}: |E|={m}, C({lb-1},2)={cap} < {m} => h >= {lb}")

        print("\n=================================================================")
        print("STEP 4: INDEPENDENT CNF SOUNDNESS + COMPLETE DRAT PROOF CHECKS")
        print("=================================================================")
        drat_checks = [
            ("Q4", 11, "certificates/cliques/Q4.clq", "certificates/drat/Q_4_k11.cnf", "certificates/drat/Q4_k11.drat"),
            ("J6_3", 18, "certificates/cliques/J6_3.clq", "certificates/drat/J_6_3__k18.cnf", "certificates/drat/J6_3_k18.drat"),
            ("dimacs:data/dimacs/mulsol.i.1.col", 136, "certificates/cliques/mulsol.i.1.clq", "certificates/drat/mulsol.i.1.col_k136.cnf", "certificates/drat/mulsol_i_1_k136.drat"),
            ("dimacs:data/dimacs/mulsol.i.2.col", 171, "certificates/cliques/mulsol.i.2.clq", "certificates/drat/mulsol.i.2.col_k171.cnf", "certificates/drat/mulsol_i_2_k171.drat"),
            ("dimacs:data/dimacs/mulsol.i.3.col", 172, "certificates/cliques/mulsol.i.3.clq", "certificates/drat/mulsol.i.3.col_k172.cnf", "certificates/drat/mulsol_i_3_k172.drat"),
            ("dimacs:data/dimacs/mulsol.i.4.col", 173, "certificates/cliques/mulsol.i.4.clq", "certificates/drat/mulsol.i.4.col_k173.cnf", "certificates/drat/mulsol_i_4_k173.drat"),
            ("dimacs:data/dimacs/mulsol.i.5.col", 174, "certificates/cliques/mulsol.i.5.clq", "certificates/drat/mulsol.i.5.col_k174.cnf", "certificates/drat/mulsol_i_5_k174.drat"),
            ("dimacs:data/dimacs/miles1500.col", 125, "certificates/cliques/miles1500.clq", "certificates/drat/miles1500.col_k125.cnf", "certificates/drat/miles1500_k125.drat"),
            ("dimacs:data/dimacs/miles1000.col", 97, "certificates/cliques/miles1000.clq", "certificates/drat/miles1000.col_k97.cnf", "certificates/drat/miles1000_k97.drat"),
            ("dimacs:data/dimacs/miles750.col", 80, "certificates/cliques/miles750.clq", "certificates/drat/miles750.col_k80.cnf", "certificates/drat/miles750_k80.drat"),
        ]
        for spec, k, rel_clq, rel_cnf, rel_drat in drat_checks:
            nvars, ncl, out = verify_cnf_soundness_and_drat(
                spec, k, REPO_ROOT / rel_clq, REPO_ROOT / rel_cnf, REPO_ROOT / rel_drat, verify_drat_bin
            )
            print(f"  [PASS] {spec:33s} k={k:3d} vars={nvars:4d} clauses={ncl:7d} | {out}")

        print("\n=================================================================")
        print("STEP 5: EXACT JOHNSON PAIR-CONFLICT MIS VERIFICATION")
        print("=================================================================")
        run_all_johnson_checks()

        run_negative_controls(verify_drat_bin, tmp_dir)

        print("\nALL 32 WITNESSES, 27 CLIQUES, ELEMENTARY LBs, 10 SAT+DRAT PROOFS, 3 JOHNSON MIS PROOFS, AND 6 NEGATIVE CONTROLS VERIFIED!")


if __name__ == "__main__":
    main()
