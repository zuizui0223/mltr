"""Independent small orbit checks and exact large symmetric-product witnesses."""
from __future__ import annotations

from collections import Counter
import itertools
import math
import random
import unittest
from unittest.mock import patch

from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_block_histograms import (
    HistogramBudgetExceeded, block_histogram_support, block_histogram,
)
from ext_transport.cyclic_orbit_frontier import (
    ColoringTransporter, ExpansionLimitExceeded, count_history_frontier,
)

try:
    import sympy
    HAS_GROUPS = sympy.__version__ == "1.14.0"
except ImportError:
    HAS_GROUPS = False


def partitions(n, rng):
    groups = []
    for i in rng.sample(range(n), n):
        if not groups or rng.randrange(3) == 0:
            groups.append([i])
        else:
            groups[rng.randrange(len(groups))].append(i)
    return tuple(tuple(g) for g in groups)


def explicit_orbit(c, blocks):
    """Independent enumeration of all permutations inside supplied blocks."""
    choices = [set(itertools.permutations(c[i] for i in b)) for b in blocks]
    for selection in itertools.product(*choices):
        row = list(c)
        for b, values in zip(blocks, selection):
            for i, value in zip(b, values):
                row[i] = value
        yield tuple(row)


def signature(c, blocks, labels):
    return tuple(tuple(sum(c[i] == l for i in b) for l in labels) for b in blocks)


def edge(u, v, psi):
    return WalkEdge(u, v, tuple((x, y) for y, x in enumerate(psi)))


def symmetric_loops(v, blocks):
    n = sum(map(len, blocks))
    edges = []
    for b in blocks:
        # A cycle and transposition generate each independent block.
        if len(b) > 1:
            p = list(range(n))
            for x,y in zip(b, b[1:]+b[:1]):
                p[x] = y
            edges.append(edge(v,v,tuple(p)))
            p = list(range(n)); p[b[0]], p[b[1]] = p[b[1]], p[b[0]]
            edges.append(edge(v,v,tuple(p)))
    return edges


class BlockHistogramTests(unittest.TestCase):
    def test_240_small_exact_joint_histograms(self):
        rng = random.Random(20261203)
        for trial in range(240):
            n = 1 + trial % 7
            m = n + trial % 4
            c = tuple(rng.randrange(1, 5) for _ in range(n))
            psi = list(range(n)) + [rng.randrange(n) for _ in range(m-n)]
            rng.shuffle(psi)
            sb,tb = partitions(n,rng),partitions(m,rng)
            labels = tuple(sorted(set(c)))
            a = block_histogram_support(c,psi,sb,tb)
            source = set(explicit_orbit(c,sb))
            expected = {signature(tuple(row[i] for i in psi),tb,labels)
                        for row in source}
            self.assertEqual({s.histogram for s in a.seeds},expected)
            self.assertEqual(a.source_mode_count,len(source))
            self.assertEqual(a.target_mode_count,sum(
                math.prod(math.factorial(sum(r)) //
                          math.prod(math.factorial(x) for x in r) for r in z)
                for z in expected
            ))
            for s in a.seeds:
                self.assertIn(s.source_coloring,source)
                self.assertEqual(s.target_coloring,tuple(s.source_coloring[i] for i in psi))
                self.assertEqual(signature(s.target_coloring,tb,labels),s.histogram)
            self.assertEqual(a.layer_state_counts[-1],len(expected))

    def test_cross_block_weights_preserve_joint_constraints(self):
        # Each receiving block sees the SAME upstream position. Marginally
        # each block allows either label, but independent marginals invent
        # combinations that no source assignment produces.
        c = (0,1)
        psi = (0,0,1,0,1,1)
        sb,tb = ((0,1),),((0,1),(2,3),(4,5))
        a = block_histogram_support(c,psi,sb,tb)
        self.assertEqual({s.histogram for s in a.seeds},
                         {((2,0),(1,1),(0,2)),((0,2),(1,1),(2,0))})
        self.assertEqual(a.fiber_weights,((2,1,0),(0,1,2)))
        self.assertEqual(a.target_mode_count,4)
        self.assertEqual(len({tuple(map(sum,zip(*s.histogram))) for s in a.seeds}),1)

    def test_local_source_block_capacities_not_global_only(self):
        a = block_histogram_support((0,0,1,1),(0,1,2,3),
                                     ((0,1),(2,3)),((0,1,2,3),))
        self.assertEqual(a.source_mode_count,1)
        self.assertEqual(len(a.seeds),1)
        self.assertEqual(a.target_mode_count,6)
        self.assertEqual(a.seeds[0].source_coloring,(0,0,1,1))

    def test_budget_and_invalid_partitions(self):
        args=((0,1,0),(0,1,0,2),((0,1),(2,)),((0,2),(1,3)))
        a=block_histogram_support(*args)
        self.assertEqual(a,block_histogram_support(*args,max_transitions=a.transition_attempts))
        with self.assertRaises(HistogramBudgetExceeded):
            block_histogram_support(*args,max_transitions=a.transition_attempts-1)
        for bad in ((),((0,1),(1,2)),((0,1),),((True,0,2),),((0,1,2,3),),((0,1,2),())):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,"partition"):
                block_histogram_support(args[0],args[1],bad,args[3])
        for bad in (((0,1,2),),((0,1),(1,2,3))):
            with self.assertRaisesRegex(ValueError,"partition"):
                block_histogram_support(args[0],args[1],args[2],bad)
        with self.assertRaisesRegex(ValueError,"onto"):
            block_histogram_support(args[0],(0,1,0),args[2],((0,1,2),))


