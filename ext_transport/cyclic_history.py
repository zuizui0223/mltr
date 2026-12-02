"""Finite-walk closure for named inherited root labels.

Semantic companion to the DAG-specific path/history certificates. This module
accepts declared product-state sizes and a supplied root-label map; it does not
certify the operational exactness of the root or infer ecological relations.
Cycles (including self-loops) retain the fixed INITIAL root assignment, never
reinitializing it on revisits. None represents a conflicted carried map.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from .exact import canonical_labels

Labels = tuple[int, ...]
Pair = tuple[int, int]
Path = tuple[int, ...]
Node = tuple[str, Labels | None]


@dataclass(frozen=True)
class WalkEdge:
    source: str
    target: str
    relation: tuple[Pair, ...]


def _validate(stages: Mapping[str, int], root: str, labels: Iterable[int],
              edges: Iterable[WalkEdge]):
    sizes = dict(stages)
    if (not sizes or root not in sizes
            or any(not isinstance(v, str) or not v or
                   not isinstance(n, int) or isinstance(n, bool) or n < 1
                   for v, n in sizes.items())):
        raise ValueError("invalid stage names, sizes, or root")
    initial = canonical_labels(labels, sizes[root])
    normalized = []
    outgoing = {v: [] for v in sizes}
    for i, e in enumerate(edges):
        if not isinstance(e, WalkEdge) or e.source not in sizes or e.target not in sizes:
            raise ValueError("invalid replacement edge")
        pairs = []
        for pair in e.relation:
            try:
                x, y = pair
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid relation pair") from exc
            if (not isinstance(x, int) or isinstance(x, bool)
                    or not isinstance(y, int) or isinstance(y, bool)
                    or not 0 <= x < sizes[e.source]
                    or not 0 <= y < sizes[e.target]):
                raise ValueError("relation index outside declared stage")
            pairs.append((x, y))
        pairs = tuple(sorted(set(pairs)))
        if ({x for x, _ in pairs} != set(range(sizes[e.source]))
                or {y for _, y in pairs} != set(range(sizes[e.target]))):
            raise ValueError("replacement relation must be total on BOTH sides")
        normalized.append(WalkEdge(e.source, e.target, pairs))
        outgoing[e.source].append(i)
    return sizes, initial, tuple(normalized), outgoing


def _carry(labels: Labels | None, relation: tuple[Pair, ...], n: int) -> Labels | None:
    """Carry through a prevalidated total relation, preserving named labels."""
    if labels is None:
        return None
    target = [-1] * n
    for x, y in relation:
        if target[y] >= 0 and target[y] != labels[x]:
            return None
        target[y] = labels[x]
    assert min(target) >= 0
    return tuple(target)


@dataclass
class WalkHistoryAudit:
    """Reachable stage/map pairs and one finite witness walk for each."""
    root: str
    initial: Labels
    edges: tuple[WalkEdge, ...]
    sizes: dict[str, int]
    witness_by_node: dict[Node, Path]

    def maps_at(self, stage: str) -> tuple[Labels, ...]:
        if stage not in self.sizes:
            raise ValueError("unknown stage")
        return tuple(sorted(labels for v, labels in self.witness_by_node
                            if v == stage and labels is not None))

    def conflict_witness(self, stage: str) -> Path | None:
        if stage not in self.sizes:
            raise ValueError("unknown stage")
        return self.witness_by_node.get((stage, None))

    def reachable(self, stage: str) -> bool:
        if stage not in self.sizes:
            raise ValueError("unknown stage")
        return any(v == stage for v, _ in self.witness_by_node)

    def coherent_at(self, stage: str) -> bool:
        return self.conflict_witness(stage) is None and len(self.maps_at(stage)) == 1

    def minimum_modes_at(self, stage: str) -> int:
        if not self.reachable(stage):
            raise ValueError("unreachable stage has no history-mode count")
        if self.conflict_witness(stage) is not None:
            raise ValueError("a conflicting walk cannot be repaired by history modes alone")
        return len(self.maps_at(stage))

    def minimum_running_modes(self) -> int:
        """Known current stage and chosen edge; all reachable walks must be defined."""
        return max(self.minimum_modes_at(v) for v in self.sizes if self.reachable(v))

    def running_mode_update(self, edge_index: int, mode: int) -> int:
        """Decode by source stage, carry through the edge, encode at target stage.

        Mode IDs are reused across stages; maps_at orders named tuples
        lexicographically. Only reachable source-stage/mode pairs are accepted.
        """
        self.minimum_running_modes()  # refuse a partial machine with hidden failures
        if (not isinstance(edge_index, int) or isinstance(edge_index, bool)
                or not 0 <= edge_index < len(self.edges)):
            raise ValueError("invalid edge index")
        edge = self.edges[edge_index]
        maps = self.maps_at(edge.source)
        if (not isinstance(mode, int) or isinstance(mode, bool)
                or not 0 <= mode < len(maps)):
            raise ValueError("unreachable source mode")
        target = _carry(maps[mode], edge.relation, self.sizes[edge.target])
        if target is None:
            raise AssertionError("defined running machine encountered a conflict")
        return self.maps_at(edge.target).index(target)


def audit_walk_history(stages: Mapping[str, int], root: str,
                       root_labels: Iterable[int], edges: Iterable[WalkEdge]) -> WalkHistoryAudit:
    """Explore all finite walks by finite stage/map closure, not path enumeration."""
    sizes, initial, edges, outgoing = _validate(stages, root, root_labels, edges)
    first = (root, initial)
    witness: dict[Node, Path] = {first: ()}
    queue = deque([first])
    while queue:
        node = queue.popleft()
        v, labels = node
        for i in outgoing[v]:
            edge = edges[i]
            successor = (edge.target, _carry(labels, edge.relation, sizes[edge.target]))
            if successor not in witness:
                witness[successor] = witness[node] + (i,)
                queue.append(successor)
    return WalkHistoryAudit(root, initial, edges, sizes, witness)


def reachable_root_labels(stages: Mapping[str, int], root: str,
                          root_labels: Iterable[int],
                          edges: Iterable[WalkEdge]) -> dict[str, tuple[frozenset[int], ...]]:
    """Polynomial-size coherence-only closure, with named root-label sets.

    A reachable stage is coherent across ALL walks iff every returned set is a
    singleton. An unreachable stage has empty sets. Unlike full-map closure,
    this cannot distinguish same-walk conflict from disagreement across walks.
    """
    sizes, initial, edges, _ = _validate(stages, root, root_labels, edges)
    adjacency = {(v, x): [] for v, n in sizes.items() for x in range(n)}
    labels = {v: [set() for _ in range(n)] for v, n in sizes.items()}
    for e in edges:
        for x, y in e.relation:
            adjacency[e.source, x].append((e.target, y))
    queue = deque()
    for x, q in enumerate(initial):
        labels[root][x].add(q)
        queue.append((root, x, q))
    while queue:
        v, x, q = queue.popleft()
        for w, y in adjacency[v, x]:
            if q not in labels[w][y]:
                labels[w][y].add(q)
                queue.append((w, y, q))
    return {v: tuple(frozenset(row) for row in values) for v, values in labels.items()}
