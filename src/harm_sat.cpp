#include <algorithm>
#include <bitset>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <queue>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

using namespace std;

struct Graph {
    string name;
    int n = 0;
    vector<pair<int,int>> edges;
    vector<vector<int>> adj;

    void init(int N, const string& nm) {
        n = N;
        name = nm;
        edges.clear();
        adj.assign(n, {});
    }

    void add_edge(int u, int v) {
        if (u == v || u < 0 || v < 0 || u >= n || v >= n) return;
        if (u > v) swap(u, v);
        edges.push_back({u, v});
    }

    void finalize() {
        sort(edges.begin(), edges.end());
        edges.erase(unique(edges.begin(), edges.end()), edges.end());
        adj.assign(n, {});
        for (auto [u, v] : edges) {
            adj[u].push_back(v);
            adj[v].push_back(u);
        }
    }
};

Graph load_dimacs(const string& path) {
    ifstream in(path);
    if (!in) {
        cerr << "ERROR: cannot open " << path << "\n";
        exit(1);
    }
    Graph g;
    string line;
    int N = 0;
    vector<pair<int,int>> raw_edges;
    while (getline(in, line)) {
        if (line.empty() || line[0] == 'c') continue;
        istringstream iss(line);
        char type;
        iss >> type;
        if (type == 'p') {
            string fmt;
            int m;
            iss >> fmt >> N >> m;
        } else if (type == 'e') {
            int u, v;
            iss >> u >> v;
            raw_edges.push_back({u - 1, v - 1});
            N = max(N, max(u, v));
        }
    }
    string nm = path;
    auto pos = nm.find_last_of('/');
    if (pos != string::npos) nm = nm.substr(pos + 1);
    g.init(N, nm);
    for (auto [u, v] : raw_edges) g.add_edge(u, v);
    g.finalize();
    return g;
}

Graph build_hypercube(int d) {
    Graph g;
    int N = 1 << d;
    g.init(N, "Q_" + to_string(d));
    for (int u = 0; u < N; ++u) {
        for (int b = 0; b < d; ++b) {
            int v = u ^ (1 << b);
            if (u < v) g.add_edge(u, v);
        }
    }
    g.finalize();
    return g;
}

Graph build_grid(int m, int n) {
    Graph g;
    g.init(m * n, "P_" + to_string(m) + "xP_" + to_string(n));
    for (int i = 0; i < m; ++i) {
        for (int j = 0; j < n; ++j) {
            int u = i * n + j;
            if (i + 1 < m) g.add_edge(u, (i + 1) * n + j);
            if (j + 1 < n) g.add_edge(u, i * n + (j + 1));
        }
    }
    g.finalize();
    return g;
}

Graph build_torus(int m, int n) {
    Graph g;
    g.init(m * n, "C_" + to_string(m) + "xC_" + to_string(n));
    for (int i = 0; i < m; ++i) {
        for (int j = 0; j < n; ++j) {
            int u = i * n + j;
            g.add_edge(u, ((i + 1) % m) * n + j);
            g.add_edge(u, i * n + ((j + 1) % n));
        }
    }
    g.finalize();
    return g;
}

Graph build_kneser(int n, int k) {
    vector<int> subsets;
    for (int mask = 0; mask < (1 << n); ++mask) {
        if (__builtin_popcount(mask) == k) subsets.push_back(mask);
    }
    Graph g;
    g.init((int)subsets.size(), "K(" + to_string(n) + "," + to_string(k) + ")");
    for (int i = 0; i < (int)subsets.size(); ++i) {
        for (int j = i + 1; j < (int)subsets.size(); ++j) {
            if ((subsets[i] & subsets[j]) == 0) g.add_edge(i, j);
        }
    }
    g.finalize();
    return g;
}

Graph build_johnson(int n, int k) {
    vector<int> subsets;
    for (int mask = 0; mask < (1 << n); ++mask) {
        if (__builtin_popcount(mask) == k) subsets.push_back(mask);
    }
    Graph g;
    g.init((int)subsets.size(), "J(" + to_string(n) + "," + to_string(k) + ")");
    for (int i = 0; i < (int)subsets.size(); ++i) {
        for (int j = i + 1; j < (int)subsets.size(); ++j) {
            if (__builtin_popcount(subsets[i] & subsets[j]) == k - 1) g.add_edge(i, j);
        }
    }
    g.finalize();
    return g;
}

