# Stochastic carried history: decaying allocation versus persistent composition

**Companion, 2026-12-04.** Extends the fixed-source MLTR cut to declared stochastic *backward ancestry kernels*. Not a stochastic forward ecosystem model, probability law on replacement routes, or claim of measured ecological legacies. Canonical Paper A and the deterministic relation/query contracts remain unchanged.

## 1. Model and essential compatibility boundary

At stage v let P_v(x,:) be a probability vector over a fixed named root-label alphabet Q. An edge e:u->v supplies a row-stochastic B_e with receiving-state rows and source-state columns. Carriage is P_v=B_e P_u, a specified predecessor-mixture rule. The deterministic unique-predecessor case is included, but an ambiguous relation does not itself determine mixing weights. Two histories supply profiles P,T at the SAME current cut s. Their earlier routes are external to this certificate.

On the declared FUTURE graph assume reference probability rows mu_v such that mu_v B_e=mu_u on every edge. They are supplied and checked, not fitted. Thus the weighted label composition mu_v P_v is conserved. If compatibility also held on the entire past graph and both routes began at the same root profile, their conserved compositions must agree. A positive floor for same-root histories requires different past compositions (e.g. past biased retention before the compatible suffix), not merely different routes inside a globally compatible graph.

A task j specifies stage v_j, receiving state x_j and fixed root-label score f_j:Q->[0,1]. Its answer is the expectation of that score under the carried row. This is not the full outcome distribution, optimal policy, or a causal effect.

## 2. Sharp decomposition for a common suffix

Write D=P-T and z=mu_s D. For query j define d_j=D f_j and osc(d)=max d-min d. The conserved component is z f_j. For a common finite continuation p from s to v_j let B_p denote the product in reverse edge order. The signed query difference is (B_p d_j)(x_j).

Let delta(B)=max_{rows a,b} TV(a,b), the classical Dobrushin coefficient. For any two rows of a stochastic B, their difference applied to d is bounded by TV times osc(d); hence osc(Bd)<=delta(B)osc(d). Also delta is submultiplicative, including rectangular stochastic matrices. Because mu_v B_p=mu_s,

    |(B_p d_j)(x_j) - z f_j|
       <= (1-mu_v(x_j)) osc(B_p d_j)
       <= (1-mu_v(x_j)) osc(d_j) product_{e in p} delta(B_e).

The first inequality writes the centered coordinate as the weighted sum of its differences from all other coordinates. This is a centered allocation/composition decomposition, not a contraction of the entire between-history difference to zero. The factor (1-mu_v(x_j)) is attained in the balanced two-state example below.

## 3. Uniform late-query theorem on a finite graph

For a fixed block length b let gamma be the maximum of products of edge coefficients over ALL length-b walks beginning at a stage reachable from s. With no such walk take gamma=0. If gamma<1, every suffix of length ell has product at most gamma^floor(ell/b). A dynamic program using edge weights computes gamma in O(b*(|V|+|E|)) rational operations; no route enumeration is necessary. This is a sufficient certificate, not necessary for mixing (actual matrix products may contract even if edge coefficient products do not).

Call a query recurrently reachable if its stage can be reached from s by arbitrarily long finite walks. With N the number of reachable stages, endpoints of walks of length >=N are exactly these recurrently reachable stages: any length >=N walk has a repeatable cycle; conversely arbitrarily long reachability entails such a walk. They can be found by N steps of unweighted reachability followed by ordinary reachability closure.

Define L(n) as the supremum of absolute query gaps across all common finite suffixes of length >=n and all endpoint queries, with empty supremum defined as zero. Set F=max_j |z f_j| over recurrently reachable queries (zero if none), and A_j=(1-mu_vj(x_j))osc(d_j). Then for n>=N and gamma<1,

    F <= L(n) <= min(1, max_j [ |z f_j| + A_j gamma^floor(n/b) ]).

For the upper bound apply Section 2 to each eligible query. For the lower bound, choose a query attaining F and suffix lengths tending to infinity; its gap tends to F uniformly by the same inequality. The empty case is exact zero. Therefore lim_{n->infinity} L(n)=F. Approximate eventual forgetting at every recurrently reachable query holds iff z lies in the common nullspace of these query scores. In particular an invisible nonzero conserved difference can be task-irrelevant. The convergence rate of allocation is bounded separately from the irreducible, task-dependent composition floor.

If gamma=1 the code reports only a conservative upper bound and zero lower bound; it makes no convergence claim. If no recurrent query exists, the late tail is zero irrespective of mixing.

## 4. Exact witnesses

Take two states, mu=(1/2,1/2), f=(0,1), and B=[[3/4,1/4],[1/4,3/4]]. All quantities are rational. Two same-root histories with identity and swapped ancestry have different allocations but equal composition. Their query gap at either state is exactly 2^(-n), attaining the centered bound. A past biased-retention route with both rows equal to the first root state instead yields a different composition. Compared with identity ancestry, its gap at the second state is 1/2+2^(-n-1), attaining the upper bound and leaving a 1/2 floor. Both earlier routes originate at the same named two-label root. Compatibility is imposed only on the later B.

Even a rank-one complete mixing kernel (delta=0) preserves a gap of 1 between two constant but opposite label profiles. Mixing is not in itself loss of all ecological memory. Conversely, a task with equal scores on labels whose conserved weights differ need not retain that composition contrast. A query occurring only before a directed cycle need not contribute to late memory; a terminal reachable after the cycle does.

## 5. Verification, prior art and ecological use

The module performs all arithmetic in Fraction, validates stochasticity and reference compatibility exactly, and returns a fail-closed certificate. Seven tests include 1,600 two-state rational kernel/profile/query instances with 16 explicit length-four words each; the oracle propagates signed scores directly, and compares the upper bound without using the library carry or Dobrushin code. Other tests check the sharp family, same-root past routes, transient/recurrent endpoints, noncontractive certificates, and rectangular kernels.

Dobrushin contraction, consensus/Markov mixing and invariant distributions are established theory (e.g. Arlotto and Steele 2016, A central limit theorem for temporally nonhomogeneous Markov chains, Mathematics of Operations Research, section on contractions and oscillations). No generic novelty is claimed. The specific MLTR contribution candidate is the late-query residual criterion for inherited history under a fixed future graph and conserved reference composition, including the same-root compatibility firewall.

Ecological memory and residual biological legacies are established concepts (Johnstone et al. 2016, Changing disturbance regimes, ecological memory, and forest resilience, Frontiers in Ecology and the Environment, doi:10.1002/fee.1311). A motivating hypothetical distinction is redistribution of surviving propagules versus a persistent difference in the mixture of propagule types. That analogy requires independent empirical validation of the kernel, reference weights and task scores; not all biological replacement is linear, compatible or mixing. The certificate does not estimate mixing rates from observations, assert that a real community has a conserved mixture, account for new root-label values, or infer a management policy. Do not move this companion into the canonical manuscript without a separate prior-art and scope review.
