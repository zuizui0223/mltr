# Structural memory amplification: split, permutation and label imbalance

**Mathematical companion, 2026-12-03.** Moves from counting to structural comparisons, following the cyclic semantic companions. The root labels and declared relations remain fixed, finite and total on both sides. Counts refer to complete named inherited maps, not the final exact operational repair, Shannon entropy, actual ecological abundance, or demonstrated biological memory. All examples are constructed. Canonical Paper A is unchanged.

## 1. Copying alone is not amplification

For one inter-component ingress, let A={c composed with psi: c in M_C}, where psi is the normalized onto profile pullback. Surjectivity makes carriage injective, so |A|=|M_C|. Let J be the receiving return group and let O run over its distinct orbits meeting A. Its saturation M'=AJ satisfies

    |M'|/|A| = sum_O (|A intersect O|/|A|) (|O|/|A intersect O|).

In particular the factor is at least one; equality holds iff A is invariant under J. Proof: sum the disjoint orbit sizes, and note |A intersect O|<=|O| in each term. This is a diagnostic of the extra permutations admitted after ingress. It is not a decomposition of the total gain in a multi-ingress component: other incoming edges can add or overlap orbits. Copying positions without permitting any further permutations adds no named maps. If the copying creates positions always indistinguishable by their carried labels, the profile quotient may merge them; raw degree growth is not automatically profile growth.

## 2. A sharp law for one extra position

Assume a single source orbit with full symmetric action on n positions, positive named multiplicities a=(a_1,...,a_q), sum n, and full receiving symmetry on n+1 positions. One source position has fiber size two, the others size one. Any named label can occupy that position in some source coloring, so exactly the q distinct histograms a+e_l occur. The source size is n!/prod a_l!, and the receiving size is sum_l (n+1)!/[(a_l+1)! prod_{j!=l} a_j!]. Division yields

    R(a) = (n+1) sum_l 1/(a_l+1).

This is exact for the stated symmetric model; for a proper receiving subgroup the factor lies between 1 and R(a), counting the saturation of that same ingress. No other ingress is included.

**Extremal contrast.** At fixed n,q, the initial multinomial is maximized by balanced a_i. But the relative one-split amplification R is minimized by the balanced histogram and maximized by (n-q+1,1,...,1), up to permutations of names. Proof: f(k)=1/(k+1) has strictly positive second differences. For a>=b+2, moving one from a to b strictly reduces f(a)+f(b), whereas the initial multinomial increases by a/(b+1). Repeat balancing; for the maximum, move mass from smaller positive classes greater than one to a largest class. The conclusion includes degenerate q=1 or n=q cases.

Write n=qk+s, 0<=s<q. The exact minimum and maximum ratios are

    R_min=(n+1)[(q-s)/(k+1)+s/(k+2)],
    R_max=(n+1)[(q-1)/2+1/(n-q+2)].

For fixed q>=2 as n grows, the balanced factor tends to q^2, while the maximum grows as (q-1)n/2. Hence log2 of the cardinality ratio can grow logarithmically in n for a one-position split with extreme label imbalance, but stays bounded for balanced labels. Fixed-length additional binary bits are the difference of ceilings, not generally the ceiling of log2 R.

Example n=100,q=2: balanced (50,50) gives R=202/51 (~3.961); concentrated (99,1) gives R=51.51, from 100 to 5151 modes. The larger relative gain does not imply a larger absolute count. These are multiplicities in the mathematical classification, not species abundance, rarity or observed vulnerability.

## 3. Several extra positions: sharp envelope and the role of intervening permutations

For r>=0 extra receiving positions, any onto pullback n+r -> n gives each source position at least one descendant. Thus every received named histogram z satisfies z_l>=a_l. Receiving permutations cannot change that histogram. For one ingress from the prescribed source orbit, with any receiving permutation subgroup,

    N' <= U(a,r) = sum_{k_l>=0, sum k_l=r}
                       (n+r)! / prod_l (a_l+k_l)!.