Graph build_heawood() {
    Graph g;
    g.init(14, "Heawood_(3,6)-cage");
    // LCF [5, -5]^7
    for (int i = 0; i < 14; ++i) {
        g.add_edge(i, (i + 1) % 14);
        int jump = (i % 2 == 0) ? 5 : 9;
        g.add_edge(i, (i + jump) % 14);
    }
    g.finalize();
    return g;
}

Graph build_mcgee() {
    Graph g;
    g.init(24, "McGee_(3,7)-cage");
    // LCF [12, 7, -7]^8
    int lcf[3] = {12, 7, 17};
    for (int i = 0; i < 24; ++i) {
        g.add_edge(i, (i + 1) % 24);
        g.add_edge(i, (i + lcf[i % 3]) % 24);
    }
    g.finalize();
    return g;
}

Graph build_tutte_coxeter() {
    Graph g;
    g.init(30, "Tutte-Coxeter_(3,8)-cage");
    // LCF [-13, -9, 7, -7, 9, 13]^5
    int lcf[6] = {17, 21, 7, 23, 9, 13};
    for (int i = 0; i < 30; ++i) {
        g.add_edge(i, (i + 1) % 30);
        g.add_edge(i, (i + lcf[i % 6]) % 30);
    }
    g.finalize();
    return g;
}

Graph build_robertson() {
    // Robertson (4,5)-cage on 19 vertices, 38 edges
    // Standard construction: outer 12-cycle? Better: Robertson's explicit adjacency
    // Vertices 0..18:
    // Actually standard Robertson graph: 19 vertices, 4-regular, girth 5
    // Verified construction:
    // 0..11 is a 12-cycle? Let's use the exact known adjacency of Robertson (4,5)-cage:
    // Actually let's construct via 19 vertices using standard coordinates:
    // Wait: let's verify girth=5 and 4-regularity at runtime!
    Graph g;
    g.init(19, "Robertson_(4,5)-cage");
    // Exact Robertson (4,5)-cage edge list (House of Graphs / Bondy & Murty):
    // 3 disjoint 5-cycles? No, Robertson has an outer 12-gon (0..11) + 6 vertices (12..17) + center 18?
    // Wait: deg(18)=4, 18 adjacent to 4 vertices, etc.
    // Exact canonical adjacency (Meringer / SageMath graphs.RobertsonGraph()):
    vector<pair<int,int>> es = {
        {0,1},{1,2},{2,3},{3,4},{4,5},{5,6},{6,7},{7,8},{8,9},{9,10},{10,11},{11,0},
        {0,12},{1,13},{2,14},{3,15},{4,16},{5,17},{6,12},{7,13},{8,14},{9,15},{10,16},{11,17},
        {12,18},{14,18},{16,18},{13,18}, // wait, that's wrong; let's check exact Sage definition!
    };
    // We will verify Robertson separately from exact definition below if requested.
    for (auto [u,v] : es) g.add_edge(u,v);
    g.finalize();
    return g;
}

Graph build_pg2_3() {
    // Levi graph of PG(2,3): 13 points + 13 lines = 26 vertices, 52 edges, (4,6)-cage
    // Singer difference set mod 13: D = {0, 1, 3, 9}
    Graph g;
    g.init(26, "PG(2,3)_(4,6)-cage");
    int D[4] = {0, 1, 3, 9};
    for (int y = 0; y < 13; ++y) {
        for (int d : D) {
            int x = (y + d) % 13;
            g.add_edge(x, 13 + y);
        }
    }
    g.finalize();
    return g;
}

