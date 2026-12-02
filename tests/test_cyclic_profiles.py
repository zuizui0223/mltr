"""Independent finite checks of the profile-quotient companion theorem."""
from __future__ import annotations

import itertools
import math
import unittest

from ext_transport.cyclic_history import WalkEdge
from ext_transport.cyclic_profiles import audit_cyclic_profiles, multinomial_count


def all_total(n):
    pairs = tuple(itertools.product(range(n), repeat=2))
    for mask in range(1, 1 << len(pairs)):
        rel = tuple(pair for i, pair in enumerate(pairs) if mask & (1 << i))
        if {x for x, _ in rel} == set(range(n)) and {y for _, y in rel} == set(range(n)):
            yield rel


def one_loop_relation_oracle(initial, rel):
    """Independent closure of composed raw relations, not label/profile maps."""
    n = len(initial)
    identity = tuple((i, i) for i in range(n))
    current = identity
    seen = set()
    maps = set()
    while current not in seen:
        seen.add(current)
        fibres = [{initial[x] for x, y in current if y == j} for j in range(n)]
        if any(len(values) != 1 for values in fibres):
            return None
        maps.add(tuple(next(iter(values)) for values in fibres))
        current = tuple(sorted({(x, z) for x, y in current
                                for y2, z in rel if y == y2}))
    return maps


def positive_histograms(n):
    """Enumerate every ordered composition of n into positive integers."""
    for mask in range(1 << (n - 1)):
        cuts = [0] + [i + 1 for i in range(n - 1) if mask & (1 << i)] + [n]
        yield tuple(b - a for a, b in zip(cuts, cuts[1:]))


