"""Closed-form and sharp upper bounds for semantic memory amplification.

These count reachable named colorings, not operational ecological states.
The one-split formula assumes a full symmetric source orbit and full
receiving symmetry. The multi-split upper bound applies to any onto pullback
of the stated sizes, and any receiving permutation subgroup, for one ingress
from a source orbit of the prescribed histogram. No probability distribution
or ecological exchangeability is inferred.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from math import comb, factorial, prod


def _histogram(counts: Iterable[int]) -> tuple[int, ...]:
    a = tuple(counts)
    if not a or any(not isinstance(x, int) or isinstance(x, bool) or x < 1
                    for x in a):
        raise ValueError("named-label multiplicities must be positive integers")
    return a


def _extra(r: int) -> int:
    if not isinstance(r, int) or isinstance(r, bool) or r < 0:
        raise ValueError("extra state count must be a nonnegative integer")
    return r


def multinomial(counts: Iterable[int]) -> int:
    a = _histogram(counts)
    return factorial(sum(a)) // prod(factorial(x) for x in a)


@dataclass(frozen=True)
class SplitAmplification:
    source_histogram: tuple[int, ...]
    source_modes: int
    target_modes: int

    @property
    def ratio(self) -> Fraction:
        return Fraction(self.target_modes, self.source_modes)

    @property
    def additional_fixed_length_bits(self) -> int:
        """Difference of ceilings, not ceil(log2(ratio))."""
        return ((self.target_modes - 1).bit_length()
                - (self.source_modes - 1).bit_length())


def single_split_amplification(counts: Iterable[int]) -> SplitAmplification:
    """One extra position, arbitrary source/receiving permutations.

    Attainable receiving histograms are a+e_l for every named label l.
    The exact ratio is (n+1)*sum_l 1/(a_l+1).
    """
    a = _histogram(counts)
    n = sum(a)
    source = multinomial(a)
    ratio = (n + 1) * sum((Fraction(1, k+1) for k in a), Fraction())
    target = source * ratio
    if target.denominator != 1:
        raise AssertionError("nonintegral count from exact multinomial sum")
    return SplitAmplification(a, source, int(target))


def one_split_extrema(n: int, q: int) -> tuple[SplitAmplification, SplitAmplification]:
    """Sharp min/max RELATIVE amplification at fixed n,q (positive classes)."""
    if (not isinstance(n, int) or isinstance(n, bool)
            or not isinstance(q, int) or isinstance(q, bool)
            or not 1 <= q <= n):
        raise ValueError("require integer 1 <= q <= n")
    k, r = divmod(n, q)
    balanced = (k+1,)*r + (k,)*(q-r)
    concentrated = (n-q+1,) + (1,)*(q-1)
    return single_split_amplification(balanced), single_split_amplification(concentrated)


def minimum_counts_mode_count(counts: Iterable[int], extra: int) -> int:
    """Count all target words with each named count >= its source count.

    For one ingress from a full symmetric source orbit and an onto pullback
    n+r -> n, this bounds the size of its receiving orbit union above.
    It is attained by r successive one-position splits, with full symmetry
    at every intermediate stage. If r <= min(counts), it is also attained
    by one edge duplicating r different source positions once each.

    DP over extra counts, not colorings or contingency tables. O(q*r^2)
    binomial arithmetic operations, O(r) live integer entries.
    """
    a, r = _histogram(counts), _extra(extra)
    ways = [1] + [0]*r
    prefix = 0
    for capacity in a:
        prefix += capacity
        following = []
        for s in range(r+1):
            # Choose positions of the newly admitted named label among
            # all positions of this prefix; previously counted words fill
            # the remaining positions in order.
            following.append(sum(
                comb(prefix+s, capacity+k) * ways[s-k]
                for k in range(s+1)
            ))
        ways = following
    return ways[r]


def multiple_split_upper_bound(counts: Iterable[int], extra: int) -> SplitAmplification:
    a, r = _histogram(counts), _extra(extra)
    return SplitAmplification(a, multinomial(a), minimum_counts_mode_count(a, r))


def concentrated_split_amplification(counts: Iterable[int], extra: int) -> SplitAmplification:
    """All extra positions descend from one source position; full symmetries.

    For r>0, only a+r*e_l are attainable; r=0 has one histogram, not q.
    """
    a, r = _histogram(counts), _extra(extra)
    source = multinomial(a)
    if r == 0:
        return SplitAmplification(a, source, source)
    ratio = Fraction(factorial(sum(a)+r), factorial(sum(a))) * sum(
        (Fraction(factorial(k), factorial(k+r)) for k in a), Fraction()
    )
    target = source * ratio
    if target.denominator != 1:
        raise AssertionError("nonintegral count from exact multinomial sum")
    return SplitAmplification(a, source, int(target))


@dataclass(frozen=True)
class SaturationGrowth:
    ingress_modes: int
    saturated_modes: int
    # (ingress count in a receiving orbit, complete receiving orbit size)
    occupancy: tuple[tuple[int, int], ...]

    @property
    def ratio(self) -> Fraction:
        return Fraction(self.saturated_modes, self.ingress_modes)

    @property
    def invariant(self) -> bool:
        return all(a == b for a, b in self.occupancy)


def saturation_growth(ingress_sizes: Iterable[tuple[int, int]]) -> SaturationGrowth:
    """Exact occupancy accounting for one receiving group saturation.

    Input one pair (number of distinct ingress colorings, full orbit size)
    per DISTINCT touched receiving orbit. Counts must be positive and ingress
    <= orbit size. This is not a deduplication algorithm.
    """
    occupancy = tuple(tuple(row) for row in ingress_sizes)
    if (not occupancy or any(
            len(row) != 2
            or any(not isinstance(x, int) or isinstance(x, bool) for x in row)
            or not 1 <= row[0] <= row[1] for row in occupancy)):
        raise ValueError("require positive ingress counts <= orbit size")
    return SaturationGrowth(sum(a for a, _ in occupancy),
                            sum(b for _, b in occupancy), occupancy)
