"""Exact rational bounds for late query differences under backward mixing.

The kernels map receiving states to distributions over predecessor states.
A compatible reference distribution is required on the FUTURE graph only.
The two supplied profiles are at the same cut; their past routes are external.
No probabilities of taking replacement edges, field inference or utility
optimization are implied.
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import combinations


@dataclass(frozen=True)
class MixingEdge:
    source: str
    target: str
    kernel: tuple[tuple[F, ...], ...]


@dataclass(frozen=True)
class LinearQuery:
    stage: str
    state: int
    values: tuple[F, ...]  # ordered root-label scores in [0,1]


def _rational(x):
    if type(x) is int or isinstance(x, F):
        return F(x)
    raise ValueError("use exact int or Fraction, not a floating-point probability")


def _prob(row, n):
    row = tuple(_rational(x) for x in row)
    if len(row) != n or any(x < 0 for x in row) or sum(row) != 1:
        raise ValueError("invalid probability row")
    return row


def _matrix(rows, n, m):
    rows = tuple(_prob(r, n) for r in rows)
    if len(rows) != m:
        raise ValueError("invalid kernel/profile row count")
    return rows


def _dot(a, b):
    return sum((x * y for x, y in zip(a, b)), F(0))


def carry(kernel, profile):
    """Validated matrices: B P, with receiving-state rows."""
    return tuple(tuple(_dot(row, col) for col in zip(*profile)) for row in kernel)


def dobrushin(kernel):
    """Max total variation between rows of a validated stochastic kernel."""
    return max((sum(abs(x - y) for x, y in zip(a, b)) / 2
                for a, b in combinations(kernel, 2)), default=F(0))


@dataclass(frozen=True)
class QueryBound:
    query: int
    conserved_gap: F  # absolute projected difference of conserved mixtures
    amplitude: F      # centered oscillation bound including target weight


@dataclass(frozen=True)
class MixingAudit:
    start: str
    reachable: frozenset
    long_reachable: frozenset
    transient_cutoff: int
    block_length: int
    block_factor: F
    conserved_difference: tuple[F, ...]
    late_queries: tuple[QueryBound, ...]

    @property
    def uniform_decay_certified(self):
        # Vacuous late tasks have an exact zero tail.
        return not self.late_queries or self.block_factor < 1

    @property
    def residual_floor(self):
        return max((b.conserved_gap for b in self.late_queries), default=F(0))

    def tail_bounds(self, n):
        """Bounds on sup of absolute query gaps over ALL suffixes of length >= n.

        Only for n >= transient_cutoff. The lower floor uses convergence and
        is therefore returned only when uniform mixing is certified.
        Otherwise the lower bound is zero, not an inferred persistent gap.
        """
        if type(n) is not int or n < self.transient_cutoff:
            raise ValueError("length must be an integer >= transient_cutoff")
        factor = self.block_factor ** (n // self.block_length)
        upper = min(F(1), max((b.conserved_gap + factor * b.amplitude
                              for b in self.late_queries), default=F(0)))
        lower = self.residual_floor if self.uniform_decay_certified else F(0)
        return lower, upper


def audit_mixing(sizes, weights, edges, start, left, right, queries, block_length=1):
    """Certificate for mixing on an explicit finite future replacement graph.

    Every edge B:u->v has rows indexed by v, columns by u, and mu_v B=mu_u.
    Block contraction is a conservative upper bound from products of edge
    Dobrushin coefficients, computed by dynamic programming, not path listing.
    """
    sizes = dict(sizes)
    if (start not in sizes or any(type(n) is not int or n < 1 for n in sizes.values())
            or set(weights) != set(sizes)):
        raise ValueError("invalid stages/reference distributions")
    if type(block_length) is not int or block_length < 1:
        raise ValueError("positive block length required")
    mu = {v: _prob(weights[v], n) for v, n in sizes.items()}
    left = tuple(tuple(row) for row in left)
    right = tuple(tuple(row) for row in right)
    if not left or not left[0]:
        raise ValueError("nonempty root-label alphabet required")
    q = len(left[0])
    left = _matrix(left, q, sizes[start])
    right = _matrix(right, q, sizes[start])
    outgoing = {v: [] for v in sizes}
    for e in edges:
        if not isinstance(e, MixingEdge) or e.source not in sizes or e.target not in sizes:
            raise ValueError("invalid edge")
        b = _matrix(e.kernel, sizes[e.source], sizes[e.target])
        if tuple(_dot(mu[e.target], col) for col in zip(*b)) != mu[e.source]:
            raise ValueError("edge violates reference-weight compatibility")
        outgoing[e.source].append((e.target, dobrushin(b)))

    def descendants(seeds):
        seen = set(seeds)
        queue = deque(seen)
        while queue:
            v = queue.popleft()
            for w, _ in outgoing[v]:
                if w not in seen:
                    seen.add(w)
                    queue.append(w)
        return frozenset(seen)

    reachable = descendants((start,))
    cutoff = len(reachable)
    frontier = {start}
    for _ in range(cutoff):
        frontier = {w for v in frontier for w, _ in outgoing[v]}
    # A walk of >= cutoff edges repeats a vertex, so its endpoint can
    # be reached at arbitrarily large lengths by repeating that cycle.
    long_reachable = descendants(frontier)

    # Worst product over all length-b blocks beginning at reachable stages.
    # Missing paths contribute no candidate. All edge factors are <= 1.
    best = {v: F(1) for v in reachable}
    for _ in range(block_length):
        nxt = {}
        for v, val in best.items():
            for w, delta in outgoing[v]:
                nxt[w] = max(nxt.get(w, F(0)), val * delta)
        best = nxt
    factor = max(best.values(), default=F(0))

    diff = tuple(tuple(a - b for a, b in zip(p, r)) for p, r in zip(left, right))
    conserved = tuple(_dot(mu[start], col) for col in zip(*diff))
    late = []
    for j, task in enumerate(queries):
        if (not isinstance(task, LinearQuery) or task.stage not in sizes
                or type(task.state) is not int or not 0 <= task.state < sizes[task.stage]):
            raise ValueError("invalid query endpoint")
        f = tuple(_rational(x) for x in task.values)
        if len(f) != q or any(not 0 <= x <= 1 for x in f):
            raise ValueError("query must have one score in [0,1] per root label")
        if task.stage in long_reachable:
            d = tuple(_dot(row, f) for row in diff)
            osc = max(d) - min(d)
            late.append(QueryBound(j, abs(_dot(conserved, f)),
                                   (1 - mu[task.stage][task.state]) * osc))
    return MixingAudit(start, reachable, long_reachable, cutoff, block_length,
                       factor, conserved, tuple(late))
