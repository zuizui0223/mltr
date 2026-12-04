from itertools import product

import pytest

from ext_transport.partial_history import (
    PartialEdge, audit_partial_history, chain_label_sets, live_supports, named_map,
)


def relations(n, m):
    # Independent enumeration: choose a nonempty predecessor set per target.
    for masks in product(range(1, 1 << n), repeat=m):
        yield tuple((x, y) for y, mask in enumerate(masks)
                    for x in range(n) if mask & (1 << x))


def direct_labels(labels, r, s, m):
    composite = {(x, z) for x, y in r for yy, z in s if y == yy}
    return tuple(frozenset(labels[x] for x, zz in composite if zz == z)
                 for z in range(m))


def test_all_two_to_three_to_two_chains():
    # 27 * 49 * 4 = 5292 chains, including conflict erasure.
    for r, s, labels in product(relations(2, 3), relations(3, 2), product(range(2), repeat=2)):
        stages = chain_label_sets(labels, (2, 3, 2), (r, s))
        live = live_supports((2, 3, 2), (r, s))
        assert stages[-1] == direct_labels(labels, r, s, 2)
        assert (named_map(stages[-1]) is not None) == all(
            len(stages[i][x]) == 1 for i, xs in enumerate(live) for x in xs)


def test_exact_erasure_criterion_for_successful_maps():
    maps = list(product(range(2), repeat=3))
    # 49 relations * 64 pairs = 3136 comparisons.
    for r, c, d in product(relations(3, 2), maps, maps):
        a = named_map(chain_label_sets(c, (3, 2), (r,))[-1])
        b = named_map(chain_label_sets(d, (3, 2), (r,))[-1])
        if a is not None and b is not None:
            domain = {x for x, _ in r}
            assert (a == b) == all(c[x] == d[x] for x in domain)


def test_conflict_can_disappear_while_both_named_labels_survive():
    r = PartialEdge('r', 'm', ((0, 0), (1, 0), (0, 1), (1, 2)))
    s = PartialEdge('m', 't', ((1, 0), (2, 1)))
    a = audit_partial_history({'r': 2, 'm': 3, 't': 2}, 'r', (0, 1), (r, s))
    assert a.conflict_witness('m') == (0,)
    with pytest.raises(ValueError):
        a.minimum_modes_at('m')
    assert a.conflict_witness('t') is None
    assert a.maps_at('t') == ((0, 1),)
    assert a.minimum_modes_at('t') == 1


def test_exponential_history_collapse_with_fixed_named_anchors():
    m = 8
    n = 2 + 2 * m
    edges = []
    for i in range(m):
        a, b = 2 + 2 * i, 3 + 2 * i
        edges.append(PartialEdge('r', 'r', tuple((x, b if x == a else a if x == b else x)
                                               for x in range(n))))
    edges.append(PartialEdge('r', 't', ((0, 0), (1, 1))))
    a = audit_partial_history({'r': n, 't': 2}, 'r', (0, 1) * (m + 1), edges)
    assert a.minimum_modes_at('r') == 2 ** m
    assert a.maps_at('t') == ((0, 1),)
    assert a.minimum_modes_at('t') == 1


def test_incomplete_target_coverage_is_not_silently_treated_as_erasure():
    with pytest.raises(ValueError):
        chain_label_sets((0, 1), (2, 2), (((0, 0),),))


def test_cyclic_closure_against_independent_relation_composition():
    for r, s in product(relations(2, 2), repeat=2):
        identity = frozenset(((0, 0), (1, 1)))
        reached = {identity}
        frontier = [identity]
        while frontier:
            p = frontier.pop()
            for e in (r, s):
                q = frozenset((x, z) for x, y in p for yy, z in e if y == yy)
                if q not in reached:
                    reached.add(q)
                    frontier.append(q)
        expected = {tuple(frozenset(x for x, y in p if y == z) for z in range(2))
                    for p in reached}
        a = audit_partial_history({'r': 2}, 'r', (0, 1), (
            PartialEdge('r', 'r', r), PartialEdge('r', 'r', s)))
        assert {sets for v, sets in a.witnesses if v == 'r'} == expected
