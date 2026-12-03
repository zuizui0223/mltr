"""Companion: named history under target-covered, source-partial relations.

Unlike the two-sided-total audit, retain a set of root labels at EVERY state:
conflicts can disappear if all descendants of the conflicted states are lost.
No new labels, empirical relations, or operational dynamics are inferred.
"""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class PartialEdge:
    source: str
    target: str
    relation: tuple[tuple[int, int], ...]


def _size(n):
    if type(n) is not int or n < 1:
        raise ValueError("stage size must be a positive integer")
    return n


def _relation(pairs, n, m):
    _size(n)
    _size(m)
    pairs = tuple(pairs)
    for x, y in pairs:
        if type(x) is not int or type(y) is not int or not (0 <= x < n and 0 <= y < m):
            raise ValueError("relation index outside stage")
    if {y for _, y in pairs} != set(range(m)):
        raise ValueError("every target state must have a predecessor")
    return tuple(sorted(set(pairs)))


def _initial(labels, n):
    labels = tuple(labels)
    if len(labels) != n or any(type(x) is not int or x < 0 for x in labels):
        raise ValueError("one nonnegative named root label per state required")
    return tuple(frozenset((x,)) for x in labels)


def _carry(sets, pairs, m):
    target = [set() for _ in range(m)]
    for x, y in pairs:
        target[y].update(sets[x])
    return tuple(frozenset(s) for s in target)


def named_map(sets):
    """Return singleton labels, or None for an ambiguous carried map."""
    return tuple(next(iter(s)) for s in sets) if all(len(s) == 1 for s in sets) else None


def live_supports(sizes, relations):
    """States having at least one descendant at the specified chain endpoint."""
    sizes = tuple(_size(n) for n in sizes)
    relations = tuple(relations)
    if not sizes or len(relations) != len(sizes) - 1:
        raise ValueError("one relation per consecutive stage required")
    pairs = tuple(_relation(r, n, m) for r, n, m in zip(relations, sizes, sizes[1:]))
    live = [frozenset(range(sizes[-1]))]
    for r in reversed(pairs):
        live.append(frozenset(x for x, y in r if y in live[-1]))
    return tuple(reversed(live))


def chain_label_sets(labels, sizes, relations):
    """Return full set-valued root carriage at each stage, including conflicts."""
    sizes = tuple(_size(n) for n in sizes)
    relations = tuple(relations)
    if not sizes or len(relations) != len(sizes) - 1:
        raise ValueError("one relation per consecutive stage required")
    stages = [_initial(labels, sizes[0])]
    for r, n, m in zip(relations, sizes, sizes[1:]):
        stages.append(_carry(stages[-1], _relation(r, n, m), m))
    return tuple(stages)


@dataclass
class PartialHistoryAudit:
    sizes: dict
    witnesses: dict

    def maps_at(self, stage):
        self._check(stage)
        return tuple(sorted({c for (v, s) in self.witnesses if v == stage
                             if (c := named_map(s)) is not None}))

    def _check(self, stage):
        if stage not in self.sizes:
            raise ValueError("unknown stage")

    def conflict_witness(self, stage):
        self._check(stage)
        return next((p for (v, s), p in self.witnesses.items()
                     if v == stage and named_map(s) is None), None)

    def minimum_modes_at(self, stage):
        if self.conflict_witness(stage) is not None:
            raise ValueError("some walks have an ambiguous terminal map")
        maps = self.maps_at(stage)
        if not maps:
            raise ValueError("unreachable stage")
        return len(maps)


def audit_partial_history(sizes, root, labels, edges):
    """All finite walks, without making conflicts permanently absorbing.

    Each reachable node is (stage, tuple of nonempty root-label sets). The
    number of nodes is at most sum_v (2**q - 1)**n_v. Keep one shortest witness
    per node. A terminal conflict, not an intermediate one, blocks terminal
    history completion. Only target coverage is required at each edge.
    """
    sizes = dict(sizes)
    if root not in sizes:
        raise ValueError("unknown root")
    for n in sizes.values():
        _size(n)
    outgoing = {v: [] for v in sizes}
    for i, e in enumerate(edges):
        if e.source not in sizes or e.target not in sizes:
            raise ValueError("unknown edge endpoint")
        pairs = _relation(e.relation, sizes[e.source], sizes[e.target])
        outgoing[e.source].append((i, e.target, pairs))
    first = (root, _initial(labels, sizes[root]))
    witnesses = {first: ()}
    queue = deque([first])
    while queue:
        v, sets = queue.popleft()
        for i, w, pairs in outgoing[v]:
            nxt = (w, _carry(sets, pairs, sizes[w]))
            if nxt not in witnesses:
                witnesses[nxt] = witnesses[v, sets] + (i,)
                queue.append(nxt)
    return PartialHistoryAudit(sizes, witnesses)
