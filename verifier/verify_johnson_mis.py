#!/usr/bin/env python3
"""
Independent exact verifier for Johnson graphs J(6,3), J(7,3), and J(8,3).
Proves from first principles that:
  1. For n in {6, 7, 8}, two vertices of J(n,3) have dist >= 3 iff they are disjoint 3-subsets.
  2. Since 3 + 3 + 3 = 9 > n, no 3 vertices are pairwise at dist >= 3, so alpha(J(n,3)^2) = 2.
  3. Therefore every color class in any harmonious coloring has size 1 or 2, and
     h(J(n,3)) = C(n,3) - alpha(H_n), where H_n is the pair-conflict graph on disjoint 3-subset pairs.
  4. Computes exact alpha(H_n) using Tomita MCS branch-and-bound (using S_n transitivity on
     unordered disjoint pairs, explicitly verified by regularity check) and cross-checks
     against the serialized witness coloring in witnesses/.
"""
import sys

sys.dont_write_bytecode = True

import os
import time
from pathlib import Path

_VERIFIER_DIR = os.path.dirname(os.path.abspath(__file__))
if _VERIFIER_DIR not in sys.path:
    sys.path.insert(0, _VERIFIER_DIR)

from release_io import REPO_ROOT, require, require_int, resolve_safe_path
from verify_harmonious import verify_witness


def verify_johnson_exact(
    n: int,
    expected_h: int,
    witness_path: str,
    *,
    repo_root: Path | None = None,
    bytes_cache: dict[str, bytes] | None = None,
) -> tuple[int, int, int]:
    require_int(n, "n", minimum=6, maximum=8)
    require_int(expected_h, "expected_h", minimum=1)

    t0 = time.time()
    # Colexicographic order: ascending integer bitmask of 3-subsets
    subs = [m for m in range(1 << n) if bin(m).count("1") == 3]
    num_vertices = len(subs)
    adj: list[set[int]] = [set() for _ in range(num_vertices)]
    for i in range(num_vertices):
        for j in range(i + 1, num_vertices):
            if bin(subs[i] & subs[j]).count("1") == 2:
                adj[i].add(j)
                adj[j].add(i)

    # Verify dist >= 3 <=> disjoint
    g2 = [set(adj[i]) for i in range(num_vertices)]
    for i in range(num_vertices):
        for u in adj[i]:
            g2[i].update(adj[u])
        g2[i].discard(i)

    pairs: list[tuple[int, int]] = []
    for i in range(num_vertices):
        for j in range(i + 1, num_vertices):
            disjoint = (subs[i] & subs[j]) == 0
            dist_ge3 = j not in g2[i]
            require(disjoint == dist_ge3, f"J({n},3): disjoint/dist>=3 characterization failed")
            if dist_ge3:
                pairs.append((i, j))

    # Verify alpha(G^2) <= 2 (no triple of pairwise disjoint 3-subsets)
    for (i, j) in pairs:
        u_mask = subs[i] | subs[j]
        for k in range(j + 1, num_vertices):
            require((u_mask & subs[k]) != 0, f"J({n},3): found triple at dist >= 3")

    num_pairs = len(pairs)
    conf = [0] * num_pairs
    for a in range(num_pairs):
        u1, v1 = pairs[a]
        for b in range(a + 1, num_pairs):
            u2, v2 = pairs[b]
            if (
                u1 == u2
                or u1 == v2
                or v1 == u2
                or v1 == v2
                or (u2 in adj[u1] and v2 in adj[v1])
                or (v2 in adj[u1] and u2 in adj[v1])
            ):
                conf[a] |= 1 << b
                conf[b] |= 1 << a

    # Check regularity (S_n acts transitively on unordered pairs of disjoint 3-subsets)
    degs = {bin(c).count("1") for c in conf}
    require(len(degs) == 1, f"J({n},3): pair conflict graph not regular: {degs}")

    nonconf = [((1 << num_pairs) - 1) ^ conf[i] ^ (1 << i) for i in range(num_pairs)]
    best = [0]
    nodes = 0

    def expand(cur: list[int], cand: int) -> None:
        nonlocal best, nodes
        nodes += 1
        if cand == 0:
            if len(cur) > len(best):
                best = list(cur)
            return
        order: list[int] = []
        colors: list[int] = []
        rem = cand
        c = 0
        while rem:
            c += 1
            avail = rem
            while avail:
                lsb = avail & -avail
                v = lsb.bit_length() - 1
                order.append(v)
                colors.append(c)
                rem ^= lsb
                avail &= conf[v]
        for idx in range(len(order) - 1, -1, -1):
            if len(cur) + colors[idx] <= len(best):
                return
            v = order[idx]
            expand(cur + [v], cand & nonconf[v])
            cand ^= 1 << v

    expand([0], nonconf[0])
    exact_h = num_vertices - len(best)
    require(exact_h == expected_h, f"J({n},3) mismatch: got {exact_h}, expected {expected_h}")

    ok, msg = verify_witness(
        f"J{n}_3",
        witness_path,
        bytes_cache=bytes_cache,
        repo_root=repo_root,
    )
    require(ok and f"declared k={expected_h}" in msg, f"J({n},3) witness failed: {msg}")
    dt = time.time() - t0
    print(
        f"  [PASS] J({n},3): |V|={num_vertices}, |N3|={num_pairs}, alpha(G^2)=2 verified, "
        f"exact MIS={len(best)} (nodes={nodes}, {dt:.2f}s) => EXACT h(J({n},3)) = {exact_h}"
    )
    return exact_h, len(best), nodes


def run_all_johnson_checks(
    *,
    repo_root: Path | None = None,
    bytes_cache: dict[str, bytes] | None = None,
) -> None:
    root = REPO_ROOT if repo_root is None else repo_root
    cache = {} if bytes_cache is None else bytes_cache
    verify_johnson_exact(6, 19, "witnesses/J6_3.wit", repo_root=root, bytes_cache=cache)
    verify_johnson_exact(7, 28, "witnesses/J7_3.wit", repo_root=root, bytes_cache=cache)
    verify_johnson_exact(8, 45, "witnesses/J8_3.wit", repo_root=root, bytes_cache=cache)


def run_selftest() -> None:
    # Verify bool rejection and J(6,3) exactness.
    bool_rejected = False
    try:
        verify_johnson_exact(True, 19, "witnesses/J6_3.wit", repo_root=REPO_ROOT)  # type: ignore[arg-type]
    except ValueError:
        bool_rejected = True
    require(bool_rejected, "Expected bool n to raise ValueError")

    exact_h, mis, _ = verify_johnson_exact(6, 19, "witnesses/J6_3.wit", repo_root=REPO_ROOT, bytes_cache={})
    require(exact_h == 19 and mis == 1, "J(6,3) selftest mismatch")
    print("[PASS] verify_johnson_mis.py selftest passed.")


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "--selftest":
        run_selftest()
        return 0
    if len(argv) == 3 and argv[1] == "--repo-root":
        root = resolve_safe_path(argv[2], expect="dir", label="--repo-root")
        run_all_johnson_checks(repo_root=root, bytes_cache={})
        return 0
    if len(argv) != 1:
        print("Usage: verify_johnson_mis.py [--selftest | --repo-root <path>]")
        return 2
    run_all_johnson_checks()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
