"""Netzerzeuger: erfundene Straßennetze eines Lieferverkehrs (Gitter, Hub-Netz, Zufallsnetz, das Handbeispiel „Umgehung“).

Jede Straße (Kante) hat eine Fahrzeit c (ganzzahlig, 1..cmax) und eine Gefahrgut-Exposition w (ganzzahlig, 1..9, unabhängig von c).
Sperrbar sind nur die Straßen; die Zuführungen an Super-Quelle und Super-Senke (`sup`) sind es nicht. Alle Zufallszahlen kommen aus fgf_rng.SplitMix64."""

from dataclasses import dataclass
from functools import lru_cache

import fgf_constants as C
from fgf_rng import SplitMix64


@dataclass(frozen=True)
class Net:
    """n Knoten, `edges` = ((u, v, c, w), ...) ungerichtet und sperrbar, `sup` = ((a, b), ...) gerichtet, nicht sperrbar, Kosten 0.

    `pos` = (x, y) je Knoten nur für die Zeichnung."""

    n: int
    edges: tuple
    sup: tuple
    s: int
    t: int
    pos: tuple
    name: str

    @property
    def E(self) -> int:
        return len(self.edges)


@lru_cache(maxsize=256)
def arcs_of(net: Net) -> tuple:
    """Gerichtete Bögen (u, v, c, w, e): jede Straße in beide Richtungen mit ihrer Nummer e, Zuführungen mit e = -1."""
    arcs = []
    for e, (u, v, c, w) in enumerate(net.edges):
        arcs.append((u, v, c, w, e))
        arcs.append((v, u, c, w, e))
    for (a, b) in net.sup:
        arcs.append((a, b, 0, 0, -1))
    return tuple(arcs)


def node_name(net: Net, i: int) -> str:
    """Name eines Knotens für Listen: s, t, beim Handbeispiel a und b, sonst K<i>."""
    if i == net.s:
        return "s"
    if i == net.t:
        return "t"
    if net.name == "Umgehung":
        return "ab"[i - 1]
    return f"K{i}"


def _cw(r: SplitMix64, cmax: int) -> tuple:
    return 1 + r.below(cmax), 1 + r.below(C.W_MAX)


def edge_connectivity(net: Net) -> int:
    """Kantenzusammenhang zwischen Quelle und Senke: größter Fluss, jede Straße in jeder Richtung mit Kapazität 1, Zuführungen unbeschränkt
    (Edmonds-Karp). Höchstens λ − 1 Sperrungen trennen die Spedition nie von ihrem Ziel."""
    cap = {}

    def add(a, b, x):
        cap.setdefault(a, {})
        cap.setdefault(b, {})
        cap[a][b] = cap[a].get(b, 0) + x
        cap[b].setdefault(a, 0)

    for (u, v, _c, _w) in net.edges:
        add(u, v, 1)
        add(v, u, 1)
    for (a, b) in net.sup:
        add(a, b, 10**6)
    flow = 0
    while True:
        parent = {net.s: None}
        queue = [net.s]
        for u in queue:
            for v, x in cap[u].items():
                if x > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if net.t not in parent:
            return flow
        v = net.t
        while parent[v] is not None:
            u = parent[v]
            cap[u][v] -= 1
            cap[v][u] += 1
            v = u
        flow += 1


def k_limit(net: Net) -> int:
    """Größtes k, bei dem keine Sperrung die Spedition abschneidet: Kantenzusammenhang − 1."""
    return edge_connectivity(net) - 1


def umgehung_net(scale: int = 1) -> Net:
    """Handbeispiel: Orte s, a, b, t; Straßen e0 s–t (c 3, w 7), e1 s–a (3, 3), e2 a–t (1, 2), e3 s–b (4, 1), e4 b–t (2, 1), e5 a–b (1, 1)."""
    edges = ((0, 3, 3 * scale, 7), (0, 1, 3 * scale, 3), (1, 3, 1 * scale, 2), (0, 2, 4 * scale, 1), (2, 3, 2 * scale, 1), (1, 2, 1 * scale, 1))
    pos = ((0.0, 0.0), (1.0, 1.0), (1.0, -1.0), (2.0, 0.0))
    return Net(4, edges, (), 0, 3, pos, "Umgehung")