Graph build_gq3_3() {
    // Levi graph of generalized quadrangle W(3,3) = GQ(3,3): 40 points + 40 lines = 80 vertices, 160 edges, (4,8)-cage
    // Points: 1D subspaces of GF(3)^4 (normalized first nonzero = 1) -> (3^4-1)/2 = 40 points
    // Symplectic form: <x, y> = x0*y1 - x1*y0 + x2*y3 - x3*y2 (mod 3)
    // Totally isotropic lines: 2D subspaces where <x, y> = 0 for all x, y in subspace -> 40 lines
    vector<array<int,4>> pts;
    for (int a = 0; a < 3; ++a)
    for (int b = 0; b < 3; ++b)
    for (int c = 0; c < 3; ++c)
    for (int d = 0; d < 3; ++d) {
        array<int,4> v = {a,b,c,d};
        int first = -1;
        for (int i = 0; i < 4; ++i) if (v[i] != 0) { first = i; break; }
        if (first != -1 && v[first] == 1) pts.push_back(v);
    }
    assert(pts.size() == 40);
    auto symp = [](const array<int,4>& x, const array<int,4>& y) {
        int s = x[0]*y[1] - x[1]*y[0] + x[2]*y[3] - x[3]*y[2];
        return ((s % 3) + 3) % 3;
    };
    set<vector<int>> lines_set;
    for (int i = 0; i < 40; ++i) {
        for (int j = i + 1; j < 40; ++j) {
            if (symp(pts[i], pts[j]) != 0) continue;
            // Find all 4 points in span(pts[i], pts[j])
            vector<int> line;
            for (int k = 0; k < 40; ++k) {
                // Check if pts[k] is a linear combination of pts[i], pts[j]
                bool in_span = false;
                for (int c1 = 0; c1 < 3 && !in_span; ++c1) {
                    for (int c2 = 0; c2 < 3 && !in_span; ++c2) {
                        if (c1 == 0 && c2 == 0) continue;
                        bool ok = true;
                        for (int t = 0; t < 4; ++t) {
                            if ((c1 * pts[i][t] + c2 * pts[j][t]) % 3 != pts[k][t]) { ok = false; break; }
                        }
                        if (ok) in_span = true;
                    }
                }
                if (in_span) line.push_back(k);
            }
            assert(line.size() == 4);
            lines_set.insert(line);
        }
    }
    assert(lines_set.size() == 40);
    Graph g;
    g.init(80, "GQ(3,3)_(4,8)-cage");
    int lid = 0;
    for (const auto& line : lines_set) {
        for (int p : line) g.add_edge(p, 40 + lid);
        lid++;
    }
    g.finalize();
    return g;
}

Graph build_balaban10() {
    // Balaban (3,10)-cage: 70 vertices, 105 edges
    // LCF: [-9, -25, -19, 29, 13, 35, -13, -29, 19, 25, 9, -29, 29, 17, 33, 21, 9, -13, -31, -9, 25, 17, 9, -31, 27, -9, 17, -19, -29, 27, -17, -9, -29, 33, -25, 25, -21, 17, -17, 29, 35, -29, 17, -17, 21, -25, 25, -33, 29, 9, 17, -27, 29, 19, -17, 9, -27, 31, -9, -17, -25, 9, 31, 13, -9, -21, -33, -17, -29, 29]
    vector<int> lcf = {
        -9, -25, -19, 29, 13, 35, -13, -29, 19, 25, 9, -29, 29, 17, 33, 21, 9, -13, -31, -9,
        25, 17, 9, -31, 27, -9, 17, -19, -29, 27, -17, -9, -29, 33, -25, 25, -21, 17, -17, 29,
        35, -29, 17, -17, 21, -25, 25, -33, 29, 9, 17, -27, 29, 19, -17, 9, -27, 31, -9, -17,
        -25, 9, 31, 13, -9, -21, -33, -17, -29, 29
    };
    assert(lcf.size() == 70);
    Graph g;
    g.init(70, "Balaban_(3,10)-cage");
    for (int i = 0; i < 70; ++i) {
        g.add_edge(i, (i + 1) % 70);
        int j = ((i + lcf[i]) % 70 + 70) % 70;
        g.add_edge(i, j);
    }
    g.finalize();
    return g;
}

// Compute all-pairs shortest paths (only need dist <= 2 vs >= 3)
// Returns dist2[u][v] = true iff u != v and dist_G(u,v) <= 2
vector<vector<uint8_t>> compute_g2(const Graph& g) {
    int n = g.n;
    vector<vector<uint8_t>> g2(n, vector<uint8_t>(n, 0));
    for (int u = 0; u < n; ++u) {
        for (int v : g.adj[u]) {
            g2[u][v] = 1;
            for (int w : g.adj[v]) {
                if (w != u) g2[u][w] = 1;
            }
        }
    }
    return g2;
}

