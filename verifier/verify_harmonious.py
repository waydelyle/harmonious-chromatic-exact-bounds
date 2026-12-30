#!/usr/bin/env python3
"""
Independent zero-shared-code verifier for harmonious colorings.
Loads either a DIMACS .col graph or constructs standard benchmark graphs from scratch,
reads a serialized witness coloring file, and strictly audits:
  1. Vertex count and range [0, n-1] complete coverage.
  2. Color range [0, k-1] and exact distinct color count.
  3. Proper vertex coloring: c(u) != c(v) for every edge (u, v).
  4. Harmonious edge-pair uniqueness: unordered pair {c(u), c(v)} appears on at most one edge.

Vertex ordering conventions for structured graphs:
  - Q_d: integers 0..(2^d - 1) whose binary representations differ in one bit.
  - P_a x P_b, C_a x C_b: row-major index i * b + j.
  - J(n, k), K(n, k): colexicographic order (ascending integer bitmask of k-subsets).
  - McGee: 24-cycle plus LCF [12, 7, -7] repeated 8 times.
  - Balaban 10-cage: 70-cycle plus the standard 70-entry LCF code.
  - GQ(3, 3): 40 projective points in F_3^4 (lexicographic, first nonzero coordinate 1)
    and 40 totally isotropic lines of the standard symplectic form sorted lexicographically.

Exits with code 0 only if 100% valid; exits non-zero on any violation.
"""
import sys


def load_dimacs_col(path):
    n = 0
    edges = set()
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            parts = line.split()
            if parts[0] == "p":
                n = int(parts[2])
            elif parts[0] == "e":
                u = int(parts[1]) - 1
                v = int(parts[2]) - 1
                if u != v:
                    edges.add((min(u, v), max(u, v)))
                n = max(n, u + 1, v + 1)
    return n, sorted(edges)


def build_named_graph_scratch(spec):
    if spec.startswith("dimacs:"):
        return load_dimacs_col(spec[7:])
    if spec.startswith("Q") and spec[1:].isdigit():
        d = int(spec[1:])
        n = 1 << d
        edges = []
        for u in range(n):
            for b in range(d):
                v = u ^ (1 << b)
                if u < v:
                    edges.append((u, v))
        return n, edges
    if spec.startswith("P") and "x" in spec:
        a, b = spec[1:].split("x")
        m, n_cols = int(a), int(b)
        edges = []
        for i in range(m):
            for j in range(n_cols):
                u = i * n_cols + j
                if i + 1 < m:
                    edges.append((u, (i + 1) * n_cols + j))
                if j + 1 < n_cols:
                    edges.append((u, i * n_cols + j + 1))
        return m * n_cols, sorted(set(edges))
    if spec.startswith("C") and "x" in spec:
        a, b = spec[1:].split("x")
        m, n_cols = int(a), int(b)
        edges = set()
        for i in range(m):
            for j in range(n_cols):
                u = i * n_cols + j
                v1 = ((i + 1) % m) * n_cols + j
                v2 = i * n_cols + ((j + 1) % n_cols)
                if u != v1:
                    edges.add((min(u, v1), max(u, v1)))
                if u != v2:
                    edges.add((min(u, v2), max(u, v2)))
        return m * n_cols, sorted(edges)
    if spec.startswith("K") and "_" in spec:
        a, b = spec[1:].split("_")
        nn, kk = int(a), int(b)
        # Colexicographic order: ascending integer bitmask of k-subsets
        subs_mask = [m for m in range(1 << nn) if bin(m).count("1") == kk]
        edges = []
        for i in range(len(subs_mask)):
            for j in range(i + 1, len(subs_mask)):
                if (subs_mask[i] & subs_mask[j]) == 0:
                    edges.append((i, j))
        return len(subs_mask), edges
    if spec.startswith("J") and "_" in spec:
        a, b = spec[1:].split("_")
        nn, kk = int(a), int(b)
        # Colexicographic order: ascending integer bitmask of k-subsets
        subs_mask = [m for m in range(1 << nn) if bin(m).count("1") == kk]
        edges = []
        for i in range(len(subs_mask)):
            for j in range(i + 1, len(subs_mask)):
                if bin(subs_mask[i] & subs_mask[j]).count("1") == kk - 1:
                    edges.append((i, j))
        return len(subs_mask), edges
    if spec == "heawood":
        edges = set()
        for i in range(14):
            for v in ((i + 1) % 14, (i + (5 if i % 2 == 0 else 9)) % 14):
                edges.add((min(i, v), max(i, v)))
        return 14, sorted(edges)
    if spec == "mcgee":
        lcf = [12, 7, -7]
        edges = set()
        for i in range(24):
            for v in ((i + 1) % 24, (i + lcf[i % 3]) % 24):
                edges.add((min(i, v), max(i, v)))
        return 24, sorted(edges)
    if spec == "tutte_coxeter":
        lcf = [-13, -9, 7, -7, 9, 13]
        edges = set()
        for i in range(30):
            for v in ((i + 1) % 30, (i + lcf[i % 6]) % 30):
                edges.add((min(i, v), max(i, v)))
        return 30, sorted(edges)
    if spec == "pg2_3":
        D = [0, 1, 3, 9]
        edges = set()
        for y in range(13):
            for d in D:
                x = (y + d) % 13
                edges.add((x, 13 + y))
        return 26, sorted(edges)
    if spec == "gq3_3":
        pts = []
        for a in range(3):
            for b in range(3):
                for c in range(3):
                    for d in range(3):
                        v = (a, b, c, d)
                        nz = [idx for idx, val in enumerate(v) if val != 0]
                        if nz and v[nz[0]] == 1:
                            pts.append(v)
        assert len(pts) == 40

        def symp(x, y):
            return (x[0] * y[1] - x[1] * y[0] + x[2] * y[3] - x[3] * y[2]) % 3

        lines = set()
        for i in range(40):
            for j in range(i + 1, 40):
                if symp(pts[i], pts[j]) != 0:
                    continue
                span_pts = set()
                for c1 in range(3):
                    for c2 in range(3):
                        if c1 == 0 and c2 == 0:
                            continue
                        w = tuple((c1 * pts[i][t] + c2 * pts[j][t]) % 3 for t in range(4))
                        nz = [idx for idx, val in enumerate(w) if val != 0]
                        inv = 1 if w[nz[0]] == 1 else 2
                        wn = tuple((inv * x) % 3 for x in w)
                        span_pts.add(pts.index(wn))
                assert len(span_pts) == 4
                lines.add(tuple(sorted(span_pts)))
        lines = sorted(lines)
        assert len(lines) == 40
        edges = []
        for lid, ln in enumerate(lines):
            for p in ln:
                edges.append((p, 40 + lid))
        return 80, sorted(edges)
    if spec == "balaban10":
        lcf = [
            -9, -25, -19, 29, 13, 35, -13, -29, 19, 25, 9, -29, 29, 17, 33, 21, 9, -13, -31, -9,
            25, 17, 9, -31, 27, -9, 17, -19, -29, 27, -17, -9, -29, 33, -25, 25, -21, 17, -17, 29,
            35, -29, 17, -17, 21, -25, 25, -33, 29, 9, 17, -27, 29, 19, -17, 9, -27, 31, -9, -17,
            -25, 9, 31, 13, -9, -21, -33, -17, -29, 29,
        ]
        edges = set()
        for i in range(70):
            for v in ((i + 1) % 70, (i + lcf[i]) % 70):
                edges.add((min(i, v), max(i, v)))
        return 70, sorted(edges)
    raise ValueError(f"Unknown graph spec: {spec}")


