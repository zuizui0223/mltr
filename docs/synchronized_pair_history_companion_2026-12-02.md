# Synchronized pair reachability for carried history

**2026-12-02 — mathematical companion; not a new general automata or partition-refinement theorem.** Uses the existing fixed-root finite-walk semantics and two-sided-total relations. All walks are finite; the graph may have cycles and parallel edges. Root labels are named and fixed initially, never reset on a return to the root. The graph and source classification are supplied, not inferred. This note does not certify ecological intervention dynamics or operational exactness.

## 1. A polynomial-size test distinguishing two kinds of history failure

The full-map worklist of the cyclic companion can require exponentially many maps. Its separate single-state label-union test detects lack of coherence but cannot distinguish a conflict within one walk from disagreement between different walks.

Let the initial root map be c_r. Construct a synchronized product graph with vertices (v,x,y), where x and y are states of stage v. Start from every (r,x,y) for which c_r(x) differs from c_r(y). Across each declared edge e:u->v, permit a transition (u,x,y)->(v,a,b) exactly when (x,a) and (y,b) both belong to R_e. **Both state paths use the same edge e.** They need not follow the same relation pair. In particular, parallel edges must not be conflated.

Let D_v be the set of ordered state pairs reached by this search. Then:

- (a,b) in D_v iff one common finite root-to-v walk has a root state of one label reaching a and a root state of a different label reaching b.
- Some finite root-to-v walk has a conflicted carried map iff (a,a) belongs to D_v for at least one a.
- A finite search witness ending at a diagonal gives the exact common replacement-edge sequence and two root-to-terminal state sequences carrying incompatible labels to that state.

**Proof.** Induct on the length of the shared edge sequence. The initial pairs are precisely the unequal-root-label pairs. The synchronized transition is precisely independent extension of the two witnesses through the SAME relation. Conversely, any two witnesses for the same finite walk can be followed together in this graph. The diagonal criterion is then the definition of a carried-label conflict. Totality ensures target coverage, so a missing predecessor is not an additional failure case. QED.

A diagonal that is reached can propagate along every suffix because each source state has a successor. Hence this test agrees with the conflict sentinel of the earlier full-map closure, without enumerating maps.

## 2. Computing history-profile blocks without enumerating maps

Fix a **reachable stage v with no reachable diagonal**. All root-to-v walks carry one defined complete map. For any states a,b at v:

    (a,b) in D_v  iff  some carried map c in M_v has c(a) != c(b).

The forward direction uses the common-walk characterization and absence of within-walk conflict. The reverse direction chooses predecessors with different initial labels in that map's composite relation. It follows that the complement of D_v is the equivalence relation of agreement under every reachable carried map. Its blocks are exactly the semantic profile quotient B_v of the cyclic profile companion. These are not necessarily classes of equal ecological output or intervention response.

This local conclusion requires only absence of conflict at v, not absence throughout the graph. If v is conflict-free, every reachable stage that can reach v is also conflict-free. An unreachable stage has no history profile or mode count. With only one root label the pair search has no seeds, so every reachable stage has one profile block; reachability must be checked independently.

The single-state label-union search gives sets L_v(x). Combining the two searches gives four distinct terminal outcomes:

- unreachable;
- within-walk conflict (some reachable diagonal);
- all walks defined, but between-walk disagreement (no diagonal, at least one L_v(x) has multiple labels);
- coherent (no diagonal and every L_v(x) is a singleton).

The last two are deliberately distinct: reaching a diagonal in the synchronized product requires one shared edge sequence, whereas the label-union test can combine witnesses from different sequences.

## 3. Computational consequence

For explicit stage sizes n_v and relations R_e, the ordered pair graph has at most sum_v n_v^2 vertices and sum_e |R_e|^2 directed transition incidences. Indexed outgoing relation lists permit a worklist to explore only reached pairs. Store one predecessor per reached vertex; a witness walk can be reconstructed on demand. The synchronized search, including source-pair initialization and relation indexing, requires O(sum_v n_v^2 + sum_e |R_e|^2) elementary operations under constant-time hash-table operations. Stored pair predecessors and relation indices require O(sum_v n_v^2 + sum_e |R_e|) space; reconstructing a witness takes time linear in its length. These are explicit finite input-size bounds, not bounds for a succinctly encoded exponentially large state set.

The extra single-label union search costs O(q sum_v n_v + q sum_e |R_e|) indexed incidences, where q is the number of root labels. A profile partition can be constructed by comparing states to block representatives in O(n_v^2) time.

When the root is conflict-free, take b_i to be the number of root profile blocks with initial label i. The previous root-component multinomial bound b! / prod_i b_i!, b=sum_i b_i, can therefore be evaluated **without enumerating reachable maps**. For this application restrict to the root SCC: all walks returning to it are conflict-free, and all root-to-stage walks ending there lie inside it. Conflicts in downstream components cannot invalidate the bound for root returns. The profile histogram may differ from the raw-state histogram, as established by the unequal-block swap example.

**This is not an algorithm for the exact number of history modes in general.** The pairwise disagreement relation loses correlations across three or more states. Even when all walks are defined, the exact number of complete carried maps need not be recoverable from the pair graph or profile blocks alone. For example, one three-state root with initial labels (0,1,2), a cyclic-permutation self-loop, and a second version additionally admitting a transposition, has three vs six distinct maps. Both have exactly the same off-diagonal D_r, singleton profile blocks, and full label sets L_r(x)={0,1,2}. Thus the cheap diagnostic and upper bound cannot replace exact map counting.

## 4. Meaning for ecological model reuse

The distinction is useful before designing historical monitoring. A conflicting walk is incompatible with a single carried label at a terminal state, even if the walk identity is known. A collection of individually well-defined walks with differing maps instead admits a finite history-mode repair. The synchronized check diagnoses the first case, and computes the semantic state distinctions needed to express the latter, without enumerating history classes.

These are consequences of the declared model, not evidence that real ecological histories satisfy totality, that ecological outputs are irreversibly path-dependent, or that storing these distinctions benefits management. The added tests use finite mathematical examples and independent relation-composition enumeration only. Canonical Paper A and the earlier empirical claims remain unchanged.
