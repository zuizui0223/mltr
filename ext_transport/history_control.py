"""Best/worst long-term inherited-score gaps on a certified query-live graph.

General finite-prefix enclosures plus exact zero attainability for a restricted
two-state rational inverse-lattice class. A route is an infinite live spine;
a finite suffix to the query can be appended after arbitrarily many steps.
No probability law on routes, policy feedback or empirical control is inferred.
"""
from collections import deque
from dataclasses import dataclass
from fractions import Fraction as F
from math import lcm

from .route_history_limits import (
    LimitWitness, PrefixBudgetExceeded, _product, _pull, _stationary,
)
from .stochastic_history import _dot


def _value(limit, witness):
    return abs(_dot(witness.weights, limit.score))


def _extend(limit, prefix, seed):
    matrix = _product(prefix, limit.edges, len(limit.score))
    return LimitWitness(_pull(seed.weights, matrix),
                        prefix + seed.prefix, seed.period)


@dataclass(frozen=True)
class ControlBounds:
    best_lower: F
    best_upper: F
    worst_lower: F
    worst_upper: F
    best_witness: LimitWitness | None
    worst_witness: LimitWitness | None
    prefix_count: int
    has_late_query: bool

    def classify(self, epsilon):
        """Feasibility means residual <= epsilon, not finite-time erasure."""
        if type(epsilon) is not int and not isinstance(epsilon, F):
            raise ValueError("use an exact rational tolerance")
        if epsilon < 0:
            raise ValueError("negative tolerance")
        if not self.has_late_query:
            return "no_late_query"
        if self.worst_upper <= epsilon:
            return "all_routes"
        if self.best_lower > epsilon:
            return "no_route"
        if self.best_upper <= epsilon < self.worst_lower:
            return "coexist"
        return "undetermined"


def control_bounds(limit, depth=4, max_prefix_transitions=100_000):
    """Joint best/worst certificates from live prefixes, retaining witnesses."""
    if type(depth) is not int or depth < 0:
        raise ValueError("nonnegative integer depth required")
    if type(max_prefix_transitions) is not int or max_prefix_transitions < 0:
        raise ValueError("nonnegative transition budget required")
    if limit.start not in limit.live:
        return ControlBounds(F(0), F(0), F(0), F(0), None, None, 0, False)
    frontier = {(limit.start, limit.score): ()}
    attempts = 0
    for _ in range(depth):
        nxt = {}
        for (v, d), path in frontier.items():
            for i in limit.outgoing[v]:
                attempts += 1
                if attempts > max_prefix_transitions:
                    raise PrefixBudgetExceeded("prefix transition budget exhausted")
                e = limit.edges[i]
                values = tuple(_dot(row, d) for row in e.kernel)
                nxt.setdefault((e.target, values), path + (i,))
        frontier = nxt
    # Every live prefix can be completed by a seed; every infinite live walk
    # starts with one of these prefixes. An interval is an enclosure only.
    best_lower = F(1)
    worst_upper = F(0)
    witnesses = list(limit.basis)
    for (v, d), path in frontier.items():
        lo, hi = min(d), max(d)
        nearest = F(0) if lo <= 0 <= hi else min(abs(lo), abs(hi))
        best_lower = min(best_lower, nearest)
        worst_upper = max(worst_upper, abs(lo), abs(hi))
        witnesses.append(_extend(limit, path, limit.seeds[v]))
    best = min(witnesses, key=lambda w: _value(limit, w))
    worst = max(witnesses, key=lambda w: _value(limit, w))
    best_upper, worst_lower = _value(limit, best), _value(limit, worst)
    if limit.exact_forgetting:
        best_lower = worst_upper = F(0)
    return ControlBounds(best_lower, best_upper, worst_lower, worst_upper,
                         best, worst, len(frontier), True)


class InverseLatticeUnsupported(ValueError):
    pass


class GridBudgetExceeded(ValueError):
    pass


@dataclass(frozen=True)
class ExactZeroControl:
    status: str
    zero_witness: LimitWitness | None
    nonzero_witness: LimitWitness | None
    grid_denominator: int | None
    visited_grid_nodes: int


def _path_to(node, pred):
    path = []
    while pred[node] is not None:
        node, i = pred[node]
        path.append(i)
    return tuple(reversed(path))


def _lasso_witness(limit, prefix, period):
    n = len(limit.edges[period[0]].kernel[0])
    pi = _stationary(_product(period, limit.edges, n))
    return LimitWitness(_pull(pi, _product(prefix, limit.edges, len(limit.score))),
                        prefix, period)


