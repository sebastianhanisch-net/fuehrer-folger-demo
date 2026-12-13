"""Randfälle der Kernroutinen (DEMO-PLAYBOOK §12): k = 0, k = λ − 1, k ≥ λ, genau zwei Straßen, alle Kosten gleich, leere Plan-Menge, Gleichstände, Skala."""

import numpy as np
import pytest

import fgf_analysis as AN
import fgf_constants as C
import fgf_core as K
import fgf_evaluation as ev
import fgf_net as N


def test_k_zero_is_the_empty_blocking_only(umgehung):
    """k = 0: genau eine Sperrung (die leere); das Optimum ist der Wert ohne Sperrung (die Lücke zum High-Point-Wert bleibt)."""
    resp = K.enumerate_responses(umgehung, 0)
    assert resp["subs"].shape[0] == 1 and resp["sizes"].tolist() == [0]
    a = AN.analyse_instance(resp, 0, "Z1")
    assert (a["nsets"], a["vo"], a["vp"], a["w_hp"], a["gap"], a["n_exact"]) == (1, 7, 7, 2, 5, 1)   # ohne Sperrung fährt die Spedition e0 (w 7), der HP-Weg e3, e4 hat w 2
    assert a["plan_n"] == 1 and a["plan_frac"] == 1.0      # die leere Sperrung lässt den High-Point-Weg frei


def test_budget_is_clamped_to_lambda_minus_one_and_one_more_raises(umgehung):
    k_eff, lam = ev.effective_k(umgehung, 4)
    assert (k_eff, lam) == (2, 3)
    K.enumerate_responses(umgehung, 2)                      # k = λ − 1 geht
    with pytest.raises(ValueError):
        K.enumerate_responses(umgehung, 3)                  # k = λ trennt s und t


def test_two_edges_is_the_smallest_case_with_a_choice():
    """Das Netz mit genau zwei Straßen parallel: k = 1 sperrt eine, die Spedition fährt die andere; λ = 2."""
    net = N.Net(2, ((0, 1, 1, 5), (0, 1, 2, 1)), (), 0, 1, ((0.0, 0.0), (1.0, 0.0)), "zwei")
    assert N.edge_connectivity(net) == 2
    resp = K.enumerate_responses(net, 1)
    a = AN.analyse_instance(resp, 1, "Z1")
    assert (a["vo"], a["vp"]) == (1, 1) and a["gap"] == 0   # e0 sperren: Fahrzeit 2, Exposition 1; HP-Wert ist ebenfalls 1


def test_all_costs_equal_makes_the_followers_choice_pure_tie_breaking():
    """Kosten 1..1 (alle Fahrzeiten gleich): alle kürzesten Wege sind gleich schnell; Z1 bricht ausschließlich über die Annahme, Nullsumme bleibt gleich."""
    net = N.make_net("gitter5", 3, 1)
    resp = K.enumerate_responses(net, 2)
    z1 = AN.analyse_instance(resp, 2, "Z1")
    z0 = AN.analyse_instance(resp, 2, "Z0")
    assert z1["vp"] >= z1["vo"] and z0["vo"] == z0["vp"]
    # alle Wege einer Länge: Nullsumme-Optimum = Weglänge nach dem besten Schnitt; Exposition optimistisch = HP-Wert, solange der HP-Weg kürzest ist
    assert z1["w_hp"] <= z1["vo"]


def test_empty_plan_set_gives_nan_not_an_error():
    """Trifft jede Sperrung mit genau k Straßen den High-Point-Weg (hier von Hand gesetzte Antworten), bleiben die Plan-Kennzahlen NaN: kein Absturz, keine 0."""
    resp = {"subs": np.array([[9, 9], [0, 9], [1, 9]]), "sizes": np.array([0, 1, 1]), "c": np.array([3, 5, 6]), "wo": np.array([2, 4, 4]),
            "wp": np.array([2, 4, 4]), "wall": np.array([2, 3, 3])}   # leere Sperrung: HP-Wert 2; beide 1-Sperrungen heben ihn auf 3
    a = AN.analyse_instance(resp, 1, "Z1")
    assert a["plan_n"] == 0 and a["plan_frac"] == 0.0 and np.isnan(a["plan_share"]) and a["plan_any"] == -1
    assert a["gap"] == 0 and a["all_share"] == 0.0 and a["nonplan_share"] == 0.0   # Optimum 2 liegt bei der leeren Sperrung (zählt nicht zu den „genau 1“)


