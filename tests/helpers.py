"""Unabhängige Prüfer (andere Rechenwege als fgf_core): Aufzählung aller einfachen Wege, Dijkstra mit Rückwärts-DAG, Fluss-LP, Handtabelle des Handbeispiels.

Nichts hier benutzt fgf_core, fgf_analysis oder arcs_of: Die Bögen werden aus net.edges und net.sup selbst gebaut."""

import heapq
import itertools

import numpy as np

HP_INF = 1 << 60


def arc_list(net):
    """Gerichtete Bögen (u, v, c, w, e); Zuführungen mit e = −1."""
    out = []
    for e, (u, v, c, w) in enumerate(net.edges):
        out.append((u, v, c, w, e))
        out.append((v, u, c, w, e))
    for (a, b) in net.sup:
        out.append((a, b, 0, 0, -1))
    return out


def paths_by_enumeration(net):
    """Definition: alle einfachen Quelle-Senke-Wege durch Tiefensuche; je Weg (Straßenmenge, Fahrzeit, Exposition)."""
    arcs = arc_list(net)
    out = []

    def dfs(u, seen, edges, c, w):
        if u == net.t:
            out.append((frozenset(edges), c, w))
            return
        for (a, b, cc, ww, e) in arcs:
            if a == u and b not in seen:
                dfs(b, seen | {b}, edges + ([e] if e >= 0 else []), c + cc, w + ww)

    dfs(net.s, {net.s}, [], 0, 0)
    return out


def folger_by_paths(paths, X):
    """Antwort aus der Wegliste: (kleinste Fahrzeit, kleinste und größte Exposition der zeitgleich kürzesten Wege, Zahl dieser Wege)."""
    alive = [(c, w) for (E, c, w) in paths if not (E & X)]
    cm = min(c for c, w in alive)
    ws = [w for c, w in alive if c == cm]
    return cm, min(ws), max(ws), len(ws)


def folger_first_found(paths, X):
    """ABSICHTLICH FALSCH (Prüfung der Prüfung): bei Gleichstand der zuerst aufgezählte Weg."""
    alive = [(c, w) for (E, c, w) in paths if not (E & X)]
    cm = min(c for c, w in alive)
    return next(w for c, w in alive if c == cm)


def dijkstra_dag(net, blocked):
    """Fahrzeit, kleinste und größte Exposition über alle kürzesten Wege (Dijkstra, dann Rückwärts-DAG mit Gedächtnis); reines Python."""
    arcs = arc_list(net)
    adj = [[] for _ in range(net.n)]
    for (u, v, c, w, e) in arcs:
        adj[u].append((v, c, w, e))
    dist = [HP_INF] * net.n
    dist[net.s] = 0
    heap = [(0, net.s)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for (v, c, w, e) in adj[u]:
            if e >= 0 and e in blocked:
                continue
            if d + c < dist[v]:
                dist[v] = d + c
                heapq.heappush(heap, (d + c, v))
    radj = [[] for _ in range(net.n)]
    for (u, v, c, w, e) in arcs:
        if e >= 0 and e in blocked:
            continue
        if dist[u] < HP_INF and dist[u] + c == dist[v]:
            radj[v].append((u, w))
    memo = {}

    def rec(v):
        if v == net.s:
            return 0, 0
        if v not in memo:
            lo, hi = HP_INF, -1
            for (u, w) in radj[v]:
                a, b = rec(u)
                lo, hi = min(lo, a + w), max(hi, b + w)
            memo[v] = (lo, hi)
        return memo[v]

    lo, hi = rec(net.t)
    return dist[net.t], lo, hi


def min_w_dijkstra(net, blocked):
    """Kleinste Exposition über alle Wege des Restnetzes (Dijkstra nach w)."""
    arcs = arc_list(net)
    dist = [HP_INF] * net.n
    dist[net.s] = 0
    heap = [(0, net.s)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for (a, v, c, w, e) in arcs:
            if a != u or (e >= 0 and e in blocked):
                continue
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return dist[net.t]


def folger_by_lp(net, X):
    """Anderes Rechenprinzip: Folger als Min-Kosten-Fluss (Einheitsfluss) mit linprog; zweite LP über die optimale Fläche für kleinste und größte Exposition."""
    from scipy.optimize import linprog

    arcs = [a for a in arc_list(net) if a[4] < 0 or a[4] not in X]
    A = len(arcs)
    Aeq = np.zeros((net.n, A))
    for j, (u, v, c, w, e) in enumerate(arcs):
        Aeq[u, j] += 1
        Aeq[v, j] -= 1
    beq = np.zeros(net.n)
    beq[net.s], beq[net.t] = 1, -1
    cvec = np.array([a[2] for a in arcs], float)
    wvec = np.array([a[3] for a in arcs], float)
    r0 = linprog(cvec, A_eq=Aeq, b_eq=beq, bounds=[(0, None)] * A, method="highs")
    assert r0.status == 0
    vstar = r0.fun
    res = []
    for sign in (1.0, -1.0):
        r = linprog(sign * wvec, A_ub=cvec[None, :], b_ub=[vstar + 1e-7], A_eq=Aeq, b_eq=beq, bounds=[(0, None)] * A, method="highs")
        assert r.status == 0
        res.append(sign * r.fun)
    return vstar, res[0], res[1]


def hp_value_lp(net):
    """High-Point-Wert als Fluss-LP: kleinste Exposition über alle Wege."""
    from scipy.optimize import linprog

    arcs = arc_list(net)
    A = len(arcs)
    Aeq = np.zeros((net.n, A))
    for j, (u, v, c, w, e) in enumerate(arcs):
        Aeq[u, j] += 1
        Aeq[v, j] -= 1
    beq = np.zeros(net.n)
    beq[net.s], beq[net.t] = 1, -1
    return linprog([a[3] for a in arcs], A_eq=Aeq, b_eq=beq, bounds=[(0, None)] * A, method="highs").fun


def subsets_upto(E, k):
    return [frozenset(X) for r in range(k + 1) for X in itertools.combinations(range(E), r)]


# Handtabelle des Handbeispiels „Umgehung“ (von Hand gerechnet): Sperrung -> (Fahrzeit, w optimistisch, w pessimistisch, Zahl der kürzesten Wege)
def hand_table():
    hand = {X: (3, 7, 7, 1) for X in subsets_upto(6, 2)}  # e0 frei: P0 (c 3, w 7)
    hand[frozenset({0})] = (4, 5, 5, 1)
    hand[frozenset({0, 1})] = (6, 2, 4, 2)
    hand[frozenset({0, 2})] = (6, 2, 5, 2)
    hand[frozenset({0, 3})] = (4, 5, 5, 1)
    hand[frozenset({0, 4})] = (4, 5, 5, 1)
    hand[frozenset({0, 5})] = (4, 5, 5, 1)
    return hand
