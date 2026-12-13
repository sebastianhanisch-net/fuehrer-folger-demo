"""Eigenschaften, die für jede Instanz gelten (Band statt Einzelwert), und der Zweigtest: jede Variante weicht irgendwo von den anderen ab."""

import numpy as np
import pytest

import fgf_analysis as AN
import fgf_constants as C
import fgf_core as K
import fgf_net as N

FAMS = ("gitter5", "hub", "zufall")


def _resp(fam, seed, cmax=9, kmax=2):
    net = N.make_net(fam, seed, cmax)
    return net, K.enumerate_responses(net, min(kmax, N.k_limit(net)))


@pytest.mark.parametrize("fam", FAMS)
def test_orderings_hold_on_many_instances(fam):
    """High-Point ≤ optimistisches Optimum ≤ pessimistisches Optimum (Z1); Z2: optimistisch ≥ pessimistisch im Wert (val); Nullsumme: beide gleich; das Optimum von Gefahrgut (Minimierung) wird mit k nie schlechter."""
    for seed in range(1, 31):
        net, resp = _resp(fam, seed)
        k = min(2, N.k_limit(net))
        a1 = AN.analyse_instance(resp, k, "Z1")
        assert a1["w_hp"] <= a1["vo"] <= a1["vp"]
        a2 = AN.analyse_instance(resp, k, "Z2")
        assert a2["val_o"] >= a2["val_p"]               # der Folger hilft: größere Exposition
        a0 = AN.analyse_instance(resp, k, "Z0")
        assert a0["vo"] == a0["vp"]
        prev = None
        for kk in range(0, k + 1):
            v = AN.analyse_instance(resp, kk, "Z1")["vo"]
            assert prev is None or v <= prev            # mehr Budget kann das Optimum nur verbessern (Minimierung)
            prev = v


def test_a_plan_blocking_never_removes_the_high_point_path():
    for seed in range(1, 11):
        net, resp = _resp("gitter5", seed)
        w_hp = int(resp["wall"][0])
        sizes = resp["sizes"]
        plan = (sizes == 2) & (resp["wall"] == w_hp)
        assert plan.any()
        assert (resp["wall"][plan] == w_hp).all() and (resp["wo"][plan] >= w_hp).all()   # der Folger kann nie unter den High-Point-Wert kommen


def test_counting_unit_per_instance_is_not_the_pooled_one():
    """Mittel je Instanz und gepoolter Anteil sind verschiedene Einheiten (P1-B9): in den Tabellen weichen sie in mindestens einer Zelle ab, die Verdikte nutzen das Mittel je Instanz."""
    import fgf_evaluation as ev
    diffs = [abs(c["plan_share_pct"] - c["plan_pooled_pct"]) for c in ev.tables()["netze"].values()]
    assert max(diffs) > 0.05 and max(diffs) < 5


def test_each_variant_deviates_somewhere():
    """Zweigtest: Gefahrgut und Störung geben bei Kosten 1..2 in einem Teil der Instanzen verschiedene Optima, die Nullsumme nie; ein Verfahren, das den Gleichstand weglässt, fiele auf."""
    n_z1 = n_z2 = n_z0 = 0
    for seed in range(1, 41):
        net, resp = _resp("gitter5", seed, cmax=2)
        n_z1 += AN.analyse_instance(resp, 2, "Z1")["verschieden"]
        n_z2 += AN.analyse_instance(resp, 2, "Z2")["verschieden"]
        n_z0 += AN.analyse_instance(resp, 2, "Z0")["verschieden"]
    assert n_z1 >= 5 and n_z2 >= 5 and n_z0 == 0


def test_base_rate_makes_plan_share_uninformative():
    """Kernaussage der Messung: im Gitter 5×5 liegt der Anteil optimaler Plan-Sperrungen höchstens wenige Punkte über dem aller Sperrungen mit genau k Straßen."""
    import fgf_evaluation as ev
    for k in (1, 2, 3):
        c = ev.net_cell("gitter5", k)
        assert 0 <= c["plan_share_pct"] - c["all_share_pct"] < 6 and c["plan_frac_pct"] > 70


def test_reaction_is_exact_for_the_hand_example(umgehung_resp):
    assert np.isfinite(umgehung_resp["wo"]).all() and (umgehung_resp["wo"] <= umgehung_resp["wp"]).all()


def test_budget_never_exceeds_lambda_minus_one_in_the_tables():
    for fam in ("gitter5", "gitter6", "gitter8", "hub", "zufall"):
        for seed in range(1, 6):
            net = N.make_net(fam, seed, 9)
            assert N.k_limit(net) == N.edge_connectivity(net) - 1 and N.edge_connectivity(net) <= C.FAM_EDGES[fam]