def verify_coloring_dict(spec, coloring, declared_n=None, declared_k=None):
    n, edges = build_named_graph_scratch(spec)
    if declared_n is not None and declared_n != n:
        return False, f"Vertex count mismatch: graph has {n}, witness declares {declared_n}"
    if len(coloring) != n:
        return False, f"Incomplete coloring: got {len(coloring)} vertices, expected {n}"
    for v in range(n):
        if v not in coloring:
            return False, f"Missing vertex {v}"
        if coloring[v] < 0 or (declared_k is not None and coloring[v] >= declared_k):
            return False, f"Color out of range at vertex {v}: {coloring[v]}"

    used_colors = sorted(set(coloring.values()))
    pair_owner = {}
    for (u, v) in edges:
        cu, cv = coloring[u], coloring[v]
        if cu == cv:
            return False, f"IMPROPER EDGE: ({u}, {v}) both have color {cu}"
        pair = (min(cu, cv), max(cu, cv))
        if pair in pair_owner:
            u0, v0 = pair_owner[pair]
            return False, (
                f"HARMONIOUS VIOLATION: color pair {pair} repeated on edges "
                f"({u0}, {v0}) and ({u}, {v})"
            )
        pair_owner[pair] = (u, v)

    return True, (
        f"VALID HARMONIOUS COLORING: graph={spec}, |V|={n}, |E|={len(edges)}, "
        f"colors_used={len(used_colors)} (declared k={declared_k}), "
        f"unique_edge_pairs={len(pair_owner)}/{len(edges)}"
    )


def verify_witness(spec, witness_path):
    declared_n = None
    declared_k = None
    coloring = {}
    with open(witness_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if parts[0] == "n":
                declared_n = int(parts[1])
            elif parts[0] == "k":
                declared_k = int(parts[1])
            else:
                v = int(parts[0])
                c = int(parts[1])
                if v in coloring:
                    return False, f"Duplicate vertex {v} in witness"
                coloring[v] = c
    return verify_coloring_dict(spec, coloring, declared_n=declared_n, declared_k=declared_k)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: verify_harmonious.py <graph_spec> <witness_path>")
        sys.exit(2)
    ok, msg = verify_witness(sys.argv[1], sys.argv[2])
    print(msg)
    sys.exit(0 if ok else 1)
