# History-profile quotients and the sharp root-return bound

**Scope:** a mathematical companion to the cyclic carriage extension, not a revision of the canonical Paper A and not an empirical result or claim of novelty in permutation-group theory. As in the existing extension, fix named initial root labels and require every root-reachable finite walk to carry them consistently through declared, finite, two-sided-total replacement relations. The root is not reset on revisits.

## 1. The profile partition

Let M_v be the set of all reachable named maps at stage v. Define x ~_v y iff c(x)=c(y) for every c in M_v, and let B_v=X_v/~_v be its blocks. This is the coarsest state partition on which all reachable carried maps factor. Every c is constant on each block; write its block-level coloring as bar(c). Distinct maps give distinct block colorings. This is a semantic quotient, not necessarily an exact interface for ecological outputs and actions.

**Proposition 1 (edge pullback).** For each reachable edge e:u->v there is a unique surjection phi_e:B_v->B_u such that for every relation pair (x,y) in R_e, phi_e([y])=[x], and bar(T_e(c))=bar(c) composed with phi_e for every c in M_u.

**Proof.** Target coverage supplies a predecessor for every y. All predecessors of y have identical values in every c in M_u, since all those maps carry successfully through e. They therefore occupy one source profile block. If y and y' occupy the same target profile block, every T_e(c) in M_v agrees on them, so their predecessor blocks are also equal. This defines a unique phi_e. Source coverage supplies at least one successor for each source state, proving surjectivity. The displayed factorization follows from the definition of carriage. QED.

Consequently |B_u| <= |B_v|. Inside each reachable strongly connected component (SCC) the inequality in both directions forces equality: each internal edge induces a **bijection of profile blocks**, although its raw relation may be many-to-many and raw stage sizes may differ. The corresponding edge map on reachable colorings is injective and, inside the SCC, bijective by the same argument on |M_v|. Pullbacks compose contravariantly along walks.

## 2. Closed walks and the root orbit

A closed walk at a reachable stage v induces a permutation of B_v. The set of permutations realized by finite closed walks, including the empty walk, is closed under composition. It is a subgroup of the symmetric group: every element has finite order and its inverse is a nonnegative power realized by repetitions of the walk.

At the root r the full set M_r is exactly the orbit of its fixed initial coloring under these permutations (all root-to-root walks are closed). Thus every reachable quotient coloring has the initial histogram of named labels on **profile blocks**. This statement need not hold for the histogram of raw states: a block with two raw states can exchange its label with a singleton block. In a non-root SCC there can be multiple ingress histories and hence multiple orbits. It is not valid to impose the initial root histogram bound on those components.

For any v in the root SCC, a fixed root-to-v walk induces a bijection both on profile blocks and on the reachable map sets, by monotonicity and the return path. Thus the root-component result does not depend on where in that component the history is decoded.

## 3. Sharp bound for prescribed initial label multiplicities

Let n_i >= 1 be the number of root raw states with named initial label i, for i=1,...,q, and n=sum_i n_i. Write b_i for the number of root profile blocks contained in initial label i, and b=sum_i b_i. Since the initial map is reachable via the empty walk, each profile block is contained in exactly one initial-label class and 1 <= b_i <= n_i.

The orbit at the root is contained in the set of quotient colorings with multiplicities b_i. Therefore

    |M_r| <= b! / prod_i b_i! <= n! / prod_i n_i!.

For the second inequality, increasing one multiplicity a_i by one multiplies the multinomial by (sum_j a_j + 1)/(a_i + 1), which is at least one. Increase each b_i to n_i. Both bounds also apply at every stage in the root SCC. In information units the upper bound for the number of bits is log2 of the multinomial; this concerns the cardinality of a mode alphabet, not the Shannon entropy of a probability distribution of histories. A fixed-length binary encoding uses the ceiling of that logarithm.

**Sharpness:** For every positive integer histogram (n_1,...,n_q), take a single stage of n raw states and its initial coloring with that histogram. Permit two total bijective self-relations: the n-cycle and the transposition of the first two states (identity when n=1). They generate all permutations of n states: conjugating the transposition by powers of the cycle gives adjacent transpositions, which generate the symmetric group. Every walk is defined and the orbit is exactly all assignments with the specified histogram. Its size is n! / prod_i n_i!. This proves sharpness over the admitted family, not a statement that every observed ecological cycle realizes all permutations.

Examples for n=10:
- Ten distinct named labels: 3,628,800 possible modes.
- Two equally represented labels (5,5): 252.
- Two labels (9,1): 10.
- A single label: 1.

The count is maximized at fixed n,q by balanced multiplicities (moving one state from a larger class of size a to a smaller class of size b with a>=b+2 increases the count by a/(b+1)>1).

## 4. Why the assumptions matter

**Unequal blocks:** root map (0,0,1) and relation {(0,2),(1,2),(2,0),(2,1)}. All walks are defined; return maps are (0,0,1) and (1,1,0), with different raw histograms. The two profile blocks {0,1} and {2} are swapped. The profile bound is 2 while the raw bound is 3.

**Beyond the root SCC:** take root labels (0,1) on two states and a downstream stage with three states. For each of the six onto binary maps at the downstream stage, include a separate edge mapping root state i to all target states assigned i. All six walks are defined, and adding an identity self-loop changes none of them. The downstream stage needs six modes, greater than the root bound 2. The general onto-map bound from the earlier finite-walk theorem still applies there.

The all-defined assumption is not dispensable: if any root-reachable walk is conflicted, the companion refuses to count a history alphabet for all walks. No raw label renumbering or history reset is performed.

## 5. Interpretation and validation

The exact scope is named inherited classification, not biological function, resilience, or actual historical irreversibility. The theorem distinguishes the number of possible histories from the number of state distinguishability profiles, and shows how co-occurring labels constrain memory in recurrent structural replacement. Whether the labels or relations are ecologically justified remains external to the theorem.

The implementation in ext_transport/cyclic_profiles.py builds the profile quotient from the previously verified full finite-walk closure. It checks the induced surjections and root-SCC histogram invariance, composes quotient pullbacks, and computes both bounds. It does not bypass the potentially large reachable-map enumeration.

Tests include all positive integer label histograms for n=1,...,6 against the independent enumeration of distinct permutations, all 265 total 3-by-3 single-loop relations compared with an independent root-relation-composition oracle, the unequal-block and downstream counterexamples, non-nested recurrent stage sizes, and the rejection of conflicts. These are finite mathematical checks, not empirical confirmations. The proof supplies the general bound.
