# Independent symmetric-product history transfer

**Companion, 2026-12-03.** Generalizes the full-symmetric weighted-histogram DP of PR #61. All prior fixed-root, named-label, two-sided-total and conflict-free-terminal assumptions remain. "Functional group" is a possible ecological interpretation of a point orbit; the algorithm does not infer biological exchangeability. It verifies the actual group action. This is a combinatorial reduction, not a new generic group theorem or an empirical finding.

## 1. Exact admission condition

For a permutation group G with point orbits A_1,...,A_p, every element preserves each A_i setwise, so G is a subgroup of the independent product of the symmetric groups S(A_i). Equality of finite orders

    |G| = product_i |A_i|!

is necessary and sufficient for equality to that full product. The same test applies to receiving group J with point orbits B_1,...,B_b. Merely being transitive within each point orbit is NOT sufficient. For example, the simultaneous swap (0 1)(2 3) generates order two, not the order-four independent product. A coloring that differs by just one of the two swaps has the same per-orbit histogram but can lie in a different group orbit.

When both order tests pass, the named-label histogram of each point orbit is a complete coloring-orbit invariant. The implementation uses the corresponding direct within-orbit transporter. Proper groups retain the previous exact transporter and fallback algorithms.

## 2. Joint weighted histograms

Fix a normalized onto profile pullback psi from receiving positions to source positions. Source point orbits are A_i, target point orbits B_j. Let a_il count named label l in source orbit A_i for one upstream representative. The source group orbit consists exactly of the assignments with these separate capacities. For each source position x define a nonnegative vector

    w_xj = number of y in B_j with psi(y)=x.

Surjectivity ensures sum_j w_xj is positive. A source assignment c contributes receiving histogram z_jl = sum over x with c(x)=l of w_xj. Let Z be the support of the JOINT matrix z under all assignments satisfying a_il. Its generating polynomial is

    product over source positions x of
      (sum over labels l of X_(i(x),l) product_j Y_(j,l)^(w_xj)).

Take only positive coefficients whose X powers equal a_il. Each distinct feasible z is one distinct receiving orbit, so the exact receiving mode count for one edge and source orbit is

    sum over z in Z of product_j ( |B_j|! / product_l z_jl! ).

When multiple ingress edges or source orbits occur, deduplicate the entire ordered matrix z before adding orbit sizes. The product over receiving point orbits cannot be replaced by a global multinomial: the receiving group cannot exchange positions across its point orbits. Nor may marginal supports for each B_j be combined independently: one source position can feed several B_j, and its label must agree across all of them. The tests include a three-receiving-block example with only two joint histograms despite two independent choices in the outer marginal blocks; both joint histograms have the same global label counts.

## 3. Exact support DP

Process the source point orbits in a fixed order and the positions in each orbit consecutively. Keep the used capacities of the first q-1 labels of the ACTIVE source block, and the accumulated weighted counts of those labels in every receiving block. The last label is implied by the prefix length and final receiving block sizes. Assign a position to any label with remaining local capacity. At the end of a source block the local capacities are exactly met; reset those counters for the next block, retaining the global receiving loads.

Identical keys have identical continuation sets, so keeping one predecessor per key preserves the entire attainable support by induction. At completion, recover one actual source and target coloring per distinct joint matrix, check all local source and target counts, and sum the disjoint orbit sizes. The finite frontier verifies the source orbit count and deduplicates receiving signatures across ingress edges.

For explicit total source and receiving degrees n,m, label count q and b receiving point orbits, at most (n+1)^(q-1) (m+1)^(b(q-1)) states occur in each DP layer. There are n+1 layers, at most q attempted assignments per key, with vector update cost depending on q,b. Fixed q AND b therefore give a polynomial-size support calculation, not a uniform polynomial guarantee. The number of source point orbits is not an exponent because local capacity counters reset. Witness reconstruction retains all layers. Group computations and output orbit support can still dominate.

Opt in with block_dp=True and its separate max_block_dp_transitions cumulative budget. The full-lift path still takes precedence, followed by the original symmetric_dp path if explicitly enabled and applicable. Only certified full products use the new block shortcut. On exhaustion it raises ExpansionLimitExceeded without returning a partial exact count; there is no silent fallback. The default counting policy is unchanged. The exact direct transporter for certified products is also used by existing paths, avoiding a generic backtrack without changing the accepted orbit equivalence.

## 4. Synthetic witness and validation

Take two independent source groups of 16 positions each, each with eight positions of each of two named labels. Each source group maps to a distinct receiving group of 24 positions: eight fibers of weight one and eight of weight two. The source count is binomial(16,8)^2 = 165,636,900. Each receiving group has nine possible counts for the first label (8,...,16). There are 81 joint receiving histograms and the exact count is (sum_{k=8}^{16} binomial(24,k))^2. The integrated 32-to-48 graph test prohibits source expansion and coset enumeration. This is a mathematical example, not a real species-replacement observation.

Independent tests compare 240 small joint supports against explicit within-block permutations and 80 seeded two-component graphs against the prior complete-map closure. They verify cross-block coupling, distinct local source capacities, budgets, multi-group transport, and the refusal to shortcut correlated subgroups on either end. They do not establish that a real ecological functional group permits independent arbitrary replacements. Paper A and prior empirical findings are not changed.
