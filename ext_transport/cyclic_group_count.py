"""Exact root-SCC history-mode counting via a generated permutation group.

The synchronized-pair audit supplies profile blocks without enumerating
complete carried maps. This module turns internal profile pullbacks into
root-coordinate permutations, then counts the initial coloring's orbit by
orbit/stabilizer. Named labels, fixed initial root, and two-sided-total
relations are essential. Only walks ending in the root SCC are counted.

SymPy 1.14.0 is an optional dependency for the group-order backend. Its
general subgroup search can take exponential time; we do not claim a
polynomial algorithm for arbitrary color stabilizers.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_history import WalkEdge
from .cyclic_pair_audit import audit_synchronized_pairs

PermutationTuple = tuple[int, ...]


def _composition(f: PermutationTuple, g: PermutationTuple) -> PermutationTuple:
    """Conventional function composition f after g."""
    return tuple(f[j] for j in g)


def _inverse(p: PermutationTuple) -> PermutationTuple:
    if set(p) != set(range(len(p))):
        raise AssertionError("profile pullback must be a bijection in the root SCC")
    inv = [-1] * len(p)
    for i, j in enumerate(p):
        inv[j] = i
    return tuple(inv)


@dataclass(frozen=True)
class RootLoopPresentation:
    """A generator for each internal edge, expressed on root profile blocks.

    Edge indices refer to the original input order, including parallel edges.
    Frames are pullbacks along one selected root-to-stage path.
    """
    root: str
    root_component: tuple[str, ...]
    root_blocks: tuple[tuple[int, ...], ...]
    initial_coloring: tuple[int, ...]
    frames: tuple[tuple[str, PermutationTuple], ...]
    frame_paths: tuple[tuple[str, tuple[int, ...]], ...]
    edge_generators: tuple[tuple[int, PermutationTuple], ...]

    @property
    def degree(self) -> int:
        return len(self.root_blocks)

    @property
    def profile_bound(self) -> int:
        return factorial(self.degree) // prod(
            factorial(n) for n in Counter(self.initial_coloring).values()
        )


def root_loop_presentation(stages: Mapping[str, int], root: str,
                           root_labels: Iterable[int],
                           edges: Iterable[WalkEdge]) -> RootLoopPresentation:
    """Produce root-loop group generators using pair reachability, not maps.

    A root conflict invalidates the all-walk mode count. A downstream conflict
    that cannot return to the root does not invalidate the root SCC.
    """
    audit = audit_synchronized_pairs(stages, root, root_labels, edges)
    if audit.conflict(root):
        raise ValueError("conflicting root-return walk: no complete history-mode count")

    # All vertices in the root SCC are both root-reachable and able to return.
    reverse = {v: [] for v in audit.sizes}
    for e in audit.edges:
        reverse[e.target].append(e.source)
    can_return = {root}
    queue = deque([root])
    while queue:
        for u in reverse[queue.popleft()]:
            if u not in can_return:
                can_return.add(u)
                queue.append(u)
    component = tuple(sorted(v for v in can_return if audit.reachable(v)))
    members = set(component)
    root_blocks = audit.profile_blocks(root)
    degree = len(root_blocks)
    identity = tuple(range(degree))

    # Each internal edge pulls target profile blocks back to source blocks.
    internal = {}
    outgoing = {v: [] for v in component}
    for i, e in enumerate(audit.edges):
        if e.source in members and e.target in members:
            phi = audit.profile_pullback(i)
            if len(phi) != degree or set(phi) != set(identity):
                raise AssertionError("SCC profile cardinality/bijection invariant failed")
            internal[i] = phi
            outgoing[e.source].append(i)

    # F_v is a bijection B_v -> B_r carried along a reference path P_v.
    frames = {root: identity}
    paths: dict[str, tuple[int, ...]] = {root: ()}
    queue = deque([root])
    while queue:
        u = queue.popleft()
        for i in outgoing[u]:
            v = audit.edges[i].target
            if v not in frames:
                frames[v] = _composition(frames[u], internal[i])
                paths[v] = paths[u] + (i,)
                queue.append(v)
    if set(frames) != members:
        raise AssertionError("reference frames do not cover root SCC")

    # F_u phi_e F_v^-1. Each is a product of a closed-walk pullback
    # and the inverse of a closed-walk pullback; see companion proof.
    generators = tuple(
        (i, _composition(_composition(frames[audit.edges[i].source], phi),
                         _inverse(frames[audit.edges[i].target])))
        for i, phi in internal.items()
    )
    return RootLoopPresentation(
        root, component, root_blocks,
        tuple(audit.initial[b[0]] for b in root_blocks),
        tuple((v, frames[v]) for v in component),
        tuple((v, paths[v]) for v in component),
        generators,
    )


@dataclass(frozen=True)
class ColoringOrbitCount:
    group_order: int
    stabilizer_order: int
    mode_count: int
    method: str
    backend: str

    @property
    def fixed_length_bits(self) -> int:
        """ceil(log2(mode_count)), with exact integer arithmetic."""
        return (self.mode_count - 1).bit_length()


def count_coloring_orbit(colors: Iterable[int],
                         generators: Iterable[PermutationTuple]) -> ColoringOrbitCount:
    """Count a named coloring orbit without constructing its members.

    SymPy's Schreier-Sims group order and subgroup_search are standard
    algorithms. We pin the optional version because the latter's partial
    test callbacks receive the list of current partial transversal words in
    that release. A callback uses only base images fixed at its search depth.
    """
    colors = tuple(colors)
    n = len(colors)
    if not n or any(not isinstance(x, int) or isinstance(x, bool) or x < 0
                    for x in colors):
        raise ValueError("coloring must contain nonnegative integer labels")
    gens = tuple(tuple(g) for g in generators)
    for g in gens:
        if (len(g) != n or any(not isinstance(x, int) or isinstance(x, bool) for x in g)
                or set(g) != set(range(n))):
            raise ValueError("each generator must permute the coloring positions")

    try:
        import sympy
        from sympy.combinatorics import Permutation, PermutationGroup
    except ImportError as exc:
        raise ImportError("install ext-ecological-transport[groups] for exact group counting") from exc
    if sympy.__version__ != "1.14.0":
        raise RuntimeError("group-count backend requires SymPy 1.14.0")

    group = PermutationGroup([Permutation(list(g), size=n) for g in gens]
                             or [Permutation(list(range(n)), size=n)])
    order = int(group.order())

    def preserves(g):
        return all(colors[i] == colors[g(i)] for i in range(n))

    if order == 1:
        stab_order, method = 1, "trivial_group"
    elif all(preserves(g) for g in group.generators):
        stab_order, method = order, "coloring_fixed_by_generators"
    elif len(set(colors)) == n:
        stab_order, method = 1, "distinct_named_labels"
    elif order == factorial(n):
        # The subgroup has the full symmetric-group order, so it is S_n.
        # Ordered color-class stabilizer is a product of symmetric groups.
        stab_order = prod(factorial(k) for k in Counter(colors).values())
        method = "full_symmetric_group"
    else:
        base, strong_gens = group.schreier_sims_incremental()
        # SymPy 1.14.0 passes the partial-word list to each tests[level].
        # Once a base image violates its initial named color, no continuation
        # can repair that fixed image.
        tests = [
            lambda words, level=l: all(
                colors[i] == colors[words[level](i)] for i in base[:level + 1]
            )
            for l in range(len(base))
        ]
        stabilizer = group.subgroup_search(
            preserves, base=base, strong_gens=strong_gens, tests=tests
        )
        if not all(group.contains(g) and preserves(g) for g in stabilizer.generators):
            raise AssertionError("computed subgroup generators fail membership/color check")
        stab_order, method = int(stabilizer.order()), "color_stabilizer_backtrack"

    if not 1 <= stab_order <= order or order % stab_order:
        raise AssertionError("invalid orbit-stabilizer orders")
    return ColoringOrbitCount(order, stab_order, order // stab_order,
                              method, "SymPy " + sympy.__version__)


@dataclass(frozen=True)
class RootHistoryCount:
    presentation: RootLoopPresentation
    orbit: ColoringOrbitCount

    @property
    def minimum_modes(self) -> int:
        return self.orbit.mode_count


def count_root_history_modes(stages: Mapping[str, int], root: str,
                             root_labels: Iterable[int],
                             edges: Iterable[WalkEdge]) -> RootHistoryCount:
    """Exact number of named carried maps at every stage of the root SCC."""
    presentation = root_loop_presentation(stages, root, root_labels, edges)
    result = count_coloring_orbit(presentation.initial_coloring,
                                  (g for _, g in presentation.edge_generators))
    if not 1 <= result.mode_count <= presentation.profile_bound:
        raise AssertionError("mode count exceeds profile multinomial bound")
    return RootHistoryCount(presentation, result)
