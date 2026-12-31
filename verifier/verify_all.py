#!/usr/bin/env python3
"""
Master standalone verification suite for harmonious chromatic number witnesses,
elementary lower bounds, G^2-clique certificates, SAT CNF soundness, DRAT UNSAT proofs,
exact Johnson pair-conflict MIS proofs, hostile negative controls, and post-semantic
release integrity verification.

All paths are resolved safely relative to the repository root; compiled binaries are
placed in a temporary directory and cleaned up automatically.
"""
import sys

sys.dont_write_bytecode = True

import gzip
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

_VERIFIER_DIR = os.path.dirname(os.path.abspath(__file__))
if _VERIFIER_DIR not in sys.path:
    sys.path.insert(0, _VERIFIER_DIR)

from release_io import (
    REPO_ROOT,
    decode_strict_utf8_lf,
    dump_strict_json,
    parse_strict_int,
    parse_strict_json,
    python_subprocess_flags,
    read_cached_repo_bytes,
    read_regular_bytes,
    require,
    require_int,
    resolve_safe_path,
    split_lf_lines,
    validate_git_directory,
    validate_orcid,
    validate_png_bytes,
    verify_release_integrity,
)
from verify_harmonious import build_named_graph, verify_coloring_dict, verify_witness
from verify_johnson_mis import run_all_johnson_checks


def compute_g2(n: int, edges: list[tuple[int, int]]) -> tuple[list[set[int]], list[set[int]]]:
    require_int(n, "n", minimum=1)
    adj: list[set[int]] = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    g2 = [set(adj[u]) for u in range(n)]
    for u in range(n):
        for v in adj[u]:
            g2[u].update(adj[v])
        g2[u].discard(u)
    return adj, g2


