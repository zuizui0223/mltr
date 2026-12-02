"""Exact partial-lift subgroup and double-coset checks."""
from __future__ import annotations

import itertools
import math
import random
import unittest
from unittest.mock import patch

try:
    import sympy
    HAS_GROUPS = sympy.__version__ == "1.14.0"
except ImportError:
    HAS_GROUPS = False

from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_orbit_frontier import (
    ColoringTransporter, ExpansionLimitExceeded, count_history_frontier,
)
from ext_transport.cyclic_partial_lifts import liftable_subgroup, double_coset_seeds


def edge(u, v, psi):
    return WalkEdge(u, v, tuple((x, y) for y, x in enumerate(psi)))


def compose(a, b):
    return tuple(a[j] for j in b)


def closure(initial, gens):
    seen = {initial}
    pending = [initial]
    for x in pending:
        for g in gens:
            y = compose(x, g)
            if y not in seen:
                seen.add(y)
                pending.append(y)
    return seen


def symmetric(v, n):
    return [edge(v, v, tuple((i + 1) % n for i in range(n))),
            edge(v, v, (1, 0, *range(2, n)) if n > 1 else (0,))]


@unittest.skipUnless(HAS_GROUPS, "optional SymPy 1.14.0 backend")
class PartialLiftTests(unittest.TestCase):
    def test_240_exact_lift_subgroups_and_double_cosets(self):
        rng = random.Random(20261202)
        for trial in range(240):
            n = 1 + trial % 5
            m = n + trial % 3
            sg = [tuple(rng.sample(range(n), n)) for _ in range(1 + trial % 2)]
            dg = [tuple(rng.sample(range(m), m)) for _ in range(1 + trial % 3)]
            p = list(range(n)) + [rng.randrange(n) for _ in range(m-n)]
            rng.shuffle(p)
            psi = tuple(p)
            G = closure(tuple(range(n)), sg)
            D = closure(tuple(range(m)), dg)
            # Independent exhaustive definition of K, not source subgroup search.
            rhs = {compose(psi, t) for t in D}
            expected = {g for g in G if compose(g, psi) in rhs}
            source = ColoringTransporter(n, sg)
            target = ColoringTransporter(m, dg)
            K = liftable_subgroup(source, target, psi)
            actual = closure(tuple(range(n)), K.generators)
            self.assertEqual(actual, expected)
            c = tuple(rng.randrange(3) for _ in range(n))
            X = {compose(c, g) for g in G}
            seeds = double_coset_seeds(source, K, c, len(X), max_cosets=len(G))
            # All output reps lie in X; their K-orbits partition X.
            seen = set()
            for rep in seeds.colorings:
                orbit = {compose(rep, k) for k in expected}
                self.assertTrue(seen.isdisjoint(orbit))
                seen.update(orbit)
            self.assertEqual(seen, X)
            self.assertEqual(seeds.cosets_examined, len(G)//len(expected))

    def test_large_nonliftable_transfer_uses_two_seeds_not_601m_colorings(self):
        n = 32
        psi = (0, 0, *range(1, n))
        edges = [*symmetric("r", n), edge("r", "t", psi), *symmetric("t", n+1)]
        stages = {"r": n, "t": n+1}
        colors = (0,)*16 + (1,)*16
        with self.assertRaises(ExpansionLimitExceeded):
            count_history_frontier(stages, "r", colors, edges, "t", max_expanded=0)
        with patch("ext_transport.cyclic_orbit_frontier._expand_orbit",
                   side_effect=AssertionError("source coloring expansion forbidden")):
            a = count_history_frontier(stages, "r", colors, edges, "t",
                                       max_expanded=0, partial_lifts=True, max_cosets=32)
        self.assertEqual(a.counts_by_stage, {"r": math.comb(32,16),
                                            "t": 2*math.comb(33,16)})
        self.assertEqual(a.partial_lift_edges, (2,))
        self.assertEqual(a.partial_lift_cosets, 32)
        self.assertEqual(a.partial_lift_seeds, 2)
        self.assertEqual(a.expanded_source_colorings, 0)
        self.assertEqual(a.partial_lift_audit,
                         ((2, math.factorial(32), math.factorial(31),
                           math.comb(32,16), 32, 2),))
        self.assertEqual(len(a.components[-1].orbit_representatives), 2)
        with self.assertRaises(ExpansionLimitExceeded):
            count_history_frontier(stages, "r", colors, edges, "t",
                                   max_expanded=0, partial_lifts=True, max_cosets=31)

    def test_partial_path_matches_full_closure_for_120_multicomponent_graphs(self):
        rng = random.Random(602)
        for j in range(120):
            n = 2+j%4
            m = n+j%3
            edges = [edge("r","r",tuple(rng.sample(range(n),n))) for _ in range(2)]
            edges += [edge("t","t",tuple(rng.sample(range(m),m))) for _ in range(2)]
            for _ in range(2):
                p = list(range(n))+[rng.randrange(n) for _ in range(m-n)]
                rng.shuffle(p)
                edges.append(edge("r","t",tuple(p)))
            labels = tuple(i%2 for i in range(n))
            sizes = {"r":n,"t":m}
            old = audit_walk_history(sizes,"r",labels,edges)
            a = count_history_frontier(sizes,"r",labels,edges,"t",partial_lifts=True)
            self.assertEqual(a.counts_by_stage, {v:old.minimum_modes_at(v) for v in sizes})

    def test_coset_budget_falls_back_to_original_when_affordable(self):
        edges = [*symmetric("r",4),edge("r","t",(0,0,1,2,3)),*symmetric("t",5)]
        args = ({"r":4,"t":5},"r",(0,0,1,1),edges,"t")
        old = count_history_frontier(*args)
        a = count_history_frontier(*args,partial_lifts=True,max_cosets=0,max_expanded=6)
        b = count_history_frontier(*args,partial_lifts=True,max_cosets=4,max_expanded=0)
        self.assertEqual(old.minimum_modes, a.minimum_modes)
        self.assertEqual(a.minimum_modes, b.minimum_modes)
        self.assertEqual(a.expanded_source_colorings, 6)
        self.assertEqual(b.expanded_source_colorings, 0)
        self.assertEqual(b.partial_lift_cosets,4)
        self.assertEqual(b.partial_lift_seeds,2)

    def test_invalid_pullback_and_budgets_fail_closed(self):
        G = ColoringTransporter(2, [(1,0)])
        D = ColoringTransporter(3, [(1,0,2)])
        for psi in ((0,0,0),(0,1),(0,1,2),(True,0,1)):
            with self.assertRaisesRegex(ValueError,"onto"):
                liftable_subgroup(G,D,psi)
        K = liftable_subgroup(G,D,(0,0,1))
        with self.assertRaisesRegex(ValueError,"coset budget"):
            double_coset_seeds(G,K,(0,1),2,max_cosets=0)
        with self.assertRaisesRegex(ValueError,"max_cosets"):
            count_history_frontier({"r":1},"r",(0,),[],"r",max_cosets=-1)
        with self.assertRaisesRegex(ValueError,"partial_lifts"):
            count_history_frontier({"r":1},"r",(0,),[],"r",partial_lifts=1)


if __name__ == "__main__":
    unittest.main()
