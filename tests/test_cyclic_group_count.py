"""Group-count companion: independent small orbit and full-map comparisons."""
from __future__ import annotations

from collections import Counter
import itertools
import math
import random
import unittest
from unittest.mock import patch

from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_group_count import (
    count_coloring_orbit, count_root_history_modes, root_loop_presentation,
)

try:
    import sympy
    HAS_GROUPS = sympy.__version__ == "1.14.0"
except ImportError:
    HAS_GROUPS = False


def perm_edge(u, v, p):
    # A forward state permutation. Pullback is its inverse.
    return WalkEdge(u, v, tuple(enumerate(p)))


def permutation_family(n):
    return [perm_edge("r", "r", tuple((i+1) % n for i in range(n))),
            perm_edge("r", "r", (1, 0, *range(2,n)) if n > 1 else (0,))]


def direct_orbit(coloring, generators):
    """Independent explicit coloring closure, ONLY for small tests."""
    seen = {coloring}
    pending = [coloring]
    for c in pending:
        for g in generators:
            nxt = tuple(c[i] for i in g)
            if nxt not in seen:
                seen.add(nxt)
                pending.append(nxt)
    return seen


def total_relations(n):
    pairs = tuple(itertools.product(range(n), repeat=2))
    for mask in range(1, 1 << len(pairs)):
        rel = tuple(p for i,p in enumerate(pairs) if mask & (1 << i))
        if ({x for x,y in rel} == set(range(n))
                and {y for x,y in rel} == set(range(n))):
            yield rel


class PresentationTests(unittest.TestCase):
    def test_frame_transport_and_parallel_edge_generators(self):
        edges = [perm_edge("r","t",(1,2,0)),
                 perm_edge("r","t",(0,2,1)),
                 perm_edge("t","r",(1,0,2))]
        p = root_loop_presentation({"r":3,"t":3},"r",(0,1,2),edges)
        self.assertEqual(p.root_component, ("r","t"))
        self.assertEqual(dict(p.frames)["t"], (2,0,1))
        self.assertEqual(dict(p.frame_paths)["t"], (0,))
        self.assertEqual(dict(p.edge_generators)[0], (0,1,2))
        # The return-edge generator must not be computed by treating
        # the inverse reference frame as a forward state permutation.
        self.assertEqual(dict(p.edge_generators)[2], (0,2,1))
        old = audit_walk_history({"r":3,"t":3},"r",(0,1,2),edges)
        self.assertEqual(direct_orbit(p.initial_coloring,
                                      [g for _,g in p.edge_generators]),
                         set(old.maps_at("r")))

    def test_downstream_conflict_does_not_invalidate_root_count(self):
        edges = [perm_edge("r","r",(1,0)),
                 WalkEdge("r","bad",((0,0),(1,0)))]
        p = root_loop_presentation({"r":2,"bad":1},"r",(0,1),edges)
        self.assertEqual(p.root_component, ("r",))
        self.assertEqual(p.edge_generators, ((0,(1,0)),))

    def test_conflict_returning_to_root_is_rejected(self):
        edges = [WalkEdge("r","bad",((0,0),(1,0))),
                 WalkEdge("bad","r",((0,0),(0,1)))]
        with self.assertRaisesRegex(ValueError,"conflicting root-return"):
            root_loop_presentation({"r":2,"bad":1},"r",(0,1),edges)

    def test_nonnested_profile_bijection(self):
        edges = [WalkEdge("r","t",((0,0),(1,0),(2,1),(2,2),(2,3))),
                 WalkEdge("t","r",((0,2),(1,0),(1,1),(2,0),(2,1),(3,0),(3,1)))]
        p = root_loop_presentation({"r":3,"t":4},"r",(0,0,1),edges)
        self.assertEqual(p.root_blocks, ((0,1),(2,)))
        self.assertEqual(p.initial_coloring, (0,1))
        self.assertEqual(dict(p.edge_generators)[1], (1,0))
        self.assertEqual(p.profile_bound, 2)

    def test_input_validation(self):
        for g in ((0,0),(0,2),(True,0),(0,)):
            with self.subTest(g=g),self.assertRaisesRegex(ValueError,"generator"):
                count_coloring_orbit((0,1),[g])
        for c in ((),(True,),(0,-1)):
            with self.subTest(c=c),self.assertRaisesRegex(ValueError,"coloring"):
                count_coloring_orbit(c,[])
        with self.assertRaisesRegex(ValueError,"BOTH"):
            root_loop_presentation({"r":2},"r",(0,1),
                                   [WalkEdge("r","r",((0,0),))])


