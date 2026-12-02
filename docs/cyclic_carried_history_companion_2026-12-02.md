# Cyclic carried history: finite-walk closure and non-erasure

**Companion scope, 2026-12-02.** Extension of the fixed-root, total-relation semantic contract in Paper A, not a change to its DAG theorem or to the empirical record. The following is a mathematical consequence of that contract and standard finite reachability; no historical novelty claim is made. It does not infer relations, impose operational exactness on replacement edges, or claim that ecological histories are irreversible in general.

## 1. Replace a DAG by a finite directed multigraph

Let each stage v have a nonempty finite product-state set X_v. Fix the accepted root map c_r: X_r -> Q onto q named root labels. Each directed edge e:u->v has a relation R_e total on BOTH sides. Edges may repeat and self-loops are allowed. A history is any finite walk starting at r; the empty walk is admitted. On returning to r, do not reinitialize c_r. The root assignment is an initial condition, not a circular equation for the root law.

For a map c:X_u->Q, define T_e(c) only when each target state receives exactly one label from its R_e predecessors. This extends the existing fixed-route semantics. If defined, T_e(c) is onto Q because R_e covers every source state. Thus there are finitely many maps at each stage, even if there are infinitely many walks.

## 2. Non-erasure lemma

**Conflict propagation.** If a walk has already brought two distinct root labels to a single state, every extension has a state receiving those two labels. Indeed each source state has an outgoing pair in the next relation; propagate the two root-to-state witnesses through the same pair. Induction handles an arbitrary suffix.

**Injectivity of successful carriage.** Suppose c and d are maps on X_u, both carry successfully through e, and c != d. Choose x with c(x)!=d(x). Source coverage gives some y with x R_e y. Then T_e(c)(y)=c(x) and T_e(d)(y)=d(x), so T_e(c)!=T_e(d).

Consequently two distinct named carried maps cannot become equal under a common suffix on which both are defined. This conclusion concerns retention of the entire inherited label map, not the observability or utility of those labels in a particular management problem. It does not forbid different replacement routes or externally changed root contracts producing the same map.

## 3. Finite closure theorem

Construct a reachability graph of pairs (v,c), where c is an onto map X_v->Q, and one extra failure state (v, bottom) at each stage. Start at (r,c_r). A successful edge goes to (v,T_e(c)); a conflicting edge goes to (v,bottom); bottom propagates along every outgoing edge.

For any terminal t:

- The reachable nonfailure maps M_t are exactly the maps induced by all successfully carried finite root-to-t walks.
- Failure is reachable at t iff some finite root-to-t walk has an undefined carried map.
- If failure is absent and M_t is nonempty, the minimum number of immutable terminal history modes representing **all** walks is |M_t|, by the same lower-bound and equality-class construction used for the existing DAG theorem.
- If failure is present, no history-mode assignment preserving a single inherited label per terminal state can represent all declared walks. Counting only successful maps is not a repair of this failure. Unreachable terminals have no history-mode count.

Proof: map/failure transitions exactly match one-edge semantic composition by induction, with conflict propagation justifying the failure sentinel. Each reachable pair has a finite witness walk, and every finite walk visits such pairs. A worklist saturates because the state universe is finite.

If n_v=|X_v| and q=|Q|, at most q! S(n_v,q) onto maps can occur at v (zero if n_v<q), plus at most one failure state. Here S is a Stirling number of the second kind. This is a counting upper bound, not a polynomial runtime bound for enumerating all modes. For n_v=q, two self-loop bijections generating the symmetric group (a cycle and a transposition) reach all q! maps. The bound is sharp in that family; do not claim sharpness for arbitrary n_v and q.

## 4. A cheaper yes/no coherence check

Independently propagate triples (v,x,a) for stage, state and root label. Start with (r,x,c_r(x)) for all root states, and propagate the label along all edge relation pairs to a fixed point. Let L_v(x) be the labels reachable at x by any root-starting walk ending at v. A reachable terminal is coherent across **all** finite walks exactly when each L_v(x) is a singleton. If one set contains two labels, the witnesses may be two distinct walks or one conflicting walk; this check alone does not separate those cases.

The proof follows by propagation of individual root-to-state paths in the composite relations. Since every finite walk has total target coverage, singleton sets characterize one common complete map; failure or disagreement makes some set non-singleton. This check visits at most q sum_v n_v triples, and with indexed outgoing pairs processes at most q sum_e |R_e| pair incidences. It need not enumerate history modes. The full-map closure is required to count the modes and distinguish conflicting walks from different well-defined walks.

## 5. Running history context and strongly connected components

Assume every reachable walk is semantically defined. Each edge u->v induces an injection M_u -> M_v by the non-erasure lemma. Thus mode counts are nondecreasing along any reachable directed path, and equal inside each reachable strongly connected component. Every closed walk at a reachable stage induces a permutation of its finite reachable map set, because it is a total injection from that set to itself.

If the current stage and the chosen replacement edge are externally known to the memory update mechanism, one can reuse integer mode IDs across stages. The minimum size of a **single shared finite mode alphabet** supporting online updates and decoding the complete named carried map at every reachable stage is

    max_v |M_v|.

Lower bound: two distinct maps at the same stage cannot share one mode. Upper bound: assign each stage's reachable maps injectively to a shared alphabet of this size; the edge and current stage determine the next carried map, hence its next mode. Unused stage/mode combinations need not be reachable. Without stage/edge access, or with partial relations, this minimum need not apply. For a specified terminal with all walks defined, these claims can also be applied to the reachable subgraph that can reach that terminal; every walk in that subgraph is valid by conflict propagation.

## 6. Ecological implication and limits

Repeated disturbance and restoration can return the structural stage to a previous configuration while inherited state names change. If the declared relations satisfy total coverage, retaining those exact names can require historical modes even when the current stage is known. A return to a stage is not by itself proof that the original labels were restored. With all walks defined, recurrence inside a strongly connected component permutes carried semantic maps rather than erasing distinctions under a common route.

These are structural constraints of the stated abstraction, not evidence for ecological hysteresis, field recovery times, biological mechanism, or a positive empirical value of genotype-specific interventions. The genome/fitness/rainfall experiments do not observe such replacement relations. No revision to Paper A's canonical manuscript or its current novelty boundary is implied.

Implementation: [ext_transport/cyclic_history.py](../ext_transport/cyclic_history.py) uses finite stage sizes, a supplied root-label tuple and explicit total relations. The [tests](../tests/test_cyclic_history.py) compare reachable maps and conflicts against an independent root-to-stage **relation-composition** oracle on all 343 two-stage cyclic graphs in the declared family, check injectivity across all total 3-by-3 relations for onto binary root maps, and compare with existing DAG witnesses. The supplied root labels must come from an accepted source contract; this API does not itself certify exact root dynamics. All evidence is synthetic or exact enumeration, not empirical validation.