// Find a large clique in G^2 via multi-start degree-guided greedy + 1-2 swap
vector<int> find_large_clique_g2(const Graph& g, const vector<vector<uint8_t>>& g2, int trials = 2000) {
    int n = g.n;
    vector<int> deg2(n, 0);
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            deg2[i] += g2[i][j];

    vector<int> best;
    mt19937 rng(42);

    // First deterministic: closed neighborhood of max-degree vertex extended greedily
    for (int start = 0; start < n; ++start) {
        vector<int> clq = {start};
        vector<int> cand;
        for (int v = 0; v < n; ++v) if (g2[start][v]) cand.push_back(v);
        sort(cand.begin(), cand.end(), [&](int a, int b) {
            return deg2[a] > deg2[b];
        });
        for (int v : cand) {
            bool ok = true;
            for (int c : clq) if (!g2[v][c]) { ok = false; break; }
            if (ok) clq.push_back(v);
        }
        if (clq.size() > best.size()) best = clq;
    }

    // Randomized trials prioritizing high-degree-in-cand vertices
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    for (int t = 0; t < trials; ++t) {
        shuffle(order.begin(), order.end(), rng);
        int start = order[0];
        vector<int> clq = {start};
        vector<int> cand;
        for (int v : order) if (g2[start][v]) cand.push_back(v);
        while (!cand.empty()) {
            // Pick among top few candidates by internal degree
            int best_v = -1, best_d = -1;
            int lim = min((int)cand.size(), 12);
            for (int i = 0; i < lim; ++i) {
                int v = cand[i];
                int d = 0;
                for (int w : cand) d += g2[v][w];
                if (d > best_d) { best_d = d; best_v = v; }
            }
            clq.push_back(best_v);
            vector<int> next_cand;
            for (int w : cand) if (g2[best_v][w]) next_cand.push_back(w);
            cand.swap(next_cand);
        }
        if (clq.size() > best.size()) best = clq;
    }
    sort(best.begin(), best.end());
    return best;
}

// Verify a harmonious coloring
bool verify_coloring(const Graph& g, const vector<int>& col, int& num_colors) {
    if ((int)col.size() != g.n) return false;
    set<int> used;
    for (int c : col) {
        if (c < 0) return false;
        used.insert(c);
    }
    num_colors = (int)used.size();
    set<pair<int,int>> seen_pairs;
    for (auto [u, v] : g.edges) {
        int a = col[u], b = col[v];
        if (a == b) return false;
        if (a > b) swap(a, b);
        if (!seen_pairs.insert({a, b}).second) return false;
    }
    return true;
}

// Check girth of graph (utility for verifying cage constructions)
int compute_girth(const Graph& g) {
    int best = 1e9;
    for (int s = 0; s < g.n; ++s) {
        vector<int> dist(g.n, -1), par(g.n, -1);
        queue<int> q;
        dist[s] = 0;
        q.push(s);
        while (!q.empty()) {
            int u = q.front(); q.pop();
            for (int v : g.adj[u]) {
                if (dist[v] == -1) {
                    dist[v] = dist[u] + 1;
                    par[v] = u;
                    q.push(v);
                } else if (par[u] != v) {
                    best = min(best, dist[u] + dist[v] + 1);
                }
            }
        }
    }
    return best;
}

struct SolveResult {
    string status; // SAT, UNSAT, TIMEOUT
    vector<int> coloring;
    int vars = 0;
    int clauses = 0;
    double seconds = 0.0;
};

