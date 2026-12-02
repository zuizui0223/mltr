"""Exact weighted orbit-histogram support for products of symmetric groups.

The source and target groups must be full independent symmetric products on
their respective point orbits. This stdlib kernel takes those partitions as
input. The history frontier separately certifies that the groups really are
the full products, not proper correlated subgroups with the same point orbits.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_symmetric_histograms import HistogramBudgetExceeded

Blocks = tuple[tuple[int, ...], ...]
Histogram = tuple[tuple[int, ...], ...]


def _partition(blocks: Iterable[Iterable[int]], n: int, name: str) -> Blocks:
    result = tuple(tuple(block) for block in blocks)
    flat = tuple(x for block in result for x in block)
    if (not result or any(not block for block in result)
            or any(not isinstance(x, int) or isinstance(x, bool) for x in flat)
            or len(flat) != n or set(flat) != set(range(n))):
        raise ValueError(f"{name} must partition every position exactly once")
    return result


def block_histogram(coloring, blocks: Blocks, labels: tuple[int, ...]) -> Histogram:
    """Named-label counts in fixed block order, including zero counts."""
    rows = [Counter(coloring[i] for i in b) for b in blocks]
    return tuple(tuple(row[l] for l in labels) for row in rows)


def multinomial_rows(histogram: Histogram) -> int:
    return prod(factorial(sum(row)) // prod(factorial(x) for x in row)
                for row in histogram)


@dataclass(frozen=True)
class BlockHistogramSeed:
    histogram: Histogram
    source_coloring: tuple[int, ...]
    target_coloring: tuple[int, ...]
    orbit_size: int


@dataclass(frozen=True)
class BlockHistogramSupport:
    labels: tuple[int, ...]
    source_blocks: Blocks
    target_blocks: Blocks
    source_histogram: Histogram
    fiber_weights: tuple[tuple[int, ...], ...]
    seeds: tuple[BlockHistogramSeed, ...]
    transition_attempts: int
    layer_state_counts: tuple[int, ...]

    @property
    def source_mode_count(self) -> int:
        return multinomial_rows(self.source_histogram)

    @property
    def target_mode_count(self) -> int:
        return sum(seed.orbit_size for seed in self.seeds)


def block_histogram_support(
    coloring: Iterable[int], pullback: Iterable[int],
    source_blocks: Iterable[Iterable[int]], target_blocks: Iterable[Iterable[int]],
    *, max_transitions: int = 1_000_000,
) -> BlockHistogramSupport:
    """Distinct receiving block histograms, with one actual witness each.

    The DP processes one source point orbit at a time. Within that orbit
    the used-label counters are local; on finishing it they reset to zero.
    The receiving block-weight totals are global across all source orbits.
    The last named label's counters/totals are implicit. In particular the
    algorithm does NOT independently combine marginal receiving histograms.
    Every receiving block total comes from a single common source assignment.

    The budget counts all attempted label assignments, including rejections.
    Failure raises HistogramBudgetExceeded; no partial support is returned.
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
    sb = _partition(source_blocks, n, "source_blocks")
    tb = _partition(target_blocks, m, "target_blocks")
    labels = tuple(sorted(set(c)))
    q, b = len(labels), len(tb)
    hist = block_histogram(c, sb, labels)
    weight_rows = [[0] * b for _ in range(n)]
    for j, block in enumerate(tb):
        for y in block:
            weight_rows[psi[y]][j] += 1
    weights = tuple(tuple(row) for row in weight_rows)
    if any(not sum(row) for row in weights):
        raise AssertionError("surjectivity failed to supply a positive fiber")
    zero_used = (0,) * (q - 1)
    start = (zero_used, (0,) * (b * (q - 1)))
    layers = [{start: None}]
    processed_positions = []
    attempts = 0
    for a, block in enumerate(sb):
        limits = hist[a]
        for i, x in enumerate(block):
            processed_positions.append(x)
            final_in_block = i + 1 == len(block)
            following = {}
            for key in layers[-1]:
                used, loads = key
                last_used = i - sum(used)
                for j in range(q):
                    if attempts >= max_transitions:
                        raise HistogramBudgetExceeded(
                            "exact block histogram support unavailable: "
                            f"transition budget {max_transitions} exhausted "
                            f"at source block {a}, position {i}"
                        )
                    attempts += 1
                    if j == q - 1:
                        if last_used >= limits[j]:
                            continue
                        new_used, new_loads = used, loads
                    else:
                        if used[j] >= limits[j]:
                            continue
                        updated = list(used)
                        updated[j] += 1
                        new_used = tuple(updated)
                        weighted = list(loads)
                        for t in range(b):
                            weighted[t * (q - 1) + j] += weights[x][t]
                        new_loads = tuple(weighted)
                    if final_in_block:
                        if (new_used != limits[:-1]
                                or len(block) - sum(new_used) != limits[-1]):
                            raise AssertionError("source block capacities not met")
                        new_used = zero_used
                    following.setdefault((new_used, new_loads), (key, j))
            if not following:
                raise AssertionError("valid source block histogram has no assignment")
            layers.append(following)

    seeds = []
    for final in sorted(layers[-1]):
        used, loads = final
        if used != zero_used:
            raise AssertionError("local source counters not reset")
        target_hist = []
        for t, block in enumerate(tb):
            row = loads[t * (q - 1):(t + 1) * (q - 1)]
            target_hist.append(row + (len(block) - sum(row),))
        target_hist = tuple(target_hist)
        source = [-1] * n
        key = final
        for step in range(n, 0, -1):
            parent, j = layers[step][key]
            source[processed_positions[step - 1]] = labels[j]
            key = parent
        if key != start or any(x < 0 for x in source):
            raise AssertionError("invalid reconstructed source assignment")
        source = tuple(source)
        target = tuple(source[i] for i in psi)
        if (block_histogram(source, sb, labels) != hist
                or block_histogram(target, tb, labels) != target_hist):
            raise AssertionError("recovered representative has wrong block histogram")
        seeds.append(BlockHistogramSeed(target_hist, source, target,
                                        multinomial_rows(target_hist)))
    if len({s.histogram for s in seeds}) != len(seeds):
        raise AssertionError("duplicate output block histogram")
    result = BlockHistogramSupport(labels, sb, tb, hist, weights, tuple(seeds),
                                   attempts, tuple(map(len, layers)))
    if result.target_mode_count < result.source_mode_count:
        raise AssertionError("surjective pullback lost source colorings")
    return result
