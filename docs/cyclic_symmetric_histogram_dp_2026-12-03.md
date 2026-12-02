# Direct weighted-histogram counting for full symmetric return groups

**Companion, 2026-12-03.** Extends the lift-subgroup/double-coset frontier of PR #60 under an additional, explicitly checked condition: the source and receiving profile return groups are both full symmetric groups. Fixed named initial root labels and declared finite, two-sided-total replacement relations remain unchanged. No empirical ecology, operational exactness, or new generic combinatorial-algorithm claim.

## 1. Exact receiving orbit support

Fix a normalized onto profile pullback psi:B_D->B_C, with n source and m receiving blocks. The positive fiber weights w_i=|psi^{-1}(i)| sum to m. Suppose the source return group is S_n and the receiver is S_m. For one upstream orbit with named color multiplicities a_1,...,a_q (sum n), every assignment of labels to n positions with exactly these multiplicities is reachable at the source. If position i is assigned label l, it contributes w_i receiving blocks with that label.

The attainable receiving histograms Z(a,w) are therefore precisely the weighted sums z_l of assignments with those source capacities. Equivalently they are the z for which the coefficient of x^a y^z in

    product over i=1,...,n of (sum over l=1,...,q of x_l y_l^(w_i))

is positive. Only the coefficient SUPPORT matters, not the number of assignments. The full receiving symmetric group acts transitively on all named colorings of a prescribed histogram. Distinct histograms give disjoint receiving orbits. Consequently the exact number of receiving modes produced by this single source orbit and edge is

    sum over z in Z(a,w) of m! / product_l z_l!.

For several ingress edges or upstream orbits, union their attainable histograms before counting: no duplicate receiving orbit should be added twice. Existing SCC anchor frames and the frontier's topological recurrence justify propagation through any remaining stages.

An alternative derivation groups source positions by distinct weights. If there are N_j fibers of weight w_j, consider nonnegative integer tables A_lj with row sums a_l and column sums N_j. Each table contributes z_l=sum_j w_j A_lj. Different tables can yield the same z. For weights (1,2,3,4) and source histogram (2,2), the six possible subsets of two positions give only five target histograms: 1+4=2+3. Counting tables, even after quotienting by the lift subgroup, may overcount receiving orbits.

## 2. Dynamic programming without cosets or contingency-table enumeration

Process source positions one by one. A key after i positions records the used number of positions and accumulated weight of each of the first q-1 named labels; the last label is determined by the prefix length and prefix weight sum. Start with zeros; assign the next weight to any label with remaining capacity. Keep one predecessor per distinct key. Identical keys admit exactly the same future continuations. By induction the final keys are exactly all attainable weighted histograms, and backtracking yields one actual source coloring and its pulled-back target coloring for each.

This is elementary bounded-capacity weighted assignment DP. It needs neither explicit source orbit elements nor the G/K transversal nor enumeration of all feasible contingency tables. It still enumerates **distinct reachable DP keys and output histograms**. With n,m explicit, at most (n+1)^(q-1)(m+1)^(q-1) keys occur per layer; there are n+1 layers and at most q attempts per key per step. Tuple processing has a further factor of O(q). Thus the method is polynomial in explicit n,m for fixed q, not uniformly polynomial in q or in the bit length of a succinct weighted representation. Witness storage retains one predecessor per key per layer. There is also no bound here on generic group/stabilizer search or on the prior synchronized-pair computation.

The pure stdlib function weighted_histogram_support validates positive fiber sizes via surjectivity, preserves named labels, recovers and verifies each witness, and computes the disjoint multinomial sum. The frontier uses it only if both return-group orders are factorials of their respective profile degrees, which certifies the full symmetric groups. Full lifts are still preferred when present. Enable symmetric_dp=True to choose DP before partial_lifts or explicit expansion on eligible nonliftable edges. The separate cumulative max_dp_transitions budget counts attempted label assignments, including rejected attempts. If exceeded, the opt-in path raises ExpansionLimitExceeded with no partial exact count and no implicit fallback. Other edges use the existing group algorithms. The default remains unchanged. Audit fields distinguish DP edges, transitions, total layer states per call and passed representatives; passing several representatives from different source orbits/edges can still require deduplication downstream.

## 3. Sharp synthetic witnesses

Take n=32, a=(16,16), and weights consisting of sixteen ones and sixteen twos. The receiving degree is m=48. Both return groups are full symmetric. The previous lift subgroup K is S_16 x S_16, so the transversal would have binomial(32,16)=601,080,390 candidates. Yet choosing the positions for the first named color gives only 17 possible weighted totals 16,...,32, and the exact receiving count is sum_{k=16}^{32} binomial(48,k). The DP constructs just 17 receiving representatives, without enumerating even one group coset or a source orbit. This is an exact mathematical example, not a measurement of ecological memory.

The pure DP test also counts a 64-to-96 example with 32+32 source labels and 32 fibers of each weight 1,2: only 33 receiving histograms, source count binomial(64,32), receiving count sum_{k=32}^{64} binomial(96,k). This latter example verifies the combinatorial kernel alone, not an executed 96-state SCC graph.

## 4. Verification and boundary

The new stdlib tests compare 300 small cases against independent source-permutation enumeration, include the colliding-histogram example, verify witnesses and exact budget boundaries, and evaluate the 64-to-96 pure DP. The optional group-backend tests execute the 32-to-48 SCC example with both expansion budgets set to zero, compare 80 seeded two-component graphs against the old full-map closure, check duplicate ingress histogram union followed by a proper-subgroup receiver, and verify fail-closed behavior. The tests do not use biological data.

The reduction is specific to full symmetric return groups: a proper subgroup may split one histogram into several orbits, so histogram identity alone would be invalid. This is why the frontier refuses to use this shortcut for a proper group. It leaves the canonical Paper A manuscript, prior semantic claims, and empirical findings unchanged. Potential extension to products of full symmetric groups would require tracking source point-orbit capacities and receiving point-orbit weighted histograms separately.