@unittest.skipUnless(HAS_GROUPS,"optional SymPy 1.14.0 backend")
class BlockFrontierTests(unittest.TestCase):
    def test_independent_vs_correlated_swaps(self):
        # Same point orbits, different group order. Histograms alone must
        # NOT identify two colorings under the correlated subgroup.
        independent=ColoringTransporter(4,[(1,0,2,3),(0,1,3,2)])
        coupled=ColoringTransporter(4,[(1,0,3,2)])
        self.assertEqual(independent.point_orbits,coupled.point_orbits)
        self.assertTrue(independent.is_symmetric_product)
        self.assertFalse(coupled.is_symmetric_product)
        c,d=(0,1,0,1),(1,0,0,1)
        self.assertEqual(coupled.signature(c),coupled.signature(d))
        self.assertIsNone(coupled.find(c,d))
        p=independent.find(c,d)
        self.assertEqual(tuple(c[i] for i in p),d)

    def test_large_two_functional_groups_without_cosets_or_expansion(self):
        sb=(tuple(range(16)),tuple(range(16,32)))
        tb=(tuple(range(24)),tuple(range(24,48)))
        c=(0,)*8+(1,)*8+(0,)*8+(1,)*8
        psi=tuple(i for i in range(32) for _ in range(1 if i%16<8 else 2))
        edges=[*symmetric_loops("r",sb),edge("r","t",psi),*symmetric_loops("t",tb)]
        args=({"r":32,"t":48},"r",c,edges,"t")
        with patch("ext_transport.cyclic_orbit_frontier._expand_orbit",
                   side_effect=AssertionError("source expansion forbidden")), \
             patch("ext_transport.cyclic_partial_lifts.double_coset_seeds",
                   side_effect=AssertionError("coset enumeration forbidden")):
            a=count_history_frontier(*args,block_dp=True,max_expanded=0,
                                     partial_lifts=True,max_cosets=0)
        expected_source=math.comb(16,8)**2
        expected_target=sum(math.comb(24,k) for k in range(8,17))**2
        self.assertEqual(a.counts_by_stage,{"r":expected_source,"t":expected_target})
        self.assertEqual(a.block_dp_edges,(4,))
        self.assertEqual(a.block_dp_seeds,81)
        self.assertEqual(a.expanded_source_colorings,0)
        self.assertEqual(a.partial_lift_cosets,0)
        self.assertEqual(a.symmetric_dp_transitions,0)
        direct=block_histogram_support(c,psi,sb,tb)
        self.assertEqual(a.block_dp_transitions,direct.transition_attempts)
        self.assertEqual(a.block_dp_audit,((4,expected_source,direct.transition_attempts,
                                            sum(direct.layer_state_counts),81),))
        with self.assertRaisesRegex(ExpansionLimitExceeded,"transition budget"):
            count_history_frontier(*args,block_dp=True,max_block_dp_transitions=0,
                                   max_expanded=0,max_cosets=0)

    def test_proper_groups_refuse_shortcut_on_either_end(self):
        # All root labels differ, so profile quotients retain all positions.
        edges=[edge("r","r",(1,0,3,2)),edge("r","t",(0,0,1,2,3)),
               *symmetric_loops("t",(tuple(range(5)),))]
        sizes={"r":4,"t":5}
        a=count_history_frontier(sizes,"r",(0,1,2,3),edges,"t",block_dp=True)
        self.assertEqual(a.block_dp_edges,())
        self.assertEqual(a.expanded_source_colorings,2)
        self.assertEqual(a.minimum_modes,120)
        edges=[*symmetric_loops("r",(tuple(range(4)),)),
               edge("r","t",(0,1,2,3)),edge("t","t",(1,0,3,2))]
        a=count_history_frontier({"r":4,"t":4},"r",(0,1,2,3),edges,"t",block_dp=True)
        self.assertEqual(a.block_dp_edges,())
        self.assertEqual(a.expanded_source_colorings,24)
        self.assertEqual(a.minimum_modes,24)

    def test_80_seeded_multigroup_graphs_against_full_maps(self):
        rng=random.Random(20261203)
        for trial in range(80):
            n=2+trial%5
            m=n+trial%3
            sb,tb=partitions(n,rng),partitions(m,rng)
            c=tuple(i%min(n,2+trial%2) for i in range(n))
            edges=[*symmetric_loops("r",sb),*symmetric_loops("t",tb)]
            for _ in range(2):
                p=list(range(n))+[rng.randrange(n) for _ in range(m-n)]
                rng.shuffle(p)
                edges.append(edge("r","t",tuple(p)))
            sizes={"r":n,"t":m}
            old=audit_walk_history(sizes,"r",c,edges)
            a=count_history_frontier(sizes,"r",c,edges,"t",block_dp=True)
            self.assertEqual(a.counts_by_stage,{v:old.minimum_modes_at(v) for v in sizes})

    def test_opt_in_and_priority(self):
        args=({"r":4,"t":5},"r",(0,0,1,1),
              [*symmetric_loops("r",((0,1,2,3),)),
               edge("r","t",(0,0,1,2,3)),
               *symmetric_loops("t",((0,1,2,3,4),))],"t")
        a=count_history_frontier(*args,block_dp=True,symmetric_dp=True)
        self.assertEqual(a.symmetric_dp_edges,(2,))
        self.assertEqual(a.block_dp_edges,())
        with self.assertRaisesRegex(ValueError,"block_dp"):
            count_history_frontier(*args,block_dp=1)
        with self.assertRaisesRegex(ValueError,"max_block_dp_transitions"):
            count_history_frontier(*args,max_block_dp_transitions=-1)


if __name__=="__main__":
    unittest.main()