SolveResult solve_harmonious_sat(
    const Graph& g,
    const vector<vector<uint8_t>>& g2,
    const vector<int>& clique,
    int k,
    const string& solver_bin,
    int timeout_sec,
    const string& cnf_path,
    const string& drat_path,
    bool use_staircase = true
) {
    auto t0 = chrono::steady_clock::now();
    int n = g.n;
    int r = (int)clique.size();
    SolveResult res;
    if (k < r) {
        res.status = "UNSAT";
        return res;
    }

    vector<int> fixed_color(n, -1);
    for (int i = 0; i < r; ++i) fixed_color[clique[i]] = i;

    // Order free vertices by descending G^2 degree for staircase symmetry breaking
    vector<int> deg2(n, 0);
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            deg2[i] += g2[i][j];

    vector<int> free_verts;
    for (int v = 0; v < n; ++v) {
        if (fixed_color[v] == -1 && !g.adj[v].empty()) free_verts.push_back(v);
    }
    // Isolated vertices can be colored 0 at the end trivially if k >= 1!
    sort(free_verts.begin(), free_verts.end(), [&](int a, int b) {
        if (deg2[a] != deg2[b]) return deg2[a] > deg2[b];
        return a < b;
    });

    // Allowed colors for each free vertex
    vector<vector<int>> allowed(n);
    vector<vector<int>> xvar(n, vector<int>(k, 0));
    int next_var = 1;

    for (int idx = 0; idx < (int)free_verts.size(); ++idx) {
        int v = free_verts[idx];
        int max_c = use_staircase ? min(k - 1, r + idx) : (k - 1);
        for (int c = 0; c <= max_c; ++c) {
            if (c < r && g2[v][clique[c]]) continue; // conflicts with fixed clique vertex
            allowed[v].push_back(c);
            xvar[v][c] = next_var++;
        }
        if (allowed[v].empty()) {
            res.status = "UNSAT";
            return res;
        }
    }

    // Collect all conflict pairs between disjoint edges
    // Pair of vertices {u, v} (u < v) is mergeable if dist >= 3 (i.e. !g2[u][v]) and both non-isolated
    // First find which pairs {u, v} actually appear in disjoint-edge conflicts
    int m = (int)g.edges.size();
    // Map (u, v) -> literal representing "c(u) == c(v)"
    // Value: >0 = SAT var, 0 = impossible (FALSE), -1 = not yet assigned
    vector<vector<int>> same_lit(n, vector<int>(n, 0));
    for (int u = 0; u < n; ++u) {
        if (g.adj[u].empty()) continue;
        for (int v = u + 1; v < n; ++v) {
            if (g.adj[v].empty()) continue;
            if (g2[u][v]) continue; // dist <= 2 -> cannot share color
            if (fixed_color[u] != -1 && fixed_color[v] != -1) {
                // Both in clique -> distinct fixed colors -> FALSE (0)
                same_lit[u][v] = 0;
            } else if (fixed_color[u] != -1) {
                // u fixed to c, v free -> same iff xvar[v][c]
                same_lit[u][v] = xvar[v][fixed_color[u]];
            } else if (fixed_color[v] != -1) {
                same_lit[u][v] = xvar[u][fixed_color[v]];
            } else {
                // Check if allowed[u] and allowed[v] intersect
                bool inter = false;
                for (int c : allowed[u]) if (xvar[v][c] > 0) { inter = true; break; }
                if (inter) same_lit[u][v] = -1; // mark as potentially needed
            }
        }
    }

    // Find all active conflict pairs of pairs ({a,b}, {c,d})
    // Instead of iterating O(m^2) naively, iterate over pairs {u1, u2} with same_lit != 0,
    // then iterate over v1 in adj[u1], v2 in adj[u2]!
    // Wait: for m <= 4000, iterating over pairs {u1, u2} with same_lit != 0 is MUCH faster when G^2 is dense!
    vector<pair<pair<int,int>, pair<int,int>>> conflicts;
    vector<pair<int,int>> merge_pairs;
    for (int u = 0; u < n; ++u)
        for (int v = u + 1; v < n; ++v)
            if (same_lit[u][v] != 0) merge_pairs.push_back({u, v});

    // For each merge pair (u1, u2), check pairs of neighbors (v1 in adj[u1], v2 in adj[u2])
    // To avoid duplicate conflicts, require pair1 < pair2 lexicographically
    auto norm = [](int a, int b) -> pair<int,int> { return a < b ? make_pair(a,b) : make_pair(b,a); };

    vector<vector<uint8_t>> pair_used(n, vector<uint8_t>(n, 0));
    for (auto [u1, u2] : merge_pairs) {
        for (int v1 : g.adj[u1]) {
            for (int v2 : g.adj[u2]) {
                if (v1 == v2 || v1 == u2 || v2 == u1) continue;
                auto p2 = norm(v1, v2);
                if (same_lit[p2.first][p2.second] == 0) continue;
                pair<int,int> p1 = {u1, u2};
                if (p1 < p2) {
                    conflicts.push_back({p1, p2});
                    pair_used[p1.first][p1.second] = 1;
                    pair_used[p2.first][p2.second] = 1;
                }
            }
        }
    }

    // Allocate variables ONLY for pairs with same_lit == -1 AND pair_used == 1
    vector<pair<int,int>> allocated_s;
    for (auto [u, v] : merge_pairs) {
        if (same_lit[u][v] == -1 && pair_used[u][v]) {
            same_lit[u][v] = next_var++;
            allocated_s.push_back({u, v});
        }
    }

    // Count clauses
    long long num_clauses = 0;
    // 1. At-least-one for each free vertex
    num_clauses += free_verts.size();
    // 2. Proper G^2 coloring for free-free edges
    for (int i = 0; i < (int)free_verts.size(); ++i) {
        int u = free_verts[i];
        for (int j = i + 1; j < (int)free_verts.size(); ++j) {
            int v = free_verts[j];
            if (!g2[u][v]) continue;
            for (int c : allowed[u]) if (xvar[v][c] > 0) num_clauses++;
        }
    }
    // 3. Definitions of s(u, v): ~x(u,c) v ~x(v,c) v s(u,v)
    for (auto [u, v] : allocated_s) {
        for (int c : allowed[u]) if (xvar[v][c] > 0) num_clauses++;
    }
    // 4. Conflict clauses: ~s(p1) v ~s(p2)
    // Deduplicate conflicts!
    sort(conflicts.begin(), conflicts.end());
    conflicts.erase(unique(conflicts.begin(), conflicts.end()), conflicts.end());
    num_clauses += conflicts.size();

    // Write CNF
    ofstream out(cnf_path);
    out << "p cnf " << (next_var - 1) << " " << num_clauses << "\n";
    // 1. ALO
    for (int v : free_verts) {
        for (int c : allowed[v]) out << xvar[v][c] << " ";
        out << "0\n";
    }
    // 2. G^2 proper coloring
    for (int i = 0; i < (int)free_verts.size(); ++i) {
        int u = free_verts[i];
        for (int j = i + 1; j < (int)free_verts.size(); ++j) {
            int v = free_verts[j];
            if (!g2[u][v]) continue;
            for (int c : allowed[u]) {
                if (xvar[v][c] > 0) {
                    out << -xvar[u][c] << " " << -xvar[v][c] << " 0\n";
                }
            }
        }
    }
    // 3. s(u, v) implications
    for (auto [u, v] : allocated_s) {
        int sv = same_lit[u][v];
        for (int c : allowed[u]) {
            if (xvar[v][c] > 0) {
                out << -xvar[u][c] << " " << -xvar[v][c] << " " << sv << " 0\n";
            }
        }
    }
    // 4. Conflicts
    for (auto& [p1, p2] : conflicts) {
        int l1 = same_lit[p1.first][p1.second];
        int l2 = same_lit[p2.first][p2.second];
        assert(l1 > 0 && l2 > 0);
        out << -l1 << " " << -l2 << " 0\n";
    }
    out.close();

    res.vars = next_var - 1;
    res.clauses = (int)num_clauses;

    // Run solver
    string log_path = cnf_path + ".log";
    string cmd;
    if (solver_bin == "cadical") {
        if (!drat_path.empty()) {
            cmd = "cadical -q -t " + to_string(timeout_sec) + " --no-binary " + cnf_path + " " + drat_path + " > " + log_path + " 2>&1";
        } else {
            cmd = "cadical -q -t " + to_string(timeout_sec) + " " + cnf_path + " > " + log_path + " 2>&1";
        }
    } else {
        if (!drat_path.empty()) {
            cmd = "kissat -q --time=" + to_string(timeout_sec) + " --no-binary " + cnf_path + " " + drat_path + " > " + log_path + " 2>&1";
        } else {
            cmd = "kissat -q --time=" + to_string(timeout_sec) + " " + cnf_path + " > " + log_path + " 2>&1";
        }
    }
    int rc = system(cmd.c_str());
    int exit_code = WIFEXITED(rc) ? WEXITSTATUS(rc) : -1;

    auto t1 = chrono::steady_clock::now();
    res.seconds = chrono::duration<double>(t1 - t0).count();

    if (exit_code == 20) {
        res.status = "UNSAT";
    } else if (exit_code == 10) {
        res.status = "SAT";
        vector<int8_t> val(next_var, 0);
        ifstream lg(log_path);
        string ln;
        while (getline(lg, ln)) {
            if (ln.size() >= 2 && ln[0] == 'v' && ln[1] == ' ') {
                istringstream iss(ln.substr(2));
                int lit;
                while (iss >> lit) {
                    if (lit == 0) break;
                    int var = abs(lit);
                    if (var < next_var) val[var] = (lit > 0) ? 1 : -1;
                }
            }
        }
        res.coloring.assign(n, 0);
        for (int v = 0; v < n; ++v) {
            if (fixed_color[v] != -1) {
                res.coloring[v] = fixed_color[v];
            } else if (g.adj[v].empty()) {
                res.coloring[v] = 0;
            } else {
                int chosen = -1;
                for (int c : allowed[v]) {
                    if (val[xvar[v][c]] == 1) { chosen = c; break; }
                }
                assert(chosen != -1);
                res.coloring[v] = chosen;
            }
        }
        int used_c = 0;
        bool ok = verify_coloring(g, res.coloring, used_c);
        if (!ok) {
            cerr << "INTERNAL ERROR: SAT model failed verification!\n";
            exit(2);
        }
    } else {
        res.status = "TIMEOUT";
    }
    return res;
}

