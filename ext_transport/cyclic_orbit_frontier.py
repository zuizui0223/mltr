"""Exact history-mode counts on the SCC ancestors of a declared terminal.

Use named-color orbit representatives, not all terminal maps. A cross-SCC
edge can transfer a whole upstream orbit as one seed when every upstream
generator lifts through its profile pullback to the receiving group.
Otherwise expand that upstream orbit with an explicit, fail-closed budget.
The optional partial_lifts path first compresses via exact lift subgroups
and double-coset representatives, with a separate coset budget.
The optional symmetric_dp path computes weighted histogram support directly
when both return groups are full symmetric, without any coset transversal.
The optional block_dp generalizes this to independent symmetric products.
No polynomial-time or empirical ecological claim is made.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_history import WalkEdge
from .cyclic_pair_audit import audit_synchronized_pairs
from .cyclic_group_count import _composition, _inverse, count_coloring_orbit

Coloring = tuple[int, ...]


class ExpansionLimitExceeded(ValueError):
    """The exact count was not obtained; no partial count is returned."""


class ColoringTransporter:
    """Exact named-color transporter via a stabilizer-chain search.

    Return p in G with c[p(i)]=d[i], or None. No orbit list is needed.
    A generic search may still examine exponentially many group elements.
    """

    def __init__(self, degree: int, generators: Iterable[tuple[int, ...]]):
        import sympy
        from sympy.combinatorics import Permutation, PermutationGroup

        if sympy.__version__ != "1.14.0":
            raise RuntimeError("group-count backend requires SymPy 1.14.0")
        if not isinstance(degree, int) or isinstance(degree, bool) or degree < 1:
            raise ValueError("degree must be a positive integer")
        self.degree = degree
        self.identity = tuple(range(degree))
        self.generators = tuple(tuple(g) for g in generators)
        for g in self.generators:
            if (len(g) != degree or any(not isinstance(i, int) or isinstance(i, bool)
                                         for i in g) or set(g) != set(self.identity)):
                raise ValueError("invalid group generator")
        self.group = PermutationGroup([
            Permutation(list(g), size=degree) for g in self.generators
        ] or [Permutation(list(self.identity), size=degree)])
        self.order = int(self.group.order())
        self.point_orbits = tuple(tuple(sorted(o)) for o in self.group.orbits())
        # Every group preserves its point orbits. Equality of orders certifies
        # the entire independent direct product, not just transitivity.
        self.is_symmetric_product = self.order == prod(
            factorial(len(o)) for o in self.point_orbits
        )
        self.base = tuple(self.group.base)
        self.transversals = tuple(tuple(tuple(p(i) for i in range(degree))
                                       for p in table.values())
                                  for table in self.group.basic_transversals)

    def signature(self, colors: Coloring):
        if len(colors) != self.degree:
            raise ValueError("coloring degree mismatch")
        return tuple(tuple(sorted(Counter(colors[i] for i in orbit).items()))
                     for orbit in self.point_orbits)

    def find(self, c: Coloring, d: Coloring) -> tuple[int, ...] | None:
        c, d = tuple(c), tuple(d)
        if self.signature(c) != self.signature(d):
            return None
        if c == d:
            return self.identity
        from sympy.combinatorics import Permutation
        if self.order == 1:
            return None
        if len(set(c)) == self.degree:
            inverse_colors = {color: i for i, color in enumerate(c)}
            p = tuple(inverse_colors[color] for color in d)
            return p if self.group.contains(Permutation(list(p), size=self.degree)) else None
        if self.is_symmetric_product:
            # Signature equality is sufficient only for the full independent
            # product; construct a within-point-orbit transporter directly.
            p = [-1] * self.degree
            for orbit in self.point_orbits:
                positions = {}
                for i in orbit:
                    positions.setdefault(c[i], deque()).append(i)
                for i in orbit:
                    p[i] = positions[d[i]].popleft()
            return tuple(p)

        # A stabilizer-chain transversal at depth k fixes all earlier
        # base points. Conventional composition p after t therefore
        # preserves earlier matched colors. At a leaf verify all points.
        stack = [(0, self.identity)]
        while stack:
            k, p = stack.pop()
            if k == len(self.base):
                if tuple(c[j] for j in p) == d:
                    if not self.group.contains(Permutation(list(p), size=self.degree)):
                        raise AssertionError("transporter not in group")
                    return p
                continue
            i = self.base[k]
            for t in reversed(self.transversals[k]):
                if c[p[t[i]]] == d[i]:
                    stack.append((k + 1, _composition(p, t)))
        return None

    def lifts(self, source_generators, pullback: tuple[int, ...]) -> bool:
        """Sufficient whole-orbit transfer criterion, independent of coloring."""
        if len(pullback) != self.degree:
            raise ValueError("pullback degree mismatch")
        return all(self.find(pullback, _composition(g, pullback)) is not None
                   for g in source_generators)


@dataclass(frozen=True)
class OrbitRepresentative:
    coloring: Coloring
    size: int
    stabilizer_order: int


@dataclass(frozen=True)
class ComponentCount:
    anchor: str
    stages: tuple[str, ...]
    profile_degree: int
    group_order: int
    generators: tuple[tuple[int, ...], ...]
    orbit_representatives: tuple[OrbitRepresentative, ...]

    @property
    def mode_count(self) -> int:
        return sum(o.size for o in self.orbit_representatives)


@dataclass(frozen=True)
class HistoryOrbitFrontier:
    terminal: str
    components: tuple[ComponentCount, ...]
    liftable_edges: tuple[int, ...]
    expanded_edges: tuple[int, ...]
    expanded_source_colorings: int
    partial_lift_edges: tuple[int, ...] = ()
    partial_lift_cosets: int = 0
    partial_lift_seeds: int = 0
    # (edge, source group order, lift group order, source orbit size,
    #  cosets examined, representatives passed)
    partial_lift_audit: tuple[tuple[int, int, int, int, int, int], ...] = ()
    symmetric_dp_edges: tuple[int, ...] = ()
    symmetric_dp_transitions: int = 0
    symmetric_dp_seeds: int = 0
    # (edge, source orbit size, transition attempts, total layer states, seeds)
    symmetric_dp_audit: tuple[tuple[int, int, int, int, int], ...] = ()
    block_dp_edges: tuple[int, ...] = ()
    block_dp_transitions: int = 0
    block_dp_seeds: int = 0
    # (edge, source orbit size, transition attempts, total layer states, seeds)
    block_dp_audit: tuple[tuple[int, int, int, int, int], ...] = ()

    @property
    def counts_by_stage(self) -> dict[str, int]:
        return {v: c.mode_count for c in self.components for v in c.stages}

    @property
    def minimum_modes(self) -> int:
        return self.counts_by_stage[self.terminal]


def _reach(start, adjacency):
    visited = {start}
    queue = deque([start])
    while queue:
        for v in adjacency[queue.popleft()]:
            if v not in visited:
                visited.add(v)
                queue.append(v)
    return visited


def _expand_orbit(seed, generators):
    """Fallback only: distinct colorings of ONE upstream orbit, not paths."""
    seen = {seed}
    queue = deque([seed])
    while queue:
        c = queue.popleft()
        yield c
        for g in generators:
            nxt = _composition(c, g)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)


def count_history_frontier(stages: Mapping[str, int], root: str,
                           root_labels: Iterable[int], edges: Iterable[WalkEdge],
                           terminal: str, *, max_expanded: int = 100_000,
                           partial_lifts: bool = False, max_cosets: int = 100_000,
                           symmetric_dp: bool = False,
                           max_dp_transitions: int = 1_000_000,
                           block_dp: bool = False,
                           max_block_dp_transitions: int = 1_000_000
                           ) -> HistoryOrbitFrontier:
    """Exact all-walk count for terminal and its root-reachable ancestors.

    The bound limits the number of distinct upstream colorings expanded,
    summed across nonliftable inter-SCC edges. Zero disallows all fallback
    expansion. It is NOT a runtime bound on group/stabilizer searches.
    With partial_lifts=True, prefer a lift-subgroup transversal if its
    index is smaller than the source orbit and it fits max_cosets, summed
    across used transversals. With symmetric_dp=True, on a nonliftable edge
    between full symmetric groups prefer exact weighted-histogram DP over
    either expansion strategy. Its separate cumulative transition budget
    fails closed if exhausted (no silent fallback). The old default and its
    audit remain intact. With block_dp=True, a separate exact DP handles
    full independent products of symmetric groups, with its own cumulative
    max_block_dp_transitions budget. If both options are enabled, the original
    full-symmetric DP retains precedence. None of these budgets bounds
    generic group searches.
    """
    if (not isinstance(max_expanded, int) or isinstance(max_expanded, bool)
            or max_expanded < 0):
        raise ValueError("max_expanded must be a nonnegative integer")
    if not isinstance(partial_lifts, bool):
        raise ValueError("partial_lifts must be boolean")
    if (not isinstance(max_cosets, int) or isinstance(max_cosets, bool)
            or max_cosets < 0):
        raise ValueError("max_cosets must be a nonnegative integer")
    if not isinstance(symmetric_dp, bool):
        raise ValueError("symmetric_dp must be boolean")
    if (not isinstance(max_dp_transitions, int) or isinstance(max_dp_transitions, bool)
            or max_dp_transitions < 0):
        raise ValueError("max_dp_transitions must be a nonnegative integer")
    if not isinstance(block_dp, bool):
        raise ValueError("block_dp must be boolean")
    if (not isinstance(max_block_dp_transitions, int)
            or isinstance(max_block_dp_transitions, bool)
            or max_block_dp_transitions < 0):
        raise ValueError("max_block_dp_transitions must be a nonnegative integer")
    audit = audit_synchronized_pairs(stages, root, root_labels, edges)
    if not audit.reachable(terminal):
        raise ValueError("unreachable terminal")
    if audit.conflict(terminal):
        raise ValueError("conflicting terminal walk: no complete history-mode count")

    # Restrict to reachable stages that can reach the requested terminal.
    reverse = {v: [] for v in audit.sizes}
    for e in audit.edges:
        reverse[e.target].append(e.source)
    relevant = {v for v in _reach(terminal, reverse) if audit.reachable(v)}
    if any(audit.conflict(v) for v in relevant):
        raise AssertionError("conflict failed to propagate to terminal")
    out = {v: [] for v in relevant}
    back = {v: [] for v in relevant}
    edge_ids = []
    for i, e in enumerate(audit.edges):
        if e.source in relevant and e.target in relevant:
            out[e.source].append(e.target)
            back[e.target].append(e.source)
            edge_ids.append(i)

    # Explicit SCC partition by mutual reachability; no recursion.
    owner = {}
    components = {}
    for v in sorted(relevant):
        if v in owner:
            continue
        members = tuple(sorted(_reach(v, out) & _reach(v, back)))
        anchor = root if root in members else members[0]
        components[anchor] = members
        owner.update((u, anchor) for u in members)

    blocks = {v: audit.profile_blocks(v) for v in relevant}
    pullbacks = {i: audit.profile_pullback(i) for i in edge_ids}
    inner = {v: [] for v in relevant}
    incoming = {a: [] for a in components}
    next_components = {a: set() for a in components}
    predecessors = {a: set() for a in components}
    for i in edge_ids:
        e = audit.edges[i]
        a, b = owner[e.source], owner[e.target]
        if a == b:
            inner[e.source].append(i)
        else:
            incoming[b].append(i)
            next_components[a].add(b)
            predecessors[b].add(a)

    frames = {}
    engines = {}
    for a, members in components.items():
        n = len(blocks[a])
        identity = tuple(range(n))
        frames[a] = identity
        queue = deque([a])
        while queue:
            u = queue.popleft()
            for i in inner[u]:
                v = audit.edges[i].target
                phi = pullbacks[i]
                if len(phi) != n or set(phi) != set(identity):
                    raise AssertionError("internal SCC pullback not bijective")
                if v not in frames:
                    frames[v] = _composition(frames[u], phi)
                    queue.append(v)
        if any(v not in frames for v in members):
            raise AssertionError("SCC reference frames incomplete")
        gens = []
        for u in members:
            for i in inner[u]:
                v = audit.edges[i].target
                gens.append(_composition(_composition(frames[u], pullbacks[i]),
                                         _inverse(frames[v])))
        engines[a] = ColoringTransporter(n, gens)

    # Topological propagation on the condensation DAG.
    indegree = {a: len(p) for a, p in predecessors.items()}
    ready = deque(sorted(a for a, d in indegree.items() if d == 0))
    results = {}
    liftable, expanded = [], []
    expanded_count = 0
    partial_edges = []
    coset_count = seed_count = 0
    partial_audit = []
    dp_edges = []
    dp_transitions = dp_seeds = 0
    dp_audit = []
    block_edges = []
    block_transitions = block_seeds = 0
    block_audit = []
    while ready:
        a = ready.popleft()
        engine = engines[a]
        full_symmetric = engine.order == factorial(engine.degree)
        representatives = []
        buckets = {}

        def admit(c):
            signature = engine.signature(c)
            if ((symmetric_dp and full_symmetric)
                    or (block_dp and engine.is_symmetric_product)):
                # The ordered point-orbit histograms are complete invariants
                # for the full independent product, including S_n itself.
                if signature in buckets:
                    return
                stab_order = prod(
                    factorial(k) for point_orbit in engine.point_orbits
                    for k in Counter(c[i] for i in point_orbit).values()
                )
                orbit = OrbitRepresentative(c, engine.order // stab_order, stab_order)
            else:
                for previous in buckets.get(signature, ()):
                    if engine.find(previous.coloring, c) is not None:
                        return
                count = count_coloring_orbit(c, engine.generators)
                if count.group_order != engine.order:
                    raise AssertionError("inconsistent receiving group order")
                orbit = OrbitRepresentative(c, count.mode_count, count.stabilizer_order)
            representatives.append(orbit)
            buckets.setdefault(signature, []).append(orbit)

        if a == root:
            admit(tuple(audit.initial[b[0]] for b in blocks[root]))
        for i in incoming[a]:
            e = audit.edges[i]
            source = owner[e.source]
            previous = results[source]
            psi = _composition(_composition(frames[e.source], pullbacks[i]),
                               _inverse(frames[e.target]))
            if set(psi) != set(range(previous.profile_degree)):
                raise AssertionError("inter-component pullback not onto")
            if engine.lifts(previous.generators, psi):
                liftable.append(i)
                for orbit in previous.orbit_representatives:
                    admit(_composition(orbit.coloring, psi))
            elif (symmetric_dp and full_symmetric
                    and previous.group_order == factorial(previous.profile_degree)):
                from .cyclic_symmetric_histograms import (
                    weighted_histogram_support, HistogramBudgetExceeded,
                )
                dp_edges.append(i)
                for orbit in previous.orbit_representatives:
                    try:
                        support = weighted_histogram_support(
                            orbit.coloring, psi,
                            max_transitions=max_dp_transitions-dp_transitions,
                        )
                    except HistogramBudgetExceeded as exc:
                        raise ExpansionLimitExceeded(
                            f"exact count unavailable: edge {i}: {exc}"
                        ) from exc
                    if support.source_mode_count != orbit.size:
                        raise AssertionError("full symmetric source orbit mismatch")
                    dp_transitions += support.transition_attempts
                    dp_seeds += len(support.seeds)
                    dp_audit.append((i, orbit.size, support.transition_attempts,
                                     sum(support.layer_state_counts), len(support.seeds)))
                    for seed in support.seeds:
                        admit(seed.target_coloring)
            elif (block_dp and engine.is_symmetric_product
                    and engines[source].is_symmetric_product):
                from .cyclic_block_histograms import (
                    block_histogram_support, HistogramBudgetExceeded,
                )
                block_edges.append(i)
                for orbit in previous.orbit_representatives:
                    try:
                        support = block_histogram_support(
                            orbit.coloring, psi, engines[source].point_orbits,
                            engine.point_orbits,
                            max_transitions=max_block_dp_transitions-block_transitions,
                        )
                    except HistogramBudgetExceeded as exc:
                        raise ExpansionLimitExceeded(
                            f"exact count unavailable: edge {i}: {exc}"
                        ) from exc
                    if support.source_mode_count != orbit.size:
                        raise AssertionError("symmetric product source orbit mismatch")
                    block_transitions += support.transition_attempts
                    block_seeds += len(support.seeds)
                    block_audit.append((i, orbit.size, support.transition_attempts,
                                        sum(support.layer_state_counts), len(support.seeds)))
                    for seed in support.seeds:
                        admit(seed.target_coloring)
            else:
                # Exact K is computed only when the caller opts in, and once
                # per edge. Preserve prior behavior if partial_lifts is False.
                lift = None
                if partial_lifts:
                    from .cyclic_partial_lifts import liftable_subgroup, double_coset_seeds
                    lift = liftable_subgroup(engines[source], engine, psi)
                index = previous.group_order // lift.order if lift is not None else None
                for orbit in previous.orbit_representatives:
                    if (lift is not None and index < orbit.size
                            and coset_count + index <= max_cosets):
                        compressed = double_coset_seeds(
                            engines[source], lift, orbit.coloring, orbit.size,
                            max_cosets=max_cosets-coset_count,
                        )
                        if i not in partial_edges:
                            partial_edges.append(i)
                        coset_count += compressed.cosets_examined
                        seed_count += len(compressed.colorings)
                        partial_audit.append((i, compressed.source_group_order,
                                              compressed.lift_group_order,
                                              orbit.size, compressed.cosets_examined,
                                              len(compressed.colorings)))
                        for c in compressed.colorings:
                            admit(_composition(c, psi))
                        continue
                    if i not in expanded:
                        expanded.append(i)
                    needed = orbit.size
                    if expanded_count + needed > max_expanded:
                        raise ExpansionLimitExceeded(
                            f"exact count unavailable: edge {i} needs {needed} "
                            f"upstream colorings, {max_expanded-expanded_count} remaining"
                        )
                    n_seen = 0
                    for c in _expand_orbit(orbit.coloring, previous.generators):
                        admit(_composition(c, psi))
                        n_seen += 1
                    if n_seen != orbit.size:
                        raise AssertionError("upstream expansion disagrees with orbit count")
                    expanded_count += n_seen
        if not representatives:
            raise AssertionError("reachable component without an ingress orbit")
        report = ComponentCount(a, components[a], engine.degree, engine.order,
                                engine.generators, tuple(representatives))
        if any(report.mode_count < results[p].mode_count for p in predecessors[a]):
            raise AssertionError("history count decreased along a total edge")
        results[a] = report
        for b in sorted(next_components[a]):
            indegree[b] -= 1
            if indegree[b] == 0:
                ready.append(b)
    if set(results) != set(components):
        raise AssertionError("incomplete SCC condensation traversal")
    return HistoryOrbitFrontier(terminal, tuple(results.values()), tuple(liftable),
                                tuple(expanded), expanded_count, tuple(partial_edges),
                                coset_count, seed_count, tuple(partial_audit),
                                tuple(dp_edges), dp_transitions, dp_seeds, tuple(dp_audit),
                                tuple(block_edges), block_transitions, block_seeds,
                                tuple(block_audit))
