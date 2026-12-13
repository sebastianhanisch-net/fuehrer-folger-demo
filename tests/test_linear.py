"""Lineares Mini-Beispiel (ohne Netz): Handbeispiel von Hand, Eckenaufzählung gegen scipy.linprog, Ordnung der Werte, Tabelle gegen Neuberechnung (Teilmenge)."""

import numpy as np
import pytest

import fgf_constants as C
import fgf_evaluation as ev
import fgf_linear as LIN

linprog = pytest.importorskip("scipy.optimize").linprog


def test_hand_instance_bilevel_6_high_point_0_gap_6():
    r = LIN.analyse_linear(LIN.hand_instance())
    assert (r["vo"], r["vp"], r["vh"], r["gap"]) == (6.0, 6.0, 0.0, 6.0)
    assert r["gap_pos"] == 1 and r["verschieden"] == 0
    assert r["n_hp"] == 1 and r["hp_share"] == 1.0         # x = 0 ist High-Point-optimal und bilevel-optimal


def test_hand_instance_follower_answer_by_hand():
    """Folger min −y unter y ≤ 6 − x: y* = 6 − x; Führerwert 2x + y* = x + 6 für x = 0..4."""
    inst = LIN.hand_instance()
    tr = LIN.enumerate_truth(inst)
    assert tr["Fopt"].tolist() == [6.0, 7.0, 8.0, 9.0, 10.0]
    assert tr["Fhp"].tolist() == [0.0, 2.0, 4.0, 6.0, 8.0]


@pytest.mark.parametrize("seed", [200001, 200002, 200003, 200010, 200033])
def test_follower_optimum_equals_linprog_and_values_are_ordered(seed):
    inst = LIN.gen_instance(seed, 9)
    tr = LIN.enumerate_truth(inst)
    X = LIN.x_grid(inst)
    for i in np.flatnonzero(tr["feas"])[:25]:
        res = linprog(inst["f"], A_ub=inst["A"], b_ub=inst["b"] - inst["B"] @ X[i], bounds=[(0, None)] * inst["n"], method="highs")
        assert res.status == 0
        # der Folger-Optimalwert über die Ecken stimmt mit linprog überein: Führer-Wert der optimistischen Ecke liegt zwischen den beiden Annahmen
        assert tr["Fhp"][i] <= tr["Fopt"][i] + 1e-9 <= tr["Fpes"][i] + 2e-9
        assert abs(tr["vstar"][i] - res.fun) < 1e-6
    r = LIN.analyse_linear(inst)
    assert r["vh"] <= r["vo"] + 1e-9 and r["vo"] <= r["vp"] + 1e-9


def test_gap_is_never_negative_over_many_instances():
    for seed in range(200001, 200041):
        r = LIN.analyse_linear(LIN.gen_instance(seed, 3))
        if r:
            assert r["gap"] >= -1e-9


@pytest.mark.parametrize("frange", [9, 999])
def test_linear_table_cells_are_reproduced_exactly(frange):
    """Alle 400 Tabelleninstanzen (Zufalls-Seeds ab 200001) neu gerechnet und gegen data/fgf_tables.json verglichen (der Rest der Tabelle: tools/fgf_make_tables.py --check)."""
    rows = [r for r in (LIN.analyse_linear(LIN.gen_instance(C.LINEAR_SEED0 + i, frange)) for i in range(400)) if r]
    ag = LIN.aggregate_linear(rows)
    cell = ev.tables()["linear"][f"f{frange}"]
    assert ag["n"] == cell["n"]
    for key in ("gap_pos_pct", "gap_mean", "verschieden_pct", "hp_share_pct", "hp_any_pct"):
        assert ag[key] == pytest.approx(cell[key], rel=1e-9), key


def test_generator_is_deterministic_and_uses_only_integers():
    a, b = LIN.gen_instance(5, 9), LIN.gen_instance(5, 9)
    for key in ("A", "B", "b", "f", "a", "d"):
        assert (a[key] == b[key]).all() and (a[key] == np.round(a[key])).all()
