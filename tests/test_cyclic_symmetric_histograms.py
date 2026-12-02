"""Histogram support: independent enumeration and large exact frontier checks."""
from __future__ import annotations

from collections import Counter
import itertools
import math
import random
import unittest
from unittest.mock import patch

from ext_transport.cyclic_symmetric_histograms import (
    HistogramBudgetExceeded, weighted_histogram_support,
)
from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_orbit_frontier import (
    ExpansionLimitExceeded, count_history_frontier,
)

try:
    import sympy
    HAS_GROUPS = sympy.__version__ == "1.14.0"
except ImportError:
    HAS_GROUPS = False


def edge(u, v, psi):
    return WalkEdge(u, v, tuple((x, y) for y, x in enumerate(psi)))


def symmetric(v, n):
    return [edge(v, v, tuple((i+1) % n for i in range(n))),
            edge(v, v, (1,0,*range(2,n)) if n>1 else (0,))]


def explicit_histograms(c, psi):
    labels = sorted(set(c))
    return {
        tuple(Counter(p[j] for j in psi)[label] for label in labels)
        for p in set(itertools.permutations(c))
    }


class HistogramTests(unittest.TestCase):
    def test_300_small_histogram_supports_against_permutations(self):
        rng = random.Random(20261203)
        for trial in range(300):
            n = 1 + trial % 7
            c = tuple(rng.randrange(1, 5) for _ in range(n))
            psi = list(range(n)) + [rng.randrange(n) for _ in range(trial % 5)]
            rng.shuffle(psi)
            x = weighted_histogram_support(c, psi)
            expected = explicit_histograms(c, psi)
            self.assertEqual({s.histogram for s in x.seeds}, expected)
            self.assertEqual(len(x.seeds), len(expected))
            self.assertEqual(x.source_mode_count, len(set(itertools.permutations(c))))
            self.assertEqual(x.target_mode_count, sum(
                math.factorial(len(psi)) // math.prod(math.factorial(k) for k in z)
                for z in expected
            ))
            for s in x.seeds:
                self.assertEqual(Counter(s.source_coloring), Counter(c))
                self.assertEqual(s.target_coloring, tuple(s.source_coloring[i] for i in psi))
            self.assertEqual(x.layer_state_counts[-1], len(expected))

    def test_different_fiber_tables_can_have_identical_histogram(self):
        # Weights 1,2,3,4. Choosing two zeros gives six subsets but
        # the totals 1+4 and 2+3 coincide, hence just five target orbits.
        psi = tuple(i for i in range(4) for _ in range(i+1))
        a = weighted_histogram_support((0,0,1,1), psi)
        self.assertEqual([s.histogram[0] for s in a.seeds], [3,4,5,6,7])
        self.assertEqual(a.source_mode_count, 6)
        self.assertEqual(a.target_mode_count, sum(math.comb(10,k) for k in range(3,8)))

    def test_large_balanced_fibers_without_group_backend(self):
        n = 64
        psi = tuple(i for i in range(n) for _ in range(1 if i<32 else 2))
        a = weighted_histogram_support((0,)*32+(1,)*32, psi)
        self.assertEqual(a.source_mode_count, math.comb(64,32))
        self.assertEqual(len(a.seeds), 33)
        self.assertEqual(a.target_mode_count, sum(math.comb(96,k) for k in range(32,65)))
        self.assertLess(a.transition_attempts, 100_000)
        self.assertEqual(a.layer_state_counts[-1],33)

    def test_budget_exact_boundary_and_invalid_inputs(self):
        c,psi=(0,0,1,1),(0,1,2,3,3)
        a=weighted_histogram_support(c,psi)
        self.assertEqual(a,weighted_histogram_support(c,psi,max_transitions=a.transition_attempts))
        with self.assertRaises(HistogramBudgetExceeded):
            weighted_histogram_support(c,psi,max_transitions=a.transition_attempts-1)
        for bad in (-1, True, 0.5):
            with self.assertRaises(ValueError):
                weighted_histogram_support(c,psi,max_transitions=bad)
        for bad in ((0,1),(0,1,2,4),(True,0,1,2,3)):
            with self.assertRaisesRegex(ValueError,"onto"):
                weighted_histogram_support(c,bad)
        for bad in ((),(False,),(-1,)):
            with self.assertRaisesRegex(ValueError,"coloring"):
                weighted_histogram_support(bad,psi)


