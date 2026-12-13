"""Orakel-Tests fuehrer-folger-demo: die Vollaufzählung (Bellman-Ford über alle Sperrungen zugleich, ganzzahlige lexikographische Gewichte) gegen ANDERE Rechenwege.

Orakel (nie dieselbe Funktion wie das Modell): (1) Aufzählung aller einfachen Wege durch Tiefensuche (Definition), (2) Dijkstra mit Rückwärts-DAG in reinem Python,
(3) Fluss-LP mit scipy.optimize.linprog, (4) scipy.sparse.csgraph.maximum_flow für den Kantenzusammenhang. Dazu die Prüfung der Prüfung: eine absichtlich falsche
Auswertung (Gleichstand nach Kantenreihenfolge) muss auffallen. Alle Mini-Netze und Zufalls-Seeds sind fest."""

import random

import numpy as np
import pytest

import fgf_core as K
import fgf_net as N
from helpers import (
    dijkstra_dag,
    folger_by_lp,
    folger_by_paths,
    folger_first_found,
    hp_value_lp,
    min_w_dijkstra,
    paths_by_enumeration,
    subsets_upto,
)


def _set_of(row, E):
    return frozenset(int(e) for e in row if e < E)


def test_mini_gitter_3x3_gegen_aufzaehlung_aller_wege():
    """6 Zufalls-Seeds, 3×3-Gitter mit Fahrzeiten 1..3 (viele Gleichstände), alle 79 Sperrungen mit höchstens zwei Straßen: jede Einheit gegen die Wegaufzählung."""
    n_checked = 0
    for seed in range(1, 7):
        net = N.grid_net(3, seed, 3)
        paths = paths_by_enumeration(net)
        resp = K.enumerate_responses(net, 2)
        assert len(resp["c"]) == 79
        for j in range(79):
            X = _set_of(resp["subs"][j], net.E)
            c0, lo, hi, _ = folger_by_paths(paths, X)
            assert (int(resp["c"][j]), int(resp["wo"][j]), int(resp["wp"][j])) == (c0, lo, hi), (seed, sorted(X))
            assert int(resp["wall"][j]) == min(w for (E, c, w) in paths if not (E & X)), (seed, sorted(X))
            n_checked += 1
    assert n_checked == 6 * 79


@pytest.mark.parametrize("family", ["gitter5", "hub", "zufall", "gitter6"])
def test_zufallsnetze_gegen_dijkstra_mit_rueckwaerts_dag(family):
    """Je Familie 3 Instanzen, je 25 zufällige Sperrungen mit höchstens drei Straßen gegen Dijkstra/DAG (Fahrzeit, kleinste und größte Exposition) und Dijkstra nach w."""
    rnd = random.Random(7)
    for seed in (11, 12, 13):
        net = N.make_net(family, seed, 9)
        resp = K.enumerate_responses(net, 3)
        for j in rnd.sample(range(len(resp["c"])), 25):
            X = _set_of(resp["subs"][j], net.E)
            d, lo, hi = dijkstra_dag(net, X)
            assert (int(resp["c"][j]), int(resp["wo"][j]), int(resp["wp"][j])) == (d, lo, hi), (family, seed, sorted(X))
            assert int(resp["wall"][j]) == min_w_dijkstra(net, X), (family, seed, sorted(X))


def test_handbeispiel_gegen_fluss_lp_und_hochpunkt_lp(umgehung):
    pytest.importorskip("scipy")
    for X in subsets_upto(6, 2):
        v, lo, hi = folger_by_lp(umgehung, X)
        c0, lo0, hi0, _ = folger_by_paths(paths_by_enumeration(umgehung), X)
        assert abs(v - c0) < 1e-6 and abs(lo - lo0) < 1e-6 and abs(hi - hi0) < 1e-6, sorted(X)
    assert hp_value_lp(umgehung) == pytest.approx(2.0)


def test_mini_gitter_gegen_fluss_lp():
    pytest.importorskip("scipy")
    net = N.grid_net(3, 3, 3)
    resp = K.enumerate_responses(net, 2)
    for j in range(0, 79, 3):
        X = _set_of(resp["subs"][j], net.E)
        v, lo, hi = folger_by_lp(net, X)
        assert (int(resp["c"][j]), int(resp["wo"][j]), int(resp["wp"][j])) == (round(v), round(lo), round(hi)), sorted(X)
    assert hp_value_lp(net) == pytest.approx(float(resp["wall"][0]))


