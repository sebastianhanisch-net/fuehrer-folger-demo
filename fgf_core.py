"""Kern: Vollaufzählung aller Sperrungen mit höchstens k Straßen, die Antwort des Folgers (kürzester Weg mit Gleichstandsregel) und Hilfseinheiten.

Der Folger (die Spedition) fährt den zeitkürzesten Weg im Netz ohne die gesperrten Straßen. Gibt es mehrere zeitgleich kürzeste Wege, entscheidet die Annahme:
optimistisch (strong Stackelberg) wählt unter ihnen den für den Führer besten, pessimistisch (weak Stackelberg) den schlechtesten. Gleichstände werden NIE
nach der Kantenreihenfolge gebrochen. Wahrheit ist die Aufzählung; sie ist exakt (ganzzahlige lexikographische Gewichte), kein MILP.

Einheiten (je eine Funktion, DEMO-PLAYBOOK §1b): all_subsets, blocked_matrix, shortest_all, enumerate_responses, follower_path, best_simple_path, count_subsets."""

import heapq
import itertools
from functools import lru_cache
from math import comb

import numpy as np

import fgf_constants as C
from fgf_net import Net, arcs_of

INF, BIG = C.INF, C.BIG


def count_subsets(E: int, k: int) -> int:
    """Zahl der Sperrungen mit höchstens k von E Straßen: Σ_{i ≤ k} C(E, i)."""
    return sum(comb(E, i) for i in range(k + 1))


@lru_cache(maxsize=32)
def all_subsets(E: int, kmax: int):
    """Alle Sperrungen mit höchstens kmax Straßen als Zeilen einer int16-Matrix (aufgefüllt mit E = „keine Straße“) und ihre Größen; Zeile 0 ist die leere Sperrung."""
    rows, sizes = [], []
    for k in range(kmax + 1):
        for comb_ in itertools.combinations(range(E), k):
            rows.append(comb_ + (E,) * (kmax - k))
            sizes.append(k)
    return np.array(rows, dtype=np.int16).reshape(len(rows), kmax), np.array(sizes, dtype=np.int8)


def blocked_matrix(E: int, subs: np.ndarray) -> np.ndarray:
    """Bool-Matrix (E + 1) × S: Zeile e, Spalte j ist wahr, wenn Sperrung j die Straße e sperrt (Zeile E ist die Füllzeile)."""
    S = len(subs)
    blocked = np.zeros((E + 1, S), dtype=bool)
    if subs.shape[1]:
        blocked[subs.T.astype(np.int64), np.arange(S)[None, :]] = True
    return blocked


def shortest_all(net: Net, blocked: np.ndarray, weights) -> np.ndarray:
    """Kürzeste Entfernung Quelle → Senke für alle Sperrungen zugleich (Bellman-Ford über die Spalten); `weights` je Bogen von arcs_of, ganze Zahlen.
    Nicht erreichbar bleibt INF."""
    S = blocked.shape[1]
    dist = np.full((net.n, S), INF, dtype=np.int64)
    dist[net.s] = 0
    arcs = arcs_of(net)
    changed = True
    while changed:
        changed = False
        for a, (u, v, _c, _w, e) in enumerate(arcs):
            cand = dist[u] + weights[a]
            if e >= 0:
                cand = np.where(blocked[e], INF, cand)
            new = np.minimum(dist[v], np.minimum(cand, INF))
            if (new != dist[v]).any():
                dist[v] = new
                changed = True
    return dist[net.t].copy()


def enumerate_responses(net: Net, kmax: int) -> dict:
    """Antwort des Folgers auf jede Sperrung mit höchstens kmax Straßen.

    Rückgabe: subs, sizes, c (kleinste Fahrzeit), wo / wp (kleinste / größte Exposition unter den zeitgleich kürzesten Wegen), wall (kleinste Exposition über ALLE
    Wege des Restnetzes, Grundlage der High-Point-Relaxation). Trennt eine Sperrung Quelle und Senke (kmax ≥ Kantenzusammenhang), gibt es kein Ergebnis: ValueError."""
    E = net.E
    subs, sizes = all_subsets(E, kmax)
    blocked = blocked_matrix(E, subs)
    arcs = arcs_of(net)
    d1 = shortest_all(net, blocked, [c * BIG + w for (_u, _v, c, w, _e) in arcs])
    d2 = shortest_all(net, blocked, [c * BIG - w for (_u, _v, c, w, _e) in arcs])
    d3 = shortest_all(net, blocked, [w for (_u, _v, _c, w, _e) in arcs])
    if (d1 >= INF).any():
        raise ValueError("Eine Sperrung trennt Quelle und Senke: k muss kleiner als der Kantenzusammenhang sein")
    cmin = d1 // BIG
    wo = d1 % BIG
    c2 = (d2 + BIG - 1) // BIG
    wp = c2 * BIG - d2
    assert (c2 == cmin).all()
    return {"subs": subs, "sizes": sizes, "c": cmin, "wo": wo, "wp": wp, "wall": d3}


def follower_path(net: Net, blocked, sign: int = 1, primary: str = "c"):
    """Ein Weg für EINE Sperrung (Menge von Straßennummern): primary = „c“ (Folger): zeitkürzester Weg, unter gleich schnellen der mit kleinster (sign = +1,
    optimistisch bei Z1) bzw. größter (sign = −1) Exposition; primary = „w“ (High-Point-Weg): kleinste Exposition, unter gleichen die kürzeste Fahrzeit.
    Rückgabe: (Liste der Straßennummern, Fahrzeit, Exposition) oder None, wenn kein Weg bleibt. Dijkstra mit lexikographischen Gewichten;
    nur für die Zeichnung und als Einheit mit eigenem Test."""
    arcs = arcs_of(net)
    adj = [[] for _ in range(net.n)]
    for (u, v, c, w, e) in arcs:
        if e >= 0 and e in blocked:
            continue
        adj[u].append((v, c * BIG + sign * w if primary == "c" else w * BIG + c, c, w, e))
    dist = {net.s: 0}
    prev = {}
    heap = [(0, net.s)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, INF):
            continue
        for (v, wt, c, w, e) in adj[u]:
            if d + wt < dist.get(v, INF):
                dist[v] = d + wt
                prev[v] = (u, e, c, w)
                heapq.heappush(heap, (d + wt, v))
    if net.t not in dist:
        return None
    path, tot_c, tot_w, v = [], 0, 0, net.t
    while v != net.s:
        u, e, c, w = prev[v]
        if e >= 0:
            path.append(e)
        tot_c += c
        tot_w += w
        v = u
    return path[::-1], tot_c, tot_w


def best_simple_path(net: Net, key: str) -> int:
    """Größte Fahrzeit (key = „c“) bzw. Exposition (key = „w“) über ALLE einfachen Wege von der Quelle zur Senke (Tiefensuche, ohne Sperrung).
    Das ist der High-Point-Wert der Ziele Nullsumme (Z0) bzw. Störung (Z2): der Führer wählt Sperrung und Weg zugleich. Nur für kleine Netze und Tabellen."""
    arcs = arcs_of(net)
    out = [[] for _ in range(net.n)]
    for (u, v, c, w, _e) in arcs:
        out[u].append((v, c if key == "c" else w))
    best = [-1]
    seen = [False] * net.n
    seen[net.s] = True

    def dfs(u, acc):
        if u == net.t:
            if acc > best[0]:
                best[0] = acc
            return
        for (v, x) in out[u]:
            if not seen[v]:
                seen[v] = True
                dfs(v, acc + x)
                seen[v] = False

    dfs(net.s, 0)
    return best[0]
