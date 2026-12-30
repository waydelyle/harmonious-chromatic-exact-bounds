// Standalone zero-dependency C++20 ASCII DRAT proof checker (RUP + RAT + deletion).
// Independently verifies that a DIMACS CNF file is UNSAT according to an ASCII DRAT proof,
// checking every clause addition and deletion through the explicit empty clause to EOF
// while reporting both the first root-propagation conflict step and full proof addition count.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

using namespace std;

struct Clause {
    vector<int> lits;        // watched literals are always at [0] and [1] when size >= 2
    vector<int> key_sorted;  // canonical sorted literals for exact deletion lookup
    bool deleted = false;
};

struct DratChecker {
    int max_var = 0;
    vector<Clause> clauses;
    vector<vector<int>> watches;
    unordered_map<uint64_t, vector<int>> hash_table;

    // Permanent + temporary trail assignment: 0 = unassigned, 1 = true, -1 = false
    vector<int8_t> assign;
    vector<int> trail;
    bool permanent_unsat = false;

    inline int lit_to_idx(int lit) const {
        return (lit > 0) ? (2 * lit) : (2 * (-lit) + 1);
    }

    inline int8_t val(int lit) const {
        int v = abs(lit);
        if (v >= (int)assign.size()) return 0;
        int8_t a = assign[v];
        return (lit > 0) ? a : (int8_t)(-a);
    }

    void ensure_var(int v) {
        if (v > max_var) {
            max_var = v;
            assign.resize(max_var + 1, 0);
            watches.resize(2 * max_var + 2);
        }
    }

    static uint64_t hash_clause(const vector<int>& sorted_lits) {
        uint64_t h = 1469598103934665603ULL;
        for (int x : sorted_lits) {
            uint64_t k = (uint64_t)(uint32_t)x;
            h ^= k;
            h *= 1099511628211ULL;
        }
        return h;
    }

    bool enqueue(int lit) {
        ensure_var(abs(lit));
        int8_t v = val(lit);
        if (v == 1) return true;
        if (v == -1) return false;
        assign[abs(lit)] = (lit > 0) ? 1 : -1;
        trail.push_back(lit);
        return true;
    }

    void rollback(size_t mark) {
        while (trail.size() > mark) {
            assign[abs(trail.back())] = 0;
            trail.pop_back();
        }
    }

    bool propagate(size_t qhead) {
        while (qhead < trail.size()) {
            int p = trail[qhead++];
            int neg_p = -p;
            int widx = lit_to_idx(neg_p);
            auto& wl = watches[widx];
            size_t j = 0;
            for (size_t i = 0; i < wl.size(); ++i) {
                int cid = wl[i];
                Clause& c = clauses[cid];
                if (c.deleted) continue;
                if (c.lits[0] == neg_p) swap(c.lits[0], c.lits[1]);
                if (val(c.lits[0]) == 1) {
                    wl[j++] = cid;
                    continue;
                }
                bool found = false;
                for (size_t k = 2; k < c.lits.size(); ++k) {
                    if (val(c.lits[k]) != -1) {
                        swap(c.lits[1], c.lits[k]);
                        watches[lit_to_idx(c.lits[1])].push_back(cid);
                        found = true;
                        break;
                    }
                }
                if (found) continue;
                wl[j++] = cid;
                if (val(c.lits[0]) == -1) {
                    for (size_t k = i + 1; k < wl.size(); ++k) wl[j++] = wl[k];
                    wl.resize(j);
                    return false;
                }
                enqueue(c.lits[0]);
            }
            wl.resize(j);
        }
        return true;
    }

    void add_clause(vector<int> raw_lits, bool apply_permanent_units) {
        sort(raw_lits.begin(), raw_lits.end());
        raw_lits.erase(unique(raw_lits.begin(), raw_lits.end()), raw_lits.end());
        for (int x : raw_lits) ensure_var(abs(x));

        int cid = (int)clauses.size();
        Clause c;
        c.key_sorted = raw_lits;
        c.lits = raw_lits;
        c.deleted = false;
        clauses.push_back(std::move(c));

        uint64_t h = hash_clause(clauses[cid].key_sorted);
        hash_table[h].push_back(cid);

        Clause& cl = clauses[cid];
        if (!apply_permanent_units) {
            if (cl.lits.size() >= 2) {
                watches[lit_to_idx(cl.lits[0])].push_back(cid);
                watches[lit_to_idx(cl.lits[1])].push_back(cid);
            }
            return;
        }

        if (permanent_unsat) return;

        // Move non-false literals to front so watches are valid with respect to permanent trail
        size_t nonfalse = 0;
        bool satisfied = false;
        for (size_t i = 0; i < cl.lits.size(); ++i) {
            int8_t v = val(cl.lits[i]);
            if (v == 1) satisfied = true;
            if (v != -1) {
                swap(cl.lits[nonfalse], cl.lits[i]);
                nonfalse++;
            }
        }
        if (satisfied) return;
        if (nonfalse == 0) {
            permanent_unsat = true;
            return;
        }
        if (nonfalse == 1) {
            size_t qh = trail.size();
            if (!enqueue(cl.lits[0]) || !propagate(qh)) {
                permanent_unsat = true;
            }
            return;
        }
        // Watch two non-false literals
        watches[lit_to_idx(cl.lits[0])].push_back(cid);
        watches[lit_to_idx(cl.lits[1])].push_back(cid);
    }

