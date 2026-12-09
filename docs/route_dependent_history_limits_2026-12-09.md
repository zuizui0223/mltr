# Route-dependent long-term history: exact forgetting without shared composition

**Companion, 2026-12-09.** Builds on #66 but removes its common compatible reference measure. Retains declared row-stochastic backward ancestry kernels, a fixed cut, two supplied history profiles P,T on that cut, linear root-label query scores, and a sufficient uniform block-contraction test. No stochastic law over routes, causal identification, changing root alphabet, or nonlinear ecological dynamics is implied. Canonical Paper A is unchanged.

## 1. Query-live graph and path-specific limiting weights

Fix a cut stage s and a query j at stage t, state x, with score f_j. Set d=(P-T)f_j. For a finite walk p=(e_1,...,e_k), let M_p=B_e_k ... B_e_1; its gap is |(M_p d)_x| if it ends at t. Let L_j(n) be the supremum of these gaps over all walks of length >=n ending at t, with empty supremum zero.

First restrict stages to those reachable from s and able to reach t. Iteratively delete sinks. The remaining live graph H_j consists exactly of stages from which an infinite walk can continue while preserving the option of reaching t. A query may be a sink outside H_j, as long as one can exit from a cycle to it. If s is not live, L_j(n)=0 for n>=N, the number of stages reachable from s. Proof: any walk with at least N edges repeats a vertex, and its cycle could have been repeated arbitrarily often before completing the same walk to t.

Suppose every length-b block in H_j has Dobrushin edge-coefficient product <=gamma<1. We compute gamma by the previous max-product DP on H_j, not on unrelated branches. This suffices for all live products of length k to have row total-variation diameter <=gamma^floor(k/b). For each infinite live walk omega, the convex hulls of the rows of successive M_prefix are nonempty, compact, and nested (the next kernel forms convex combinations of earlier rows). Their diameters shrink to zero. They therefore intersect in a unique probability row lambda(omega) on X_s, independent of which current state is queried. This does not assert that lambda is the same for different walks. In fact any two live walks sharing their first k edges have limit rows within gamma^floor(k/b) in total variation.

Let A_j be the set of limit rows of infinite live walks starting at s. It is compact by finite branching, the shared-prefix estimate, and diagonal subsequence extraction. Then

    F_j := lim_{n->infinity} L_j(n) = max_{lambda in A_j} |lambda d|.

Proof, lower bound: take any infinite live walk, follow its first k edges, then append any path to t. The endpoint row lies in the prefix row hull, within its shrinking diameter of lambda. These walks have length at least k, giving F_j <= L_j(n) for every n. For the upper bound, choose arbitrarily long walks ending at t with scores approaching the late supremum. Extract an infinite common-prefix subsequence by finite branching; every prefix endpoint lies in H_j because arbitrarily long suffixes remain to t. Each endpoint row lies in its prefix hull, so its score tends to that infinite walk's limit score. This proves equality. The empty live case has F_j=0.

The analogous worst gap over a finite family of queries is max_j F_j. Under the #66 common-weight compatibility, every live limit row is the same mu_s, recovering its formula. Without compatibility, the set of limiting weights need not be a singleton.

## 2. Exact zero test using finitely many periodic witnesses

For each v in H_j, choose one infinite ultimately periodic walk: follow arbitrary live edges until the first repeat of a stage, giving a finite prefix and nonempty directed period. The period matrix C is square. Its powers contract by the live-block condition, so it has exactly one stationary probability row pi_C (existence by the limit of repeated products, uniqueness by contraction). If the prefix product is M, its limiting row at v is pi_C M. With rational kernels this row is rational and computable by linear equations.

Start a linear space W_v with this one actual limit row at every live v. Repeatedly pull each independent basis row w at target v backwards along each live edge e:u->v, adding w B_e to W_u only if it is linearly independent. Maintain actual witness rows and their ultimately periodic walks separately from the Gaussian echelon arithmetic. At most sum_v |X_v| independent additions are possible; there is no enumeration of all paths. The worklist terminates and satisfies W_v = span of its seed and all pulled-back basis rows.

**Exact span theorem:** W_v = span of all attainable infinite-walk limit rows at v. Each inserted row is attainable by prefixing an edge to an actual ultimately periodic witness, so W_v is contained in the desired span. Conversely, take any infinite live walk and truncate after k edges at u; append the chosen seed walk of u. Its pulled-back seed row lies in W_v by closure. Both this row and the desired limit lie in the common prefix hull; the distance vanishes as k grows. A finite-dimensional linear subspace is closed, so the desired limit belongs to W_v. QED.

