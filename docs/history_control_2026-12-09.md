# Route-selective forgetting: best/worst limits and exact inverse-lattice certificates

**Companion, 2026-12-09.** Builds on #67's query-live uniform-contraction contract. A route is an infinite live replacement spine admitting an arbitrarily late finite exit to the specified query. This is a set of allowable schedules, not a probability distribution or feedback control policy. The named source law, cut profiles and query score are fixed. No empirical or canonical Paper A claims change.

## 1. Best and worst long-run memory

For a query j with a nonempty live limit set A_j, write d=(P-T)f_j and define

    G_j = min_{lambda in A_j} |lambda d|,
    F_j = max_{lambda in A_j} |lambda d|.

Compactness from #67 ensures both extrema are attained. For any rational tolerance eps>=0, there are exactly three cases: all routes satisfy it (F_j<=eps), no route satisfies it (G_j>eps), or both acceptable and unacceptable routes exist (G_j<=eps<F_j). At eps=0 these distinguish universal forgetting, impossibility of forgetting, and route-selective exact asymptotic forgetting. With no arbitrarily late query, report a separate vacuous status rather than a biological control conclusion.

The span certificate in #67 solves F_j=0, not G_j=0. In particular, signed gaps of both signs do not imply an attainable zero: the limit set need not be convex. Randomizing between complete routes and averaging responses would be a different contract.

## 2. Quantitative two-sided enclosures for arbitrary admitted finite graphs

For each length-k live prefix p ending at v, set d_p=M_p d. Every continuation has signed limit in I_p=[min d_p,max d_p]. One attainable point in I_p is the seed continuation from #67. Thus

    min_p dist(0,I_p) <= G_j <= min_p |seed_v d_p|,
    max_p |seed_v d_p| <= F_j <= max_p max(|min d_p|,|max d_p|).

Include the previous actual basis witnesses to tighten the two feasible bounds. Both bracket widths are at most osc(d) gamma^floor(k/b), since the distance/absolute-value functions are 1-Lipschitz and every prefix interval has this width bound. Equal (stage,score-vector) keys may be deduplicated, retaining a representative prefix for witness recovery. The upper best-case and lower worst-case bounds come with actual ultimately periodic routes. A finite prefix budget fails closed.

This yields finite certificates for strict tolerance decisions away from unresolved equality boundaries. In particular, if G_j>0 some finite depth proves impossibility of exact forgetting; if G_j=0 prefix bounds may converge without certifying the exact equality. A zero contained in every enclosing union is not automatically a zero attained by one periodic witness in a general rational system. Exact-zero decidability below is deliberately restricted.

## 3. Exact zero attainability for a two-state inverse-lattice class

At every query-live stage assume two states. A limiting probability row is (x,1-x), x in [0,1]. A live backward kernel with first column (a,b) induces the pullback map

    phi_e(x)=b+(a-b)x = beta_e+alpha_e*x.

The attainable sets satisfy the graph-directed equations A_u = union_{e:u->v} phi_e(A_v) in first-coordinate form. Assume the existing uniform block contraction. Each nonconstant edge further has alpha_e=+/-1/r_e for an integer r_e>=1; the rational offsets beta_e need not share one radix. Constant edges are allowed. A signed score d=(d_0,d_1) has zero at x*= -d_1/(d_0-d_1) unless the score is constant; reject roots outside [0,1]. A universal-zero certificate and trivial constant-score cases can be decided directly.

Let D be the least common multiple of the denominator of x* and all denominators of beta_e/alpha_e over nonconstant live edges. Then any inverse pullback

    x_next=(x-beta_e)/alpha_e

maps the lattice (1/D)Z into itself because 1/alpha_e is an integer. Build a finite directed graph of (stage,k) with 0<=k<=D, representing desired remaining weight k/D. A nonconstant edge is allowed iff its inverse stays in [0,1]; a constant edge is a successful terminal if its value matches k/D, and can then be followed by any live seed.

**Exact membership theorem.** There is an infinite live route attaining x* iff the inverse graph from (s,D*x*) reaches a matching constant edge or a directed cycle. Necessity: along an attaining route every remaining tail weight lies in [0,1] and follows the inverse equation, until a matching constant edge is used. Otherwise the finite inverse graph contains a repeat. Sufficiency: a matching constant permits any live continuation; a reachable cycle supplies an ultimately periodic inverse path. Along the resulting infinite route the original x* belongs to every nested prefix interval phi_prefix([0,1]), whose widths vanish under block contraction. Its unique limit is therefore x*. QED.

There are at most |H_j|(D+1) grid nodes and (D+1)|E_live| transition incidences. This is pseudopolynomial in the common denominator, not polynomial in its bit size. Signed slopes, mixed integer reciprocal bases, identity/reflection edges within contracting blocks, rational offsets and parallel edges are allowed. The implementation uses exact Fractions, reachable grid traversal, sink pruning for cycles, and exact rational periodic-weight replay. A finite grid budget raises an exception; nonconstant slopes not of this form are rejected unless a trivial/universal result has already decided the case. No claim of exact zero decision for arbitrary rational contractions or higher-dimensional limit hyperplanes.

Combining the membership decision with #67's actual nonzero basis witness gives an exact trichotomy for this class. When zero is attainable and universal forgetting fails, both a zero and a nonzero ultimately periodic route are returned. When no route attains zero, compactness implies a strictly positive minimum, and Section 2 can bound it. A query itself may be outside the live graph (e.g. a sink reached after arbitrarily long delay).

## 4. Sharp gap witness: same extreme signs, different attainable interior

Take two states with d=(1,-1), so signed gap is 2x-1.

Binary maps x/2 and (x+1)/2 generate [0,1]; zero is attainable at x=1/2 and nonzero is attainable at x=0. Thus G=0 and F=1.

Ternary maps x/3 and (x+2)/3 generate the middle-third Cantor set. The two extreme weights 0 and 1 are still attainable, but there is no weight in (1/3,2/3). Consequently G=1/3 and F=1, and both signs are attainable without a zero. The first-prefix interval certificate gives the exact positive lower bound, attained by a constant-tail route. All four maps correspond to legitimate two-state stochastic backward kernels. This example does not hold mixing strength fixed across the binary/ternary models and makes no claim that a biological system has a Cantor attractor.

The resulting impossibility is stronger than an average-effect claim: within the declared deterministic schedule repertoire, no infinitely delayed common route erases that particular historical score. Adding a new legal edge can enlarge the attainable set and change the conclusion.

## 5. Verification and claim boundary

Seven tests include all 25 nonempty digit families in bases 2,3,4 against 47 rational targets of denominator at most 12 (1,175 cases), using an independent radix-expansion oracle that handles the two possible terminating representations. They also check both prefix-bracket error guarantees, the Cantor gap, mixed signed slopes and rational offsets, constant-edge completion, sink queries, and fail-closed budgets. Run python -m pytest tests/test_history_control.py.

Graph-directed iterated function systems, integer-base coding and finite automata are established; see Charlier, Leroy and Rigo (2015), An analogue of Cobham's theorem for graph directed iterated function systems, Advances in Mathematics 280:86–120, doi:10.1016/j.aim.2015.04.008. The finite inverse-lattice observation is a restricted arithmetic construction, not claimed as a novel general fractal membership algorithm. The MLTR-specific interpretation is to distinguish universal, route-selective and impossible asymptotic forgetting for the same inherited query contract, with explicit schedule witnesses. This is not proof of a new ecological management effect, optimal policy, identifiability of ancestral weights, or biological control. Canonical Paper A remains unchanged.
