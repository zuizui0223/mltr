from fractions import Fraction as F
from itertools import product

import pytest

from ext_transport.stochastic_history import MixingEdge, LinearQuery, audit_mixing
from ext_transport.route_history_limits import (
    audit_route_limits, MixingNotCertified, PrefixBudgetExceeded,
)


I = ((1,0),(0,1))
A = ((1,0),(F(1,2),F(1,2)))
B = ((F(1,2),F(1,2)),(0,1))
M = ((F(3,4),F(1,4)),(F(1,4),F(3,4)))
Z = ((0,1),(0,1))
S = ((0,1),(1,0))
Q = LinearQuery("s",0,(1,0))


def independent_step(k,d):
    return tuple(sum(a*b for a,b in zip(row,d)) for row in k)


def replay(w, start, edges, sizes):
    # Independent witness check: verify the stationary row through the
    # period in scalar-coordinate form, then its prefix composition.
    v = start
    for i in w.prefix:
        assert edges[i].source == v
        v = edges[i].target
    cycle_stage = v
    for i in w.period:
        assert edges[i].source == v
        v = edges[i].target
    assert v == cycle_stage and w.period
    # Finite iteration independently encloses the limiting weight.
    path = w.prefix + w.period*12
    for x in range(sizes[start]):
        d = tuple(F(i==x) for i in range(sizes[start]))
        for i in path:
            d = independent_step(edges[i].kernel,d)
        assert min(d) <= w.weights[x] <= max(d)


def test_same_operations_different_order():
    # Force alternating A,B or B,A by using distinct intermediate stages.
    def alternating(first,second):
        edges=(MixingEdge("s","t",first),MixingEdge("t","s",second))
        a,=audit_route_limits({"s":2,"t":2},edges,"s",I,Z,(Q,))
        return a,edges
    a,e=alternating(A,B)
    b,f=alternating(B,A)
    assert a.span_rank == b.span_rank == 1
    assert a.basis[0].weights == (F(2,3),F(1,3))
    assert b.basis[0].weights == (F(1,3),F(2,3))
    for c,edges,expected in ((a,e,F(2,3)),(b,f,F(1,3))):
        assert not c.exact_forgetting
        z=c.bounds(8)
        assert z.residual_lower == expected <= z.residual_upper
        assert z.residual_upper-expected <= F(1,256)
        replay(c.basis[0],"s",edges,{"s":2,"t":2})


def test_branching_route_span_detects_nonzero_beyond_seed():
    # First listed loop has equal-weight stationary row, hiding the
    # (1,-1) score. A later loop creates an independent limiting row.
    edges=(MixingEdge("s","s",M),MixingEdge("s","s",A))
    a,=audit_route_limits({"s":2},edges,"s",I,S,(Q,))
    assert a.seeds["s"].weights == (F(1,2),F(1,2))
    assert a.span_rank == 2 and a.nonzero_witness is not None
    replay(a.nonzero_witness,"s",edges,{"s":2})
    lo=a.bounds(6)
    assert lo.residual_lower <= 1 == lo.residual_upper
    assert lo.residual_upper-lo.residual_lower <= F(1,64)


def test_common_reference_special_case():
    edges=(MixingEdge("s","s",M),)
    a,=audit_route_limits({"s":2},edges,"s",I,S,(Q,))
    b,=audit_route_limits({"s":2},edges,"s",I,Z,(Q,))
    c=audit_mixing({"s":2},{"s":(F(1,2),F(1,2))},edges,"s",I,Z,(Q,))
    assert a.exact_forgetting and a.bounds(0).residual_upper==0
    assert b.span_rank == 1
    assert b.bounds(6).residual_lower == c.residual_floor == F(1,2)


def test_rank_two_but_task_invisible():
    a=(F(1,2),F(1,2),0)
    b=(F(1,4),F(1,4),F(1,2))
    edges=(MixingEdge("s","s",(a,)*3),MixingEdge("s","s",(b,)*3))
    p=((1,0),(0,1),(0,1))
    t=((0,1),(1,0),(0,1))
    r,=audit_route_limits({"s":3},edges,"s",p,t,(Q,))
    assert r.span_rank == 2 and r.exact_forgetting
    assert r.bounds(1).late_upper == 0