    void delete_clause(vector<int> raw_lits) {
        sort(raw_lits.begin(), raw_lits.end());
        raw_lits.erase(unique(raw_lits.begin(), raw_lits.end()), raw_lits.end());
        uint64_t h = hash_clause(raw_lits);
        auto it = hash_table.find(h);
        if (it == hash_table.end()) return;
        auto& vec = it->second;
        for (size_t i = 0; i < vec.size(); ++i) {
            int cid = vec[i];
            if (!clauses[cid].deleted && clauses[cid].key_sorted == raw_lits) {
                clauses[cid].deleted = true;
                vec[i] = vec.back();
                vec.pop_back();
                return;
            }
        }
    }

    bool seed_units() {
        for (const auto& c : clauses) {
            if (c.deleted) continue;
            if (c.lits.empty()) { permanent_unsat = true; return false; }
            if (c.lits.size() == 1) {
                if (!enqueue(c.lits[0])) { permanent_unsat = true; return false; }
            }
        }
        if (!propagate(0)) { permanent_unsat = true; return false; }
        return true;
    }

    bool is_rup(const vector<int>& lits) {
        if (permanent_unsat) return true;
        size_t mark = trail.size();
        for (int lit : lits) {
            if (!enqueue(-lit)) {
                rollback(mark);
                return true;
            }
        }
        bool ok = propagate(mark);
        rollback(mark);
        return !ok;
    }

    bool is_rat(const vector<int>& lits) {
        if (permanent_unsat) return true;
        if (lits.empty()) return false;
        int pivot = lits[0];
        int neg_pivot = -pivot;
        size_t base_mark = trail.size();
        for (int lit : lits) {
            if (!enqueue(-lit)) {
                rollback(base_mark);
                return true;
            }
        }
        if (!propagate(base_mark)) {
            rollback(base_mark);
            return true;
        }
        size_t mid_mark = trail.size();

        for (size_t cid = 0; cid < clauses.size(); ++cid) {
            const Clause& d = clauses[cid];
            if (d.deleted) continue;
            bool has_neg = false;
            for (int x : d.lits) if (x == neg_pivot) { has_neg = true; break; }
            if (!has_neg) continue;

            bool conflict = false;
            for (int x : d.lits) {
                if (x == neg_pivot) continue;
                if (!enqueue(-x)) { conflict = true; break; }
            }
            if (!conflict) {
                if (!propagate(mid_mark)) conflict = true;
            }
            rollback(mid_mark);
            if (!conflict) {
                rollback(base_mark);
                return false;
            }
        }
        rollback(base_mark);
        return true;
    }
};

int main(int argc, char** argv) {
    if (argc != 3) {
        cerr << "Usage: verify_drat <cnf_file> <drat_file>\n";
        return 2;
    }
    ifstream cnf(argv[1]);
    if (!cnf) { cerr << "ERROR: cannot open CNF " << argv[1] << "\n"; return 2; }

    DratChecker chk;
    string line;
    int orig_clauses = 0;
    while (getline(cnf, line)) {
        if (line.empty() || line[0] == 'c' || line[0] == 'p') continue;
        istringstream iss(line);
        vector<int> cl;
        int lit;
        while (iss >> lit) {
            if (lit == 0) {
                chk.add_clause(cl, false);
                orig_clauses++;
                cl.clear();
            } else {
                cl.push_back(lit);
            }
        }
    }
    cnf.close();

    if (!chk.seed_units()) {
        cout << "DRAT VERIFIED UNSAT (unit propagation on original CNF derives empty clause; "
             << orig_clauses << " clauses)\n";
        return 0;
    }

    ifstream drat(argv[2]);
    if (!drat) { cerr << "ERROR: cannot open DRAT " << argv[2] << "\n"; return 2; }

    long long added = 0, deleted = 0, rat_steps = 0;
    long long first_root_conflict = -1;
    bool derived_empty = false;

    while (getline(drat, line)) {
        if (line.empty() || line[0] == 'c') continue;
        istringstream iss(line);
        string tok;
        if (!(iss >> tok)) continue;
        if (tok == "d") {
            vector<int> cl;
            int lit;
            while (iss >> lit && lit != 0) cl.push_back(lit);
            chk.delete_clause(cl);
            deleted++;
        } else {
            vector<int> cl;
            int first = stoi(tok);
            if (first != 0) {
                cl.push_back(first);
                int lit;
                while (iss >> lit && lit != 0) cl.push_back(lit);
            }
            if (cl.empty()) {
                if (!chk.is_rup(cl)) {
                    cerr << "DRAT FAILURE: empty clause is NOT RUP at step " << added << "\n";
                    return 1;
                }
                added++;
                if (first_root_conflict < 0) first_root_conflict = added;
                derived_empty = true;
                continue;
            }
            bool ok = chk.is_rup(cl);
            if (!ok) {
                ok = chk.is_rat(cl);
                if (ok) rat_steps++;
            }
            if (!ok) {
                cerr << "DRAT FAILURE: clause at step " << added << " is neither RUP nor RAT!\n";
                return 1;
            }
            chk.add_clause(cl, true);
            added++;
            if (chk.permanent_unsat && first_root_conflict < 0) {
                first_root_conflict = added;
            }
        }
    }

    if (!derived_empty) {
        cerr << "DRAT FAILURE: proof ended without deriving explicit empty clause!\n";
        return 1;
    }

    cout << "DRAT VERIFIED UNSAT: orig_clauses=" << orig_clauses
         << " root_conflict_step=" << first_root_conflict
         << " full_added=" << added << " (RAT=" << rat_steps << ")"
         << " proof_deleted=" << deleted << "\n";
    return 0;
}
