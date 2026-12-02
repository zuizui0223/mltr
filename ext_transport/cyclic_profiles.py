"""Profile quotients and sharp root-return memory bounds for cyclic carriage.

This companion is conditional on all reachable finite walks being defined
under the existing two-sided-total, named-root-label contract. No biological
dynamics, edgewise exactness or new generic group theory is claimed.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_history import WalkEdge, WalkHistoryAudit, audit_walk_history

Blocks = tuple[tuple[int, ...], ...]


def multinomial_count(counts: Iterable[int]) -> int:
    """Number of arrangements with the prescribed named-label multiplicities."""
    counts = tuple(counts)
    if not counts or any(not isinstance(n, int) or isinstance(n, bool) or n < 1
                         for n in counts):
        raise ValueError("label multiplicities must be positive integers")
    return factorial(sum(counts)) // prod(factorial(n) for n in counts)


def _profile_blocks(maps: tuple[tuple[int, ...], ...], n: int) -> Blocks:
    """States are equivalent iff every reachable carried map agrees on them."""
    grouped: dict[tuple[int, ...], list[int]] = {}
    for x in range(n):
        profile = tuple(c[x] for c in maps)
        grouped.setdefault(profile, []).append(x)
    return tuple(tuple(xs) for xs in grouped.values())


def _block_ids(blocks: Blocks, n: int) -> tuple[int, ...]:
    result = [-1] * n
    for i, block in enumerate(blocks):
        for x in block:
            result[x] = i
    if min(result) < 0:
        raise AssertionError("profile partition does not cover the stage")
    return tuple(result)


def _histogram(labels: Iterable[int], q: int) -> tuple[int, ...]:
    counts = Counter(labels)
    result = tuple(counts[i] for i in range(q))
    if len(counts) != q or min(result) < 1:
        raise AssertionError("named root labels were not preserved")
    return result


@dataclass(frozen=True)
class CyclicProfileAudit:
    """Computed profile quotients and the exact root-component bound.

    Block IDs use first state occurrence. The pullback for edge e:u->v
    maps target block IDs to source block IDs (contravariant orientation).
    Only root-reachable stages and edges are included. The full map closure
    can be exponentially large; this is not an efficient counting oracle.
    """
    history: WalkHistoryAudit
    blocks: dict[str, Blocks]
    edge_pullbacks: dict[int, tuple[int, ...]]
    quotient_maps: dict[str, tuple[tuple[int, ...], ...]]
    root_component: tuple[str, ...]
    root_raw_histogram: tuple[int, ...]
    root_profile_histogram: tuple[int, ...]

    @property
    def root_mode_count(self) -> int:
        return len(self.quotient_maps[self.history.root])

    @property
    def root_profile_bound(self) -> int:
        return multinomial_count(self.root_profile_histogram)

    @property
    def root_raw_bound(self) -> int:
        return multinomial_count(self.root_raw_histogram)

    def walk_pullback(self, start: str, walk: Iterable[int]) -> tuple[str, tuple[int, ...]]:
        """Return the final stage and its block-to-start-block pullback."""
        if start not in self.blocks:
            raise ValueError("start stage is not reachable")
        v = start
        pullback = tuple(range(len(self.blocks[v])))
        for i in walk:
            if (not isinstance(i, int) or isinstance(i, bool)
                    or i not in self.edge_pullbacks):
                raise ValueError("invalid reachable edge index")
            edge = self.history.edges[i]
            if edge.source != v:
                raise ValueError("walk edges are not consecutive")
            pullback = tuple(pullback[j] for j in self.edge_pullbacks[i])
            v = edge.target
        return v, pullback


def audit_cyclic_profiles(stages: Mapping[str, int], root: str,
                          root_labels: Iterable[int],
                          edges: Iterable[WalkEdge]) -> CyclicProfileAudit:
    """Construct canonical profile blocks and the sharp root-return bound.

    Refuse any reachable conflict: the theorem concerns an all-defined walk
    universe, not only a selected subset of successful histories.
    """
    history = audit_walk_history(stages, root, root_labels, edges)
    history.minimum_running_modes()
    maps = {v: history.maps_at(v) for v in history.sizes if history.reachable(v)}
    blocks = {v: _profile_blocks(cs, history.sizes[v]) for v, cs in maps.items()}
    block_ids = {v: _block_ids(bs, history.sizes[v]) for v, bs in blocks.items()}
    quotient_maps = {
        v: tuple(sorted({tuple(c[b[0]] for b in blocks[v]) for c in cs}))
        for v, cs in maps.items()
    }
    if any(len(quotient_maps[v]) != len(cs) for v, cs in maps.items()):
        raise AssertionError("profile quotient lost a named map")

    pullbacks: dict[int, tuple[int, ...]] = {}
    predecessors: dict[str, set[str]] = {v: set() for v in maps}
    for i, edge in enumerate(history.edges):
        u, v = edge.source, edge.target
        if u not in maps:
            continue
        phi = [-1] * len(blocks[v])
        for x, y in edge.relation:
            a, b = block_ids[u][x], block_ids[v][y]
            if phi[b] not in (-1, a):
                raise AssertionError("target profile has incompatible predecessor profiles")
            phi[b] = a
        if set(phi) != set(range(len(blocks[u]))):
            raise AssertionError("edge pullback is not surjective")
        pullbacks[i] = tuple(phi)
        images = {tuple(c[j] for j in phi) for c in quotient_maps[u]}
        if len(images) != len(quotient_maps[u]) or not images <= set(quotient_maps[v]):
            raise AssertionError("edge does not preserve the declared reachable maps")
        predecessors[v].add(u)

    # All stages in maps are reachable from root. Those also reaching root
    # comprise its strongly connected component.
    back = {root}
    pending = [root]
    while pending:
        for u in predecessors[pending.pop()]:
            if u not in back:
                back.add(u)
                pending.append(u)
    root_component = tuple(sorted(back))

    q = max(history.initial) + 1
    raw_hist = _histogram(history.initial, q)
    profile_hist = _histogram((history.initial[b[0]] for b in blocks[root]), q)
    for v in root_component:
        if (len(blocks[v]) != len(blocks[root])
                or len(quotient_maps[v]) != len(quotient_maps[root])):
            raise AssertionError("profile or mode counts changed inside the root SCC")
        if any(_histogram(c, q) != profile_hist for c in quotient_maps[v]):
            raise AssertionError("root-component quotient label histogram changed")
    if any(b > a for a, b in zip(raw_hist, profile_hist)):
        raise AssertionError("profile histogram exceeds initial raw histogram")
    result = CyclicProfileAudit(history, blocks, pullbacks, quotient_maps,
                               root_component, raw_hist, profile_hist)
    if not (result.root_mode_count <= result.root_profile_bound <= result.root_raw_bound):
        raise AssertionError("root-return multinomial bound violated")
    return result