def _parse_clique_bytes(raw: bytes, n: int, label: str) -> list[int]:
    text = decode_strict_utf8_lf(raw, label=label, require_trailing_lf=True)
    declared_size: int | None = None
    verts: list[int] = []
    for line_no, raw_line in enumerate(split_lf_lines(text), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("size"):
            parts = line.split()
            require(len(parts) == 2 and parts[0] == "size", f"{label}:{line_no}: malformed size line")
            require(declared_size is None, f"{label}:{line_no}: duplicate size declaration")
            declared_size = parse_strict_int(parts[1], f"{label}:{line_no} size", minimum=1, maximum=n)
            continue
        verts.append(parse_strict_int(line, f"{label}:{line_no} vertex", minimum=0, maximum=n - 1))
    if declared_size is not None:
        require(
            len(verts) == declared_size,
            f"{label}: declared size {declared_size} != actual vertex count {len(verts)}",
        )
    require(len(verts) == len(set(verts)), f"Duplicate vertex in clique {label}")
    return verts


def verify_clique_file(
    spec: str,
    rel_clq: str,
    repo_root: Path,
    bytes_cache: dict[str, bytes],
) -> int:
    n, edges = build_named_graph(spec, bytes_cache=bytes_cache, repo_root=repo_root)
    _, g2 = compute_g2(n, edges)
    raw = read_cached_repo_bytes(repo_root, rel_clq, bytes_cache)
    verts = _parse_clique_bytes(raw, n, label=rel_clq)
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            u, v = verts[i], verts[j]
            require(v in g2[u], f"NOT A G^2 CLIQUE in {spec}: ({u},{v}) have dist >= 3")
    return len(verts)


def verify_regular_pigeonhole(
    spec: str,
    lb: int,
    repo_root: Path,
    bytes_cache: dict[str, bytes],
) -> tuple[int, int, int]:
    require_int(lb, "lb", minimum=2)
    n, edges = build_named_graph(spec, bytes_cache=bytes_cache, repo_root=repo_root)
    deg = [0] * n
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    r = deg[0]
    require(r >= 1 and all(d == r for d in deg), f"{spec} is not regular")
    k_test = lb - 1
    max_class = (k_test - 1) // r
    max_covered = k_test * max_class
    require(max_covered < n, f"Pigeonhole fails for {spec} at k={k_test}: {max_covered} >= {n}")
    return n, r, max_covered


def verify_edge_lb(
    spec: str,
    lb: int,
    repo_root: Path,
    bytes_cache: dict[str, bytes],
) -> tuple[int, int]:
    require_int(lb, "lb", minimum=2)
    _, edges = build_named_graph(spec, bytes_cache=bytes_cache, repo_root=repo_root)
    m = len(edges)
    k_test = lb - 1
    cap = k_test * (k_test - 1) // 2
    require(cap < m, f"Edge LB fails for {spec} at k={k_test}: C({k_test},2)={cap} >= {m}")
    return m, cap


def _load_plain_or_gz_bytes(
    repo_root: Path,
    rel_base: str,
    bytes_cache: dict[str, bytes],
) -> tuple[str, bytes]:
    plain_path = repo_root / rel_base
    if os.path.lexists(str(plain_path)):
        raw = read_cached_repo_bytes(repo_root, rel_base, bytes_cache)
        return rel_base, raw
    gz_rel = rel_base + ".gz"
    gz_raw = read_cached_repo_bytes(repo_root, gz_rel, bytes_cache)
    try:
        unpacked = gzip.decompress(gz_raw)
    except (OSError, EOFError, zlib.error) as exc:
        raise ValueError(f"{gz_rel}: gzip decompression failed: {exc}") from exc
    return gz_rel, unpacked


def _check_ascii_lf_bytes(raw: bytes, label: str) -> None:
    require(len(raw) > 0, f"{label}: empty payload")
    require(not raw.startswith(b"\xef\xbb\xbf"), f"{label}: UTF-8 BOM forbidden")
    require(b"\x00" not in raw, f"{label}: NUL byte forbidden")
    require(b"\r" not in raw, f"{label}: CR byte forbidden")
    require(raw.endswith(b"\n"), f"{label}: missing trailing LF")


def verify_cnf_soundness_and_drat(
    spec: str,
    k: int,
    rel_clq: str,
    rel_cnf: str,
    rel_drat: str,
    verify_drat_bin: str,
    tmp_dir: str,
    repo_root: Path,
    bytes_cache: dict[str, bytes],
) -> tuple[int, int, str]:
    """
    Independently reconstructs the exact sound harmonious k-coloring CNF in Python
    (from first principles, zero shared C++ code) using the verified G^2 clique and
    staircase symmetry breaking, checks exact clause-set equality against the cached
    CNF bytes, and then invokes verify_drat_bin on temp files materialized from the
    cached bytes to verify the complete DRAT UNSAT proof through the empty clause.
    """
    require_int(k, "k", minimum=1)
    n, edges = build_named_graph(spec, bytes_cache=bytes_cache, repo_root=repo_root)
    adj, g2 = compute_g2(n, edges)

    clique_raw = read_cached_repo_bytes(repo_root, rel_clq, bytes_cache)
    clique = sorted(_parse_clique_bytes(clique_raw, n, label=rel_clq))
    r = len(clique)
    for i in range(r):
        for j in range(i + 1, r):
            require(clique[j] in g2[clique[i]], f"Invalid G^2 clique for {spec}")

    fixed = {v: i for i, v in enumerate(clique)}
    deg2 = [len(g2[v]) for v in range(n)]
    free = [v for v in range(n) if v not in fixed and len(adj[v]) > 0]
    free.sort(key=lambda v: (-deg2[v], v))

    allowed: dict[int, list[int]] = {}
    xvar: dict[tuple[int, int], int] = {}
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
        require(bool(av), f"Empty allowed colors for v={v}")
        allowed[v] = av

    same_lit: dict[tuple[int, int], int] = {}
    merge_pairs: list[tuple[int, int]] = []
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
            if u in fixed:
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

    conflicts: set[tuple[tuple[int, int], tuple[int, int]]] = set()
    pair_used: set[tuple[int, int]] = set()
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

    allocated_s: list[tuple[int, int]] = []
    for p in merge_pairs:
        if same_lit[p] == -1 and p in pair_used:
            same_lit[p] = next_var
            next_var += 1
            allocated_s.append(p)

    expected: set[tuple[int, ...]] = set()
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

    cnf_label, cnf_bytes = _load_plain_or_gz_bytes(repo_root, rel_cnf, bytes_cache)
    drat_label, drat_bytes = _load_plain_or_gz_bytes(repo_root, rel_drat, bytes_cache)
    _check_ascii_lf_bytes(cnf_bytes, cnf_label)
    _check_ascii_lf_bytes(drat_bytes, drat_label)

    cnf_text = decode_strict_utf8_lf(cnf_bytes, label=cnf_label, require_trailing_lf=True)
    actual: set[tuple[int, ...]] = set()
    for line in split_lf_lines(cnf_text):
        stripped = line.strip()
        if not stripped or stripped.startswith("c") or stripped.startswith("p"):
            continue
        lits = [int(x, 10) for x in stripped.split() if x != "0"]
        actual.add(tuple(sorted(lits)))

    if actual != expected:
        diff1 = len(actual - expected)
        diff2 = len(expected - actual)
        raise ValueError(
            f"CNF MISMATCH for {spec} k={k}: extra_in_file={diff1}, missing_from_file={diff2}"
        )

    run_cnf = os.path.join(tmp_dir, "active.cnf")
    run_drat = os.path.join(tmp_dir, "active.drat")
    try:
        with open(run_cnf, "wb") as fc:
            fc.write(cnf_bytes)
        with open(run_drat, "wb") as fd:
            fd.write(drat_bytes)
        proc = subprocess.run(
            [verify_drat_bin, run_cnf, run_drat],
            capture_output=True,
            text=True,
        )
    finally:
        for p in (run_cnf, run_drat):
            if os.path.exists(p):
                os.remove(p)

    require(
        proc.returncode == 0,
        f"DRAT CHECK FAILED for {spec} k={k}: {proc.stderr} {proc.stdout}",
    )
    return next_var - 1, len(actual), proc.stdout.strip()


def run_negative_controls(
    verify_drat_bin: str,
    tmp_dir: str,
    repo_root: Path,
    bytes_cache: dict[str, bytes],
) -> None:
    print("\n=================================================================")
    print("STEP 6: HOSTILE NEGATIVE CONTROLS (MUST ALL BE REJECTED)")
    print("=================================================================")

    # Control 1: Improper edge on Q_3 (vertices 0 and 1 both colored 1)
    bad_proper = {0: 1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 0}
    ok, msg = verify_coloring_dict("Q3", bad_proper, declared_n=8, declared_k=7)
    require(not ok and "IMPROPER EDGE" in msg, f"Expected improper edge rejection, got: {ok}, {msg}")
    print(f"  [PASS] Rejected improper edge on Q_3: {msg}")

    # Control 2: Valid proper G^2-coloring of Q_3 using 6 colors (violates global edge-pair uniqueness)
    bad_harm = {0: 0, 7: 0, 1: 1, 6: 1, 2: 2, 3: 3, 4: 4, 5: 5}
    ok, msg = verify_coloring_dict("Q3", bad_harm, declared_n=8, declared_k=6)
    require(not ok and "HARMONIOUS VIOLATION" in msg, f"Expected harmonious rejection, got: {ok}, {msg}")
    print(f"  [PASS] Rejected non-harmonious proper G^2-coloring of Q_3: {msg}")

    # Control 3: Missing vertex
    bad_missing = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6}
    ok, msg = verify_coloring_dict("Q3", bad_missing, declared_n=8, declared_k=7)
    require(not ok, f"Expected incomplete coloring rejection, got: {ok}, {msg}")
    print(f"  [PASS] Rejected incomplete witness on Q_3: {msg}")

    # Control 4: Out-of-range color
    bad_range = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}
    ok, msg = verify_coloring_dict("Q3", bad_range, declared_n=8, declared_k=7)
    require(not ok, f"Expected out-of-range color rejection, got: {ok}, {msg}")
    print(f"  [PASS] Rejected out-of-range color on Q_3: {msg}")

    # Materialize cached Q_4 CNF once into tmp_dir for DRAT negative controls.
    q4_cnf_bytes = read_cached_repo_bytes(repo_root, "certificates/drat/Q_4_k11.cnf", bytes_cache)
    q4_cnf_tmp = os.path.join(tmp_dir, "neg_q4.cnf")
    with open(q4_cnf_tmp, "wb") as f:
        f.write(q4_cnf_bytes)

    # Control 5: Forged immediate empty-clause DRAT proof on Q_4 (k=11)
    forged_drat = os.path.join(tmp_dir, "forged_empty.drat")
    with open(forged_drat, "wb") as f:
        f.write(b"0\n")
    proc = subprocess.run([verify_drat_bin, q4_cnf_tmp, forged_drat], capture_output=True, text=True)
    require(
        proc.returncode != 0 and "DRAT FAILURE" in proc.stderr,
        f"Expected forged empty-clause rejection, got rc={proc.returncode}, stderr={proc.stderr}",
    )
    print(f"  [PASS] Rejected forged empty-clause DRAT proof on Q_4: {proc.stderr.strip()}")

    # Control 6: Forged non-RUP unit clause on Q_4 (k=11)
    forged_unit = os.path.join(tmp_dir, "forged_unit.drat")
    with open(forged_unit, "wb") as f:
        f.write(b"91 0\n0\n")
    proc = subprocess.run([verify_drat_bin, q4_cnf_tmp, forged_unit], capture_output=True, text=True)
    require(
        proc.returncode != 0 and "DRAT FAILURE" in proc.stderr,
        f"Expected forged unit-clause rejection, got rc={proc.returncode}, stderr={proc.stderr}",
    )
    print(f"  [PASS] Rejected forged unit-clause DRAT proof on Q_4: {proc.stderr.strip()}")


