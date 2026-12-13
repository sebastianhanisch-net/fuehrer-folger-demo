"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jeder Zweig steht hier; ein Verdikt ist eine reine Funktion (Art, Text)."""

import copy

import fgf_constants as C
import fgf_evaluation as ev


def _ana(**kw):
    base = {"vo": 12, "vp": 14, "val_o": 12, "val_p": 14, "nopt": 4, "nsets": 10, "regret": 1.5, "verschieden": 1, "diff": 2, "w_hp": 9, "gap": 3,
            "n_exact": 780, "plan_n": 636, "plan_frac": 636 / 780, "all_share": 0.25, "nonplan_share": 0.1, "plan_share": 0.3}
    base.update(kw)
    return base


def _cell(**kw):
    base = {"k": 2, "n": 1000, "gap_pos_pct": 58.0, "plan_frac_pct": 81.6, "plan_share_pct": 29.2, "all_share_pct": 26.7, "verschieden_pct": 14.4,
            "diff_mean": 0.54, "regret_mean": 3.54}
    base.update(kw)
    return base


def test_highpoint_verdict_names_numbers_base_rate_and_counter_case():
    kind, text = ev.verdict_highpoint(_ana(), _cell(), 2, "Gitter 5×5")
    assert kind == "info"
    for part in ("High-Point-Wert 9", "Bilevel-Optimum 12", "Lücke 3", "636 von 780", "Basisrate 82 %", "30 %", "25 %",
                 "1000 Instanzen", "58,0 %", "29,2 %", "26,7 %", "Gegenlage"):
        assert part in text, part
    lo, hi = ev.gap_range()
    assert f"{ev.pct(lo[0])}" in text and f"{ev.pct(hi[0])}" in text
    assert ev.below_half_text() == "Gitter 5×5 (k = 3), Zufallsnetz (k = 1, 2, 3)" and "in weniger als der Hälfte der Instanzen: Gitter 5×5 (k = 3), Zufallsnetz (k = 1, 2, 3)" in text


def test_highpoint_verdict_without_plan_blocking_and_without_table_cell():
    kind, text = ev.verdict_highpoint(_ana(plan_n=0, plan_frac=0.0, plan_share=float("nan")), None, 2, "Umgehung")
    assert "0 von 780" in text and "davon sind –" in text and "keine Tabellenzelle" in text


def test_annahme_verdict_all_branches():
    k, t = ev.verdict_annahme(_ana(), _cell(), "Z1", 2, "Gitter 5×5")
    assert "optimistisch 12, pessimistisch 14" in t and "Regret von 1,50" in t and "14,4 %" in t and "3,54" in t
    k, t = ev.verdict_annahme(_ana(verschieden=0, val_p=12, vp=12), _cell(), "Z1", 2, "Gitter 5×5")
    assert "beide Optima gleich (12 Exposition)" in t and "4 optimistisch optimalen" in t
    k, t = ev.verdict_annahme(_ana(), None, "Z1", 2, "Gitter 5×5")
    assert "Tabelle" not in t
    k, t = ev.verdict_annahme(_ana(), _cell(), "Z0", 2, "Gitter 5×5")
    assert "Nullsumme" in t and "Konstruktion" in t and "optimistisch 12" not in t


def test_spannweite_verdict_names_every_span_and_the_zero_case():
    span = ev.tables()["spannweite"]
    k, t = ev.verdict_spannweite(span)
    for c in C.CMAX_VALUES:
        assert f"(1..{c})" in t
    assert "0 von 200" in t and "Dreierregel" in t and "1,5 %" in t and "derselbe Wert wie ohne Faktor" in t
    assert "mit etwa 95 % Sicherheit höchstens etwa 1,5 % (Dreierregel)" in t


def test_spannweite_verdict_names_the_regret_peak_not_a_monotone_fall():
    t = ev.verdict_spannweite(ev.tables()["spannweite"])[1]
    assert "beträgt 5,52 bei 1..1" in t and "Höchstwert 8,09 bei 1..2" in t and "bei 1..1000 bei 0,00" in t
    span = copy.deepcopy(ev.tables()["spannweite"])
    span["c1"]["Z1"]["regret_mean"] = 9.0
    t2 = ev.verdict_spannweite(span)[1]
    assert "beträgt 9,00 bei 1..1 und 0,00 bei 1..1000" in t2 and "Höchstwert" not in t2