def exact_zero_control(limit, max_grid_nodes=100_000):
    """Exact existence of a zero limit for signed reciprocal-integer slopes.

    On a two-state live stage, write the first ancestral weight as x. Edge
    pullback has f(x)=beta+alpha*x. Nonconstant edges require
    alpha=+/-1/b for positive integer b. Constants are allowed. A fixed
    denominator contains the desired root x and all inverse offsets.
    The finite inverse graph has at most |live|*(D+1) nodes. This is
    pseudopolynomial, not polynomial in the bit size of the denominator.

    Vacuous, universal-zero and trivial impossible cases are handled before
    the restricted-class check. Outside that class no decision is claimed.
    """
    if type(max_grid_nodes) is not int or max_grid_nodes < 1:
        raise ValueError("positive grid-node budget required")
    if limit.start not in limit.live:
        return ExactZeroControl("no_late_query", None, None, None, 0)
    nonzero = limit.nonzero_witness
    if limit.exact_forgetting:
        return ExactZeroControl("all_routes", limit.seeds[limit.start], None, None, 0)
    if len(limit.score) != 2:
        raise InverseLatticeUnsupported("two-state cut required")
    a, b = limit.score
    if a == b or not 0 <= -b/(a-b) <= 1:
        return ExactZeroControl("no_route", None, nonzero, None, 0)
    target = -b/(a-b)
    denominator = target.denominator
    affine = {}
    for ids in limit.outgoing.values():
        for i in ids:
            kernel = limit.edges[i].kernel
            if len(kernel) != 2 or len(kernel[0]) != 2:
                raise InverseLatticeUnsupported("all live stages must have two states")
            beta = kernel[1][0]
            alpha = kernel[0][0] - beta
            if alpha:
                inverse = 1/abs(alpha)
                if inverse.denominator != 1:
                    raise InverseLatticeUnsupported("nonconstant slope not reciprocal integer")
                denominator = lcm(denominator, (beta/alpha).denominator)
            affine[i] = alpha, beta

    start = (limit.start, int(target*denominator))
    pred = {start: None}
    outgoing = {}
    queue = deque((start,))

    def result(prefix, period):
        witness = _lasso_witness(limit, prefix, period)
        if _value(limit, witness):
            raise AssertionError("zero witness does not replay exactly")
        return ExactZeroControl("coexist", witness, nonzero, denominator, len(pred))

    while queue:
        node = queue.popleft()
        v, k = node
        x = F(k, denominator)
        outgoing[node] = []
        for i in limit.outgoing[v]:
            alpha, beta = affine[i]
            w = limit.edges[i].target
            if not alpha:
                if x == beta:
                    seed = limit.seeds[w]
                    return result(_path_to(node, pred) + (i,) + seed.prefix,
                                  seed.period)
                continue
            y = (x-beta)/alpha
            if not 0 <= y <= 1:
                continue
            scaled = y*denominator
            if scaled.denominator != 1:
                raise AssertionError("inverse lattice not closed")
            nxt = w, int(scaled)
            outgoing[node].append((i, nxt))
            if nxt not in pred:
                if len(pred) >= max_grid_nodes:
                    raise GridBudgetExceeded("inverse grid budget exhausted")
                pred[nxt] = node, i
                queue.append(nxt)

    # Greatest subgraph with an infinite continuation: remove sinks.
    incoming = {node: [] for node in pred}
    degree = {node: len(row) for node, row in outgoing.items()}
    for node, row in outgoing.items():
        for _, nxt in row:
            incoming[nxt].append(node)
    queue = deque(node for node, count in degree.items() if not count)
    alive = set(pred)
    while queue:
        node = queue.popleft()
        alive.remove(node)
        for prev in incoming[node]:
            if prev in alive:
                degree[prev] -= 1
                if not degree[prev]:
                    queue.append(prev)
    if start not in alive:
        return ExactZeroControl("no_route", None, nonzero, denominator, len(pred))
    # Follow any surviving edges until the full (stage, coordinate) repeats.
    seen = {}
    path = []
    node = start
    while node not in seen:
        seen[node] = len(path)
        i, node = next((i, nxt) for i, nxt in outgoing[node] if nxt in alive)
        path.append(i)
    k = seen[node]
    return result(tuple(path[:k]), tuple(path[k:]))