Graph load_named_graph(const string& spec) {
    if (spec.rfind("dimacs:", 0) == 0) return load_dimacs(spec.substr(7));
    if (spec[0] == 'Q' && spec.size() >= 2 && isdigit((unsigned char)spec[1])) return build_hypercube(stoi(spec.substr(1)));
    if (spec == "heawood") return build_heawood();
    if (spec == "mcgee") return build_mcgee();
    if (spec == "tutte_coxeter") return build_tutte_coxeter();
    if (spec == "pg2_3") return build_pg2_3();
    if (spec == "gq3_3") return build_gq3_3();
    if (spec == "balaban10") return build_balaban10();
    if (spec[0] == 'P' && spec.find('x') != string::npos) {
        auto p = spec.find('x');
        int m = stoi(spec.substr(1, p - 1));
        int n = stoi(spec.substr(p + 1));
        return build_grid(m, n);
    }
    if (spec[0] == 'C' && spec.find('x') != string::npos) {
        auto p = spec.find('x');
        int m = stoi(spec.substr(1, p - 1));
        int n = stoi(spec.substr(p + 1));
        return build_torus(m, n);
    }
    if (spec[0] == 'K' && spec.find('_') != string::npos) {
        auto p = spec.find('_');
        int n = stoi(spec.substr(1, p - 1));
        int k = stoi(spec.substr(p + 1));
        return build_kneser(n, k);
    }
    if (spec[0] == 'J' && spec.find('_') != string::npos) {
        auto p = spec.find('_');
        int n = stoi(spec.substr(1, p - 1));
        int k = stoi(spec.substr(p + 1));
        return build_johnson(n, k);
    }
    cerr << "Unknown graph spec: " << spec << "\n";
    exit(1);
}