def test_aggregate_skips_instances_without_plan_blocking(monkeypatch):
    fake = [
        {"verschieden": 0, "diff": 0, "val_o": 5, "val_p": 5, "regret": 0.0, "nopt": 1, "nsets": 3, "gap": 0, "w_hp": 5, "plan_n": 0, "n_exact": 2, "plan_frac": 0.0,
         "plan_o": float("nan"), "plan_p": float("nan"), "plan_share": float("nan"), "plan_any": -1, "plan_good": 0, "all_share": 0.5, "nonplan_share": 0.5},
        {"verschieden": 1, "diff": 2, "val_o": 5, "val_p": 7, "regret": 1.0, "nopt": 2, "nsets": 3, "gap": 1, "w_hp": 4, "plan_n": 1, "n_exact": 2, "plan_frac": 0.5,
         "plan_o": 0.0, "plan_p": 1.0, "plan_share": 1.0, "plan_any": 1, "plan_good": 1, "all_share": 0.5, "nonplan_share": 0.0},
    ]
    out = AN.aggregate(fake, "Z1")
    assert out["plan_share_pct"] == 100.0 and out["plan_any_pct"] == 100.0 and out["gap_pos_pct"] == 50.0 and out["n"] == 2


def test_ties_never_depend_on_edge_order():
    """Zwei Netze mit denselben Straßen in anderer Reihenfolge geben dieselben Optima (Gleichstände entscheidet die Annahme, nie die Listenreihenfolge)."""
    net = N.make_net("gitter5", 11, 2)
    perm = list(reversed(range(net.E)))
    net2 = N.Net(net.n, tuple(net.edges[i] for i in perm), net.sup, net.s, net.t, net.pos, net.name)
    a = AN.analyse_instance(K.enumerate_responses(net, 2), 2, "Z1")
    b = AN.analyse_instance(K.enumerate_responses(net2, 2), 2, "Z1")
    for key in ("vo", "vp", "nopt", "w_hp", "plan_n", "gap"):
        assert a[key] == b[key], key


def test_cost_scale_does_not_change_any_tie():
    """Alle Fahrzeiten mal 100 ändern keinen Gleichstand und kein Optimum."""
    for seed in (1, 2, 3):
        a = AN.analyse_instance(K.enumerate_responses(N.make_net("gitter5", seed, 3), 2), 2, "Z1")
        b = AN.analyse_instance(K.enumerate_responses(N.make_net("gitter5", seed, 3, 100), 2), 2, "Z1")
        assert (a["vo"], a["vp"], a["nopt"]) == (b["vo"], b["vp"], b["nopt"])


def test_live_limit_blocks_large_instances_and_hands_over_to_the_tables():
    s = ev.Settings(C.FAM_G8, 4, 9, C.ZIEL_GEFAHR, C.ANN_OPT, 5)
    res = ev.run(s)
    assert res["too_big"] and res["resp"] is None and res["ana"] is None
    assert res["n_sets"] > C.LIVE_LIMIT
    s3 = ev.Settings(C.FAM_G5, 4, 9, C.ZIEL_GEFAHR, C.ANN_OPT, 5)   # λ = 5, also k_eff = 4: 102 091 Sperrungen
    assert K.count_subsets(40, 4) == 102091 and ev.run(s3)["too_big"] is True
    s2 = ev.Settings(C.FAM_G8, 2, 9, C.ZIEL_GEFAHR, C.ANN_OPT, 5)
    assert K.count_subsets(112, 2) == 6329 and ev.run(s2)["too_big"] is False


def test_binomial_count_matches_the_enumerated_rows():
    for e, k in ((6, 2), (40, 2), (22, 3), (30, 3)):
        assert K.count_subsets(e, k) == sum(int(np.prod([e - j for j in range(i)]) // np.prod(range(1, i + 1))) for i in range(k + 1))
