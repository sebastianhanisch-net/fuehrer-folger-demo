"""Aussagen der README gegen die Daten (DEMO-PLAYBOOK §4): jede Tabellenzeile steht wörtlich in der README und stammt aus data/fgf_tables.json; jede Zahl im Fließtext
wird hier aus denselben Daten neu berechnet. Zahl → Test: siehe die Namen der Tests.

Die Tabellen selbst werden von tools/fgf_make_tables.py --check (und tests/test_tables.py für die billigen Zellen) gegen eine Neuberechnung geprüft."""

import re
from pathlib import Path

import readme_rows as R

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
T = R.T
CELLS = list(T["netze"].values())


def de(x, nd=1):
    return R.de(x, nd)


def test_every_table_row_of_the_readme_comes_from_the_json():
    for rows in (R.rows_gitter5(), R.rows_families(), R.rows_span(), R.rows_linear(), [R.row_z0()]):
        for row in rows:
            assert row in README, row


def test_family_table_is_complete_and_has_fourteen_cells():
    assert len(CELLS) == 14 and len(R.rows_families()) == 14
    assert all(c["n"] >= 100 for c in CELLS)


def test_base_rate_range_and_plan_advantage():
    fr = [c["plan_frac_pct"] for c in CELLS]
    assert f"{de(min(fr))} bis {de(max(fr))} %" in README          # Plan-Sperrungen 73,3 bis 94,5 % aller Sperrungen mit genau k Straßen
    diff = [c["plan_share_pct"] - c["all_share_pct"] for c in CELLS]
    assert f"{de(min(diff))} bis {de(max(diff))} Punkte" in README  # 0,4 bis 4,8
    ratio = [c["plan_share_pct"] / c["all_share_pct"] for c in CELLS]
    assert f"{de(min(ratio), 2)} bis {de(max(ratio), 2)}" in README   # 1,01 bis 1,21


def test_plan_against_the_blocks_that_hit_the_high_point_path():
    """Gegen die Sperrungen, die den High-Point-Weg treffen, ist der Plan öfter optimal (Aussagenprüfung P1); Anteil dieser Sperrungen; Abweichung gepoolt gegen Mittel je Instanz."""
    vs = [c["plan_share_pct"] / c["nonplan_share_pct"] for c in CELLS]
    assert all(v > 1 for v in vs) and f"{de(min(vs), 2).rstrip('0')}- bis {de(max(vs), 1)}-mal so oft optimal" in README   # 1,25- bis 5,2-mal
    rest = [100 - c["plan_frac_pct"] for c in CELLS]
    assert f"{de(min(rest))} bis {de(max(rest))} % der Sperrungen mit genau k Straßen" in README                         # 5,5 bis 26,7
    pooled = max(abs(c["plan_share_pct"] - c["plan_pooled_pct"]) for c in CELLS)
    assert de(pooled) == "1,3" and "bis zu 1,3 Punkte" in README


def test_gap_range_and_cell_counts():
    gp = [c["gap_pos_pct"] for c in CELLS]
    assert f"{de(min(gp))} bis {de(max(gp))} %" in README           # 21,5 bis 89,0 %
    below = sorted(k for k, c in T["netze"].items() if c["gap_pos_pct"] < 50)
    assert below == ["gitter5|k3", "zufall|k1", "zufall|k2", "zufall|k3"] and "In 4 von 14 Zellen" in README


def test_nonplan_and_verschieden_ranges_and_regret_series():
    npl = [c["nonplan_share_pct"] for c in CELLS]
    assert f"({de(min(npl))} bis {de(max(npl))} % je Zelle)" in README                      # 6,6 bis 39,4
    vs = [c["verschieden_pct"] for c in CELLS]
    assert f"in {de(min(vs))} bis {de(max(vs))} % der Instanzen" in README                  # 5,5 bis 34,0
    reg = [T["netze"][f"gitter5|k{k}"]["regret_mean"] for k in (1, 2, 3)]
    assert f"von {de(reg[0], 2)} über {de(reg[1], 2)} auf {de(reg[2], 2)}" in README
    assert reg[0] < reg[1] < reg[2]


def test_plan_any_and_standard_errors():
    assert f"mindestens {de(min(c['plan_any_pct'] for c in CELLS))} % der Instanzen" in README   # 96,0
    se = [c["plan_share_se"] for c in CELLS]
    assert f"bei {de(min(se))} bis {de(max(se))} Punkten" in README                          # 1,1 bis 4,4
    g = T["netze"]["gitter5|k2"]
    p = g["gap_pos_pct"] / 100
    assert round((p * (1 - p) / g["n"]) ** 0.5 * 100, 1) == 1.6 and "Standardfehler 1,6 Punkte" in README
    assert round((g["verschieden_pct"] / 100 * (1 - g["verschieden_pct"] / 100) / g["n"]) ** 0.5 * 100, 1) == 1.1 and de(g["plan_share_se"]) == "1,2"


