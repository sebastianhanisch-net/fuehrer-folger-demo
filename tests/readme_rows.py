"""Tabellenzeilen der README, aus data/fgf_tables.json erzeugt (eine Quelle für die README-Texte und für tests/test_claims.py).

Aufruf `python tests/readme_rows.py` druckt alle Tabellen; die README enthält jede Zeile wörtlich (test_claims prüft das)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fgf_constants as C  # noqa: E402

T = json.loads((ROOT / "data" / "fgf_tables.json").read_text(encoding="utf-8"))


def de(x, nd=1):
    return f"{x:.{nd}f}".replace(".", ",")


def rows_gitter5():
    out = []
    for k in (1, 2, 3):
        c = T["netze"][f"gitter5|k{k}"]
        out.append(f"| {k} | {de(c['n_exact_mean'], 0)} | {de(c['plan_n_mean'])} ({de(c['plan_frac_pct'])} %) | {de(c['plan_share_pct'])} % | {de(c['all_share_pct'])} % | "
                   f"{de(c['nonplan_share_pct'])} % | {de(c['verschieden_pct'])} % | {de(c['gap_pos_pct'])} % | {de(c['gap_mean'], 2)} | {de(c['regret_mean'], 2)} |")
    return out


def rows_families():
    out = []
    for key, c in T["netze"].items():
        lam = f"{c['lam_min']}" if c["lam_min"] == c["lam_max"] else f"{c['lam_min']} bis {c['lam_max']}"
        out.append(f"| {C.FAM_SHORT[c['family']]} ({c['edges']} Kanten) | {lam} | {c['k']} | {c['n']} | {de(c['gap_pos_pct'])} % | {de(c['verschieden_pct'])} % | "
                   f"{de(c['plan_frac_pct'])} % | {de(c['plan_share_pct'])} % | {de(c['all_share_pct'])} % |")
    return out


def rows_span():
    out = []
    for cmax in C.CMAX_VALUES:
        c = T["spannweite"][f"c{cmax}"]
        out.append(f"| 1..{cmax} | {de(c['Z1']['verschieden_pct'])} % | {de(c['Z2']['verschieden_pct'])} % | {de(c['Z0']['verschieden_pct'])} % | "
                   f"{de(c['Z1']['regret_mean'], 2)} | {de(c['Z1']['gap_pos_pct'])} % |")
    return out


def rows_linear():
    out = []
    for fr in (1, 3, 9, 99, 999):
        c = T["linear"][f"f{fr}"]
        out.append(f"| bis {fr} | {c['n']} | {de(c['gap_pos_pct'])} % | {de(c['verschieden_pct'], 2)} % | {de(c['hp_share_pct'])} % | {de(c['hp_any_pct'])} % |")
    return out


def row_z0():
    z = T["z0hp"]
    return (f"| {z['n']} | {de(z['longest_mean'])} ({z['longest_min']} bis {z['longest_max']}) | {de(z['opt_k1_mean'])} | {de(z['opt_k2_mean'])} | {de(z['opt_k3_mean'])} |")


if __name__ == "__main__":
    for title, rows in (("Gitter 5x5", rows_gitter5()), ("Familien", rows_families()), ("Spannweite", rows_span()), ("Linear", rows_linear()), ("Z0", [row_z0()])):
        print("##", title)
        print("\n".join(rows))
