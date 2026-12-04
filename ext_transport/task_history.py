"""Exact task-conditioned carriage on a fixed declared replacement graph.

A task query projects the named root labels at a specified stage/state to a
declared answer. The contract demands a unique answer on every reaching walk.
Compute future obligations before enumerating compressed history signatures.
Stage and chosen edge are externally known; this is not policy optimization.
"""
from collections import deque
from dataclasses import dataclass

from .partial_history import PartialEdge, _relation, _size, _initial


@dataclass(frozen=True)
class TaskQuery:
    stage: str
    state: int
    # Response IDs in increasing order of distinct named initial labels.
    projection: tuple[int, ...]


@dataclass(frozen=True)
class TaskConflict:
    query: int
    path: tuple[int, ...]
    root_labels: tuple[int, int]


class TaskAmbiguity(ValueError):
    def __init__(self, witness):
        super().__init__("a declared query has incompatible answers on one walk")
        self.witness = witness


@dataclass
class TaskHistoryAudit:
    sizes: dict
    edges: tuple
    queries: tuple
    obligations: dict
    witnesses: dict
    transitions: dict

    def signatures_at(self, stage):
        if stage not in self.sizes:
            raise ValueError("unknown stage")
        return tuple(sorted(s for v, s in self.witnesses if v == stage))

    def minimum_modes_at(self, stage):
        ss = self.signatures_at(stage)
        if not ss:
            raise ValueError("unreachable stage")
        return len(ss)

    def minimum_running_modes(self):
        return max(len(self.signatures_at(v)) for v in self.sizes)

    def update(self, edge, mode):
        if type(edge) is not int or not 0 <= edge < len(self.edges):
            raise ValueError("unknown edge")
        e = self.edges[edge]
        ss = self.signatures_at(e.source)
        if type(mode) is not int or not 0 <= mode < len(ss):
            raise ValueError("unreachable mode")
        nxt = self.transitions[e.source, ss[mode], edge]
        return self.signatures_at(e.target).index(nxt)

    def answers(self, stage, mode):
        ss = self.signatures_at(stage)
        if type(mode) is not int or not 0 <= mode < len(ss):
            raise ValueError("unreachable mode")
        sig = ss[mode]
        return {j: sig[q.state][self.obligations[stage][q.state].index(j)]
                for j, q in enumerate(self.queries) if q.stage == stage}


def audit_task_history(sizes, root, labels, edges, queries):
    """Return exact minimal query-memory quotient; reject ambiguous queries.

    Query answer projections are fixed in advance. The admission search uses
    synchronized pairs, not raw history-map closure. The subsequent worklist
    explores only the backward-obligation signatures.
    """
    sizes = dict(sizes)
    if root not in sizes:
        raise ValueError("unknown root")
    for n in sizes.values():
        _size(n)
    labels = tuple(labels)
    _initial(labels, sizes[root])
    alphabet = sorted(set(labels))
    index = {a: i for i, a in enumerate(alphabet)}
    edges = tuple(edges)
    queries = tuple(queries)
    outgoing = {v: [] for v in sizes}
    backwards = {(v, x): [] for v, n in sizes.items() for x in range(n)}
    incoming = {}
    successors = {}
    for i, e in enumerate(edges):
        if not isinstance(e, PartialEdge) or e.source not in sizes or e.target not in sizes:
            raise ValueError("invalid edge")
        pairs = _relation(e.relation, sizes[e.source], sizes[e.target])
        outgoing[e.source].append(i)
        ins = [[] for _ in range(sizes[e.target])]
        outs = [[] for _ in range(sizes[e.source])]
        for x, y in pairs:
            ins[y].append(x)
            outs[x].append(y)
            backwards[e.target, y].append((e.source, x))
        incoming[i] = tuple(tuple(xs) for xs in ins)
        successors[i] = tuple(tuple(ys) for ys in outs)
    query_at = {(v, x): [] for v, n in sizes.items() for x in range(n)}
    projections = []
    for j, q in enumerate(queries):
        if (not isinstance(q, TaskQuery) or q.stage not in sizes
                or type(q.state) is not int or not 0 <= q.state < sizes[q.stage]
                or len(q.projection) != len(alphabet)
                or any(type(a) is not int for a in q.projection)):
            raise ValueError("invalid query or projection")
        projections.append(dict(zip(alphabet, q.projection)))
        query_at[q.stage, q.state].append(j)

    # Backward propagation of query obligations along individual relation pairs.
    obligations = {vx: set(js) for vx, js in query_at.items()}
    queue = deque((v, x, j) for (v, x), js in query_at.items() for j in js)
    while queue:
        v, x, j = queue.popleft()
        for u, y in backwards[v, x]:
            if j not in obligations[u, y]:
                obligations[u, y].add(j)
                queue.append((u, y, j))
    obs = {v: tuple(tuple(sorted(obligations[v, x])) for x in range(n))
           for v, n in sizes.items()}

    # A conflict needs TWO witnesses along the SAME edge sequence.
    # Tags retain original label identities even after two paths meet.
    seeds = [(root, x, y, a, b) for x, a in enumerate(labels)
             for y, b in enumerate(labels) if a < b]
    pred = {s: None for s in seeds}
    queue = deque(seeds)
    while queue:
        node = queue.popleft()
        v, x, y, a, b = node
        if x == y:
            for j in query_at[v, x]:
                if projections[j][a] != projections[j][b]:
                    path = []
                    cur = node
                    while pred[cur] is not None:
                        cur, i = pred[cur]
                        path.append(i)
                    raise TaskAmbiguity(TaskConflict(j, tuple(reversed(path)), (a, b)))
        for i in outgoing[v]:
            e = edges[i]
            for xx in successors[i][x]:
                for yy in successors[i][y]:
                    nxt = (e.target, xx, yy, a, b)
                    if nxt not in pred:
                        pred[nxt] = (node, i)
                        queue.append(nxt)

    # Each obligation has exactly one projected value on every reaching history.
    first = tuple(tuple(projections[j][a] for j in js)
                  for a, js in zip(labels, obs[root]))
    witness = {(root, first): ()}
    transitions = {}
    queue = deque(witness)
    while queue:
        v, sig = queue.popleft()
        for i in outgoing[v]:
            w = edges[i].target
            nxt = tuple(
                tuple(sig[xs[0]][obs[v][xs[0]].index(j)] for j in obs[w][y])
                for y, xs in enumerate(incoming[i])
            )
            # All predecessors must agree by the admission theorem.
            transitions[v, sig, i] = nxt
            node = (w, nxt)
            if node not in witness:
                witness[node] = witness[v, sig] + (i,)
                queue.append(node)
    return TaskHistoryAudit(sizes, edges, queries, obs, witness, transitions)
