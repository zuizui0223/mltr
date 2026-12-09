from fractions import Fraction as F
from itertools import product

import pytest

from ext_transport.stochastic_history import (
    MixingEdge, LinearQuery, audit_mixing, carry, dobrushin,
)


I = ((1, 0), (0, 1))
SWAP = ((0, 1), (1, 0))
HALF = (F(1, 2), F(1, 2))
MEAN = (HALF, HALF)
MIX = ((F(3, 4), F(1, 4)), (F(1, 4), F(3, 4)))
A = ((1, 0), (1, 0))
B = ((0, 1), (0, 1))


def score(p, r, f, x):
    return abs(sum((a-b)*w for a,b,w in zip(p[x], r[x], f)))


def test_sharp_exponential_loss_and_persistent_floor_from_same_root():
    # Two distinct past routes from the same root law; compatibility is
    # imposed on the common suffix, not on those earlier ingress edges.
    root = I
    left, swapped = carry(I, root), carry(SWAP, root)
    biased = carry(A, root)
    sizes = {"s": 2}
    weights = {"s": HALF}
    edges = (MixingEdge("s", "s", MIX),)
    queries = (LinearQuery("s", 0, (0, 1)),)
    a = audit_mixing(sizes, weights, edges, "s", left, swapped, queries)
    b = audit_mixing(sizes, weights, edges, "s", left, biased, queries)
    assert a.block_factor == F(1, 2)
    assert a.residual_floor == 0 and b.residual_floor == F(1, 2)
    p, r, t = left, swapped, biased
    for n in range(1, 17):
        p, r, t = carry(MIX, p), carry(MIX, r), carry(MIX, t)
        assert score(p, r, (0, 1), 0) == F(1, 2)**n
        assert a.tail_bounds(n) == (0, F(1, 2)**n)
        # At x=0, the residual approaches the floor from below.
        assert score(p, t, (0, 1), 0) == F(1, 2) - F(1, 2)**(n+1)
        assert b.tail_bounds(n) == (F(1, 2), F(1, 2) + F(1, 2)**(n+1))


def test_complete_mixing_does_not_erase_conserved_composition():
    e = (MixingEdge("s", "s", MEAN),)
    a = audit_mixing({"s":2}, {"s":HALF}, e, "s", A, B,
                     (LinearQuery("s",0,(0,1)),))
    assert a.block_factor == 0
    assert a.tail_bounds(1) == (1,1)
    assert carry(MEAN,A) == A and carry(MEAN,B) == B


def test_task_projections_can_hide_conserved_label_differences():
    p = ((1,0,0),(0,0,1))
    r = ((0,1,0),(0,0,1))
    a = audit_mixing({"s":2}, {"s":HALF}, (MixingEdge("s","s",MIX),),
                     "s",p,r,(LinearQuery("s",0,(0,0,1)),))
    assert a.conserved_difference == (F(1,2),-F(1,2),0)
    assert a.tail_bounds(1) == (0,0)


def test_block_mixing_and_transient_query_exclusion():
    # No single-edge strict bound, but every two-edge block contracts.
    sizes={"a":2,"b":2,"short":2,"unused":2}
    weights={v:HALF for v in sizes}
    edges=(MixingEdge("a","b",I),MixingEdge("b","a",MIX),
           MixingEdge("a","short",I))
    # short IS recurrently reachable because the a-b cycle can precede it.
    a=audit_mixing(sizes,weights,edges,"a",I,SWAP,
                   (LinearQuery("short",1,(0,1)),),block_length=2)
    assert a.long_reachable == {"a","b","short"}
    assert a.block_factor == F(1,2)
    assert a.tail_bounds(4) == (0,F(1,4))
    # A query upstream of the cycle cannot be reached arbitrarily late.
    edges=(MixingEdge("short","a",I),MixingEdge("a","b",I),
           MixingEdge("b","a",MIX))
    b=audit_mixing(sizes,weights,edges,"short",A,B,
                   (LinearQuery("short",0,(0,1)),),block_length=2)
    assert b.long_reachable == {"a","b"} and b.tail_bounds(3) == (0,0)


def test_no_contraction_certificate_does_not_assert_an_exact_floor():
    a=audit_mixing({"s":2},{"s":HALF},(MixingEdge("s","s",I),),
                   "s",I,SWAP,(LinearQuery("s",0,(0,1)),))
    assert not a.uniform_decay_certified
    assert a.tail_bounds(10)==(0,1)


def test_rectangular_weights_and_validation():
    # Three descendants with unequal weights; parent mixture preserved.
    b=((1,0),(0,1),HALF)
    mu=(F(1,4),F(1,4),F(1,2))
    sizes={"a":2,"b":3}
    a=audit_mixing(sizes,{"a":HALF,"b":mu},(MixingEdge("a","b",b),),
                   "a",I,SWAP,(LinearQuery("b",2,(0,1)),))
    assert not a.long_reachable and a.tail_bounds(2)==(0,0)
    with pytest.raises(ValueError,match="compatibility"):
        audit_mixing(sizes,{"a":HALF,"b":(1,0,0)},(MixingEdge("a","b",b),),
                     "a",I,SWAP,())
    with pytest.raises(ValueError,match="Fraction"):
        audit_mixing({"a":2},{"a":(0.5,0.5)},(),"a",I,SWAP,())


def test_rational_exhaustive_direct_products_and_queries():
    # 5^2 kernel pairs * 4^2 binary profiles * 4 query score vectors = 1600
    # independent finite instances, all 2^4 words per instance at length 4.
    kernels=tuple(((F(k,4),1-F(k,4)),(1-F(k,4),F(k,4))) for k in range(5))
    profiles=(I,SWAP,A,B)
    fs=((0,0),(0,1),(1,0),(1,1))
    for k,l,p,r,f in product(kernels,kernels,profiles,profiles,fs):
        edges=(MixingEdge("s","s",k),MixingEdge("s","s",l))
        audit=audit_mixing({"s":2},{"s":HALF},edges,"s",p,r,
                            (LinearQuery("s",0,f),LinearQuery("s",1,f)),2)
        delta=max(abs(2*k[0][0]-1),abs(2*l[0][0]-1))
        assert audit.block_factor == delta**2
        low,high=audit.tail_bounds(4)
        for word in product((k,l),repeat=4):
            # Direct scalar propagation, independent of carry/dobrushin.
            d=[sum((a-b)*w for a,b,w in zip(u,v,f)) for u,v in zip(p,r)]
            for matrix in word:
                d=[sum(a*b for a,b in zip(row,d)) for row in matrix]
            assert max(map(abs,d)) <= high
        if delta < 1:
            assert low == abs(sum(sum((a-b)*w for a,b,w in zip(u,v,f))
                                  for u,v in zip(p,r))/F(2))
