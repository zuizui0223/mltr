# Task-conditioned history: latent obligation, erasure and exact running memory

**Mathematical companion.** Extends the source-partial finite-walk contract of PR #64 without changing the canonical Paper A. Named root semantics and the replacement graph are fixed. The new input is a declared query contract, not a learned policy, a claim of empirical management value, or an optimized open-versus-closed grammar comparison (CCOC).

## 1. Contract and admission

For a finite graph of target-covered replacement relations, a history at stage v carries a vector S(x) of nonempty sets of named root labels, propagated by predecessor union. A query j specifies a stage v_j, state x_j and fixed projection f_j:Q->A_j. A projection may represent an intervention-response category or a stipulated eligibility rule. It is not necessarily an optimal action. A query is answered by f_j[S(x_j)]. The contract is **admitted** only if every query on every reaching finite root walk gives a singleton answer. The empty continuation is allowed, and queries at unreachable stages impose no root-reachable requirement.

A raw semantic conflict can therefore be irrelevant to a task if its labels have the same projected answer. Conversely, two individually unambiguous histories can give different answers. This is not an assertion that the underlying ecological dynamics are the same.

Admission can be tested without enumerating carried maps. Track (v,x,y,a,b) with a,b distinct initial root labels and x,y the endpoints of two relational paths using the SAME replacement-edge sequence. Seed at the root using pairs of initial states with a<b; propagate both coordinates independently through each common edge. A reached diagonal x=y=x_j with f_j(a) != f_j(b) is exactly a within-walk query conflict, and its predecessor chain supplies a witness. Both implications follow by the synchronized-path argument. Parallel edges must be kept distinct. With q root labels, this graph has at most binomial(q,2) sum_v n_v^2 vertices and binomial(q,2) sum_e |R_e|^2 pair incidences, plus query checks. This is a polynomial explicit-input admission test, not a polynomial bound on counting all minimal modes.

## 2. Backward obligations

Let J_v(x) be the set of all queries j reachable from (v,x) along a finite sequence of state-relation pairs, including a query at (v,x) itself. This is computed by backward reachability in the stage/state graph. For any root-reachable carried vector S and any j in J_v(x), f_j[S(x)] is a singleton: choose a path from x to the queried state; every label in S(x) propagates to it on that continuation, and admission excludes unequal projected answers there.

Define the signature

    K_v(S) = ( the unique element of f_j[S(x)] : x in X_v, j in J_v(x) ).

Coordinates are ordered by state and query ID. The signature may be empty. It is not the full carried label vector. It preserves a projected distinction only at a state from which some declared future query can expose it.

## 3. Exact future-query equivalence theorem

For two root-reachable vectors S,T at the SAME stage of an admitted contract, the following are equivalent:

1. K_v(S)=K_v(T).
2. Every common finite replacement continuation yields identical answers to every query at its endpoint (including zero-length continuation).

Proof of 1=>2: take a query j at the end of a continuation. Target coverage guarantees an initial predecessor x; j belongs to J_v(x). Pick any label from S(x), respectively T(x). Each reaches the queried state, and the unique endpoint answers are equal by signature equality. For 2=>1, take a differing coordinate (x,j). By the definition of J_v(x), there is a common continuation and relational path taking x to the queried state. The two different projected values must be the respective unique endpoint answers by admission. Contradiction. QED.

Thus this signature identifies exact history classes for this fixed query family. The theorem is a source-relative backward-support factorization of ordinary future-output equivalence, not a claim that automata minimization, reward machines, or task-dependent abstraction are new.

## 4. Minimal running memory without raw-map enumeration

For an edge e:v->w, any predecessor x of y satisfies J_w(y) subset J_v(x). The signature at (y,j) can be updated by copying the old coordinate (x,j) from any predecessor. All choices agree on reachable vectors by admission and union carriage. This gives a well-defined update on signatures alone.

Start with singleton initial root labels; use a finite worklist of stage/signature pairs and their edge updates. Each node is reachable by a finite walk, every walk is represented, and no raw-map closure is necessary. For a known current stage and externally supplied next edge, the minimum size of a single shared alphabet supporting all current query outputs and all future updates is max_v |K_v(M_v)| over reachable v, where M_v is the set of reachable set-valued maps. Necessity follows from future-query equivalence; sufficiency follows by stage-local encoding of the reachable signatures and deterministic updates. This is not a lower bound when the full carried map is independently available to the decoder, when an actual physical state is supplied as additional side information, or when the query family changes after the memory is built.

Along a particular common edge, two signatures once equal remain equal: safe task erasure is irreversible under the FIXED declared future contract, even when some raw semantic distinctions remain. Current-answer equality alone has no such guarantee. Stage mode counts may increase via multiple incoming histories; no global monotonicity is asserted.

## 5. Three boundaries and a sharp family

- **Latent relevance:** a stage has no current query, but two return maps differ at a state feeding a future query. Its current answer vector is identical (empty), yet two running modes are necessary. A different partial edge retaining only a common anchor erases the distinction and needs one terminal mode.
- **Conflict without task ambiguity:** a target receives root labels 10 and 42. It cannot carry a single named source label, yet a task mapping both labels to response 7 is exact. A query distinguishing the two instead fails admission.
- **Exponential semantic/task separation:** m independent two-state swaps produce 2^m distinct named maps with two labels. Query one state of only k pairs, with no future edge mixing pairs. Exactly 2^k task signatures are reachable; distinctions in the other pairs cannot affect any declared query. Both counts are sharp in this family. At m=20,k=3, the semantic count is analytically 1,048,576 and the executable compressed worklist visits exactly eight nodes (no full-map enumeration). This is not a field-derived information estimate.

## 6. Ecology and verification boundary

The distinction between residual biological material and its future functional consequence is familiar from ecological memory research (Johnstone et al. 2016, Frontiers in Ecology and the Environment, doi:10.1002/fee.1311). Finite automata for history-dependent rewards are also established (Toro Icarte et al. 2022, Reward Machines: Exploiting Reward Function Structure in Reinforcement Learning, JAIR). The particular claim here is the exact reduction of a declared replacement-carried query interface to backward obligations, with a conflict test and compressed update. Historical novelty has not been established.

A seed bank or residual pollinator channel can matter after a subsequent disturbance even if today's prescribed response is unchanged. Conversely, a history label can survive without altering any response in the specified task. Neither assertion licenses treating named source labels as measured ecological legacies. Real response functions, probabilities, costs, and utility-optimal policies need independent empirical or decision-theoretic validation.

The tests use an independent raw set-vector closure and ordinary output refinement as the oracle for 729 two-state cyclic relation/query contracts; conflict witnesses are replayed against composed set carriage. Additional tests cover dormant relevance, partial loss, noncontiguous named labels, parallel edges, task-specific ambiguity, unreachable stages, and the exponential family. Run python -m pytest tests/test_task_history.py. No empirical claims or changes to the canonical manuscript.
