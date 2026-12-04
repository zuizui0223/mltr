from itertools import product

import pytest

from ext_transport.partial_history import (
    PartialEdge, audit_partial_history, chain_label_sets,
)
from ext_transport.task_history import TaskQuery, TaskAmbiguity, audit_task_history


def relations(n):
    for masks in product(range(1, 1 << n), repeat=n):
        yield tuple((x, y) for y, mask in enumerate(masks)
                    for x in range(n) if mask & (1 << x))


def oracle(sizes, root, labels, edges, queries):
    # Independent raw set-vector closure, then ordinary Moore refinement.
    raw = audit_partial_history(sizes, root, labels, edges)
    nodes = tuple(raw.witnesses)
    alpha = sorted(set(labels))
    output = {}
    nxt = {}
    for v, sets in nodes:
        row = []
        for j, q in enumerate(queries):
            if q.stage == v:
                vals = {q.projection[alpha.index(a)] for a in sets[q.state]}
                if len(vals) != 1:
                    return None
                row.append((j, next(iter(vals))))
        output[v, sets] = tuple(row)
        for i, e in enumerate(edges):
            if e.source == v:
                target = tuple(frozenset(a for x, yy in e.relation if yy == y for a in sets[x])
                               for y in range(sizes[e.target]))
                nxt[v, sets, i] = (e.target, target)

    def encode(keys):
        ids = {}
        return {n: ids.setdefault(k, len(ids)) for n, k in zip(nodes, keys)}

    block = encode((n[0], output[n]) for n in nodes)
    while True:
        refined = encode((block[n], tuple(block[nxt[n[0], n[1], i]]
                                        for i, e in enumerate(edges) if e.source == n[0]))
                         for n in nodes)
        if refined == block:
            break
        block = refined
    return {v: len({block[n] for n in nodes if n[0] == v}) for v in sizes}


def test_all_small_cyclic_graphs_and_query_patterns():
    # 9*9 relations, 3*3 query patterns = 729 independent oracle cases.
    patterns = (None, (0, 0), (0, 1))
    for r, s, a, b in product(relations(2), relations(2), patterns, patterns):
        edges = (PartialEdge("r", "r", r), PartialEdge("r", "r", s))
        queries = tuple(TaskQuery("r", x, p) for x, p in enumerate((a, b)) if p is not None)
        expected = oracle({"r": 2}, "r", (0, 1), edges, queries)
        if expected is None:
            with pytest.raises(TaskAmbiguity) as exc:
                audit_task_history({"r": 2}, "r", (0, 1), edges, queries)
            w = exc.value.witness
            q = queries[w.query]
            stages = chain_label_sets((0, 1), (2,) * (len(w.path) + 1),
                                      tuple(edges[i].relation for i in w.path))
            assert set(w.root_labels) <= stages[-1][q.state]
            assert q.projection[w.root_labels[0]] != q.projection[w.root_labels[1]]
        else:
            audit = audit_task_history({"r": 2}, "r", (0, 1), edges, queries)
            assert audit.minimum_modes_at("r") == expected["r"]
            for mode, sig in enumerate(audit.signatures_at("r")):
                path = audit.witnesses["r", sig]
                sets = chain_label_sets((0, 1), (2,) * (len(path) + 1),
                                        tuple(edges[i].relation for i in path))[-1]
                assert audit.answers("r", mode) == {
                    j: q.projection[next(iter(sets[q.state]))] for j, q in enumerate(queries)}
                for i, e in enumerate(edges):
                    result = audit.update(i, mode)
                    assert audit.signatures_at("r")[result] == audit.transitions["r", sig, i]


def test_latent_history_reactivation_and_partial_erasure():
    sizes = {"r": 4, "t": 1, "e": 1, "unused": 1}
    edges = (
        PartialEdge("r", "r", ((0, 0), (1, 1), (2, 3), (3, 2))),
        PartialEdge("r", "t", ((2, 0),)),
        PartialEdge("r", "e", ((0, 0),)),
    )
    queries = (TaskQuery("t", 0, (0, 1)), TaskQuery("e", 0, (0, 1)))
    a = audit_task_history(sizes, "r", (0, 1, 0, 1), edges, queries)
    assert oracle(sizes, "r", (0, 1, 0, 1), edges, queries) == {"r": 2, "t": 2, "e": 1, "unused": 0}
    assert a.minimum_running_modes() == 2
    assert a.minimum_modes_at("r") == 2
    assert all(a.answers("r", h) == {} for h in range(2))
    assert {a.update(1, h) for h in range(2)} == {0, 1}
    assert {a.update(2, h) for h in range(2)} == {0}
    with pytest.raises(ValueError):
        a.minimum_modes_at("unused")


def test_semantic_conflict_may_be_task_unambiguous():
    edge = PartialEdge("r", "t", ((0, 0), (1, 0)))
    sizes = {"r": 2, "t": 1}
    assert audit_partial_history(sizes, "r", (10, 42), (edge,)).conflict_witness("t") == (0,)
    a = audit_task_history(sizes, "r", (10, 42), (edge,), (TaskQuery("t", 0, (7, 7)),))
    assert a.answers("t", 0) == {0: 7}
    with pytest.raises(TaskAmbiguity):
        audit_task_history(sizes, "r", (10, 42), (edge,), (TaskQuery("t", 0, (0, 1)),))


def test_exponential_compression_without_raw_map_enumeration():
    m, k = 20, 3
    n = 2 * m
    edges = tuple(PartialEdge("r", "r", tuple((x, x ^ 1 if x // 2 == i else x)
                                             for x in range(n))) for i in range(m))
    queries = tuple(TaskQuery("r", 2 * i, (0, 1)) for i in range(k))
    a = audit_task_history({"r": n}, "r", (0, 1) * m, edges, queries)
    assert a.minimum_modes_at("r") == 2 ** k
    assert len(a.witnesses) == 2 ** k  # raw named-map count is analytically 2**m
    assert len({tuple(a.answers("r", h).values()) for h in range(2 ** k)}) == 2 ** k


def test_admission_ignores_dead_conflict_and_keeps_edge_identity():
    edges = (
        PartialEdge("r", "t", ((0, 0), (1, 1))),
        PartialEdge("r", "t", ((1, 0), (0, 1))),
        PartialEdge("t", "z", ((0, 0),)),
    )
    a = audit_task_history({"r": 2, "t": 2, "z": 1}, "r", (0, 1), edges,
                           (TaskQuery("z", 0, (0, 1)),))
    assert a.minimum_modes_at("z") == 2
    bad = (PartialEdge("r", "t", ((0, 0), (1, 0), (0, 1))), edges[2])
    # A query at t,1 is unambiguous even though t,0 conflicts.
    a = audit_task_history({"r": 2, "t": 2, "z": 1}, "r", (0, 1), bad,
                           (TaskQuery("t", 1, (0, 1)),))
    assert a.answers("t", 0) == {0: 0}
    with pytest.raises(TaskAmbiguity):
        audit_task_history({"r": 2, "t": 2, "z": 1}, "r", (0, 1), bad,
                           (TaskQuery("z", 0, (0, 1)),))
