"""Exact histogram-support DP for full symmetric source/receiving groups.

A surjective profile pullback has positive integer fiber sizes. With the
full symmetric group at the source, all named colorings with the initial
histogram occur; with the full symmetric group at the receiver, a weighted
histogram determines a whole receiving orbit. Enumerate attainable histograms
by DP, not source colorings, group cosets or contingency tables.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from math import factorial, prod


class HistogramBudgetExceeded(ValueError):
    """The exact support was not completed; no partial answer is returned."""


@dataclass(frozen=True)
class HistogramSeed:
    histogram: tuple[int, ...]
    source_coloring: tuple[int, ...]
    target_coloring: tuple[int, ...]
    orbit_size: int


@dataclass(frozen=True)
class WeightedHistogramSupport:
    labels: tuple[int, ...]
    source_histogram: tuple[int, ...]
    fiber_sizes: tuple[int, ...]
    seeds: tuple[HistogramSeed, ...]
    transition_attempts: int
    layer_state_counts: tuple[int, ...]

    @property
    def source_mode_count(self) -> int:
        return factorial(sum(self.source_histogram)) // prod(
            factorial(k) for k in self.source_histogram
        )

    @property
    def target_mode_count(self) -> int:
        """Exact count for this one source orbit and this one receiving edge."""
        return sum(seed.orbit_size for seed in self.seeds)


def weighted_histogram_support(
    coloring: Iterable[int], pullback: Iterable[int], *,
    max_transitions: int = 1_000_000,
) -> WeightedHistogramSupport:
    """Return one actual representative per attainable receiving histogram.

    Requires the FULL symmetric source and receiving groups for this result to
    represent an orbit transfer. This pure combinatorial function is also useful
    independently; the frontier verifies both group orders before calling it.

    The DP key records used source multiplicities and accumulated weights for
    all but the last named label. The last coordinates are implied by the
    processed prefix. A single predecessor per reachable key suffices because
    all future possibilities depend only on the key and the remaining weights.
    The budget counts attempted label assignments, including rejected attempts.
    """
    c, psi = tuple(coloring), tuple(pullback)
    n, m = len(c), len(psi)
    if (not n or any(not isinstance(x, int) or isinstance(x, bool) or x < 0
                     for x in c)):
        raise ValueError("coloring must contain nonnegative integer labels")
    if (any(not isinstance(x, int) or isinstance(x, bool) for x in psi)
            or set(psi) != set(range(n))):
        raise ValueError("pullback must be onto the source positions")
    if (not isinstance(max_transitions, int) or isinstance(max_transitions, bool)
            or max_transitions < 0):
        raise ValueError("max_transitions must be a nonnegative integer")

    label_counts = Counter(c)
    labels = tuple(sorted(label_counts))
    limits = tuple(label_counts[x] for x in labels)
    fiber_counts = Counter(psi)
    weights = tuple(fiber_counts[i] for i in range(n))
    q = len(labels)
    zero = (0,) * (q - 1)
    start = (zero, zero)

    # Store layers to recover one witness for each distinct final histogram.
    # Keys: (number of slots for first q-1 labels, weighted totals for them).
    # Values: previous key and chosen label index. At most one witness per key.
    layers = [{start: None}]
    attempts = 0
    for i, w in enumerate(weights):
        following = {}
        for key in layers[-1]:
            used, loads = key
            last_used = i - sum(used)
            for j in range(q):
                if attempts >= max_transitions:
                    raise HistogramBudgetExceeded(
                        f"exact histogram support unavailable: transition budget "
                        f"{max_transitions} exhausted at source position {i}"
                    )
                attempts += 1
                if j == q - 1:
                    if last_used >= limits[j]:
                        continue
                    new = key
                else:
                    if used[j] >= limits[j]:
                        continue
                    new_used = used[:j] + (used[j] + 1,) + used[j + 1:]
                    new_loads = loads[:j] + (loads[j] + w,) + loads[j + 1:]
                    new = (new_used, new_loads)
                following.setdefault(new, (key, j))
        if not following:
            raise AssertionError("valid source histogram has no assignment")
        layers.append(following)

    seeds = []
    for final in sorted(layers[-1]):
        used, loads = final
        if used != limits[:-1] or n - sum(used) != limits[-1]:
            raise AssertionError("completed assignment violates source capacities")
        histogram = loads + (m - sum(loads),)
        key = final
        reverse = []
        for i in range(n, 0, -1):
            parent, j = layers[i][key]
            reverse.append(labels[j])
            key = parent
        if key != start:
            raise AssertionError("histogram witness does not return to initial DP key")
        source = tuple(reversed(reverse))
        target = tuple(source[i] for i in psi)
        target_counts = Counter(target)
        if Counter(source) != label_counts or tuple(target_counts[x] for x in labels) != histogram:
            raise AssertionError("recovered representative has wrong histogram")
        size = factorial(m) // prod(factorial(k) for k in histogram)
        seeds.append(HistogramSeed(histogram, source, target, size))

    if len({s.histogram for s in seeds}) != len(seeds):
        raise AssertionError("duplicate receiving histogram in exact support")
    result = WeightedHistogramSupport(labels, limits, weights, tuple(seeds),
                                      attempts, tuple(map(len, layers)))
    # Totality makes pullback on complete colorings injective.
    if result.target_mode_count < result.source_mode_count:
        raise AssertionError("symmetric receiving mode count decreased")
    return result