class CyclicProfilesTests(unittest.TestCase):
    def test_unequal_block_swap_preserves_profile_not_raw_histogram(self):
        swap = WalkEdge("r", "r", ((0, 2), (1, 2), (2, 0), (2, 1)))
        a = audit_cyclic_profiles({"r": 3}, "r", (0, 0, 1), [swap])
        self.assertEqual(a.blocks["r"], ((0, 1), (2,)))
        self.assertEqual(a.edge_pullbacks[0], (1, 0))
        self.assertEqual(a.history.maps_at("r"), ((0, 0, 1), (1, 1, 0)))
        self.assertEqual(a.root_raw_histogram, (2, 1))
        self.assertEqual(a.root_profile_histogram, (1, 1))
        self.assertEqual(a.root_mode_count, 2)
        self.assertEqual(a.root_profile_bound, 2)
        self.assertEqual(a.root_raw_bound, 3)
        self.assertEqual(a.walk_pullback("r", (0, 0)), ("r", (0, 1)))

    def test_non_nested_recurrent_stages_have_isomorphic_profiles(self):
        forward = WalkEdge("r", "t", ((0, 0), (1, 0), (2, 1), (2, 2), (2, 3)))
        back = WalkEdge("t", "r", ((0, 2), (1, 0), (1, 1), (2, 0),
                                   (2, 1), (3, 0), (3, 1)))
        a = audit_cyclic_profiles({"r": 3, "t": 4}, "r", (0, 0, 1), [forward, back])
        self.assertEqual(a.root_component, ("r", "t"))
        self.assertEqual(a.blocks["r"], ((0, 1), (2,)))
        self.assertEqual(a.blocks["t"], ((0,), (1, 2, 3)))
        self.assertEqual(a.edge_pullbacks, {0: (0, 1), 1: (1, 0)})
        self.assertEqual(a.walk_pullback("r", (0, 1)), ("r", (1, 0)))
        self.assertEqual(a.walk_pullback("r", (0, 1, 0)), ("t", (1, 0)))
        self.assertEqual(a.quotient_maps["t"], ((0, 1), (1, 0)))

    def test_downstream_component_can_exceed_root_histogram_bound(self):
        terminal_maps = [c for c in itertools.product(range(2), repeat=3)
                         if len(set(c)) == 2]
        edges = [WalkEdge("r", "t", tuple((value, j) for j, value in enumerate(c)))
                 for c in terminal_maps]
        edges.append(WalkEdge("t", "t", ((0, 0), (1, 1), (2, 2))))
        a = audit_cyclic_profiles({"r": 2, "t": 3}, "r", (0, 1), edges)
        self.assertEqual(a.root_component, ("r",))
        self.assertEqual(a.root_raw_bound, 2)
        self.assertEqual(a.root_mode_count, 1)
        self.assertEqual(len(a.quotient_maps["t"]), 6)
        self.assertEqual(len(a.blocks["t"]), 3)
        self.assertEqual(a.history.minimum_running_modes(), 6)
        self.assertTrue(all(set(phi) == {0, 1} for i, phi in a.edge_pullbacks.items()
                            if i < len(terminal_maps)))

    def test_all_reachable_conflicts_are_rejected_even_outside_root_component(self):
        edges = [WalkEdge("r", "bad", ((0, 0), (1, 0)))]
        with self.assertRaisesRegex(ValueError, "conflicting walk"):
            audit_cyclic_profiles({"r": 2, "bad": 1}, "r", (0, 1), edges)

    def test_unreachable_stage_is_not_part_of_profile_certificate(self):
        a = audit_cyclic_profiles({"r": 2, "u": 1}, "r", (0, 0), [])
        self.assertEqual(a.blocks, {"r": ((0, 1),)})
        self.assertEqual(a.root_component, ("r",))
        self.assertEqual(a.root_mode_count, 1)
        self.assertEqual(a.root_raw_bound, 1)
        with self.assertRaises(ValueError):
            a.walk_pullback("u", [])

    def test_walk_composition_rejects_wrong_source_and_indices(self):
        a = audit_cyclic_profiles({"r": 2, "t": 2}, "r", (0, 1),
                                  [WalkEdge("r", "t", ((0, 0), (1, 1)))])
        self.assertEqual(a.walk_pullback("r", []), ("r", (0, 1)))
        with self.assertRaisesRegex(ValueError, "not consecutive"):
            a.walk_pullback("r", [0, 0])
        for index in (-1, 1, True):
            with self.subTest(index=index), self.assertRaises(ValueError):
                a.walk_pullback("r", [index])

    def test_sharpness_for_every_named_label_histogram_through_six_states(self):
        count = 0
        for n in range(1, 7):
            rotate = tuple((i, (i + 1) % n) for i in range(n))
            swap = tuple((i, 1 - i if i < 2 and n > 1 else i) for i in range(n))
            edges = [WalkEdge("r", "r", rotate), WalkEdge("r", "r", swap)]
            for hist in positive_histograms(n):
                count += 1
                initial = tuple(i for i, k in enumerate(hist) for _ in range(k))
                a = audit_cyclic_profiles({"r": n}, "r", initial, edges)
                expected = set(itertools.permutations(initial))
                self.assertEqual(set(a.history.maps_at("r")), expected)
                bound = math.factorial(n) // math.prod(math.factorial(k) for k in hist)
                self.assertEqual(a.root_raw_bound, bound)
                self.assertEqual(a.root_mode_count, bound)
                self.assertEqual(a.root_profile_bound, bound)
                self.assertEqual(len(a.blocks["r"]), n if len(hist) > 1 else 1)
        self.assertEqual(count, 63)

    def test_all_265_total_three_state_self_relations_against_raw_oracle(self):
        n_relations = 0
        for rel in all_total(3):
            n_relations += 1
            for hist in ((3,), (2, 1), (1, 2), (1, 1, 1)):
                initial = tuple(i for i, k in enumerate(hist) for _ in range(k))
                expected = one_loop_relation_oracle(initial, rel)
                edge = WalkEdge("r", "r", rel)
                if expected is None:
                    with self.assertRaisesRegex(ValueError, "conflicting walk"):
                        audit_cyclic_profiles({"r": 3}, "r", initial, [edge])
                    continue
                a = audit_cyclic_profiles({"r": 3}, "r", initial, [edge])
                self.assertEqual(set(a.history.maps_at("r")), expected)
                phi = a.edge_pullbacks[0]
                self.assertEqual(set(phi), set(range(len(a.blocks["r"]))))
                self.assertEqual(len(phi), len(set(phi)))
                self.assertLessEqual(len(expected), a.root_profile_bound)
                self.assertLessEqual(a.root_profile_bound, a.root_raw_bound)
                for coloring in a.quotient_maps["r"]:
                    self.assertEqual(tuple(sorted(coloring)),
                                     tuple(sorted(a.quotient_maps["r"][0])))
        self.assertEqual(n_relations, 265)

    def test_multinomial_examples_and_invalid_multiplicities(self):
        self.assertEqual(multinomial_count((5, 5)), 252)
        self.assertEqual(multinomial_count((9, 1)), 10)
        self.assertEqual(multinomial_count((10,)), 1)
        self.assertEqual(multinomial_count((1,) * 10), 3628800)
        for bad in ((), (0, 1), (True, 2), (1.5, 2), (-2,)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                multinomial_count(bad)


if __name__ == "__main__":
    unittest.main()
