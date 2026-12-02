"""Synchronized pair reachability for fixed-root carried semantics.

No enumeration of complete carried maps is needed to detect a within-walk
conflict or compute conflict-free history-profile blocks. This is the
two-sided-total finite semantic contract, not an ecological dynamics model.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_history import WalkEdge, _validate, reachable_root_labels

PairNode = tuple[str, int, int]
Predecessor = tuple[PairNode, int] | None


@dataclass(frozen=True)
class PairWitness:
    """Two state paths following exactly the same sequence of replacement edges."""
    edge_indices: tuple[int, ...]
    state_pairs: tuple[PairNode, ...]
    initial_labels: tuple[int, int]


@dataclass
class SynchronizedPairAudit:
    """Explicit finite reachability evidence; does not store complete carried maps."""
    root: str
    initial: tuple[int, ...]
    sizes: dict[str, int]
    edges: tuple[WalkEdge, ...]
    label_sets: dict[str, tuple[frozenset[int], ...]]
    predecessors: dict[PairNode, Predecessor]

    def _check_stage(self, stage: str) -> None:
        if stage not in self.sizes:
            raise ValueError("unknown stage")

    def reachable(self, stage: str) -> bool:
        self._check_stage(stage)
        return any(self.label_sets[stage])

    def conflict(self, stage: str) -> bool:
        self._check_stage(stage)
        return any((stage, x, x) in self.predecessors for x in range(self.sizes[stage]))

    def status_at(self, stage: str) -> str:
        if not self.reachable(stage):
            return "UNREACHABLE"
        if self.conflict(stage):
            return "WITHIN_WALK_CONFLICT"
        if any(len(labels) != 1 for labels in self.label_sets[stage]):
            return "BETWEEN_WALK_DISAGREEMENT"
        return "COHERENT"

    def witness(self, stage: str, x: int, y: int) -> PairWitness | None:
        self._check_stage(stage)
        if any(not isinstance(z, int) or isinstance(z, bool)
               or not 0 <= z < self.sizes[stage] for z in (x, y)):
            raise ValueError("invalid state index")
        node = (stage, x, y)
        if node not in self.predecessors:
            return None
        nodes = [node]
        edges = []
        while self.predecessors[node] is not None:
            parent, i = self.predecessors[node]
            edges.append(i)
            node = parent
            nodes.append(node)
        v, a, b = node
        assert v == self.root and self.initial[a] != self.initial[b]
        return PairWitness(tuple(reversed(edges)), tuple(reversed(nodes)),
                           (self.initial[a], self.initial[b]))

    def conflict_witness(self, stage: str) -> PairWitness | None:
        self._check_stage(stage)
        # Insertion order is BFS discovery order, so this is a shortest
        # common-edge-sequence witness among diagonals at this stage.
        for v, x, y in self.predecessors:
            if v == stage and x == y:
                return self.witness(v, x, y)
        return None

    def profile_blocks(self, stage: str) -> tuple[tuple[int, ...], ...]:
        """Agreement under every complete carried map at a conflict-free stage."""
        if not self.reachable(stage):
            raise ValueError("unreachable stage has no history profile")
        if self.conflict(stage):
            raise ValueError("conflicting walk: no all-walk history profile")
        blocks: list[list[int]] = []
        for x in range(self.sizes[stage]):
            for block in blocks:
                if (stage, x, block[0]) not in self.predecessors:
                    block.append(x)
                    break
            else:
                blocks.append([x])
        return tuple(tuple(block) for block in blocks)

    def profile_pullback(self, edge_index: int) -> tuple[int, ...]:
        """Target-block to source-block surjection when the target is conflict-free."""
        if (not isinstance(edge_index, int) or isinstance(edge_index, bool)
                or not 0 <= edge_index < len(self.edges)):
            raise ValueError("invalid edge index")
        e = self.edges[edge_index]
        source, target = self.profile_blocks(e.source), self.profile_blocks(e.target)
        sx = {x: i for i, block in enumerate(source) for x in block}
        ty = {y: i for i, block in enumerate(target) for y in block}
        phi = [-1] * len(target)
        for x, y in e.relation:
            if phi[ty[y]] not in (-1, sx[x]):
                raise AssertionError("profile quotient has conflicting predecessor blocks")
            phi[ty[y]] = sx[x]
        if set(phi) != set(range(len(source))):
            raise AssertionError("profile pullback is not surjective")
        return tuple(phi)

    def root_profile_bound(self) -> int:
        """Multinomial bound on return-to-root modes, not all downstream modes."""
        blocks = self.profile_blocks(self.root)
        counts = Counter(self.initial[b[0]] for b in blocks)
        return factorial(len(blocks)) // prod(factorial(n) for n in counts.values())


def audit_synchronized_pairs(stages: Mapping[str, int], root: str,
                             root_labels: Iterable[int],
                             edges: Iterable[WalkEdge]) -> SynchronizedPairAudit:
    """Explore pairs following a common edge sequence; keep one BFS predecessor.

    The number of reached pairs is at most sum_v |X_v|^2. Outgoing lists
    are kept separate by edge, including parallel edges.
    """
    sizes, initial, edges, outgoing = _validate(stages, root, root_labels, edges)
    successors: list[dict[int, list[int]]] = []
    for edge in edges:
        rows = {x: [] for x in range(sizes[edge.source])}
        for x, y in edge.relation:
            rows[x].append(y)
        successors.append(rows)

    predecessors: dict[PairNode, Predecessor] = {
        (root, x, y): None for x, a in enumerate(initial)
        for y, b in enumerate(initial) if a != b
    }
    queue = deque(predecessors)
    while queue:
        current = queue.popleft()
        v, x, y = current
        for i in outgoing[v]:
            w = edges[i].target
            rows = successors[i]
            for a in rows[x]:
                for b in rows[y]:
                    nxt = (w, a, b)
                    if nxt not in predecessors:
                        predecessors[nxt] = (current, i)
                        queue.append(nxt)

    label_sets = reachable_root_labels(sizes, root, initial, edges)
    return SynchronizedPairAudit(root, initial, sizes, edges, label_sets, predecessors)
