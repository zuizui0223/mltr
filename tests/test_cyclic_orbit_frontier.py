"""Finite exact comparisons of multi-orbit SCC counting against full closure."""
from __future__ import annotations

from collections import Counter
from itertools import product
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


def edge(u, v, pullback):
    return WalkEdge(u, v, tuple((x, y) for y, x in enumerate(pullback)))


def symmetric_loops(v, n):
    return [edge(v, v, tuple((i+1)%n for i in range(n))),
            edge(v, v, (1,0,*range(2,n)) if n>1 else (0,))]


def explicit_orbit(seed, generators):
    seen = {seed}
    pending = [seed]
    for c in pending:
        for p in generators:
            d = tuple(c[j] for j in p)
            if d not in seen:
                seen.add(d)
                pending.append(d)
    return seen


def all_total(n):
    pairs = tuple(product(range(n), repeat=2))
    for mask in range(1, 1 << len(pairs)):
        rel = tuple(p for i,p in enumerate(pairs) if mask & (1 << i))
        if {x for x,y in rel} == {y for x,y in rel} == set(range(n)):
            yield rel


@unittest.skipUnless(HAS_GROUPS, "optional SymPy 1.14.0 backend")
class FrontierTests(unittest.TestCase):
    def compare(self, sizes, root, labels, edges, terminal):
        old = audit_walk_history(sizes, root, labels, edges)
        if old.conflict_witness(terminal) is not None:
            with self.assertRaisesRegex(ValueError, "conflicting terminal"):
                count_history_frontier(sizes, root, labels, edges, terminal)
            return
        actual = count_history_frontier(sizes, root, labels, edges, terminal)
        self.assertEqual(actual.minimum_modes, old.minimum_modes_at(terminal))
        for stage,n in actual.counts_by_stage.items():
            self.assertEqual(n, old.minimum_modes_at(stage))
        for component in actual.components:
            seen = set()
            for rep in component.orbit_representatives:
                self.assertEqual(rep.size*rep.stabilizer_order, component.group_order)
                orbit = explicit_orbit(rep.coloring, component.generators)
                self.assertEqual(len(orbit),rep.size)
                self.assertTrue(seen.isdisjoint(orbit))
                seen.update(orbit)
            self.assertEqual(len(seen),component.mode_count)
        return actual

    def test_transporter_matches_independent_explicit_orbit_700_cases(self):
        rng = random.Random(50)
        cases = 0
        for n in range(1,8):
            for j in range(100):
                gens = [tuple(rng.sample(range(n),n)) for _ in range(1+j%3)]
                c = tuple(rng.randrange(3) for _ in range(n))
                d = tuple(rng.sample(c,n))
                engine = ColoringTransporter(n,gens)
                p = engine.find(c,d)
                self.assertEqual(p is not None,d in explicit_orbit(c,gens))
                if p is not None:
                    self.assertEqual(tuple(c[i] for i in p),d)
                cases += 1
        self.assertEqual(cases,700)

    def test_distinct_ingress_maps_merge_only_within_same_orbit(self):
        edges=[edge("r","t",(0,1,2)),edge("r","t",(1,2,0)),
               edge("r","t",(1,0,2)),edge("t","t",(1,2,0))]
        a=self.compare({"r":3,"t":3},"r",(0,1,2),edges,"t")
        self.assertEqual(a.minimum_modes,6)
        self.assertEqual([x.size for x in a.components[-1].orbit_representatives],[3,3])
        self.assertEqual(a.expanded_source_colorings,0)

    def test_unequal_fiber_expansion_changes_histogram_and_requires_fallback(self):
        edges=[edge("r","r",(1,0)),edge("r","t",(0,0,1)),*symmetric_loops("t",3)]
        a=self.compare({"r":2,"t":3},"r",(0,1),edges,"t")
        self.assertEqual(a.minimum_modes,6)
        self.assertEqual(a.expanded_edges,(1,))
        self.assertEqual(a.expanded_source_colorings,2)
        self.assertEqual(sorted(o.size for o in a.components[-1].orbit_representatives),[3,3])
        with self.assertRaisesRegex(ExpansionLimitExceeded,"exact count unavailable"):
            count_history_frontier({"r":2,"t":3},"r",(0,1),edges,"t",max_expanded=1)

    def test_nonliftable_equal_degree_edge_into_trivial_group(self):
        edges=[edge("r","r",(1,2,0)),edge("r","t",(0,1,2))]
        a=self.compare({"r":3,"t":3},"r",(0,1,2),edges,"t")
        self.assertEqual(a.minimum_modes,3)
        self.assertEqual(a.expanded_source_colorings,3)
        self.assertEqual(len(a.components[-1].orbit_representatives),3)

    def test_two_nonnested_liftable_edges_keep_two_orbits(self):
        edges=[edge("r","r",(1,0)),edge("r","t",(0,0,1,1)),
               edge("r","t",(0,1,0,1)),edge("t","t",(2,3,0,1)),
               edge("t","t",(1,0,3,2))]
        a=self.compare({"r":2,"t":4},"r",(0,1),edges,"t")
        self.assertEqual(a.minimum_modes,4)
        self.assertEqual(a.liftable_edges,(1,2))
        self.assertEqual(a.expanded_source_colorings,0)
        self.assertEqual(a.components[-1].profile_degree,4)
        self.assertEqual(sorted(o.size for o in a.components[-1].orbit_representatives),[2,2])

    def test_large_liftable_orbit_never_expanded(self):
        n=32
        edges=[*symmetric_loops("r",n),edge("r","t",tuple(range(n))),
               *symmetric_loops("t",n)]
        with patch("ext_transport.cyclic_orbit_frontier._expand_orbit",
                   side_effect=AssertionError("must not expand upstream orbit")):
            a=count_history_frontier({"r":n,"t":n},"r",(0,)*16+(1,)*16,
                                     edges,"t",max_expanded=0)
        self.assertEqual(a.counts_by_stage,{"r":601080390,"t":601080390})
        self.assertEqual(a.liftable_edges,(2,))
        self.assertEqual(a.expanded_source_colorings,0)
        self.assertEqual(len(a.components[-1].orbit_representatives),1)

    def test_conflict_on_unrelated_branch_and_unreachable_terminal(self):
        sizes={"r":2,"good":2,"bad":1,"u":1}
        edges=[edge("r","good",(0,1)),WalkEdge("r","bad",((0,0),(1,0)))]
        a=count_history_frontier(sizes,"r",(0,1),edges,"good")
        self.assertEqual(a.counts_by_stage,{"r":1,"good":1})
        with self.assertRaisesRegex(ValueError,"conflicting terminal"):
            count_history_frontier(sizes,"r",(0,1),edges,"bad")
        with self.assertRaisesRegex(ValueError,"unreachable"):
            count_history_frontier(sizes,"r",(0,1),edges,"u")

    def test_343_cyclic_two_stage_graphs(self):
        cases=0
        for f,b,l in product(tuple(all_total(2)),repeat=3):
            edges=[WalkEdge("r","t",f),WalkEdge("t","r",b),WalkEdge("t","t",l)]
            self.compare({"r":2,"t":2},"r",(0,1),edges,"t")
            cases+=1
        self.assertEqual(cases,343)

    def test_120_seeded_multiple_component_graphs(self):
        rng=random.Random(20261202)
        for j in range(120):
            n=2+j%3
            m=n+j%2
            sizes={"r":n,"s":n,"t":m,"u":m}
            edges=[]
            for a,b,k in (("r","s",n),("s","r",n),("t","u",m),("u","t",m),
                          ("r","r",n),("u","u",m)):
                edges.append(edge(a,b,tuple(rng.sample(range(k),k))))
            for a,b in (("r","t"),("s","u"),("s","t")):
                p=list(range(n))+[rng.randrange(n) for _ in range(m-n)]
                rng.shuffle(p)
                edges.append(edge(a,b,tuple(p)))
            initial=tuple(i%2 for i in range(n))
            self.compare(sizes,"r",initial,edges,"u")

    def test_root_only_count_and_budget_validation(self):
        a=count_history_frontier({"r":1},"r",(0,),[],"r",max_expanded=0)
        self.assertEqual(a.minimum_modes,1)
        for bad in (-1,True,1.5):
            with self.assertRaisesRegex(ValueError,"max_expanded"):
                count_history_frontier({"r":1},"r",(0,),[],"r",max_expanded=bad)


if __name__ == "__main__":
    unittest.main()
