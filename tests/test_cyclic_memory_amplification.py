"""Independent combinatorial and graph checks of amplification laws."""
from __future__ import annotations

from collections import Counter
from itertools import permutations, product
from fractions import Fraction
from math import comb, factorial, prod
import unittest

from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_symmetric_histograms import weighted_histogram_support
from ext_transport.cyclic_memory_amplification import (
    multinomial, single_split_amplification, one_split_extrema,
    minimum_counts_mode_count, multiple_split_upper_bound,
    concentrated_split_amplification, saturation_growth,
)


def compositions(total, q, positive=False):
    if q == 1:
        if total >= int(positive):
            yield (total,)
        return
    low = int(positive)
    for k in range(low, total - low*(q-1) + 1):
        for tail in compositions(total-k, q-1, positive):
            yield (k,) + tail


def histograms(n):
    for q in range(1,n+1):
        yield from compositions(n,q,True)


def labels(a):
    return tuple(i for i,k in enumerate(a) for _ in range(k))


def pullback(extras):
    return tuple(i for i,k in enumerate(extras) for _ in range(1+k))


def explicit_count(c, psi):
    # Independent source permutations, then receiving histogram union.
    hs={tuple(Counter(p[i] for i in psi)[l] for l in sorted(set(c)))
        for p in set(permutations(c))}
    return sum(factorial(len(psi))//prod(factorial(k) for k in z) for z in hs)


def symmetric_loops(v,n):
    return [
        WalkEdge(v,v,tuple(enumerate(tuple((i+1)%n for i in range(n))))),
        WalkEdge(v,v,tuple(enumerate((1,0,*range(2,n)) if n>1 else (0,))))
    ]


def edge(u,v,psi):
    return WalkEdge(u,v,tuple((x,y) for y,x in enumerate(psi)))


class AmplificationTests(unittest.TestCase):
    def test_one_split_matches_weighted_support_and_explicit_oracle(self):
        cases=0
        for n in range(1,8):
            for a in histograms(n):
                expected=single_split_amplification(a)
                psi=pullback((1,)+(0,)*(n-1))
                dp=weighted_histogram_support(labels(a),psi)
                self.assertEqual(expected.target_modes,dp.target_mode_count)
                self.assertEqual(expected.target_modes,explicit_count(labels(a),psi))
                self.assertEqual(expected.ratio,
                    (n+1)*sum(Fraction(1,k+1) for k in a))
                cases+=1
        self.assertEqual(cases,127)

    def test_sharp_relative_extrema_all_positive_histograms_through_n12(self):
        cases=0
        for n in range(1,13):
            for q in range(1,n+1):
                low,high=one_split_extrema(n,q)
                values=[single_split_amplification(a).ratio
                        for a in compositions(n,q,True)]
                self.assertEqual(low.ratio,min(values))
                self.assertEqual(high.ratio,max(values))
                cases+=len(values)
        self.assertEqual(cases,4095)

    def test_multiple_split_bound_all_small_fiber_distributions(self):
        cases=0
        for n in range(1,6):
            for a in histograms(n):
                for r in range(4):
                    upper=multiple_split_upper_bound(a,r)
                    direct=sum(multinomial(tuple(x+y for x,y in zip(a,k)))
                               for k in compositions(r,len(a)))
                    self.assertEqual(upper.target_modes,direct)
                    for ex in compositions(r,n):
                        count=explicit_count(labels(a),pullback(ex))
                        self.assertLessEqual(count,upper.target_modes)
                        self.assertGreaterEqual(count,upper.source_modes)
                        cases+=1
                    if r<=min(a):
                        ex=(1,)*r+(0,)*(n-r)
                        self.assertEqual(explicit_count(labels(a),pullback(ex)),
                                         upper.target_modes)
                    self.assertEqual(concentrated_split_amplification(a,r).target_modes,
                        explicit_count(labels(a),pullback((r,)+(0,)*(n-1))))
        self.assertEqual(cases,1280)

    def test_same_split_count_and_unevenness_have_no_universal_order(self):
        dispersed=pullback((1,1,0,0))
        concentrated=pullback((2,0,0,0))
        self.assertEqual(explicit_count(labels((2,2)),dispersed),50)
        self.assertEqual(explicit_count(labels((2,2)),concentrated),30)
        self.assertEqual(explicit_count(labels((3,1)),dispersed),21)
        self.assertEqual(explicit_count(labels((3,1)),concentrated),26)

    def test_sequential_rearrangement_changes_the_admitted_route_family(self):
        c=(0,0,1,1)
        # Same composite relation on the direct edges; only the intermediate
        # return permutations are added. This is not a counterexample to
        # direct-vs-stepwise carriage along one FIXED route.
        psi1=(0,0,1,2,3);psi2=(0,0,1,2,3,4)
        composed=tuple(psi1[i] for i in psi2)
        base=[*symmetric_loops("r",4),*symmetric_loops("t",6)]
        direct=audit_walk_history({"r":4,"t":6},"r",c,
                                  base+[edge("r","t",composed)])
        step=[edge("r","m",psi1),edge("m","t",psi2)]
        serial=audit_walk_history({"r":4,"m":5,"t":6},"r",c,base+step)
        mixed=audit_walk_history({"r":4,"m":5,"t":6},"r",c,
                                 base+step+symmetric_loops("m",5))
        self.assertEqual(direct.minimum_modes_at("t"),30)
        self.assertEqual(serial.minimum_modes_at("t"),30)
        self.assertEqual(mixed.minimum_modes_at("t"),50)
        self.assertEqual(mixed.minimum_modes_at("t"),minimum_counts_mode_count((2,2),2))

    def test_copying_without_receiving_permutations_does_not_add_modes(self):
        c=(0,0,1,1);psi=(0,0,0,1,2,3)
        edges=[*symmetric_loops("r",4),edge("r","t",psi)]
        x=audit_walk_history({"r":4,"t":6},"r",c,edges)
        self.assertEqual(x.minimum_modes_at("r"),6)
        self.assertEqual(x.minimum_modes_at("t"),6)
        y=audit_walk_history({"r":4,"t":6},"r",c,edges+symmetric_loops("t",6))
        self.assertEqual(y.minimum_modes_at("t"),30)

    def test_occupancy_accounting_for_orbit_saturation(self):
        # 6 source colorings, three of each duplicated-position label.
        a=saturation_growth(((3,15),(3,15)))
        self.assertEqual((a.ingress_modes,a.saturated_modes,a.ratio),(6,30,5))
        self.assertFalse(a.invariant)
        self.assertTrue(saturation_growth(((2,2),(4,4))).invariant)
        self.assertEqual(a.ratio,
            sum(Fraction(i,a.ingress_modes)*Fraction(j,i) for i,j in a.occupancy))

    def test_large_formula_and_exact_integer_bits(self):
        low,high=one_split_extrema(100,2)
        self.assertEqual(low.source_modes,comb(100,50))
        self.assertEqual(low.ratio,Fraction(202,51))
        self.assertEqual(high.source_modes,100)
        self.assertEqual(high.ratio,Fraction(5151,100))
        self.assertEqual(high.target_modes,5151)
        self.assertEqual(high.additional_fixed_length_bits,6)
        a=multiple_split_upper_bound((32,32),32)
        self.assertEqual(a.target_modes,sum(comb(96,k) for k in range(32,65)))

    def test_invalid_inputs(self):
        for a in ((),(0,1),(False,),(1.5,),(-2,)):
            with self.assertRaises(ValueError):
                single_split_amplification(a)
        for r in (-1,True,1.5):
            with self.assertRaises(ValueError):
                minimum_counts_mode_count((2,2),r)
        for n,q in ((0,0),(4,5),(True,1),(4,False)):
            with self.assertRaises(ValueError):
                one_split_extrema(n,q)
        for bad in ((),((0,1),),((2,1),),((True,2),),((1,),)):
            with self.assertRaises(ValueError):
                saturation_growth(bad)


if __name__ == "__main__":
    unittest.main()
