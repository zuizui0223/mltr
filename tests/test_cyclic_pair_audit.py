"""Compare synchronized-pair diagnostics with exact full-map closure."""
from __future__ import annotations

import itertools
import unittest

from ext_transport.cyclic_history import WalkEdge, audit_walk_history
from ext_transport.cyclic_pair_audit import audit_synchronized_pairs


def all_total(n, m):
    pairs = tuple(itertools.product(range(n), range(m)))
    for mask in range(1, 1 << len(pairs)):
        r = tuple(pair for i, pair in enumerate(pairs) if mask & (1 << i))
        if {x for x, _ in r} == set(range(n)) and {y for _, y in r} == set(range(m)):
            yield r


def profile_oracle(maps, n):
    """Explicitly compare state profiles across full maps."""
    grouped = {}
    for x in range(n):
        grouped.setdefault(tuple(c[x] for c in maps), []).append(x)
    return tuple(tuple(block) for block in grouped.values())


class SynchronizedPairTests(unittest.TestCase):
    def verify_witness(self, audit, witness, stage, x, y):
        self.assertIsNotNone(witness)
        self.assertEqual(len(witness.state_pairs), len(witness.edge_indices) + 1)
        root, a, b = witness.state_pairs[0]
        self.assertEqual(root, audit.root)
        self.assertEqual(witness.initial_labels, (audit.initial[a], audit.initial[b]))
        self.assertNotEqual(*witness.initial_labels)
        for i, left, right in zip(witness.edge_indices, witness.state_pairs,
                                  witness.state_pairs[1:]):
            e = audit.edges[i]
            self.assertEqual((left[0], right[0]), (e.source, e.target))
            self.assertIn((left[1], right[1]), e.relation)
            self.assertIn((left[2], right[2]), e.relation)
        self.assertEqual(witness.state_pairs[-1], (stage, x, y))

    def compare(self, sizes, root, initial, edges):
        old = audit_walk_history(sizes, root, initial, edges)
        new = audit_synchronized_pairs(sizes, root, initial, edges)
        for stage, n in sizes.items():
            self.assertEqual(new.reachable(stage), old.reachable(stage))
            self.assertEqual(new.conflict(stage), old.conflict_witness(stage) is not None)
            maps = old.maps_at(stage)
            if not old.reachable(stage):
                self.assertEqual(new.status_at(stage), "UNREACHABLE")
                with self.assertRaisesRegex(ValueError, "unreachable"):
                    new.profile_blocks(stage)
            elif old.conflict_witness(stage) is not None:
                self.assertEqual(new.status_at(stage), "WITHIN_WALK_CONFLICT")
                with self.assertRaisesRegex(ValueError, "conflicting walk"):
                    new.profile_blocks(stage)
                w = new.conflict_witness(stage)
                self.verify_witness(new, w, *w.state_pairs[-1])
                self.assertEqual(w.state_pairs[-1][1], w.state_pairs[-1][2])
                self.assertEqual(len(w.edge_indices), len(old.conflict_witness(stage)))
            else:
                self.assertIsNone(new.conflict_witness(stage))
                self.assertEqual(new.status_at(stage), "COHERENT" if len(maps) == 1
                                 else "BETWEEN_WALK_DISAGREEMENT")
                self.assertEqual(new.profile_blocks(stage), profile_oracle(maps, n))
                for x, y in itertools.product(range(n), repeat=2):
                    expected = any(c[x] != c[y] for c in maps)
                    w = new.witness(stage, x, y)
                    self.assertEqual(w is not None, expected)
                    if w is not None:
                        self.verify_witness(new, w, stage, x, y)
        return old, new

    def test_parallel_edges_are_never_mixed_into_one_walk(self):
        edges = [WalkEdge("r", "t", ((0, 0), (1, 1))),
                 WalkEdge("r", "t", ((0, 1), (1, 0)))]
        _, a = self.compare({"r": 2, "t": 2}, "r", (0, 1), edges)
        self.assertEqual(a.status_at("t"), "BETWEEN_WALK_DISAGREEMENT")
        self.assertFalse(a.conflict("t"))
        self.assertEqual(a.label_sets["t"], (frozenset({0, 1}),) * 2)
        self.assertEqual(a.profile_pullback(0), (0, 1))
        self.assertEqual(a.profile_pullback(1), (1, 0))

    def test_one_conflicting_walk_can_coexist_with_defined_walks(self):
        edges = [WalkEdge("r", "t", ((0, 0), (1, 1))),
                 WalkEdge("r", "t", ((0, 0), (1, 0), (1, 1)))]
        old, a = self.compare({"r": 2, "t": 2}, "r", (0, 1), edges)
        self.assertEqual(old.maps_at("t"), ((0, 1),))
        self.assertEqual(a.conflict_witness("t").edge_indices, (1,))
        self.assertEqual(a.status_at("t"), "WITHIN_WALK_CONFLICT")

    def test_conflict_propagates_through_split_but_not_unrelated_branch(self):
        edges = [
            WalkEdge("r", "bad", ((0, 0), (1, 0))),
            WalkEdge("bad", "split", ((0, 0), (0, 1))),
            WalkEdge("r", "good", ((0, 0), (1, 1))),
        ]
        _, a = self.compare({"r": 2, "bad": 1, "split": 2, "good": 2},
                            "r", (0, 1), edges)
        self.assertEqual(a.conflict_witness("split").edge_indices, (0, 1))
        self.assertEqual(a.profile_blocks("good"), ((0,), (1,)))
        self.assertEqual(a.profile_pullback(2), (0, 1))
        self.assertEqual(a.root_profile_bound(), 2)
        with self.assertRaisesRegex(ValueError, "conflicting walk"):
            a.profile_pullback(1)

    def test_one_label_and_unreachable_stages(self):
        edges = [WalkEdge("r", "t", ((0, 0), (1, 0)))]
        _, a = self.compare({"r": 2, "t": 1, "u": 3}, "r", (0, 0), edges)
        self.assertEqual(a.predecessors, {})
        self.assertEqual(a.status_at("t"), "COHERENT")
        self.assertEqual(a.profile_blocks("r"), ((0, 1),))
        self.assertEqual(a.profile_pullback(0), (0,))
        self.assertEqual(a.root_profile_bound(), 1)

    def test_nonnested_recurrent_unequal_profile_blocks(self):
        edges = [
            WalkEdge("r", "t", ((0, 0), (1, 0), (2, 1), (2, 2), (2, 3))),
            WalkEdge("t", "r", ((0, 2), (1, 0), (1, 1), (2, 0),
                                (2, 1), (3, 0), (3, 1))),
        ]
        _, a = self.compare({"r": 3, "t": 4}, "r", (0, 0, 1), edges)
        self.assertEqual(a.profile_blocks("r"), ((0, 1), (2,)))
        self.assertEqual(a.profile_blocks("t"), ((0,), (1, 2, 3)))
        self.assertEqual(a.profile_pullback(0), (0, 1))
        self.assertEqual(a.profile_pullback(1), (1, 0))
        self.assertEqual(a.root_profile_bound(), 2)

    def test_same_pair_diagnostics_can_hide_different_exact_mode_counts(self):
        cycle = WalkEdge("r", "r", ((0, 1), (1, 2), (2, 0)))
        swap = WalkEdge("r", "r", ((0, 1), (1, 0), (2, 2)))
        old1, a = self.compare({"r": 3}, "r", (0, 1, 2), [cycle])
        old2, b = self.compare({"r": 3}, "r", (0, 1, 2), [cycle, swap])
        self.assertEqual(old1.minimum_modes_at("r"), 3)
        self.assertEqual(old2.minimum_modes_at("r"), 6)
        self.assertEqual(set(a.predecessors), set(b.predecessors))
        self.assertEqual(a.label_sets, b.label_sets)
        self.assertEqual(a.profile_blocks("r"), b.profile_blocks("r"))
        self.assertEqual(a.root_profile_bound(), b.root_profile_bound())

    def test_exhaustive_343_cyclic_two_stage_graphs(self):
        relations = tuple(all_total(2, 2))
        cases = 0
        for r1, r2, r3 in itertools.product(relations, repeat=3):
            edges = [WalkEdge("r", "t", r1), WalkEdge("t", "r", r2),
                     WalkEdge("t", "t", r3)]
            self.compare({"r": 2, "t": 2}, "r", (0, 1), edges)
            cases += 1
        self.assertEqual(cases, 343)

    def test_exhaustive_265_three_state_relations_four_histograms(self):
        cases = 0
        for rel in all_total(3, 3):
            for initial in ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 2)):
                self.compare({"r": 3}, "r", initial, [WalkEdge("r", "r", rel)])
                cases += 1
        self.assertEqual(cases, 1060)

    def test_large_factorial_family_uses_quadratic_pairs_not_full_maps(self):
        # Do NOT call the full-map oracle on this example.
        n = 16
        edges = [
            WalkEdge("r", "r", tuple((i, (i + 1) % n) for i in range(n))),
            WalkEdge("r", "r", tuple((i, 1-i if i < 2 else i) for i in range(n))),
        ]
        a = audit_synchronized_pairs({"r": n}, "r", tuple(range(n)), edges)
        self.assertEqual(len(a.predecessors), n*(n-1))
        self.assertEqual(a.status_at("r"), "BETWEEN_WALK_DISAGREEMENT")
        self.assertEqual(a.root_profile_bound(), 20922789888000)

    def test_reject_partial_relation_and_invalid_indices(self):
        with self.assertRaisesRegex(ValueError, "BOTH"):
            audit_synchronized_pairs({"r": 2}, "r", (0, 1),
                                     [WalkEdge("r", "r", ((0, 0),))])
        a = audit_synchronized_pairs({"r": 2}, "r", (0, 1), [])
        for x in (-1, 2, True):
            with self.subTest(x=x), self.assertRaises(ValueError):
                a.witness("r", x, 0)
        with self.assertRaises(ValueError):
            a.status_at("missing")
        with self.assertRaises(ValueError):
            a.profile_pullback(0)


if __name__ == "__main__":
    unittest.main()
