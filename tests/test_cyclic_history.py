"""Exact finite synthetic checks; no ecological data or inferred relations."""
import itertools
import math
import unittest

from ext_transport.cyclic_history import WalkEdge, audit_walk_history, reachable_root_labels
from ext_transport.path_witnesses import coherent_defect_diamond_witness, incoherent_label_diamond_witness


def identity(n):
    return tuple((i,i) for i in range(n))


def all_total(n,m):
    pairs = tuple(itertools.product(range(n),range(m)))
    for mask in range(1,1 << len(pairs)):
        rel=tuple(pair for i,pair in enumerate(pairs) if mask & (1 << i))
        if {x for x,y in rel}==set(range(n)) and {y for x,y in rel}==set(range(m)):
            yield rel


def direct_relation_closure(sizes,root,initial,edges):
    """Independent oracle: enumerate reachable ROOT-TO-STAGE RELATIONS, not maps."""
    pending=[(root,identity(sizes[root]))]
    seen=set(pending)
    while pending:
        stage,relation=pending.pop()
        for edge in edges:
            if edge.source!=stage:
                continue
            composite=tuple(sorted({(s,y) for s,x in relation
                                    for z,y in edge.relation if x==z}))
            node=(edge.target,composite)
            if node not in seen:
                seen.add(node)
                pending.append(node)
    maps={v:set() for v in sizes}
    conflicts={v:False for v in sizes}
    union={v:[set() for _ in range(n)] for v,n in sizes.items()}
    for v,relation in seen:
        fibres=[{initial[x] for x,y in relation if y==j} for j in range(sizes[v])]
        assert all(fibres)
        for j,fibre in enumerate(fibres):
            union[v][j].update(fibre)
        if all(len(f)==1 for f in fibres):
            maps[v].add(tuple(next(iter(f)) for f in fibres))
        else:
            conflicts[v]=True
    return maps,conflicts,union