def test_kantenzusammenhang_gegen_scipy_maximum_flow():
    pytest.importorskip("scipy")
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_flow

    for family in ("gitter5", "gitter6", "hub", "zufall", "umgehung"):
        for seed in range(1, 8):
            net = N.make_net(family, seed, 9)
            cap = np.zeros((net.n, net.n), dtype=np.int32)
            for (u, v, _c, _w) in net.edges:
                cap[u, v] += 1
                cap[v, u] += 1
            for (a, b) in net.sup:
                cap[a, b] += 1000
            assert N.edge_connectivity(net) == int(maximum_flow(csr_matrix(cap), net.s, net.t).flow_value), (family, seed)


def test_laengster_weg_gegen_wegaufzaehlung():
    for seed in range(1, 5):
        net = N.grid_net(3, seed, 5)
        paths = paths_by_enumeration(net)
        assert K.best_simple_path(net, "c") == max(c for (_E, c, _w) in paths)
        assert K.best_simple_path(net, "w") == max(w for (_E, _c, w) in paths)


def test_pruefung_der_pruefung_falsche_auswertung_faellt_auf():
    """Die absichtlich falsche Auswertung (Gleichstand nach Kantenreihenfolge) muss auf mindestens einer Sperrung von der optimistischen oder der pessimistischen
    Antwort abweichen, und der richtige Prüfer ist von der Kantenreihenfolge unabhängig."""
    abweichungen = 0
    for seed in range(1, 7):
        net = N.grid_net(3, seed, 2)
        paths = paths_by_enumeration(net)
        resp = K.enumerate_responses(net, 2)
        for j in range(79):
            X = _set_of(resp["subs"][j], net.E)
            v = folger_first_found(paths, X)
            assert int(resp["wo"][j]) <= v <= int(resp["wp"][j])
            abweichungen += int(v != resp["wo"][j] or v != resp["wp"][j])
    assert abweichungen > 0


def test_kantenreihenfolge_aendert_keinen_wert(umgehung):
    from dataclasses import replace

    rev = replace(umgehung, edges=tuple(reversed(umgehung.edges)))
    r1 = K.enumerate_responses(umgehung, 2)
    r2 = K.enumerate_responses(rev, 2)
    perm = {X: (int(r1["c"][j]), int(r1["wo"][j]), int(r1["wp"][j])) for j, X in enumerate(_set_of(row, 6) for row in r1["subs"])}
    for j, X in enumerate(_set_of(row, 6) for row in r2["subs"]):
        X_orig = frozenset(5 - e for e in X)
        assert (int(r2["c"][j]), int(r2["wo"][j]), int(r2["wp"][j])) == perm[X_orig], sorted(X)


def test_follower_path_gegen_handbeispiel(umgehung):
    assert K.follower_path(umgehung, set(), +1) == ([0], 3, 7)
    assert K.follower_path(umgehung, {0}, +1) == ([1, 2], 4, 5)
    path, c, w = K.follower_path(umgehung, {0, 1}, +1)
    assert (sorted(path), c, w) == ([3, 4], 6, 2)  # optimistisch: P2
    path, c, w = K.follower_path(umgehung, {0, 1}, -1)
    assert (sorted(path), c, w) == ([2, 3, 5], 6, 4)  # pessimistisch: P4
    path, c, w = K.follower_path(umgehung, {0, 2}, -1)
    assert (sorted(path), c, w) == ([1, 4, 5], 6, 5)  # pessimistisch: P3
    assert K.follower_path(umgehung, {0, 1, 3}, +1) is None  # drei Straßen trennen s von t
    path, c, w = K.follower_path(umgehung, set(), +1, primary="w")
    assert (sorted(path), c, w) == ([3, 4], 6, 2)  # High-Point-Weg: kleinste Exposition aller Wege (P2)


def test_k_gleich_zusammenhang_ist_ein_fehler_nie_eine_zahl(umgehung):
    with pytest.raises(ValueError):
        K.enumerate_responses(umgehung, 3)
