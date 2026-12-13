"""Kern gegen Handrechnung: das Handbeispiel „Umgehung“ (22 Sperrungen mit höchstens zwei Straßen), jede Einheit an der Mini-Instanz (DEMO-PLAYBOOK §1b)."""

from dataclasses import replace
from math import comb

import numpy as np
import pytest

import fgf_analysis as AN
import fgf_core as K
import fgf_net as N
from helpers import hand_table, paths_by_enumeration


def _sets(resp, E=6):
    return [frozenset(int(e) for e in row if e < E) for row in resp["subs"]]


def test_fuenf_wege_und_22_sperrungen(umgehung, umgehung_resp):
    got = {tuple(sorted(E)): (c, w) for (E, c, w) in paths_by_enumeration(umgehung)}
    assert got == {(0,): (3, 7), (1, 2): (4, 5), (3, 4): (6, 2), (1, 4, 5): (6, 5), (2, 3, 5): (6, 4)}
    assert len(umgehung_resp["c"]) == 1 + 6 + 15 == sum(comb(6, i) for i in range(3)) == K.count_subsets(6, 2) == 22


def test_antwort_des_folgers_auf_jede_sperrung_wie_von_hand(umgehung_resp):
    hand = hand_table()
    for j, X in enumerate(_sets(umgehung_resp)):
        assert (int(umgehung_resp["c"][j]), int(umgehung_resp["wo"][j]), int(umgehung_resp["wp"][j])) == hand[X][:3], sorted(X)


def test_zwei_gleichstaende_e0_e1_und_e0_e2(umgehung_resp):
    amb = {tuple(sorted(X)) for j, X in enumerate(_sets(umgehung_resp)) if umgehung_resp["wo"][j] != umgehung_resp["wp"][j]}
    assert amb == {(0, 1), (0, 2)}


def test_optima_luecke_und_hochpunkt_k1_k2(umgehung_resp):
    r1 = AN.analyse_instance(umgehung_resp, 1, "Z1")
    r2 = AN.analyse_instance(umgehung_resp, 2, "Z1")
    assert (r1["vo"], r1["vp"]) == (5, 5) and (r2["vo"], r2["vp"]) == (2, 4)
    assert r1["w_hp"] == r2["w_hp"] == 2  # Hoch-Punkt: Weg P2, kleinste Exposition aller Wege
    assert r1["gap"] == 3 and r2["gap"] == 0  # Lücke 5 - 2, 2 - 2
    assert (r1["verschieden"], r2["verschieden"]) == (0, 1) and r2["diff"] == 2


def test_regret_ist_0_5_bei_k2(umgehung_resp):
    r2 = AN.analyse_instance(umgehung_resp, 2, "Z1")
    assert r2["nopt"] == 2  # optimistisch optimal: {e0,e1} (pessimistisch 4) und {e0,e2} (5): Regret 0 und 1
    assert r2["regret"] == pytest.approx((0 + 1) / 2)


def test_plan_sperrungen_und_basisraten_von_hand(umgehung_resp):
    # Plan-Sperrungen: genau k Straßen aus {e0,e1,e2,e5}, e3 und e4 (Hoch-Punkt-Weg P2) bleiben frei: C(4,k).
    r1 = AN.analyse_instance(umgehung_resp, 1, "Z1")
    r2 = AN.analyse_instance(umgehung_resp, 2, "Z1")
    assert (r1["plan_n"], r2["plan_n"]) == (comb(4, 1), comb(4, 2)) == (4, 6)
    assert (r1["n_exact"], r2["n_exact"]) == (6, 15)
    assert r1["plan_frac"] == pytest.approx(4 / 6) and r2["plan_frac"] == pytest.approx(6 / 15)  # Basisrate der Plan-Sperrungen
    # optimistische Werte der vier bzw. sechs Plan-Sperrungen: k = 1: 5, 7, 7, 7; k = 2: 2, 2, 5, 7, 7, 7
    assert r1["plan_o"] == pytest.approx((5 + 7 + 7 + 7) / 4 - 5) == pytest.approx(1.5)
    assert r2["plan_o"] == pytest.approx((2 + 2 + 5 + 7 + 7 + 7) / 6 - 2) == pytest.approx(3.0)
    assert r2["plan_p"] == pytest.approx((4 + 5 + 5 + 7 + 7 + 7) / 6 - 4) == pytest.approx(11 / 6)
    assert r1["plan_share"] == pytest.approx(1 / 4) and r2["plan_share"] == pytest.approx(2 / 6)
    # Basisrate des Optimums unter ALLEN Sperrungen mit genau k Straßen: nur {e0} (k = 1) bzw. {e0,e1}, {e0,e2} (k = 2)
    assert r1["all_share"] == pytest.approx(1 / 6) and r2["all_share"] == pytest.approx(2 / 15)
    assert r1["nonplan_share"] == 0 and r2["nonplan_share"] == 0  # unter den Sperrungen, die den Hoch-Punkt-Weg treffen, ist keine optimal
    assert r1["plan_any"] == r2["plan_any"] == 1


