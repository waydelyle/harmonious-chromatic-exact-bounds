#!/usr/bin/env python3
"""
Independent zero-shared-code verifier for harmonious colorings.
Loads either a DIMACS .col graph or constructs standard benchmark graphs from
first principles, reads a serialized witness coloring file, and strictly audits:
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

sys.dont_write_bytecode = True

import os
import tempfile
from pathlib import Path

_VERIFIER_DIR = os.path.dirname(os.path.abspath(__file__))
if _VERIFIER_DIR not in sys.path:
    sys.path.insert(0, _VERIFIER_DIR)

from release_io import (
    MAX_TEXT_FILE_BYTES,
    decode_strict_utf8_lf,
    parse_strict_int,
    read_cached_repo_bytes,
    read_regular_bytes,
    require,
    require_clean_str,
    require_int,
    resolve_safe_path,
    split_lf_lines,
)


def _read_text_input(
    raw_path: str,
    *,
    bytes_cache: dict[str, bytes] | None = None,
    repo_root: Path | None = None,
    label: str = "input",
) -> str:
    require_clean_str(raw_path, label)
    if bytes_cache is not None and repo_root is not None and not raw_path.startswith("/"):
        raw = read_cached_repo_bytes(repo_root, raw_path, bytes_cache, max_bytes=MAX_TEXT_FILE_BYTES)
    else:
        raw = read_regular_bytes(raw_path, max_bytes=MAX_TEXT_FILE_BYTES, base_dir=repo_root, label=label)
    return decode_strict_utf8_lf(raw, label=label, require_trailing_lf=True)


def load_dimacs_col(
    path: str,
    *,
    bytes_cache: dict[str, bytes] | None = None,
    repo_root: Path | None = None,
) -> tuple[int, list[tuple[int, int]]]:
    text = _read_text_input(path, bytes_cache=bytes_cache, repo_root=repo_root, label=f"DIMACS {path}")
    n = 0
    edges: set[tuple[int, int]] = set()
    for line_no, raw_line in enumerate(split_lf_lines(text), start=1):
        line = raw_line.strip()
        if not line or line.startswith("c"):
            continue
        parts = line.split()
        if parts[0] == "p":
            require(len(parts) == 4, f"DIMACS {path}:{line_no}: malformed header line")
            require(parts[1] in ("edge", "col"), f"DIMACS {path}:{line_no}: unexpected format {parts[1]!r}")
            n = parse_strict_int(parts[2], f"DIMACS {path}:{line_no} n", minimum=1)
            parse_strict_int(parts[3], f"DIMACS {path}:{line_no} m", minimum=0)
        elif parts[0] == "e":
            require(len(parts) == 3, f"DIMACS {path}:{line_no}: malformed edge line")
            u = parse_strict_int(parts[1], f"DIMACS {path}:{line_no} u", minimum=1) - 1
            v = parse_strict_int(parts[2], f"DIMACS {path}:{line_no} v", minimum=1) - 1
            if u != v:
                edges.add((min(u, v), max(u, v)))
            n = max(n, u + 1, v + 1)
        else:
            raise ValueError(f"DIMACS {path}:{line_no}: unexpected record type {parts[0]!r}")
    require(n >= 1, f"DIMACS {path}: empty graph")
    return n, sorted(edges)


def build_named_graph(
    spec: str,
    *,
    bytes_cache: dict[str, bytes] | None = None,
    repo_root: Path | None = None,
) -> tuple[int, list[tuple[int, int]]]:
    require_clean_str(spec, "graph spec")
    if spec.startswith("dimacs:"):
        return load_dimacs_col(spec[7:], bytes_cache=bytes_cache, repo_root=repo_root)
    if spec.startswith("Q") and spec[1:].isascii() and spec[1:].isdigit():
        d = parse_strict_int(spec[1:], "hypercube dimension", minimum=1, maximum=16)
        n = 1 << d
        edges = []
        for u in range(n):
            for b in range(d):
                v = u ^ (1 << b)
                if u < v:
                    edges.append((u, v))
        return n, edges
    if spec.startswith("P") and "x" in spec:
        parts = spec[1:].split("x")
        require(len(parts) == 2, f"Invalid grid spec: {spec!r}")
        m = parse_strict_int(parts[0], "grid rows", minimum=1, maximum=1000)
        n_cols = parse_strict_int(parts[1], "grid cols", minimum=1, maximum=1000)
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
        parts = spec[1:].split("x")
        require(len(parts) == 2, f"Invalid torus spec: {spec!r}")
        m = parse_strict_int(parts[0], "torus rows", minimum=3, maximum=1000)
        n_cols = parse_strict_int(parts[1], "torus cols", minimum=3, maximum=1000)
        edges_set: set[tuple[int, int]] = set()
        for i in range(m):
            for j in range(n_cols):
                u = i * n_cols + j
                v1 = ((i + 1) % m) * n_cols + j
                v2 = i * n_cols + ((j + 1) % n_cols)
                if u != v1:
                    edges_set.add((min(u, v1), max(u, v1)))
                if u != v2:
                    edges_set.add((min(u, v2), max(u, v2)))
        return m * n_cols, sorted(edges_set)
    if spec.startswith("K") and "_" in spec:
        parts = spec[1:].split("_")
        require(len(parts) == 2, f"Invalid Kneser spec: {spec!r}")
        nn = parse_strict_int(parts[0], "Kneser n", minimum=1, maximum=20)
        kk = parse_strict_int(parts[1], "Kneser k", minimum=1, maximum=nn)
        # Colexicographic order: ascending integer bitmask of k-subsets
        subs_mask = [m for m in range(1 << nn) if bin(m).count("1") == kk]
        edges = []
        for i in range(len(subs_mask)):
            for j in range(i + 1, len(subs_mask)):
                if (subs_mask[i] & subs_mask[j]) == 0:
                    edges.append((i, j))
        return len(subs_mask), edges
    if spec.startswith("J") and "_" in spec:
        parts = spec[1:].split("_")
        require(len(parts) == 2, f"Invalid Johnson spec: {spec!r}")
        nn = parse_strict_int(parts[0], "Johnson n", minimum=1, maximum=20)
        kk = parse_strict_int(parts[1], "Johnson k", minimum=1, maximum=nn)
        # Colexicographic order: ascending integer bitmask of k-subsets
        subs_mask = [m for m in range(1 << nn) if bin(m).count("1") == kk]
        edges = []
        for i in range(len(subs_mask)):
            for j in range(i + 1, len(subs_mask)):
                if bin(subs_mask[i] & subs_mask[j]).count("1") == kk - 1:
                    edges.append((i, j))
        return len(subs_mask), edges
    if spec == "heawood":
        edges_set = set()
        for i in range(14):
            for v in ((i + 1) % 14, (i + (5 if i % 2 == 0 else 9)) % 14):
                edges_set.add((min(i, v), max(i, v)))
        return 14, sorted(edges_set)
    if spec == "mcgee":
        lcf = [12, 7, -7]
        edges_set = set()
        for i in range(24):
            for v in ((i + 1) % 24, (i + lcf[i % 3]) % 24):
                edges_set.add((min(i, v), max(i, v)))
        return 24, sorted(edges_set)
    if spec == "tutte_coxeter":
        lcf = [-13, -9, 7, -7, 9, 13]
        edges_set = set()
        for i in range(30):
            for v in ((i + 1) % 30, (i + lcf[i % 6]) % 30):
                edges_set.add((min(i, v), max(i, v)))
        return 30, sorted(edges_set)
    if spec == "pg2_3":
        diff_set = [0, 1, 3, 9]
        edges_set = set()
        for y in range(13):
            for d in diff_set:
                x = (y + d) % 13
                edges_set.add((x, 13 + y))
        return 26, sorted(edges_set)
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
        require(len(pts) == 40, f"GQ(3,3) expected 40 points, got {len(pts)}")

        def symp(x: tuple[int, int, int, int], y: tuple[int, int, int, int]) -> int:
            return (x[0] * y[1] - x[1] * y[0] + x[2] * y[3] - x[3] * y[2]) % 3

        lines_set: set[tuple[int, ...]] = set()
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
                require(len(span_pts) == 4, f"GQ(3,3) line size mismatch: {len(span_pts)}")
                lines_set.add(tuple(sorted(span_pts)))
        lines = sorted(lines_set)
        require(len(lines) == 40, f"GQ(3,3) expected 40 lines, got {len(lines)}")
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
        edges_set = set()
        for i in range(70):
            for v in ((i + 1) % 70, (i + lcf[i]) % 70):
                edges_set.add((min(i, v), max(i, v)))
        return 70, sorted(edges_set)
    raise ValueError(f"Unknown graph spec: {spec}")


def verify_coloring_dict(
    spec: str,
    coloring: dict[int, int],
    declared_n: int | None = None,
    declared_k: int | None = None,
    *,
    bytes_cache: dict[str, bytes] | None = None,
    repo_root: Path | None = None,
) -> tuple[bool, str]:
    require(type(coloring) is dict, f"coloring must be dict, got {type(coloring).__name__}")
    if declared_n is not None:
        require_int(declared_n, "declared_n", minimum=1)
    if declared_k is not None:
        require_int(declared_k, "declared_k", minimum=1)

    n, edges = build_named_graph(spec, bytes_cache=bytes_cache, repo_root=repo_root)
    if declared_n is not None and declared_n != n:
        return False, f"Vertex count mismatch: graph has {n}, witness declares {declared_n}"
    if len(coloring) != n:
        return False, f"Incomplete coloring: got {len(coloring)} vertices, expected {n}"
    for key, val in coloring.items():
        if type(key) is not int:
            return False, f"Non-integer vertex key: {type(key).__name__}"
        if type(val) is not int:
            return False, f"Non-integer color value at vertex {key}: {type(val).__name__}"
    for v in range(n):
        if v not in coloring:
            return False, f"Missing vertex {v}"
        if coloring[v] < 0 or (declared_k is not None and coloring[v] >= declared_k):
            return False, f"Color out of range at vertex {v}: {coloring[v]}"

    used_colors = sorted(set(coloring.values()))
    pair_owner: dict[tuple[int, int], tuple[int, int]] = {}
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


def verify_witness(
    spec: str,
    witness_path: str,
    *,
    bytes_cache: dict[str, bytes] | None = None,
    repo_root: Path | None = None,
) -> tuple[bool, str]:
    text = _read_text_input(
        witness_path, bytes_cache=bytes_cache, repo_root=repo_root, label=f"witness {witness_path}"
    )
    declared_n: int | None = None
    declared_k: int | None = None
    coloring: dict[int, int] = {}
    for line_no, raw_line in enumerate(split_lf_lines(text), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        require(len(parts) == 2, f"witness {witness_path}:{line_no}: expected 2 tokens, got {len(parts)}")
        if parts[0] == "n":
            require(declared_n is None, f"witness {witness_path}:{line_no}: duplicate n declaration")
            declared_n = parse_strict_int(parts[1], f"witness {witness_path}:{line_no} n", minimum=1)
        elif parts[0] == "k":
            require(declared_k is None, f"witness {witness_path}:{line_no}: duplicate k declaration")
            declared_k = parse_strict_int(parts[1], f"witness {witness_path}:{line_no} k", minimum=1)
        else:
            v = parse_strict_int(parts[0], f"witness {witness_path}:{line_no} vertex", minimum=0)
            c = parse_strict_int(parts[1], f"witness {witness_path}:{line_no} color", minimum=0)
            if v in coloring:
                return False, f"Duplicate vertex {v} in witness"
            coloring[v] = c
    return verify_coloring_dict(
        spec,
        coloring,
        declared_n=declared_n,
        declared_k=declared_k,
        bytes_cache=bytes_cache,
        repo_root=repo_root,
    )


def run_selftest() -> None:
    # Valid 7-coloring of Q_3 (merging antipodal vertices 0 and 7).
    valid_q3 = {0: 0, 7: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}
    ok, msg = verify_coloring_dict("Q3", valid_q3, declared_n=8, declared_k=7)
    require(ok, f"Expected valid Q3 coloring, got: {msg}")

    # Reject bool in coloring value or declared_k.
    bad_bool = dict(valid_q3)
    bad_bool[1] = True  # type: ignore[assignment]
    ok_b, _ = verify_coloring_dict("Q3", bad_bool, declared_n=8, declared_k=7)
    require(not ok_b, "Expected bool color value to be rejected")

    bool_rejected = False
    try:
        verify_coloring_dict("Q3", valid_q3, declared_n=8, declared_k=True)  # type: ignore[arg-type]
    except ValueError:
        bool_rejected = True
    require(bool_rejected, "Expected bool declared_k to raise ValueError")

    # Reject CRLF witness and trailing-slash file path.
    with tempfile.TemporaryDirectory(prefix="harm_selftest_") as td:
        wit_path = os.path.join(td, "q3.wit")
        with open(wit_path, "wb") as f:
            f.write(b"n 8\r\nk 7\r\n0 0\r\n")
        crlf_rejected = False
        try:
            verify_witness("Q3", wit_path)
        except ValueError:
            crlf_rejected = True
        require(crlf_rejected, "Expected CRLF witness to be rejected")

        slash_rejected = False
        try:
            resolve_safe_path(wit_path + "/", expect="file")
        except ValueError:
            slash_rejected = True
        require(slash_rejected, "Expected trailing slash on file to be rejected")

    print("[PASS] verify_harmonious.py selftest passed.")


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--selftest":
        run_selftest()
        return 0
    if len(argv) != 3:
        print("Usage: verify_harmonious.py <graph_spec> <witness_path> | --selftest")
        return 2
    spec_raw = argv[1]
    wit_raw = argv[2]
    if spec_raw.startswith("dimacs:"):
        col_safe = resolve_safe_path(spec_raw[7:], expect="file", label="dimacs path")
        spec_clean = f"dimacs:{col_safe}"
    else:
        spec_clean = spec_raw
    wit_safe = resolve_safe_path(wit_raw, expect="file", label="witness path")
    ok, msg = verify_witness(spec_clean, str(wit_safe))
    print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