This upper bound counts a union of disjoint complete histogram classes, not individual pullback colorings. Two attainability results:

1. If r<=min_l a_l, one edge duplicating r distinct source positions once each achieves U under full source and receiving symmetry. For every weak composition k of r, assign exactly k_l of the r marked positions label l; the remaining positions can fill a_l-k_l because k_l<=r<=a_l. Full receiving symmetry supplies all arrangements.
2. For arbitrary r, U is attained by a sequence of r single-position splits with full symmetric permutations admitted between them and at the end. Every named label remains present. Before each split one can arrange for the position to be duplicated to carry the desired label, thereby realizing any desired sequence of r label increments. No other histograms can occur by the lower-count bound. This is a construction with an enlarged set of admissible routes, not a claim that decomposing ONE fixed relation changes its carried meaning.

Thus an upper envelope for one batch of splits is sharp in a stated regime and is a sharp sequential envelope for every r. It does not purport to identify the extremal fixed fiber distribution for every a,r.

If all r>0 extra positions come from the same source position, exact full-symmetric amplification is instead

    R_concentrated = ((n+r)!/n!) sum_l a_l!/(a_l+r)!.

Only q histograms a+r e_l arise. For r=0 the ratio is one, not q.

Example n=4, a=(2,2), r=2. The concentrated one-edge map produces 30 receiving modes. Duplicating two distinct positions produces 50. Two successive duplications of the same raw position with no intervening permutations produce the same 30 as their direct composite; allowing full permutations at the intermediate stage produces 50. This is the difference between a fixed route and additional histories. With no receiving permutations at all, even the concentrated split preserves just the six incoming maps.

## 4. No universal direction for fiber-size inequality

Keep n=4,m=6 and compare dispersed weights (2,2,1,1) to more concentrated weights (3,1,1,1). With full source and receiving symmetry:

| Initial named histogram | Dispersed | Concentrated |
| --- | ---: | ---: |
| (2,2) | 50 | 30 |
| (3,1) | 21 | 26 |

For the balanced case the dispersed zero-label totals are 2,3,4, while concentrated totals are 2,4. For the imbalanced case the singleton label can receive 1 or 2 copies under the dispersed weights, versus 1 or 3 under concentrated weights. Their binomial orbit sizes give the displayed counts. Thus even with the same total growth, label count and group type, majorizing the fiber weights does not universally increase or decrease history modes. An ecological inference based solely on total splitting or the inequality of replacement multiplicities would be unsupported. The joint label capacities, fiber distribution and allowed permutation group matter.

## 5. Computation and validation

The upper envelope is computable without enumerating label assignments: let D_j(s) count words with the first j named labels, their minimum capacities met, and s extra positions. Initialize D_0(0)=1 and D_0(s>0)=0. Then

    D_j(s)=sum_{k=0}^s binomial(A_j+s,a_j+k) D_{j-1}(s-k),

where A_j=sum_{l<=j} a_l. Choose the positions occupied by the newly included label; previous words occupy the complement. This uses O(q r^2) binomial arithmetic operations and O(r) live integers, excluding the bit complexity of the large integers. The stdlib implementation returns exact integer counts and rational ratios.

The tests verify the one-split law against weighted-histogram DP and independent permutation counts for every positive histogram through seven states; sharp relative extrema through twelve states; the upper bound, concentrated formula and attainment when r<=min a for all small fiber distributions (n<=5,r<=3); the counterexamples and the fixed-route vs added-permutation distinction using the existing full finite-walk closure. The 100-state and 64-to-96 formulas are exact arithmetic examples, not executed ecological graphs. No independent empirical observation or mathematical-priority claim is made.

**Ecological interpretation boundary.** A model of repeated functional replacement may keep a large space of different inherited meanings even for modest changes of the declared configuration space. The mathematical mechanism is not demographic growth itself: it is injective transport followed by the extra permutations allowed in the receiving system. Label imbalance changes relative sensitivity to a split under strong symmetry assumptions. This supplies conditional predictions for a declared model; it neither proves actual species exchangeability nor establishes decision value.