def test_spannweite_verdict_with_nonzero_end_and_scale_effect():
    span = copy.deepcopy(ev.tables()["spannweite"])
    span["c1000"]["Z1"]["verschieden_pct"] = 2.0
    span["x100"]["Z1"]["verschieden_pct"] = 20.0
    k, t = ev.verdict_spannweite(span)
    assert "4 von 200" in t and "Dreierregel" not in t and "20,0 % gegen 15,5 % ohne Faktor" in t and "Skala wirkt" in t


def test_spannweite_series_falls_with_the_span_in_the_frozen_table():
    """Band statt Schwelle: Z1-Anteil verschiedener Optima fällt von cmax 1 bis 1000 (Rauschen bis 3 Punkte je Schritt zugelassen) und endet unter dem Start."""
    vals = [ev.tables()["spannweite"][f"c{c}"]["Z1"]["verschieden_pct"] for c in C.CMAX_VALUES]
    assert vals[0] > vals[-1] and vals[0] >= 90 and vals[-1] <= 2
    assert all(b <= a + 3.0 for a, b in zip(vals, vals[1:]))


def test_nullsumme_verdict_numbers():
    z0 = {"n": 15, "longest_mean": 137.7, "longest_min": 121, "longest_max": 160, "opt_k1_mean": 16.5, "opt_k2_mean": 18.9, "opt_k3_mean": 21.2}
    k, t = ev.verdict_nullsumme(z0, (18.6, "zufall", 3))
    for part in ("15 Instanzen", "137,7", "121", "160", "16,5 / 18,9 / 21,2", "18,6 %", "Zufallsnetz, k = 3", "triviale obere Schranke"):
        assert part in t, part


def test_linear_verdict_counts_and_table():
    live = {"vh": -21.5, "vo": -8.0, "gap": 13.5, "n_hp": 4, "hp_share": 0.25}
    cell = {"n": 400, "frange": 9, "gap_pos_pct": 68.5, "hp_share_pct": 61.1, "hp_any_pct": 65.5}
    k, t = ev.verdict_linear(live, cell)
    for part in ("-21,5", "-8,0", "Lücke 13,5", "von 4 High-Point-optimalen Führerentscheidungen sind 1 bilevel-optimal", "400 Instanzen", "bis 9", "68,5 %", "61,1 %", "34,5 %"):
        assert part in t, part


def test_main_verdict_branches():
    resp_b = {"path_o": ([0], 3, 7), "path_p": ([0], 3, 7), "value_o": 7, "value_p": 7}
    k, t = ev.verdict_main("Z1", C.ANN_OPT, 2, [], resp_b, _ana())
    assert t.startswith("Ohne Sperrung fährt die Spedition in 3 Fahrzeiteinheiten; Exposition 7 (beide Annahmen gleich)")
    resp_t = {"path_o": ([0], 3, 2), "path_p": ([1], 3, 4), "value_o": 2, "value_p": 4}
    k, t = ev.verdict_main("Z1", C.ANN_OPT, 2, [1, 0], resp_t, _ana(val_o=2, val_p=4))
    assert "Bei der Sperrung {e0, e1}" in t and "Exposition 2 (optimistisch) bzw. 4 (pessimistisch): ein Gleichstand" in t and "Optimum bei k ≤ 2 ist 2 (optimistisch) bzw. 4 (pessimistisch)" in t
    k, t = ev.verdict_main("Z0", C.ANN_OPT, 2, [0], {"path_o": ([1], 6, 1), "path_p": ([1], 6, 1), "value_o": 6, "value_p": 6}, _ana(val_o=6, val_p=6))
    assert "Fahrzeit 6 (beide Annahmen gleich)" in t and "optimistisch und pessimistisch gleich, Konstruktion" in t
    k, t = ev.verdict_main("Z1", C.ANN_OPT, 2, [0, 1, 3], {"path_o": None, "path_p": None, "value_o": None, "value_p": None}, _ana())
    assert k == "error" and "trennt Quelle und Senke" in t
    k, t = ev.verdict_main("Z1", C.ANN_OPT, 2, [0], resp_b, None)
    assert "nicht live berechnet" in t and str(C.LIVE_LIMIT) in t


def test_a_wrong_threshold_would_be_caught():
    """Das Verdikt der Spannweite hängt an keiner Schwelle: Dreierregel nur bei genau 0 verschiedenen, nicht bei 0,5 %."""
    span = ev.tables()["spannweite"]
    assert span["c1000"]["Z1"]["verschieden_pct"] == 0.0
    span2 = copy.deepcopy(span)
    span2["c1000"]["Z1"]["verschieden_pct"] = 0.5
    assert "Dreierregel" not in ev.verdict_spannweite(span2)[1]
