# Partial-lift subgroup and double-coset transfer

**Companion, 2026-12-02.** Extends the exact multiple-ingress SCC frontier of PR #59. Fixed named root labels and declared two-sided-total relations; a reachable terminal must be free of within-walk conflict. No empirical ecology, operational exactness or new general group-algorithm claim.

## Exact lift subgroup

Use the previous normalized onto profile pullback psi:B_D->B_C from a receiving component D to a source component C. Write G for the source return group and J for the receiving return group. Define

    K = {g in G : there exists t in J with psi composed with t = g composed with psi}.

Identity lifts. If g,h lift through t,u, then psi t u = g h psi. Inverses lift by reversing this equality. Hence K is a subgroup. For any source orbit cG and any k in K, the two source colorings d and d k yield target seeds d psi and d k psi in one J-orbit. A whole source orbit can therefore be transferred by one representative per K-orbit on cG, followed by the existing receiving-orbit deduplication.

## Double cosets and the representation minimum

Let H=Stab_G(c). Equality c g=c g' is exactly equality of left H cosets H g=H g'. The K-action on H\G by right composition has orbits H g K. Thus the exact minimum number of source representatives **for this K-equivalence** is

    |H\G/K|.

It need not be the minimum number of distinct receiving orbits: two different double cosets may also produce the same receiving coloring orbit. Do not conflate the two equivalences. A transversal of gK, then exact K-color orbit deduplication, supplies one representative per double coset. In particular the number of retained representatives is at most min([G:K], |cG|). A final J-transporter comparison is still necessary.

This is a standard double-coset correspondence; see the [Magma double-coset documentation](https://docs.magma-maths.org/FiniteGroups/PermutationGroups/cosets-transversals.html) and [SymPy permutation groups](https://docs.sympy.org/latest/modules/combinatorics/perm_groups.html). The application-specific content is the lift subgroup for the MLTR profile pullback.

## Computation

The optional SymPy 1.14.0 backend uses exact subgroup search with the predicate that psi and g psi belong to the same receiving orbit. The predicate defines a subgroup as proved above. Counts of each fiber label within each J point orbit give necessary partial tests. For bijective psi, K is the intersection of G with the conjugate psi J psi^-1. For full symmetric G and J, K is the product of symmetric groups acting on source fibers of equal cardinality. These direct cases avoid generic subgroup search. Computed subgroup generators are checked for membership and liftability.

The backend coset_transversal uses right-action multiplication: its right cosets K*t correspond to conventional-composition tK. This orientation matters. After converting representatives to c composed with t, exact K-transporters remove double-coset duplicates. The disjoint K-orbit sizes must sum to the input source orbit size. If K has order equal to the product of factorials of its point-orbit sizes, K is that full symmetric product and point-orbit histograms suffice for deduplication and counting.

The original frontier default is unchanged for backward reproducibility. Enable partial_lifts=True to prefer this method when [G:K] is smaller than the source orbit and the remaining max_cosets budget permits. Otherwise use the prior bounded source-coloring fallback. max_cosets counts transversal candidates, not retained double-coset seeds. Both limits fail closed: when the fallback does not fit, no exact result is returned. Group/stabilizer/transporter search may still take exponential time. This is not a polynomial-time or optimal-complexity claim. The returned audit distinguishes full lifts, partial-lift candidates and seeds, and actual source-coloring expansions.

## Large nonliftable witness

Root: 32 profile blocks, full symmetric return group, two named labels of 16 blocks each. Receiving component: 33 blocks, full symmetric return group. One source fiber has size two and the other 31 have size one. Thus G=S_32, K=S_31 fixing the double fiber, [G:K]=32, and H=S_16 x S_16. The only distinction between double cosets is the label on the double fiber: exactly two representatives. The two receiving histograms are (17,16) and (16,17), yielding

    |M_r| = binomial(32,16) = 601,080,390
    |M_t| = 2 * binomial(33,16) = 2,333,606,220.

The previous all-or-nothing lift fails. Partial lifts need 32 transversal candidates and pass two seeds, with zero explicit source-coloring expansion. A budget of 31 cosets and zero source expansion is insufficient and must fail. This is an exact synthetic witness, not measured ecological memory.

## Verification

The new optional-backend tests compare the exact lift subgroup and double-coset decomposition with independent explicit group/color closures in 240 seeded small examples; compare the opt-in frontier with full-map closure in 120 multicomponent graphs; test the 32-to-33 witness, budget fallback and invalid inputs. Existing tests still exercise the original default. Canonical Paper A, previous prediction results, and all existing operational theory claims are unchanged.
