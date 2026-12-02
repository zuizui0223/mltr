"""Exact partial-lift compression on a declared profile pullback.

The liftable source permutations form a subgroup K of G. Source coloring
orbits can be represented by H\\G/K double cosets before receiving-orbit
deduplication. Only the coset transversal (or an explicit fallback in the
frontier caller) is bounded; generic group searches may be exponential.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import factorial, prod

from .cyclic_group_count import _composition, _inverse, count_coloring_orbit
from .cyclic_orbit_frontier import ColoringTransporter


def _engine(group, degree):
    return ColoringTransporter(degree, (tuple(g(i) for i in range(degree))
                                        for g in group.generators))


def liftable_subgroup(source: ColoringTransporter, receiving: ColoringTransporter,
                      psi: tuple[int, ...]) -> ColoringTransporter:
    """Return EXACT K={g in G: psi t=g psi for some t in receiving group}.

    Use direct cases where available, otherwise standard subgroup search on
    a subgroup predicate, pruned by necessary fiber-count signatures.
    """
    from sympy.combinatorics import Permutation, PermutationGroup

    n, m = source.degree, receiving.degree
    psi = tuple(psi)
    if (len(psi) != m or any(not isinstance(x, int) or isinstance(x, bool)
                             for x in psi) or set(psi) != set(range(n))):
        raise ValueError("profile pullback must be an onto map to the source")

    def lifts(g):
        return receiving.find(psi, tuple(g(x) for x in psi)) is not None

    if all(lifts(g) for g in source.group.generators):
        return source
    if receiving.order == 1:
        return ColoringTransporter(n, ())

    # For a bijective pullback the induced receiving group is simply the
    # conjugate psi D psi^-1. Intersect the smaller group by membership.
    if n == m:
        inv = _inverse(psi)
        induced = ColoringTransporter(n, (
            _composition(_composition(psi, t), inv) for t in receiving.generators
        ))
        if all(source.group.contains(g) for g in induced.group.generators):
            result = induced
        else:
            small, large = ((source, induced) if source.order <= induced.order
                            else (induced, source))
            result = _engine(small.group.subgroup_search(
                lambda g: large.group.contains(g)), n)
    else:
        # Each receiving point orbit is invariant under every t. Its counts
        # of fiber labels must be preserved by any induced source g.
        counts = [Counter(psi[i] for i in orbit) for orbit in receiving.point_orbits]
        signatures = tuple(tuple(row[x] for row in counts) for x in range(n))
        full_receiver = receiving.order == factorial(m)
        if full_receiver and source.order == factorial(n):
            # For symmetric G and D, K is the direct product of symmetric
            # groups on source fibers of equal size. Avoid generic search.
            classes = defaultdict(list)
            for i, signature in enumerate(signatures):
                classes[signature].append(i)
            gens = []
            for points in classes.values():
                for x, y in zip(points, points[1:]):
                    p = list(range(n))
                    p[x], p[y] = p[y], p[x]
                    gens.append(tuple(p))
            result = ColoringTransporter(n, gens)
        else:
            base, strong = source.group.schreier_sims_incremental()

            def predicate(g):
                if any(signatures[i] != signatures[g(i)] for i in range(n)):
                    return False
                return full_receiver or lifts(g)

            # Same pinned SymPy partial-word callback contract as the
            # existing ordered-color stabilizer implementation.
            tests = [
                lambda words, level=l: all(
                    signatures[i] == signatures[words[level](i)]
                    for i in base[:level + 1]
                )
                for l in range(len(base))
            ]
            result = _engine(source.group.subgroup_search(
                predicate, base=base, strong_gens=strong, tests=tests), n)
    if (not 1 <= result.order <= source.order or source.order % result.order
            or not all(source.group.contains(g) and lifts(g)
                       for g in result.group.generators)):
        raise AssertionError("lift subgroup failed order, membership or lift check")
    return result


@dataclass(frozen=True)
class DoubleCosetSeeds:
    source_group_order: int
    lift_group_order: int
    cosets_examined: int
    source_orbit_size: int
    colorings: tuple[tuple[int, ...], ...]


def double_coset_seeds(source: ColoringTransporter, lift: ColoringTransporter,
                       coloring: tuple[int, ...], source_orbit_size: int,
                       *, max_cosets: int) -> DoubleCosetSeeds:
    """Return one representative for every K-orbit on cG (H_c\\G/K).

    SymPy right cosets K*t use its right-action multiplication convention:
    in ordinary function composition they are t composed with K. Thus
    c composed with t is a valid candidate. Deduplicate candidates by
    exact K-color transport, not merely their histograms.
    """
    from sympy.combinatorics import PermutationGroup

    if (not isinstance(max_cosets, int) or isinstance(max_cosets, bool)
            or max_cosets < 0):
        raise ValueError("max_cosets must be a nonnegative integer")
    if (len(coloring) != source.degree or lift.degree != source.degree
            or not all(source.group.contains(g) for g in lift.group.generators)
            or source.order % lift.order):
        raise ValueError("lift must be a subgroup of the source group")
    if (not isinstance(source_orbit_size, int) or isinstance(source_orbit_size, bool)
            or source_orbit_size < 1 or source.order % source_orbit_size):
        raise ValueError("invalid source orbit size")
    index = source.order // lift.order
    if index > max_cosets:
        raise ValueError(f"coset budget exceeded: need {index}, limit {max_cosets}")
    # Work on a separate group because coset_transversal can change its base.
    group = PermutationGroup(list(source.group.generators))
    transversal = group.coset_transversal(lift.group)
    if len(transversal) != index:
        raise AssertionError("incorrect lift-subgroup transversal size")

    # If K has the order of the full product of symmetric groups on its
    # point orbits, that product is K. Histograms characterize its orbits.
    symmetric_product = lift.order == prod(factorial(len(o)) for o in lift.point_orbits)
    buckets = {}
    reps = []
    covered = 0
    for t in transversal:
        c = tuple(coloring[t(i)] for i in range(source.degree))
        signature = lift.signature(c)
        previous = buckets.setdefault(signature, [])
        if previous and (symmetric_product or any(lift.find(p, c) is not None
                                                  for p in previous)):
            continue
        previous.append(c)
        reps.append(c)
        if symmetric_product:
            size = 1
            for point_orbit in lift.point_orbits:
                hist = Counter(c[i] for i in point_orbit)
                size *= factorial(len(point_orbit)) // prod(factorial(k) for k in hist.values())
        else:
            size = count_coloring_orbit(c, lift.generators).mode_count
        covered += size
    if covered != source_orbit_size:
        raise AssertionError("K-orbit sizes do not recover the source orbit")
    return DoubleCosetSeeds(source.order, lift.order, index,
                            source_orbit_size, tuple(reps))
