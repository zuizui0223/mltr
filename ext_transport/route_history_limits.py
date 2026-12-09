"""Route-dependent late inherited-score limits without common reference weights.

A query's live graph contains stages from which one can delay arbitrarily long
and still reach that query. Uniform block contraction is certified only on that
graph. All arithmetic is exact rational; no distribution on walks is assumed.
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction as F

from .stochastic_history import (
    LinearQuery, MixingEdge, _dot, _matrix, _rational, dobrushin,
)


def _pull(row, matrix):
    return tuple(_dot(row, col) for col in zip(*matrix))


def _identity(n):
    return tuple(tuple(F(i == j) for j in range(n)) for i in range(n))


def _product(path, edges, n):
    result = _identity(n)
    for i in path:
        result = tuple(_pull(row, result) for row in edges[i].kernel)
    return result


def _stationary(matrix):
    """Unique stationary probability row, by exact Gaussian elimination."""
    n = len(matrix)
    a = [[matrix[j][i] - F(i == j) for j in range(n)] + [F(0)]
         for i in range(n - 1)]
    a.append([F(1)] * (n + 1))
    for i in range(n):
        pivot = next((k for k in range(i, n) if a[k][i]), None)
        if pivot is None:
            raise ValueError("period has no unique stationary row")
        a[i], a[pivot] = a[pivot], a[i]
        a[i] = [x / a[i][i] for x in a[i]]
        for k in range(n):
            if k != i and a[k][i]:
                c = a[k][i]
                a[k] = [x - c*y for x,y in zip(a[k], a[i])]
    row = tuple(r[-1] for r in a)
    if min(row) < 0 or sum(row) != 1 or _pull(row, matrix) != row:
        raise AssertionError("invalid stationary row")
    return row


@dataclass(frozen=True)
class LimitWitness:
    weights: tuple[F, ...]
    prefix: tuple[int, ...]
    period: tuple[int, ...]  # nonempty, repeated forever


def _seed(v, outgoing, edges, sizes):
    """Choose one ultimately periodic infinite live walk at v."""
    origin = v
    seen = {}
    path = []
    while v not in seen:
        seen[v] = len(path)
        i = outgoing[v][0]
        path.append(i)
        v = edges[i].target
    k = seen[v]
    prefix, period = tuple(path[:k]), tuple(path[k:])
    pi = _stationary(_product(period, edges, sizes[v]))
    return LimitWitness(_pull(pi, _product(prefix, edges, sizes[origin])),
                        prefix, period)


def _add_independent(row, echelon):
    """Test independence, retaining a separate echelon basis for arithmetic."""
    reduced = list(row)
    for i, vector in sorted(echelon.items()):
        if reduced[i]:
            c = reduced[i]
            reduced = [x-c*y for x,y in zip(reduced, vector)]
    pivot = next((i for i, x in enumerate(reduced) if x), None)
    if pivot is None:
        return False
    c = reduced[pivot]
    echelon[pivot] = tuple(x/c for x in reduced)
    return True


class MixingNotCertified(ValueError):
    pass


class PrefixBudgetExceeded(ValueError):
    pass


@dataclass(frozen=True)
class LimitBounds:
    residual_lower: F
    residual_upper: F
    late_upper: F
    late_after: int
    prefix_count: int  # distinct final (stage, score-vector) keys


@dataclass
class QueryLimit:
    query: int
    start: str
    score: tuple[F, ...]
    live: frozenset
    seeds: dict
    basis: tuple[LimitWitness, ...]
    edges: tuple[MixingEdge, ...]
    outgoing: dict
    cutoff: int
    block_length: int
    block_factor: F

    @property
    def span_rank(self):
        return len(self.basis)

    @property
    def exact_forgetting(self):
        return all(_dot(w.weights, self.score) == 0 for w in self.basis)

    @property
    def nonzero_witness(self):
        return next((w for w in self.basis if _dot(w.weights, self.score)), None)

    def bounds(self, depth=4, max_prefix_transitions=100_000):
        """Certified bounds on limiting worst gap and sufficiently late gaps.

        Depth controls finite prefix enumeration; an attempted transition
        budget fails closed. Exact forgetting was decided independently by
        the finite span and is available even without this enumeration.
        """
        if type(depth) is not int or depth < 0:
            raise ValueError("nonnegative integer depth required")
        if type(max_prefix_transitions) is not int or max_prefix_transitions < 0:
            raise ValueError("nonnegative transition budget required")
        if self.start not in self.live:
            return LimitBounds(F(0), F(0), F(0), depth+self.cutoff, 0)
        frontier = {(self.start, self.score)}
        attempts = 0
        for _ in range(depth):
            nxt = set()
            for v, d in frontier:
                for i in self.outgoing[v]:
                    attempts += 1
                    if attempts > max_prefix_transitions:
                        raise PrefixBudgetExceeded("prefix transition budget exhausted")
                    e = self.edges[i]
                    nxt.add((e.target, tuple(_dot(row, d) for row in e.kernel)))
            frontier = nxt
        lo = max((abs(_dot(w.weights, self.score)) for w in self.basis),
                 default=F(0))
        hi = F(0)
        for v, d in frontier:
            lo = max(lo, abs(_dot(self.seeds[v].weights, d)))
            hi = max(hi, max(map(abs, d)))
        return LimitBounds(lo, F(0) if self.exact_forgetting else hi, hi,
                           depth+self.cutoff, len(frontier))


def _reachable(start, adjacency):
    seen = set(start)
    queue = deque(seen)
    while queue:
        for v in adjacency[queue.popleft()]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return seen


def _live(query_stage, reachable, outgoing, incoming, edges):
    # Coaccessible stages, then prune sinks to obtain infinite-walk stages.
    candidates = reachable & _reachable((query_stage,), incoming)
    degree = {v: sum(edges[i].target in candidates for i in outgoing[v])
              for v in candidates}
    previous = {v: [] for v in candidates}
    for v in candidates:
        for i in outgoing[v]:
            w = edges[i].target
            if w in candidates:
                previous[w].append(v)
    queue = deque(v for v, k in degree.items() if k == 0)
    while queue:
        v = queue.popleft()
        candidates.remove(v)
        for u in previous[v]:
            if u in candidates:
                degree[u] -= 1
                if degree[u] == 0:
                    queue.append(u)
    return frozenset(candidates)


def _factor(live, outgoing, edges, deltas, b):
    best = {v: F(1) for v in live}
    for _ in range(b):
        nxt = {}
        for v, val in best.items():
            for i in outgoing[v]:
                w = edges[i].target
                nxt[w] = max(nxt.get(w, F(0)), val*deltas[i])
        best = nxt
    return max(best.values(), default=F(0))


def audit_route_limits(sizes, edges, start, left, right, queries, block_length=1):
    """Return one exact zero/nonzero limit certificate per declared query.

    Unlike audit_mixing, no compatible reference measure is required.
    Refuse nontrivial query-live graphs without a strict block certificate.
    A query need not itself lie on a cycle (or even in its live graph).
    """
    sizes = dict(sizes)
    if (start not in sizes or any(type(n) is not int or n < 1 for n in sizes.values())
            or type(block_length) is not int or block_length < 1):
        raise ValueError("invalid stages or block length")
    left = tuple(tuple(row) for row in left)
    if not left or not left[0]:
        raise ValueError("nonempty named label alphabet required")
    q = len(left[0])
    p = _matrix(left, q, sizes[start])
    t = _matrix(right, q, sizes[start])
    diff = tuple(tuple(a-b for a,b in zip(r,s)) for r,s in zip(p,t))
    outgoing = {v: [] for v in sizes}
    incoming = {v: [] for v in sizes}
    normalized = []
    for i, e in enumerate(edges):
        if not isinstance(e, MixingEdge) or e.source not in sizes or e.target not in sizes:
            raise ValueError("invalid edge")
        b = _matrix(e.kernel, sizes[e.source], sizes[e.target])
        normalized.append(MixingEdge(e.source, e.target, b))
        outgoing[e.source].append(i)
        incoming[e.target].append(e.source)
    edges = tuple(normalized)
    delta = tuple(dobrushin(e.kernel) for e in edges)
    reachable = _reachable((start,), {v: tuple(edges[i].target for i in ids)
                                       for v,ids in outgoing.items()})
    results = []
    for j, query in enumerate(queries):
        if (not isinstance(query, LinearQuery) or query.stage not in sizes
                or type(query.state) is not int
                or not 0 <= query.state < sizes[query.stage]):
            raise ValueError("invalid query endpoint")
        f = tuple(_rational(x) for x in query.values)
        if len(f) != q or any(not 0 <= x <= 1 for x in f):
            raise ValueError("invalid query scores")
        d = tuple(_dot(row, f) for row in diff)
        live = _live(query.stage, reachable, outgoing, incoming, edges)
        if start not in live:
            results.append(QueryLimit(j, start, d, live, {}, (), edges, {},
                                      len(reachable), block_length, F(0)))
            continue
        out = {v: tuple(i for i in outgoing[v] if edges[i].target in live)
               for v in sizes if v in live}
        gamma = _factor(live, out, edges, delta, block_length)
        if gamma >= 1:
            raise MixingNotCertified(f"query {j}: no strict live-block contraction")
        reverse = {v: [] for v in out}
        for v, ids in out.items():
            for i in ids:
                reverse[edges[i].target].append(i)
        seeds = {v: _seed(v, out, edges, sizes) for v in out}
        echelon = {v: {} for v in out}
        basis = {v: [] for v in out}
        queue = deque()

        def insert(v, w):
            if _add_independent(w.weights, echelon[v]):
                basis[v].append(w)
                queue.append((v, w))

        for v,w in seeds.items():
            insert(v, w)
        while queue:
            v,w = queue.popleft()
            for i in reverse[v]:
                e = edges[i]
                insert(e.source, LimitWitness(_pull(w.weights, e.kernel),
                                              (i,)+w.prefix, w.period))
        results.append(QueryLimit(j, start, d, live, seeds, tuple(basis[start]),
                                  edges, out, len(reachable), block_length, gamma))
    return tuple(results)