def grid_net(g: int, seed: int, cmax: int, scale: int = 1) -> Net:
    """g×g-Gitter; die Super-Quelle speist die linke Spalte, die rechte Spalte speist die Super-Senke (nicht sperrbar). 2·g·(g−1) Straßen."""
    r = SplitMix64(seed)
    edges = []
    for i in range(g):
        for j in range(g):
            if j + 1 < g:
                c, w = _cw(r, cmax)
                edges.append((i * g + j, i * g + j + 1, c * scale, w))
            if i + 1 < g:
                c, w = _cw(r, cmax)
                edges.append((i * g + j, (i + 1) * g + j, c * scale, w))
    s, t = g * g, g * g + 1
    sup = tuple((s, i * g) for i in range(g)) + tuple((i * g + g - 1, t) for i in range(g))
    mid = -(g - 1) / 2
    pos = tuple((float(j), -float(i)) for i in range(g) for j in range(g)) + ((-1.0, mid), (float(g), mid))
    return Net(g * g + 2, tuple(edges), sup, s, t, pos, f"Gitter {g}×{g}")


def hub_net(seed: int, cmax: int, scale: int = 1) -> Net:
    """4 Hubs (alle untereinander verbunden, Fahrzeiten 1..max(1, cmax // 3)), 8 Terminals mit je zwei Straßen zu zwei verschiedenen Hubs.
    Die Super-Quelle speist die ersten vier, die letzten vier Terminals speisen die Super-Senke. 6 + 16 = 22 Straßen."""
    r = SplitMix64(seed)
    hubs, terms = C.HUBS, C.TERMINALS
    edges = []
    for a in range(hubs):
        for b in range(a + 1, hubs):
            c, w = _cw(r, max(1, cmax // 3))
            edges.append((a, b, c * scale, w))
    for k in range(terms):
        tn = hubs + k
        h1 = r.below(hubs)
        h2 = (h1 + 1 + r.below(hubs - 1)) % hubs
        for h in (h1, h2):
            c, w = _cw(r, cmax)
            edges.append((tn, h, c * scale, w))
    n = hubs + terms
    s, t = n, n + 1
    half = terms // 2
    sup = tuple((s, hubs + k) for k in range(half)) + tuple((hubs + k, t) for k in range(half, terms))
    hub_pos = ((2.0, 1.0), (4.0, 1.0), (4.0, -1.0), (2.0, -1.0))
    left_y = (1.5, 0.5, -0.5, -1.5)
    term_pos = tuple((0.0, left_y[k]) for k in range(half)) + tuple((6.0, left_y[k - half]) for k in range(half, terms))
    pos = hub_pos + term_pos + ((-1.2, 0.0), (7.2, 0.0))
    return Net(n + 2, tuple(edges), sup, s, t, pos, "Hub-Netz")


def random_net(seed: int, cmax: int, scale: int = 1, want_lambda: int = 5) -> Net:
    """12 Knoten, 30 Straßen (zufälliger Spannbaum plus Zufallskanten); Quelle und Senke: das erste von höchstens 40 Zufallspaaren mit
    Kantenzusammenhang ≥ 5, sonst das beste gefundene Paar."""
    import math

    n, m = C.RANDOM_NODES, C.RANDOM_EDGES
    r = SplitMix64(seed)
    nodes = list(range(n))
    r.shuffle(nodes)
    es = set()
    for i in range(1, n):
        j = r.below(i)
        a, b = nodes[i], nodes[j]
        es.add((min(a, b), max(a, b)))
    while len(es) < m:
        a, b = r.below(n), r.below(n)
        if a != b:
            es.add((min(a, b), max(a, b)))
    edges = tuple((a, b) + _cw(r, cmax) for (a, b) in sorted(es))
    edges = tuple((a, b, c * scale, w) for (a, b, c, w) in edges)
    pos = tuple((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n))
    best, pairs = None, []
    for _ in range(40):
        a, b = r.below(n), r.below(n)
        if a != b:
            lam = edge_connectivity(Net(n, edges, (), a, b, pos, "tmp"))
            pairs.append((lam, a, b))
            if lam >= want_lambda:
                best = (lam, a, b)
                break
    if best is None:
        best = max(pairs)
    return Net(n, edges, (), best[1], best[2], pos, "Zufallsnetz")


def make_net(family_key: str, seed: int, cmax: int, scale: int = 1) -> Net:
    """Netz einer Familie (Schlüssel aus fgf_constants.FAM_KEY); `scale` multipliziert alle Fahrzeiten (Kontrollversuch: ändert keinen Gleichstand)."""
    if family_key == "umgehung":
        return umgehung_net(scale)
    if family_key.startswith("gitter"):
        return grid_net(int(family_key[6:]), seed, cmax, scale)
    if family_key == "hub":
        return hub_net(seed, cmax, scale)
    if family_key == "zufall":
        return random_net(seed, cmax, scale)
    raise ValueError(family_key)
