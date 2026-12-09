from fractions import Fraction as F
from itertools import combinations

import pytest

from ext_transport.stochastic_history import MixingEdge, LinearQuery
from ext_transport.route_history_limits import audit_route_limits, PrefixBudgetExceeded
from ext_transport.history_control import (
    control_bounds, exact_zero_control, GridBudgetExceeded, InverseLatticeUnsupported,
)


def kernel(alpha, beta):
    return ((alpha+beta, 1-alpha-beta), (beta, 1-beta))


def single(edges, target=F(1,2)):
    # Signed query gap d=(1-target,-target), zero at weight target.
    p=((1-target,target),(0,1))
    t=((0,1),(target,1-target))
    return audit_route_limits({"s":2}, edges, "s", p, t,
                              (LinearQuery("s",0,(1,0)),))[0]


def digit_edges(base, digits):
    return tuple(MixingEdge("s","s",kernel(F(1,base), F(d,base))) for d in digits)


def oracle_digit_membership(x, base, digits):
    # Independent radix-expansion oracle; handle both representations of
    # terminating expansions, including the closed endpoints.
    seen=set()
    while True:
        if x==0:
            return 0 in digits
        if x==1:
            return base-1 in digits
        if x in seen:
            return True
        seen.add(x)
        z=base*x
        digit=z.numerator//z.denominator
        x=z-digit
        if x==0:
            return ((digit in digits and 0 in digits) or
                    (digit-1 in digits and base-1 in digits))
        if digit not in digits:
            return False


def test_cantor_gap_not_convex_hull():
    # Full signed gap d=(1,-1) so both signs occur but zero is impossible.
    edges=digit_edges(3,(0,2))
    i=((1,0),(0,1))
    swap=((0,1),(1,0))
    a,=audit_route_limits({"s":2},edges,"s",i,swap,(LinearQuery("s",0,(1,0)),))
    assert {w.weights[0] for w in a.basis} != {F(1,2)}
    z=exact_zero_control(a)
    assert z.status=="no_route" and z.zero_witness is None
    b=control_bounds(a,1)
    assert (b.best_lower,b.best_upper,b.worst_lower,b.worst_upper)==(F(1,3),F(1,3),1,1)
    assert b.classify(F(1,4))=="no_route"
    assert b.classify(F(1,3))=="coexist"


def test_dyadic_coexistence_and_universal_cases():
    a=single(digit_edges(2,(0,1)))
    z=exact_zero_control(a)
    assert z.status=="coexist" and z.zero_witness.weights==(F(1,2),F(1,2))
    assert z.nonzero_witness is not None
    b=control_bounds(a,1)
    assert b.best_lower==b.best_upper==0 and b.worst_lower==b.worst_upper==F(1,2)
    assert b.classify(0)=="coexist" and b.classify(F(1,2))=="all_routes"
    a=single((MixingEdge("s","s",kernel(F(0),F(1,2))),))
    assert exact_zero_control(a).status=="all_routes"
    assert control_bounds(a,0).classify(0)=="all_routes"


def test_radix_grid_against_independent_expansion():
    targets=sorted({F(p,q) for q in range(1,13) for p in range(q+1)})
    assert len(targets)==47
    cases=0
    for base in (2,3,4):
        for n in range(1,base+1):
            for digits in combinations(range(base),n):
                for x in targets:
                    limit=single(digit_edges(base,digits),x)
                    z=exact_zero_control(limit)
                    expected=oracle_digit_membership(x,base,digits)
                    assert (z.zero_witness is not None)==expected
                    if z.zero_witness:
                        assert z.zero_witness.weights[0]==x
                    if z.status=="coexist":
                        assert z.nonzero_witness.weights[0]!=x
                    bound=control_bounds(limit,2)
                    assert bound.best_lower<=bound.best_upper
                    assert bound.worst_lower<=bound.worst_upper
                    err=(max(limit.score)-min(limit.score))*limit.block_factor**2
                    assert bound.best_upper-bound.best_lower<=err
                    assert bound.worst_upper-bound.worst_lower<=err
                    if expected:
                        assert bound.best_lower==0
                    cases+=1
    assert cases==1175


def test_signed_mixed_radix_and_nonintegral_offset():
    # Cycle pullback x -> 3/4 - (1/2)*(1/6+x/3) has fixed point 4/7.
    edges=(MixingEdge("s","t",kernel(-F(1,2),F(3,4))),
           MixingEdge("t","s",kernel(F(1,3),F(1,6))),
           MixingEdge("s","s",kernel(F(0),F(1,3))))
    p=((F(3,7),F(4,7)),(0,1))
    t=((0,1),(F(4,7),F(3,7)))
    a,=audit_route_limits({"s":2,"t":2},edges,"s",p,t,(LinearQuery("s",0,(1,0)),))
    z=exact_zero_control(a)
    assert z.status=="coexist"
    assert z.zero_witness.weights[0]==F(4,7)
    assert z.grid_denominator%14==0
    assert set(z.zero_witness.period)=={0,1}


def test_constant_edge_can_finish_inverse_search():
    edges=digit_edges(2,(0,))+(
        MixingEdge("s","s",kernel(F(0),F(1,3))),)
    z=exact_zero_control(single(edges,F(1,6)))
    assert z.status=="coexist" and z.zero_witness.weights[0]==F(1,6)
    assert 1 in z.zero_witness.prefix


def test_sink_query_and_no_late_query():
    edges=digit_edges(2,(0,1))+(MixingEdge("s","end",((1,0),)),)
    i=((1,0),(0,1)); swap=((0,1),(1,0))
    a,b=audit_route_limits({"s":2,"end":1,"unreachable":1},edges,"s",i,swap,
        (LinearQuery("end",0,(1,0)),LinearQuery("unreachable",0,(1,0))))
    assert exact_zero_control(a).status=="coexist"
    assert exact_zero_control(b).status=="no_late_query"
    assert control_bounds(b).classify(0)=="no_late_query"


def test_budgets_and_unsupported_slopes_fail_closed():
    a=single(digit_edges(2,(0,1)),F(1,3))
    with pytest.raises(GridBudgetExceeded):
        exact_zero_control(a,1)
    with pytest.raises(PrefixBudgetExceeded):
        control_bounds(a,1,0)
    a=single((MixingEdge("s","s",kernel(F(2,3),F(0))),
              MixingEdge("s","s",kernel(F(0),F(1)))),F(1,2))
    with pytest.raises(InverseLatticeUnsupported):
        exact_zero_control(a)
    # General enclosures remain defined without the inverse lattice.
    b=control_bounds(a,3)
    assert b.best_lower<=b.best_upper and b.worst_lower<=b.worst_upper