def test_terminal_query_live_graph_ignores_unrelated_nonmixing_cycle():
    sizes={"s":2,"a":2,"dead":2,"terminal":1,"early":1}
    edges=(MixingEdge("s","a",I),MixingEdge("a","a",M),
           MixingEdge("a","terminal",((1,0),)),MixingEdge("s","dead",I),
           MixingEdge("dead","dead",I),MixingEdge("s","early",((1,0),)))
    a,b=audit_route_limits(sizes,edges,"s",I,S,(
        LinearQuery("terminal",0,(1,0)),LinearQuery("early",0,(1,0))),
        block_length=2)
    assert a.live == {"s","a"}
    assert a.block_factor == F(1,2)
    assert a.exact_forgetting
    assert a.bounds(4).late_upper <= F(1,4)
    assert b.exact_forgetting and b.bounds().late_upper==0
    with pytest.raises(MixingNotCertified):
        audit_route_limits(sizes,edges,"s",I,S,(LinearQuery("dead",0,(1,0)),),2)


def test_rectangular_period():
    expand=((1,0),(0,1),(F(1,2),F(1,2)))
    shrink=((F(1,2),0,F(1,2)),(0,F(1,2),F(1,2)))
    edges=(MixingEdge("s","t",expand),MixingEdge("t","s",shrink))
    a,=audit_route_limits({"s":2,"t":3},edges,"s",I,S,(Q,),2)
    assert a.block_factor==F(1,2) and a.exact_forgetting
    replay(a.basis[0],"s",edges,{"s":2,"t":3})


def test_finite_prefix_budget_and_validation():
    edges=(MixingEdge("s","s",A),MixingEdge("s","s",B))
    a,=audit_route_limits({"s":2},edges,"s",I,S,(Q,))
    with pytest.raises(PrefixBudgetExceeded):
        a.bounds(1,0)
    assert a.nonzero_witness is not None
    with pytest.raises(ValueError):
        audit_route_limits({"s":2},edges,"s",I,S,(LinearQuery("s",2,(1,0)),))
    with pytest.raises(MixingNotCertified):
        audit_route_limits({"s":2},(MixingEdge("s","s",I),),"s",I,S,(Q,))


def test_exhaustive_two_state_stationary_span_and_prefix_enclosures():
    # 7 admissible matrices, 49 pairs, 16 binary profile pairs = 784.
    # Independent rank test from the analytic stationary coordinate.
    ks=[((a,1-a),(b,1-b)) for a,b in product((F(0),F(1,2),F(1)),repeat=2)
        if abs(a-b)<1]
    for k,l,p,t in product(ks,ks,(I,S,Z,((1,0),(1,0))),(I,S,Z,((1,0),(1,0)))):
        edges=(MixingEdge("s","s",k),MixingEdge("s","s",l))
        a,=audit_route_limits({"s":2},edges,"s",p,t,(Q,))
        stationary=lambda m: m[1][0]/(1-m[0][0]+m[1][0])
        u,v=stationary(k),stationary(l)
        d=tuple(F(x[0]-y[0]) for x,y in zip(p,t))
        rank=1 if u==v else 2
        zero=(u*d[0]+(1-u)*d[1]==0) if rank==1 else not any(d)
        assert a.span_rank==rank and a.exact_forgetting==zero
        bound=a.bounds(3)
        assert bound.residual_lower <= bound.residual_upper
        assert bound.residual_upper-bound.residual_lower <= (max(d)-min(d))*a.block_factor**3
        for word in product((k,l),repeat=3):
            values=d
            for matrix in word:
                values=independent_step(matrix,values)
            assert max(map(abs,values))<=bound.late_upper
            for x in (u,v):
                assert abs(x*values[0]+(1-x)*values[1])<=bound.residual_upper