def test_plan_vs_measurement_corrections_of_the_readme():
    g2 = T["netze"]["gitter5|k2"]
    assert (de(g2["plan_share_pct"]), de(g2["verschieden_pct"]), de(g2["gap_pos_pct"])) == ("29,2", "14,4", "58,0")
    assert abs(g2["gap_pos_pct"] - 53.2) < 4.9 and abs(g2["gap_pos_pct"] - 53.2) > 4.7           # „weicht um 4,8 Punkte ab“
    z3 = T["netze"]["zufall|k3"]
    assert de(z3["gap_pos_pct"]) == "21,5" and de(100 - z3["gap_pos_pct"]) == "78,5"
    lam = (min(c["lam_min"] for c in CELLS if c["family"] == "zufall"), max(c["lam_max"] for c in CELLS if c["family"] == "zufall"))
    assert lam == (5, 8) and "Kantenzusammenhang 5 bis 8" in README


def test_span_claims():
    s = T["spannweite"]
    assert s["c1000"]["Z1"]["verschieden_pct"] == 0.0 and s["c1000"]["n"] == 200 and "0 von 200 Instanzen" in README and de(300 / 200) == "1,5"
    assert s["x100"]["Z1"]["verschieden_pct"] == s["c9"]["Z1"]["verschieden_pct"] == 15.5
    assert all(s[f"c{c}"]["Z0"]["verschieden_pct"] == 0.0 for c in (1, 2, 3, 5, 9, 30, 100, 1000))
    regs = [s[f"c{c}"]["Z1"]["regret_mean"] for c in (1, 2, 3, 5, 9, 30, 100, 1000)]
    assert regs.index(max(regs)) == 1 and de(regs[0], 2) == "5,52" and de(regs[1], 2) == "8,09"
    # „Regret“ nicht monoton, „verschiedene Optima“ (Gefahrgut, Störung) fallen streng (README, Aussagenprüfung P1)
    assert regs[0] < regs[1] > regs[2]
    for z in ("Z1", "Z2"):
        v = [s[f"c{c}"][z]["verschieden_pct"] for c in (1, 2, 3, 5, 9, 30, 100, 1000)]
        assert all(a > b for a, b in zip(v, v[1:])), z
    assert "mit etwa 95 % Sicherheit höchstens etwa 1,5 %" in README


def test_linear_claims():
    L = T["linear"]
    gp = [L[f"f{f}"]["gap_pos_pct"] for f in (1, 3, 9, 99, 999)]
    assert f"{de(min(gp))} bis {de(max(gp))} %" in README        # 63,0 bis 71,2
    assert all(L[f"f{f}"]["n"] == 400 for f in (1, 3, 9, 99, 999))


def test_overlapping_samples_are_named():
    """Die Spannweitenzeile 1..9 und die Gitter-Zelle k = 2 ziehen aus denselben Zufalls-Seeds (README-Absatz „Überlappende Stichproben“)."""
    s9, g2 = T["spannweite"]["c9"], T["netze"]["gitter5|k2"]
    assert s9["seed0"] == g2["seed0"] == 700001 and s9["n"] == 200 and g2["n"] == 1000 and s9["cmax"] == g2["cmax"] == 9
    assert "Zufalls-Seeds 700001 bis 700200" in README and "700001 bis 701000" in README


def test_z0_claims():
    z = T["z0hp"]
    assert z["n"] == 15 and z["longest_min"] == 121 and z["longest_max"] == 160


def test_handbeispiel_numbers_in_readme_match_the_hand_net():
    import fgf_net as N
    net = N.umgehung_net()
    assert [(c, w) for (_u, _v, c, w) in net.edges] == [(3, 7), (3, 3), (1, 2), (4, 1), (2, 1), (1, 1)]
    for e, (c, w) in enumerate([(3, 7), (3, 3), (1, 2), (4, 1), (2, 1), (1, 1)]):
        assert re.search(rf"e{e} \(.{{3,5}}, {c}/{w}\)", README), e


def test_readme_names_each_family_edge_count_and_cost_range():
    import fgf_constants as C
    for key, e in C.FAM_EDGES.items():
        assert f"| {e} |" in README, key
    assert "1..cmax" in README and "fest 1..4" in README


def test_readme_counts_the_tests(tmp_path):
    """Die Testzahl der README stimmt mit der Sammlung überein (tools des Website-Repos prüfen es zusätzlich mit readme_test_counts.py)."""
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m", "pytest", str(Path(__file__).resolve().parent), "--collect-only", "-q", "-p", "no:cacheprovider"],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300).stdout
    m = re.search(r"(\d+) tests? collected", out)
    assert m, out[-300:]
    assert f"{m.group(1)} Tests (pytest)" in README