@unittest.skipUnless(HAS_GROUPS,"dedicated optional SymPy 1.14.0 group-count job")
class ExactGroupCountTests(unittest.TestCase):
    def test_cyclic_vs_full_symmetric_three_modes_vs_six(self):
        a = count_root_history_modes({"r":3},"r",(0,1,2),permutation_family(3)[:1])
        b = count_root_history_modes({"r":3},"r",(0,1,2),permutation_family(3))
        self.assertEqual((a.orbit.group_order,a.orbit.stabilizer_order,a.minimum_modes),(3,1,3))
        self.assertEqual((b.orbit.group_order,b.orbit.stabilizer_order,b.minimum_modes),(6,1,6))
        self.assertEqual(a.presentation.root_blocks,b.presentation.root_blocks)

    def test_proper_nontrivial_color_stabilizer(self):
        # Dihedral D5, two adjacent equal-color points: orbit 5, stabilizer 2.
        gens = [(1,2,3,4,0),(0,4,3,2,1)]
        x = count_coloring_orbit((0,0,0,1,1),gens)
        self.assertEqual((x.group_order,x.stabilizer_order,x.mode_count),(10,2,5))
        self.assertEqual(x.method,"color_stabilizer_backtrack")

    def test_420_small_independent_coloring_orbits(self):
        rng = random.Random(20261202)
        cases = 0
        for n in range(1,8):
            for j in range(60):
                colors = tuple(rng.randrange(3) for _ in range(n))
                gens = []
                for _ in range(1+j%3):
                    g=list(range(n)); rng.shuffle(g); gens.append(tuple(g))
                x = count_coloring_orbit(colors,gens)
                self.assertEqual(x.mode_count,len(direct_orbit(colors,gens)))
                self.assertEqual(x.mode_count*x.stabilizer_order,x.group_order)
                cases+=1
        self.assertEqual(cases,420)

    def test_exact_root_counts_for_343_two_stage_graphs(self):
        relations = tuple(total_relations(2))
        cases=0
        for forward,back,loop in itertools.product(relations,repeat=3):
            edges=[WalkEdge("r","t",forward),WalkEdge("t","r",back),
                   WalkEdge("t","t",loop)]
            sizes={"r":2,"t":2}
            old=audit_walk_history(sizes,"r",(0,1),edges)
            if old.conflict_witness("r") is not None:
                with self.assertRaisesRegex(ValueError,"conflicting root-return"):
                    count_root_history_modes(sizes,"r",(0,1),edges)
            else:
                a=count_root_history_modes(sizes,"r",(0,1),edges)
                self.assertEqual(a.minimum_modes,old.minimum_modes_at("r"))
                self.assertEqual(a.minimum_modes,old.minimum_modes_at("t"))
            cases+=1
        self.assertEqual(cases,343)

    def test_exact_root_counts_for_1060_self_loop_cases(self):
        cases=0
        for rel in total_relations(3):
            for labels in ((0,0,0),(0,0,1),(0,1,1),(0,1,2)):
                edges=[WalkEdge("r","r",rel)]
                old=audit_walk_history({"r":3},"r",labels,edges)
                if old.conflict_witness("r") is not None:
                    with self.assertRaises(ValueError):
                        count_root_history_modes({"r":3},"r",labels,edges)
                else:
                    a=count_root_history_modes({"r":3},"r",labels,edges)
                    self.assertEqual(a.minimum_modes,old.minimum_modes_at("r"))
                cases+=1
        self.assertEqual(cases,1060)

    def test_seeded_multistage_permutation_graphs(self):
        rng=random.Random(20261203)
        for n in range(2,6):
            for trial in range(12):
                labels=tuple(i%2 for i in range(n))
                edges=[]
                for u,v in (("r","a"),("a","b"),("b","r"),
                            ("a","r"),("r","a"),("b","b")):
                    p=list(range(n));rng.shuffle(p);edges.append(perm_edge(u,v,p))
                sizes={"r":n,"a":n,"b":n}
                old=audit_walk_history(sizes,"r",labels,edges)
                a=count_root_history_modes(sizes,"r",labels,edges)
                self.assertEqual(a.minimum_modes,old.minimum_modes_at("r"))
                self.assertEqual(a.minimum_modes,old.minimum_modes_at("a"))
                self.assertEqual(a.minimum_modes,old.minimum_modes_at("b"))

    def test_large_symmetric_examples_do_not_enumerate_complete_maps(self):
        with patch("ext_transport.cyclic_history.audit_walk_history",
                   side_effect=AssertionError("full-map enumeration forbidden")):
            a=count_root_history_modes({"r":16},"r",tuple(range(16)),permutation_family(16))
            b=count_root_history_modes({"r":32},"r",(0,)*16+(1,)*16,permutation_family(32))
            c=count_root_history_modes({"r":32},"r",(0,)*31+(1,),permutation_family(32))
        self.assertEqual(a.minimum_modes,math.factorial(16))
        self.assertEqual(b.orbit.group_order,math.factorial(32))
        self.assertEqual(b.orbit.stabilizer_order,math.factorial(16)**2)
        self.assertEqual(b.minimum_modes,601080390)
        self.assertEqual(b.orbit.method,"full_symmetric_group")
        self.assertEqual(b.orbit.fixed_length_bits,30)
        self.assertEqual(c.minimum_modes,32)
        self.assertEqual(c.orbit.fixed_length_bits,5)

    def test_empty_walk_and_fixed_color_are_one_mode(self):
        a=count_root_history_modes({"r":1},"r",(0,),[])
        self.assertEqual(a.minimum_modes,1)
        self.assertEqual(a.orbit.fixed_length_bits,0)
        b=count_coloring_orbit((0,0,1,1),[(1,0,3,2)])
        self.assertEqual((b.group_order,b.stabilizer_order,b.mode_count),(2,2,1))


if __name__=="__main__":
    unittest.main()
