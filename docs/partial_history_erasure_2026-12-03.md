# When can inherited ecological history be erased?

**Finite semantic companion, 2026-12-03.** This deliberately relaxes the source-coverage premise of the cyclic carried-history companion. Every target state must still have a predecessor. A source state may have no descendant. The initial named root labels remain fixed, but a label is allowed to disappear entirely. No empirical inference, novel generic relational algorithm, or operational exactness claim is made. This is not a change to Paper A's two-sided-total contract.

## 1. The exact survival criterion

Let R be a relation from X to Y covering Y, and D = dom(R). For a named source map c:X->Q, successful carriage T_R(c) exists iff every target receives one label. For any two maps c,d for which carriage succeeds,

    T_R(c) = T_R(d)  iff  c restricted to D = d restricted to D.

Proof: if the restrictions agree, every predecessor label agrees, hence every target label agrees. Conversely, every x in D has a successor y, at which the two successfully carried labels are c(x) and d(x). Equality at y forces equality at x. QED.

Consequently, for a finite nonempty family M of successfully carried maps, the minimum terminal immutable history mode count is exactly the number of distinct restrictions {c|D : c in M}. This is a quotient of the upstream family by equality on surviving states. The cardinality is nonincreasing along a common successful suffix, and equality holds precisely when the restriction is injective on M. Two-sided totality gives the earlier non-erasure lemma as the special case D=X. This is not a claim about total numbers of modes across several different incoming edges.

## 2. Intermediate conflicts need not survive

For a chain of target-covered relations R_i:X_i->X_{i+1}, define D_k=X_k and D_i = R_i^{-1}(D_{i+1}) by existential relational preimage. D_i is the set of states with at least one descendant at the terminal stage. Each R_i restricted to D_i x D_{i+1} covers both restricted sides: existence of a successor follows by the definition of D_i; target coverage gives a predecessor of each live successor, necessarily in D_i.

For an initial map c_0, carry the set of possible root labels at each state by union over its predecessors. The carried terminal map is single-valued iff every live state at every stage has a singleton carried label set. Indeed, a live state with multiple labels propagates its conflict along a path to the endpoint; the reverse implication includes the endpoint. Equivalently, restrict the chain to live states and apply ordinary two-sided-total compositional carriage there. Dead intermediate conflicts do not obstruct direct carriage. Full intermediate exactness is no longer equivalent to terminal exactness.

Example: root labels (0,1). The first relation sends both root states to u, only 0 to v, and only 1 to w, so intermediate sets are ({0,1},{0},{1}). The second sends v to a and w to b, with no descendant of u. Terminal labels are (0,1). Both original label values survive even though the intermediate conflict disappears. This is a semantic conflict, not a failure of ecological dynamical exactness.

## 3. Finite-walk closure without an absorbing conflict sentinel

For cycles and arbitrary finite walks, store the complete vector of nonempty root-label sets at the current stage, not only a single label map or an absorbing failure marker. The transition for an edge is exact set union over predecessor states, which composes by associativity of union and existential relational composition. Every reachable vector corresponds to a finite walk, by induction, and every walk is represented. With q named root labels and n_v states per stage, the closure has at most sum_v (2^q-1)^n_v nodes. This bound does not assert polynomial runtime. At each endpoint, a vector with any non-singleton set certifies an ambiguous walk; if all reachable vectors are singleton-valued, the distinct named maps are exactly the minimum terminal immutable modes. Unreachable stages have no count.

## 4. Sharp collapse witness

Fix two anchor states of root labels 0 and 1 and m independent pairs with labels (0,1). At the root, m self-loops independently swap the two states of each pair and fix every other state. All 2^m named maps are reachable; no loop is ambiguous. One source-partial edge to a terminal of two states retains only the anchors, preserving both named labels. All 2^m root modes collapse to one terminal mode. Thus the assumption change permits arbitrarily large semantic history loss without loss of a root label value. For m=8 the test constructs all 256 maps and verifies a single terminal map.

## 5. Verification and interpretation

The independent composition oracle checks 5,292 two-to-three-to-two chains, the survival criterion is checked across 3,136 relation/map-pair combinations (conditional on successful carriage), and cyclic closure is checked against direct composite-relation closure for all 81 pairs of target-covered two-by-two self-loop relations. Separate tests check the conflict-erasure example, exponential collapse, and rejection of an uncovered target. Run python -m pytest tests/test_partial_history.py -q from the repository root.

Ecological reading: recurrent replacement can preserve named semantic history while discontinuing all descendants of the state distinctions encoding it can erase that history. Species loss does not automatically mean deletion of a configuration state, and these relations are declared, not inferred. New states without any predecessor, uncertain relations, stochastic dynamics, observational identifiability, operational sufficiency, and actual management value remain outside this companion. In particular this theory does not certify biological recovery, reversibility, or the absence of legacy effects. Keep the existing Paper A manuscript unchanged until the new premise and prior-art boundary are separately reviewed.