def build_verify_drat(tmp_dir: str, repo_root: Path, bytes_cache: dict[str, bytes]) -> str:
    cxx = shutil.which("clang++") or shutil.which("g++")
    require(bool(cxx), "C++20 compiler (clang++ or g++) is required to build verify_drat")
    src_bytes = read_cached_repo_bytes(repo_root, "verifier/verify_drat.cpp", bytes_cache)
    decode_strict_utf8_lf(src_bytes, label="verifier/verify_drat.cpp", require_trailing_lf=True)
    src_tmp = os.path.join(tmp_dir, "verify_drat.cpp")
    with open(src_tmp, "wb") as f:
        f.write(src_bytes)
    out_bin = os.path.join(tmp_dir, "verify_drat")
    subprocess.run([str(cxx), "-O3", "-std=c++20", src_tmp, "-o", out_bin], check=True)
    return out_bin


def _make_png_chunk(ctype: bytes, data: bytes) -> bytes:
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
    # 1. Strict JSON parser negative checks
    _expect_raises(lambda: parse_strict_json('{"a": 1, "a": 2}'), "duplicate JSON key")
    _expect_raises(lambda: parse_strict_json('{"x": -0}'), "JSON -0 int")
    _expect_raises(lambda: parse_strict_json('{"x": -0.0}'), "JSON -0.0 float")
    _expect_raises(lambda: parse_strict_json('{"x": NaN}'), "JSON NaN")
    _expect_raises(lambda: parse_strict_json('{"x": Infinity}'), "JSON Infinity")
    _expect_raises(lambda: parse_strict_json('{"x": 1e400}'), "JSON float overflow")
    _expect_raises(lambda: parse_strict_json('{"x": 1e-400}'), "JSON float underflow")
    require(dump_strict_json({"ok": True}).endswith("\n"), "dump_strict_json trailing LF")

    # 2. ORCID ISO 7064 MOD 11-2 checks
    validate_orcid("0009-0002-3379-4540")
    _expect_raises(lambda: validate_orcid("0009-0002-3379-4541"), "bad ORCID check digit")
    _expect_raises(lambda: validate_orcid("\u0660009-0002-3379-4540"), "non-ASCII ORCID")

    # 3. Raw path traversal, FIFO, and .git checks in isolated temp dir
    with tempfile.TemporaryDirectory(prefix="harm_all_selftest_") as td:
        reg_file = os.path.join(td, "plain.txt")
        with open(reg_file, "wb") as f:
            f.write(b"ok\n")
        sym_dir = os.path.join(td, "sym_dir")
        os.symlink(td, sym_dir)
        fifo_path = os.path.join(td, "pipe.fifo")
        os.mkfifo(fifo_path)

        _expect_raises(lambda: resolve_safe_path(reg_file + "/", expect="any"), "file/ trailing slash")
        _expect_raises(lambda: resolve_safe_path(reg_file + "/.", expect="any"), "file/. component")
        _expect_raises(lambda: resolve_safe_path(reg_file + "/../plain.txt", expect="any"), "file/../ traversal")
        _expect_raises(lambda: resolve_safe_path(sym_dir + "/../plain.txt", expect="any"), "sym/../ traversal")
        _expect_raises(lambda: read_regular_bytes(fifo_path), "FIFO non-blocking rejection")

        # Minimal valid .git then inject hostile entries
        git_dir = Path(td) / ".git"
        (git_dir / "objects" / "info").mkdir(parents=True)
        (git_dir / "objects" / "pack").mkdir(parents=True)
        (git_dir / "refs" / "heads").mkdir(parents=True)
        (git_dir / "HEAD").write_bytes(b"ref: refs/heads/main\n")
        (git_dir / "config").write_bytes(b"[core]\n\tbare = false\n")
        (git_dir / "refs" / "heads" / "main").write_bytes(b"0" * 40 + b"\n")
        validate_git_directory(git_dir)

        bad_ref = git_dir / "refs" / "heads" / "invalid."
        bad_ref.write_bytes(b"0" * 40 + b"\n")
        _expect_raises(lambda: validate_git_directory(git_dir), ".git/refs/heads/invalid.")
        bad_ref.unlink()

        bad_pack = git_dir / "objects" / "pack" / "unrelated.txt"
        bad_pack.write_bytes(b"x\n")
        _expect_raises(lambda: validate_git_directory(git_dir), ".git/objects/pack/unrelated.txt")
        bad_pack.unlink()

        bad_info = git_dir / "objects" / "info" / "unrelated.txt"
        bad_info.write_bytes(b"x\n")
        _expect_raises(lambda: validate_git_directory(git_dir), ".git/objects/info/unrelated.txt")
        bad_info.unlink()

        # PNG validator positive & negative checks
        sig = b"\x89PNG\r\n\x1a\n"
        ihdr = _make_png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        idat = _make_png_chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
        iend = _make_png_chunk(b"IEND", b"")
        valid_png = sig + ihdr + idat + iend
        validate_png_bytes(valid_png, label="selftest valid PNG")

        _expect_raises(
            lambda: validate_png_bytes(valid_png + b"\x00", label="trailing bytes"),
            "PNG trailing bytes after IEND",
        )
        unk_crit = _make_png_chunk(b"AbCd", b"")
        _expect_raises(
            lambda: validate_png_bytes(sig + ihdr + unk_crit + idat + iend, label="unknown critical"),
            "PNG unknown critical chunk",
        )

    # 4. Run child verifier selftests propagating -B and -O/-OO flags
    for child in ("verify_harmonious.py", "verify_johnson_mis.py"):
        child_path = os.path.join(_VERIFIER_DIR, child)
        proc = subprocess.run(
            [sys.executable] + python_subprocess_flags() + [child_path, "--selftest"],
            capture_output=True,
            text=True,
        )
        require(proc.returncode == 0, f"{child} --selftest failed: {proc.stderr} {proc.stdout}")

    print("[PASS] verify_all.py selftest passed.")