@unittest.skipUnless(HAS_GROUPS, "optional SymPy 1.14.0 backend")
class SymmetricFrontierTests(unittest.TestCase):
    def test_32_to_48_skips_even_601m_cosets(self):
        n=32
        c=(0,)*16+(1,)*16
        psi=tuple(i for i in range(n) for _ in range(1 if i<16 else 2))
        edges=[*symmetric("r",n),edge("r","t",psi),*symmetric("t",48)]
        args=({"r":n,"t":48},"r",c,edges,"t")
        # Neither original fallback nor 100k-coset budget can handle this edge.
        with self.assertRaises(ExpansionLimitExceeded):
            count_history_frontier(*args,max_expanded=0,partial_lifts=True,max_cosets=100_000)
        with patch("ext_transport.cyclic_orbit_frontier._expand_orbit",
                   side_effect=AssertionError("source expansion forbidden")), \
             patch("ext_transport.cyclic_partial_lifts.double_coset_seeds",
                   side_effect=AssertionError("coset enumeration forbidden")):
            a=count_history_frontier(*args,max_expanded=0,partial_lifts=True,
                                     max_cosets=0,symmetric_dp=True)
        self.assertEqual(a.counts_by_stage,{"r":math.comb(32,16),
                                           "t":sum(math.comb(48,k) for k in range(16,33))})
        self.assertEqual(a.symmetric_dp_edges,(2,))
        self.assertEqual(a.symmetric_dp_seeds,17)
        self.assertEqual(a.partial_lift_cosets,0)
        self.assertEqual(a.expanded_source_colorings,0)
        self.assertEqual(len(a.components[-1].orbit_representatives),17)
        direct=weighted_histogram_support(c,psi)
        self.assertEqual(a.symmetric_dp_transitions,direct.transition_attempts)
        self.assertEqual(a.symmetric_dp_audit,((2,math.comb(32,16),
            direct.transition_attempts,sum(direct.layer_state_counts),17),))
        with self.assertRaisesRegex(ExpansionLimitExceeded,"transition budget"):
            count_history_frontier(*args,max_expanded=0,symmetric_dp=True,
                                   max_dp_transitions=direct.transition_attempts-1)

    def test_multiple_ingress_histogram_union_and_subsequent_transfer(self):
        # Both incoming routes can reach the same receiving histogram.
        # The next stage has a proper subgroup, so the general fallback remains
        # necessary; compare every relevant stage to the independent old code.
        edges=[*symmetric("r",4),
               edge("r","t",(0,0,1,2,3)),
               edge("r","t",(0,1,1,2,3)),
               *symmetric("t",5),
               edge("t","u",(0,1,2,3,4)),
               edge("u","u",(1,2,3,4,0))]
        sizes={"r":4,"t":5,"u":5};c=(0,0,1,1)
        args=(sizes,"r",c,edges,"u")
        old=audit_walk_history(sizes,"r",c,edges)
        a=count_history_frontier(*args,symmetric_dp=True)
        self.assertEqual(a.counts_by_stage,{v:old.minimum_modes_at(v) for v in sizes})
        self.assertEqual(a.symmetric_dp_edges,(2,3))
        self.assertEqual(a.symmetric_dp_seeds,4)
        self.assertEqual(len(a.components[1].orbit_representatives),2)
        self.assertIn(6,a.expanded_edges)
        self.assertEqual(a.minimum_modes,20)

    def test_80_seeded_two_component_graphs(self):
        rng=random.Random(20261203)
        for trial in range(80):
            n=2+trial%5;m=n+trial%3
            c=tuple(i%(2+trial%2) for i in range(n))
            edges=[*symmetric("r",n),*symmetric("t",m)]
            for _ in range(2):
                p=list(range(n))+[rng.randrange(n) for _ in range(m-n)]
                rng.shuffle(p);edges.append(edge("r","t",tuple(p)))
            sizes={"r":n,"t":m}
            old=audit_walk_history(sizes,"r",c,edges)
            a=count_history_frontier(sizes,"r",c,edges,"t",
                                     symmetric_dp=True,max_expanded=0,max_cosets=0)
            self.assertEqual(a.counts_by_stage,{v:old.minimum_modes_at(v) for v in sizes})

    def test_opt_in_validation(self):
        args=({"r":1},"r",(0,),[],"r")
        with self.assertRaisesRegex(ValueError,"symmetric_dp"):
            count_history_frontier(*args,symmetric_dp=1)
        with self.assertRaisesRegex(ValueError,"max_dp_transitions"):
            count_history_frontier(*args,max_dp_transitions=-1)


if __name__ == "__main__":
    unittest.main()