def test_nullsumme_gleiche_werte_beider_annahmen(umgehung_resp):
    r1, r2 = (AN.analyse_instance(umgehung_resp, k, "Z0") for k in (1, 2))
    assert (r1["val_o"], r2["val_o"]) == (4, 6) and r1["val_o"] == r1["val_p"] and r2["val_o"] == r2["val_p"]
    assert r1["verschieden"] == r2["verschieden"] == 0
    assert K.best_simple_path(N.umgehung_net(), "c") == 6  # längster Weg: High-Point-Wert von Z0, hier gleich dem Optimum bei k = 2, Lücke 2 bei k = 1


def test_stoerung_z2_kann_nichts_erzwingen(umgehung_resp):
    # Der Störer maximiert w; lässt er e0 frei, fährt die Spedition P0 (w 7) in jedem Fall, und 7 ist die größte Exposition aller Wege.
    r = AN.analyse_instance(umgehung_resp, 2, "Z2")
    assert (r["val_o"], r["val_p"]) == (7, 7)
    assert K.best_simple_path(N.umgehung_net(), "w") == 7


def test_gleichstand_wird_gebrochen_wenn_e5_zwei_kostet(umgehung):
    edges = list(umgehung.edges)
    edges[5] = (1, 2, 2, 1)
    net2 = replace(umgehung, edges=tuple(edges))
    resp = K.enumerate_responses(net2, 2)
    r = AN.analyse_instance(resp, 2, "Z1")
    assert (r["vo"], r["vp"]) == (2, 2)  # {e0,e1}: P2 (6) gegen P4 (7); {e0,e2}: P2 gegen P3 (7): kein Gleichstand mehr
    assert AN.analyse_instance(resp, 1, "Z1")["vo"] == 5


def test_alle_fahrzeiten_mal_100_aendern_nichts(umgehung_resp):
    resp100 = K.enumerate_responses(N.umgehung_net(scale=100), 2)
    r = AN.analyse_instance(resp100, 2, "Z1")
    assert (r["vo"], r["vp"], r["gap"]) == (2, 4, 0)  # Gleichstand und Unterschied 2 bleiben: Skalierung ist kein Regler
    assert (resp100["c"] == 100 * umgehung_resp["c"]).all()
    assert (resp100["wo"] == umgehung_resp["wo"]).all() and (resp100["wp"] == umgehung_resp["wp"]).all()


def test_zaehlformeln_der_sperrungen():
    assert [K.count_subsets(40, k) for k in (1, 2, 3, 4)] == [41, 821, 10701, 102091]  # Gitter 5×5
    assert (K.count_subsets(112, 2), K.count_subsets(112, 3)) == (6329, 234249)  # Gitter 8×8
    assert (K.count_subsets(60, 3), K.count_subsets(60, 4)) == (36051, 523686)  # Gitter 6×6


def test_all_subsets_zeile_null_ist_die_leere_sperrung_und_groessen_stimmen():
    subs, sizes = K.all_subsets(6, 2)
    assert sizes[0] == 0 and (subs[0] == 6).all()
    assert np.bincount(sizes).tolist() == [1, 6, 15]


def test_netze_haben_die_genannten_kantenzahlen_und_zusammenhang():
    for key, edges in (("gitter5", 40), ("gitter6", 60), ("gitter8", 112), ("hub", 22), ("zufall", 30), ("umgehung", 6)):
        assert N.make_net(key, 1, 9).E == edges
    assert N.k_limit(N.umgehung_net()) == 2  # Quelle hat drei Straßen: höchstens zwei Sperrungen trennen sie nicht
    assert N.k_limit(N.make_net("gitter5", 1, 9)) == 4  # fünf Straßen zwischen den ersten beiden Spalten