class CyclicHistoryTests(unittest.TestCase):
    def test_root_revisit_does_not_reset_inherited_names(self):
        edges=(WalkEdge("r","r",((0,1),(1,0))),)
        a=audit_walk_history({"r":2},"r",(0,1),edges)
        self.assertEqual(a.maps_at("r"),((0,1),(1,0)))
        self.assertEqual(a.witness_by_node["r",(0,1)],())
        self.assertEqual(a.witness_by_node["r",(1,0)],(0,))
        self.assertFalse(a.coherent_at("r"))
        self.assertEqual(a.minimum_modes_at("r"),2)
        self.assertEqual(a.minimum_running_modes(),2)
        self.assertEqual(a.running_mode_update(0,0),1)
        self.assertEqual(a.running_mode_update(0,1),0)
        self.assertEqual(reachable_root_labels({"r":2},"r",(0,1),edges)["r"],
                         (frozenset({0,1}),frozenset({0,1})))

    def test_conflict_is_permanent_even_with_later_one_to_many_split(self):
        sizes={"r":2,"merge":1,"t":2}
        edges=(WalkEdge("r","merge",((0,0),(1,0))),
               WalkEdge("merge","t",((0,0),(0,1))),
               WalkEdge("r","t",identity(2)))
        a=audit_walk_history(sizes,"r",(0,1),edges)
        self.assertEqual(a.maps_at("t"),((0,1),))
        self.assertEqual(a.conflict_witness("t"),(0,1))
        self.assertEqual(a.maps_at("merge"),())
        with self.assertRaisesRegex(ValueError,"conflicting walk"):
            a.minimum_modes_at("t")
        with self.assertRaises(ValueError):
            a.minimum_running_modes()
        self.assertFalse(a.coherent_at("t"))

    def test_multivalued_relation_can_carry_without_conflict(self):
        edges=(WalkEdge("r","t",((0,0),(0,1),(1,0),(1,1),(2,2),(2,3))),)
        a=audit_walk_history({"r":3,"t":4},"r",(0,0,1),edges)
        self.assertEqual(a.maps_at("t"),((0,0,1,1),))
        self.assertEqual(a.minimum_running_modes(),1)
        self.assertEqual(a.running_mode_update(0,0),0)

    def test_totality_is_essential_and_not_relaxed(self):
        for relation in (((0,0),),((0,0),(1,0)),((0,0),(0,1))):
            with self.subTest(relation=relation), self.assertRaisesRegex(ValueError,"BOTH"):
                audit_walk_history({"r":2,"t":2},"r",(0,1),
                                   [WalkEdge("r","t",relation)])

    def test_scc_equal_counts_and_shared_running_mode_alphabet(self):
        # Root has one map, a,b form an SCC with two maps, terminal inherits both.
        sizes={"r":2,"a":2,"b":2,"t":2}
        edges=(WalkEdge("r","a",identity(2)),
               WalkEdge("a","b",identity(2)),
               WalkEdge("b","a",((0,1),(1,0))),
               WalkEdge("b","t",identity(2)))
        a=audit_walk_history(sizes,"r",(0,1),edges)
        self.assertEqual([a.minimum_modes_at(v) for v in sizes],[1,2,2,2])
        self.assertEqual(a.minimum_running_modes(),2)
        self.assertEqual(a.running_mode_update(0,0),0)
        for i in (1,2,3):
            self.assertEqual({a.running_mode_update(i,m) for m in (0,1)},{0,1})
        self.assertEqual(a.running_mode_update(2,0),1)
        with self.assertRaises(ValueError):
            a.running_mode_update(0,1)

    def test_factorial_bound_is_attained_in_equal_label_state_family(self):
        for n in range(2,6):
            rotate=tuple((i,(i+1)%n) for i in range(n))
            swap=tuple((i,1-i if i<2 else i) for i in range(n))
            edges=(WalkEdge("r","r",rotate),WalkEdge("r","r",swap))
            a=audit_walk_history({"r":n},"r",tuple(range(n)),edges)
            self.assertEqual(a.minimum_modes_at("r"),math.factorial(n))
            self.assertEqual(set(a.maps_at("r")),set(itertools.permutations(range(n))))
            self.assertIsNone(a.conflict_witness("r"))

    def test_unreachable_stage_is_not_coherent_or_zero_mode_solution(self):
        a=audit_walk_history({"r":2,"u":1},"r",(0,0),[])
        self.assertEqual(a.maps_at("u"),())
        self.assertFalse(a.reachable("u"))
        self.assertFalse(a.coherent_at("u"))
        with self.assertRaisesRegex(ValueError,"unreachable"):
            a.minimum_modes_at("u")
        self.assertEqual(a.minimum_running_modes(),1)

    def test_existing_dag_certificates_agree(self):
        good=coherent_defect_diamond_witness()
        bad=incoherent_label_diamond_witness()
        for certificate in (good,bad):
            g=certificate.graph
            sizes={k:s.product_state_count for k,s in g.stage_map.items()}
            edges=tuple(WalkEdge(e.source,e.target,e.relation) for e in g.edges)
            audit=audit_walk_history(sizes,g.root,g.root_projection.summary_labels,edges)
            self.assertEqual(set(audit.maps_at(certificate.terminal)),set(certificate.labels_by_path))
            self.assertEqual(audit.coherent_at(certificate.terminal),certificate is good)

    def test_exhaustive_two_stage_cyclic_graphs_against_relation_oracle(self):
        sizes={"r":2,"t":2}
        relations=tuple(all_total(2,2))
        self.assertEqual(len(relations),7)
        count=0
        for link,return_edge,loop in itertools.product(relations,repeat=3):
            edges=(WalkEdge("r","t",link),WalkEdge("t","r",return_edge),
                   WalkEdge("t","t",loop))
            actual=audit_walk_history(sizes,"r",(0,1),edges)
            expected,conflicts,union=direct_relation_closure(sizes,"r",(0,1),edges)
            fast=reachable_root_labels(sizes,"r",(0,1),edges)
            for stage in sizes:
                self.assertEqual(set(actual.maps_at(stage)),expected[stage])
                self.assertEqual(actual.conflict_witness(stage) is not None,conflicts[stage])
                self.assertEqual(fast[stage],tuple(map(frozenset,union[stage])))
                self.assertEqual(actual.coherent_at(stage),all(len(f)==1 for f in fast[stage]))
            # Independently replay each reported finite witness via composition.
            for (stage,labels),walk in actual.witness_by_node.items():
                v="r";relation=identity(2)
                for i in walk:
                    e=edges[i]
                    self.assertEqual(e.source,v)
                    relation=tuple(sorted({(x,z) for x,y in relation for y2,z in e.relation if y==y2}))
                    v=e.target
                self.assertEqual(stage,v)
                fibres=[{x for x,y in relation if y==j} for j in range(2)]
                expected_label=tuple(next(iter(f)) for f in fibres) if all(len(f)==1 for f in fibres) else None
                self.assertEqual(labels,expected_label)
            count+=1
        self.assertEqual(count,343)

    def test_successful_carry_is_injective_exhaustively_for_two_labels(self):
        maps=[p for p in itertools.product(range(2),repeat=3) if len(set(p))==2]
        for rel in all_total(3,3):
            carried=[]
            for labels in maps:
                a=audit_walk_history({"r":3,"t":3},"r",labels,[WalkEdge("r","t",rel)])
                if a.conflict_witness("t") is None:
                    carried.extend(a.maps_at("t"))
            self.assertEqual(len(carried),len(set(carried)))


if __name__=="__main__":
    unittest.main()