def run_full_verification(repo_root: Path, *, integrity_only: bool = False) -> None:
    bytes_cache: dict[str, bytes] = {}

    if not integrity_only:
        with tempfile.TemporaryDirectory(prefix="harm_verify_") as tmp_dir:
            verify_drat_bin = build_verify_drat(tmp_dir, repo_root, bytes_cache)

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
                ok, msg = verify_witness(spec, rel_path, bytes_cache=bytes_cache, repo_root=repo_root)
                require(ok, f"WITNESS FAILED: {spec} -> {msg}")
                require(f"declared k={expected_k}" in msg, f"k mismatch on {spec}: {msg}")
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
                sz = verify_clique_file(spec, rel_clq, repo_root, bytes_cache)
                print(f"  [PASS] {spec:35s} G^2 clique size = {sz}")

            print("\n=================================================================")
            print("STEP 3: ELEMENTARY LOWER-BOUND CERTIFICATES (DEGREE & EDGE)")
            print("=================================================================")
            for spec, lb in [
                ("Q3", 7), ("Q5", 16), ("Q6", 22), ("Q7", 32),
                ("mcgee", 10), ("gq3_3", 20), ("balaban10", 16),
                ("C5x5", 13), ("C7x7", 17), ("C8x8", 17),
            ]:
                n, r, max_cov = verify_regular_pigeonhole(spec, lb, repo_root, bytes_cache)
                print(
                    f"  [PASS] {spec:10s}: {r}-regular on {n}v; at k={lb-1}, "
                    f"max covered={max_cov} < {n} => h >= {lb}"
                )

            for spec, lb in [
                ("P4x4", 8), ("P5x5", 10), ("P6x6", 12), ("P7x7", 14), ("P8x8", 16),
                ("K7_3", 13), ("C6x6", 13),
                ("dimacs:data/dimacs/miles250.col", 29),
                ("dimacs:data/dimacs/miles500.col", 49),
                ("dimacs:data/dimacs/games120.col", 37),
            ]:
                m, cap = verify_edge_lb(spec, lb, repo_root, bytes_cache)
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
                    spec, k, rel_clq, rel_cnf, rel_drat, verify_drat_bin, tmp_dir, repo_root, bytes_cache
                )
                print(f"  [PASS] {spec:33s} k={k:3d} vars={nvars:4d} clauses={ncl:7d} | {out}")

            print("\n=================================================================")
            print("STEP 5: EXACT JOHNSON PAIR-CONFLICT MIS VERIFICATION")
            print("=================================================================")
            run_all_johnson_checks(repo_root=repo_root, bytes_cache=bytes_cache)

            run_negative_controls(verify_drat_bin, tmp_dir, repo_root, bytes_cache)

    print("\n=================================================================")
    print("STEP 7: POST-SEMANTIC RELEASE INTEGRITY & METADATA VERIFICATION")
    print("=================================================================")
    summary = verify_release_integrity(repo_root, bytes_cache)
    print(
        f"  [PASS] Inventory, .zenodo.json (ORCID ISO 7064 MOD 11-2), PNGs, "
        f"SHA256SUMS.txt ({summary['verified_files']} files), and "
        f"pinned immutable digests ({summary['immutable_pinned']} files) verified "
        f"(git_checked={summary['has_git']})."
    )
    if not integrity_only:
        print(
            "\nALL 32 WITNESSES, 27 CLIQUES, ELEMENTARY LBs, 10 SAT+DRAT PROOFS, "
            "3 JOHNSON MIS PROOFS, 6 NEGATIVE CONTROLS, AND RELEASE INTEGRITY VERIFIED!"
        )


def main(argv: list[str]) -> int:
    repo_root = REPO_ROOT
    integrity_only = False
    selftest = False

    idx = 1
    while idx < len(argv):
        arg = argv[idx]
        if arg == "--selftest":
            selftest = True
            idx += 1
        elif arg == "--integrity-only":
            integrity_only = True
            idx += 1
        elif arg == "--repo-root":
            require(idx + 1 < len(argv), "--repo-root requires a path argument")
            repo_root = resolve_safe_path(argv[idx + 1], expect="dir", label="--repo-root")
            idx += 2
        elif arg.startswith("--repo-root="):
            repo_root = resolve_safe_path(arg.split("=", 1)[1], expect="dir", label="--repo-root")
            idx += 1
        else:
            print(f"Unknown argument: {arg}")
            print("Usage: verify_all.py [--repo-root <path>] [--integrity-only] [--selftest]")
            return 2

    if selftest:
        run_selftest()
        return 0
    run_full_verification(repo_root, integrity_only=integrity_only)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
