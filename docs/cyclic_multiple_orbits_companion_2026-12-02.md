# Exact multiple-ingress orbit counting on the replacement SCC DAG

**Companion, 2026-12-02.** Fixed named initial labels and declared finite relations total on both sides. Extends PR #58's exact root-component count to an arbitrary reachable, conflict-free terminal. This is a reduction to standard finite reachability and permutation-group algorithms, not a new general group-theoretic algorithm or an empirical ecological result.

## 1. SCC decomposition and ingress orbits

Fix a reachable terminal t. Reject any within-walk conflict at t using the synchronized-pair diagnostic. Every root-reachable ancestor of t is then conflict-free, since a conflict would propagate to t through a suffix. Ignore branches unable to reach t, but validate all declared relations. Work on the SCC condensation DAG of these ancestors.

For each SCC C choose an anchor a (the root for its own component). Let F_v be the bijective profile pullback along one internal reference path a->v. As in the root-loop presentation, normalized internal generators F_u phi_e F_v^-1 generate the closed-anchor permutation group G_C. The earlier proof applies with a replacing r: it does not require the anchor to have a unique ingress coloring. Every vertex in C has the same reachable map count.

For an edge e from u in C to v in D, let

    psi_e = F_u phi_e F_v^-1 : B_anchor(D) -> B_anchor(C).

This is a surjection, not necessarily a permutation. Here the frames are in their own anchor coordinates. From any reachable source coloring c at the source anchor, the normalized target ingress coloring is c composed with psi_e. The inverse target frame represents a realizable internal return up to a permutation in the target group, so this coloring is reachable at the target anchor: choose a directed return v->a_D with pullback K; F_v K is a closed-anchor permutation in G_D. Compose the actual ingress c F_u phi_e K with its inverse by a suitable finite closed walk. Conversely all inter-component walks can be split into their last incoming edge and an internal suffix. Hence, writing M_C for the anchor colorings, the exact recurrence is

    M_D = union over incoming edges e:C->D, c in M_C of Orb_{G_D}(c psi_e),

with the fixed initial coloring's orbit at the root component. Every orbit is realized and distinct orbits are disjoint. Therefore if A_D is a set containing one representative of each distinct ingress orbit,

    |M_D| = sum_{d in A_D} |G_D| / |Stab_{G_D}(d)|.

This is the exact minimum number of immutable history modes at each stage of D. No history-mode count exists for a conflicted terminal under this contract. This is not a count of all raw paths, or an exact operational interface.

## 2. Orbit identity, not just histograms

Two seeds c,d define the same orbit exactly when a transporter p in the receiving group satisfies c p=d. A different named-color histogram on any point orbit rules this out, but equal histograms need not suffice for a proper subgroup. The implementation uses a Schreier–Sims stabilizer chain from pinned optional SymPy 1.14.0, with one transversal factor per base level. Subsequent factors fix previous base points; reject branches violating their matched colors. Check the entire coloring at a leaf and verify group membership of returned witnesses. Trivial, full symmetric, and distinct-label cases have direct checks. Exactness follows from the transversal decomposition of every group element; generic transporter and stabilizer searches may still be exponential.

## 3. Whole-orbit transfer without expansion: the lift criterion

For a normalized incoming pullback psi: B_D->B_C, suppose for every generator s of G_C there exists t_s in G_D satisfying

    psi t_s = s psi.

These witnesses need not form a uniquely specified homomorphism. Composition and inverse closure imply that every g in G_C has some lift t in G_D. Thus for any source orbit representative c,

    Orb_{G_D}({ c g psi : g in G_C }) = Orb_{G_D}(c psi).

One seed per source orbit suffices along this edge, regardless of its orbit size. The test is an ordinary named-color transporter on the fiber labels psi, not on one selected source coloring. It is sufficient, not necessary for a specific coloring orbit to collapse to one downstream orbit. Unequal fiber multiplicities can prevent a lift because a permutation cannot change the multiplicity of a fiber label.

If the criterion fails, the implementation explicitly expands only the distinct colorings of the upstream orbit for that edge, transfers each and deduplicates the receiving orbits. A predeclared max_expanded limit counts expanded source colorings across edges; if exceeded it raises an exception and returns NO partial exact count. The limit is not a bound on the cost of the group searches, the number of orbit representatives, or synchronized reachability. The exact recurrence is complete in both branches. Terminal orbit members are never expanded merely to count them; an intermediate component can later require expansion on an outgoing edge.

## 4. Finite checks and boundary examples

- Different ingress histories into a 3-cycle: the identity and a cyclic shift generate one orbit, a transposition generates another. Two distinct orbits of size 3 yield 6 modes.
- A 2-state source with a swap and a 3-state receiving symmetric group, with pullback (0,0,1): both source modes have to enter separately; their receiving histograms differ. Two receiving orbits of size 3 yield 6 modes.
- Two unequal-grain ingress pullbacks can satisfy the lift criterion while producing different receiving orbits. The example in the tests has two root blocks and four receiving blocks, two receiving orbits of size 2, and no expansion.
- Two consecutive 32-state full symmetric components with 16+16 named colors and identity inter-component pullback: 601,080,390 modes at each, one receiving representative and zero source-coloring expansion. This example does not enumerate the orbit.

The tests compare the transporter with independent small coloring closures (700 cases), counts with the existing full-map worklist (343 two-stage cyclic cases plus 120 seeded multiple-component graphs), and explicit disjoint-orbit checks. They include conflict propagation, unreachable stages, and a fail-closed expansion limit. These are mathematical tests, not observations of ecological history or evidence of management benefits.

## 5. Scope and reproduction

The algorithm is exact given the declared root map, relations and terminal and successful completion. It does not guarantee polynomial time, infer an ecological replacement graph, or compute a minimal operational state quotient. A source component with a huge nonliftable orbit may still require intractable explicit expansion. The group count is not an explicit online encoding table. Canonical Paper A, root-only count, and empirical conclusions are unchanged.

Implementation: ext_transport/cyclic_orbit_frontier.py. Install the already pinned optional groups extra and run python -m pytest tests/test_cyclic_orbit_frontier.py. The cyclic group workflow also runs this suite.