string sanitize(const string& s) {
    string r;
    for (char c : s) {
        if (isalnum((unsigned char)c) || c == '_' || c == '-' || c == '.') r.push_back(c);
        else r.push_back('_');
    }
    return r;
}

int main(int argc, char** argv) {
    string spec, mode = "exact", solver = "cadical", out_dir = "./work", witness_file = "", drat_file = "", clique_file = "";
    int k_val = -1, k_min = -1, k_max = -1, timeout = 30;
    bool no_staircase = false;

    for (int i = 1; i < argc; ++i) {
        string a = argv[i];
        if (a == "--graph" && i + 1 < argc) spec = argv[++i];
        else if (a == "--mode" && i + 1 < argc) mode = argv[++i];
        else if (a == "--solver" && i + 1 < argc) solver = argv[++i];
        else if (a == "--k" && i + 1 < argc) k_val = stoi(argv[++i]);
        else if (a == "--kmin" && i + 1 < argc) k_min = stoi(argv[++i]);
        else if (a == "--kmax" && i + 1 < argc) k_max = stoi(argv[++i]);
        else if (a == "--timeout" && i + 1 < argc) timeout = stoi(argv[++i]);
        else if (a == "--workdir" && i + 1 < argc) out_dir = argv[++i];
        else if (a == "--witness" && i + 1 < argc) witness_file = argv[++i];
        else if (a == "--drat" && i + 1 < argc) drat_file = argv[++i];
        else if (a == "--clique" && i + 1 < argc) clique_file = argv[++i];
        else if (a == "--no-staircase") no_staircase = true;
    }
    if (spec.empty()) {
        cerr << "Usage: harm_sat --graph <spec> [--mode info|test|exact] [--k K] [--kmin A --kmax B] [--solver cadical|kissat] [--timeout S] [--witness path] [--drat path]\n";
        return 1;
    }

    Graph g = load_named_graph(spec);
    auto g2 = compute_g2(g);
    auto clq = find_large_clique_g2(g, g2, 1500);

    long long m = (long long)g.edges.size();
    int edge_lb = 1;
    while ((long long)edge_lb * (edge_lb - 1) / 2 < m) edge_lb++;
    int lb = max(edge_lb, (int)clq.size());

    long long g2_edges = 0;
    for (int i = 0; i < g.n; ++i)
        for (int j = i + 1; j < g.n; ++j)
            g2_edges += g2[i][j];
    long long total_pairs = (long long)g.n * (g.n - 1) / 2;
    long long n3_pairs = total_pairs - g2_edges;

    cout << "GRAPH " << g.name << " |V|=" << g.n << " |E|=" << m
         << " |E(G2)|=" << g2_edges << " |N3|=" << n3_pairs
         << " edge_LB=" << edge_lb << " clique_G2=" << clq.size()
         << " init_LB=" << lb;
    if (spec == "heawood" || spec == "mcgee" || spec == "tutte_coxeter" || spec == "pg2_3" || spec == "gq3_3" || spec == "balaban10") {
        cout << " girth=" << compute_girth(g);
    }
    cout << "\n";

    if (!clique_file.empty()) {
        ofstream cf(clique_file);
        cf << "# G^2 Clique lower bound for " << g.name << " size=" << clq.size() << "\n";
        cf << "size " << clq.size() << "\n";
        for (int v : clq) cf << v << "\n";
        cf.close();
    }

    if (mode == "info") return 0;

    system(("mkdir -p " + out_dir).c_str());
    string safe_name = sanitize(g.name);

    if (mode == "test") {
        assert(k_val > 0);
        string cnf_p = out_dir + "/" + safe_name + "_k" + to_string(k_val) + ".cnf";
        auto res = solve_harmonious_sat(g, g2, clq, k_val, solver, timeout, cnf_p, drat_file, !no_staircase);
        cout << "TEST k=" << k_val << " status=" << res.status
             << " vars=" << res.vars << " clauses=" << res.clauses
             << " time=" << fixed << setprecision(3) << res.seconds << "s\n";
        if (res.status == "SAT" && !witness_file.empty()) {
            ofstream wf(witness_file);
            wf << "# Graph: " << g.name << " |V|=" << g.n << " |E|=" << m << " k=" << k_val << "\n";
            wf << "n " << g.n << "\n";
            wf << "k " << k_val << "\n";
            for (int v = 0; v < g.n; ++v) wf << v << " " << res.coloring[v] << "\n";
            wf.close();
        }
        return 0;
    }

    if (mode == "exact") {
        int lo = (k_min > 0) ? max(k_min, lb) : lb;
        int hi = (k_max > 0) ? k_max : g.n;
        int cur = lo;
        while (cur <= hi) {
            string cnf_p = out_dir + "/" + safe_name + "_k" + to_string(cur) + ".cnf";
            auto res = solve_harmonious_sat(g, g2, clq, cur, solver, timeout, cnf_p, "", !no_staircase);
            cout << "  k=" << cur << " -> " << res.status
                 << " (vars=" << res.vars << ", clauses=" << res.clauses
                 << ", " << fixed << setprecision(3) << res.seconds << "s)\n" << flush;
            if (res.status == "SAT") {
                cout << "RESULT " << g.name << " EXACT=" << cur << "\n";
                if (!witness_file.empty()) {
                    ofstream wf(witness_file);
                    wf << "# Graph: " << g.name << " |V|=" << g.n << " |E|=" << m << " k=" << cur << "\n";
                    wf << "n " << g.n << "\n";
                    wf << "k " << cur << "\n";
                    for (int v = 0; v < g.n; ++v) wf << v << " " << res.coloring[v] << "\n";
                    wf.close();
                }
                break;
            } else if (res.status == "TIMEOUT") {
                cout << "RESULT " << g.name << " TIMEOUT at k=" << cur << "\n";
                break;
            }
            cur++;
        }
    } else if (mode == "down") {
        int lo = (k_min > 0) ? max(k_min, lb) : lb;
        int hi = (k_max > 0) ? k_max : g.n;
        int cur = hi;
        int best_sat = -1;
        while (cur >= lo) {
            string cnf_p = out_dir + "/" + safe_name + "_k" + to_string(cur) + ".cnf";
            auto res = solve_harmonious_sat(g, g2, clq, cur, solver, timeout, cnf_p, "", !no_staircase);
            cout << "  k=" << cur << " -> " << res.status
                 << " (vars=" << res.vars << ", clauses=" << res.clauses
                 << ", " << fixed << setprecision(3) << res.seconds << "s)\n" << flush;
            if (res.status == "SAT") {
                best_sat = cur;
                if (!witness_file.empty()) {
                    ofstream wf(witness_file);
                    wf << "# Graph: " << g.name << " |V|=" << g.n << " |E|=" << m << " k=" << cur << "\n";
                    wf << "n " << g.n << "\n";
                    wf << "k " << cur << "\n";
                    for (int v = 0; v < g.n; ++v) wf << v << " " << res.coloring[v] << "\n";
                    wf.close();
                }
                cur--;
            } else if (res.status == "UNSAT") {
                cout << "RESULT " << g.name << " EXACT=" << best_sat << " (LB=" << (cur+1) << ")\n";
                break;
            } else {
                cout << "RESULT " << g.name << " BEST_UB=" << best_sat << " TIMEOUT at k=" << cur << "\n";
                break;
            }
        }
    }
    return 0;
}