Consequently,

    F_j = 0  iff  d is orthogonal to W_s.

A nonzero dot product with an inserted basis row supplies an actual ultimately periodic walk with a nonzero asymptotic query gap. The basis rows are NOT asserted to give the maximum absolute gap; they give an exact zero/nonzero decision. The closure performs a polynomial number of rational matrix/vector and elimination operations in explicit graph sizes (plus the chosen block length). No uniform bit-complexity analysis is asserted. This is linear reachability machinery, not a novel general weighted-automaton algorithm.

## 3. Certified quantitative bounds

Enumerate only length-k live prefixes, optionally deduplicating equal (stage, score-vector) keys. For each prefix ending at u, let d_p=M_p d and use the chosen seed limit row lambda_u to obtain a feasible infinite-walk signed value lambda_u d_p. Define lower as the maximum of its absolute values (also including actual basis witness values), and upper as max_p ||d_p||_infinity. Then

    lower <= F_j <= upper,
    upper-lower <= osc(d) gamma^floor(k/b).

Proof: any continuation value is in [min d_p,max d_p]; that interval has width at most the given oscillation bound. The seed supplies a feasible value in the interval. Maxima preserve the error bound. If the span certificate establishes zero, the residual upper bound can be set to zero even for k=0.

Additionally L_j(k+N)<=upper even when the query itself is not live. Every walk of length >=k+N to t has an arbitrarily extendible first k-edge prefix: the remaining suffix has a repeatable cycle and then a route to t. Subsequent rows remain convex combinations of the prefix rows. The returned late_upper uses the unmodified prefix upper, distinct from the tighter exact-zero residual bound. The prefix method may be exponential, and a hard transition budget raises rather than reports partial exact bounds. It is unnecessary for the exact forgetting decision.

## 4. Same mixing strength and operation counts, different order

Two states, initial profiles P=I and T with both rows (0,1), and score f=(1,0), so d=(1,0). Take

    A = [[1,0],[1/2,1/2]], B = [[1/2,1/2],[0,1]].

Both have Dobrushin coefficient 1/2. The same multiset of operations repeated in chronological orders AB and BA gives stationary rows of BA and AB, respectively:

    lambda_(AB)^infty=(2/3,1/3)
    lambda_(BA)^infty=(1/3,2/3).

The long-term query differences are 2/3 and 1/3 despite identical operation counts and mixing strengths. A graph with two stages and forced alternating edges realizes each schedule; querying the start stage after even numbers of steps suffices. These kernels have no common stationary probability row.

There are also multiple-route systems with span rank greater than one but exact functional forgetting: e.g. rank-one 3-state kernels with rows (1/2,1/2,0) and (1/4,1/4,1/2) have rank-two limit span, which is orthogonal to d=(1,-1,0). Thus route dependence of the limit weights need not imply task-dependent retained history.

## 5. Verification and prior-art boundary

Tests include 784 two-state matrix/profile-pair combinations with an independent analytic stationary-coordinate rank oracle, explicit length-three score products, periodic witness replay, a forced alternating-order example, rectangular periods, exact-zero task projection, rejection without a contraction certificate, and a sink query after a cycle with irrelevant nonmixing branches. All arithmetic uses Fraction. This is finite mathematical verification, not observations. Run python -m pytest tests/test_route_history_limits.py.

Backward stochastic-matrix convergence and nested row ranges are established (Chatterjee & Seneta 1977, Towards consensus: some convergence theorems on repeated averaging, Journal of Applied Probability 14, 89–97; Leizarowitz 1992, On infinite products of stochastic matrices, Linear Algebra and its Applications 168, 189–219, doi:10.1016/0024-3795(92)90294-K). Finite linear span closure is established in weighted-automaton equivalence/reachability. Graph-directed contractive limit sets and their convex approximations also have a mature literature. The contribution candidate is their source-relative, query-live formulation, separating late inherited-score forgetting from consensus, with a finite actual periodic-walk witness; no historical firstness is established.

Ecological interpretation is conditional. Alternating disturbances can differ in how they retain ancestry or biological legacies, even at equal mixing intensity and equal disturbance counts. The witness does not demonstrate that real disturbances have these kernels, or that the resulting query is fitness or management value. The method does not cover general nonmixing systems: failure of the sufficient block test is not proof of persistent memory. The new module does not change Paper A's frozen finite deterministic theorem or its empirical boundary.
