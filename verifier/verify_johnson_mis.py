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
import time
from pathlib import Path
from verify_harmonious import verify_witness

REPO_ROOT = Path(__file__).resolve().parent.parent


def verify_johnson_exact(n, expected_h, witness_path):
    t0 = time.time()
    # Colexicographic order: ascending integer bitmask of 3-subsets
    subs = [m for m in range(1 << n) if bin(m).count("1") == 3]
    V = len(subs)
    adj = [set() for _ in range(V)]
    for i in range(V):
        for j in range(i + 1, V):
            if bin(subs[i] & subs[j]).count("1") == 2:
                adj[i].add(j)
                adj[j].add(i)

    # Verify dist >= 3 <=> disjoint
    g2 = [set(adj[i]) for i in range(V)]
    for i in range(V):
        for u in adj[i]:
            g2[i].update(adj[u])
        g2[i].discard(i)

    pairs = []
    for i in range(V):
        for j in range(i + 1, V):
            disjoint = ((subs[i] & subs[j]) == 0)
            dist_ge3 = (j not in g2[i])
            assert disjoint == dist_ge3, "Characterization failed!"
            if dist_ge3:
                pairs.append((i, j))

    # Verify alpha(G^2) <= 2 (no triple of pairwise disjoint 3-subsets)
    for (i, j) in pairs:
        u_mask = subs[i] | subs[j]
        for k in range(j + 1, V):
            assert (u_mask & subs[k]) != 0, "Found triple at dist >= 3!"

    P = len(pairs)
    conf = [0] * P
    for a in range(P):
        u1, v1 = pairs[a]
        for b in range(a + 1, P):
            u2, v2 = pairs[b]
            if (
                u1 == u2 or u1 == v2 or v1 == u2 or v1 == v2
                or (u2 in adj[u1] and v2 in adj[v1])
                or (v2 in adj[u1] and u2 in adj[v1])
            ):
                conf[a] |= (1 << b)
                conf[b] |= (1 << a)

    # Check regularity (S_n acts transitively on unordered pairs of disjoint 3-subsets)
    degs = {bin(c).count("1") for c in conf}
    assert len(degs) == 1, f"Pair conflict graph not regular: {degs}"

    nonconf = [((1 << P) - 1) ^ conf[i] ^ (1 << i) for i in range(P)]
    best = [0]
    nodes = 0

    def expand(cur, cand):
        nonlocal best, nodes
        nodes += 1
        if cand == 0:
            if len(cur) > len(best):
                best = list(cur)
            return
        order = []
        colors = []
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
            cand ^= (1 << v)

    expand([0], nonconf[0])
    exact_h = V - len(best)
    assert exact_h == expected_h, f"Mismatch: got {exact_h}, expected {expected_h}"

    ok, msg = verify_witness(f"J{n}_3", str(witness_path))
    assert ok and f"declared k={expected_h}" in msg, f"Witness failed: {msg}"
    dt = time.time() - t0
    print(
        f"  [PASS] J({n},3): |V|={V}, |N3|={P}, alpha(G^2)=2 verified, "
        f"exact MIS={len(best)} (nodes={nodes}, {dt:.2f}s) => EXACT h(J({n},3)) = {exact_h}"
    )
    return exact_h, len(best), nodes


def run_all_johnson_checks():
    verify_johnson_exact(6, 19, REPO_ROOT / "witnesses" / "J6_3.wit")
    verify_johnson_exact(7, 28, REPO_ROOT / "witnesses" / "J7_3.wit")
    verify_johnson_exact(8, 45, REPO_ROOT / "witnesses" / "J8_3.wit")


if __name__ == "__main__":
    run_all_johnson_checks()
