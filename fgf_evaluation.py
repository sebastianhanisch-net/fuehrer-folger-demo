"""Einstellungen, Rechnung für eine Instanz, eingefrorene Tabellen und die Verdikte der App (reine Funktionen: Eingabe → (Art, Text); DEMO-PLAYBOOK §12).

Jede Zahl in einem Verdikt kommt aus der Rechnung oder aus data/fgf_tables.json (Erzeuger tools/fgf_make_tables.py), nie aus dem Gedächtnis."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import fgf_analysis as AN
import fgf_constants as C
import fgf_core as K
import fgf_net as N
from fgf_rng import SplitMix64

TABLES_PATH = Path(__file__).resolve().parent / "data" / "fgf_tables.json"


def de(x: float, nd: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def pct(x: float, nd: int = 1) -> str:
    return de(x, nd) + " %"


@dataclass(frozen=True)
class Settings:
    family: str = C.FAM_G5
    k: int = C.DEFAULT_K
    cmax: int = C.DEFAULT_CMAX
    ziel: str = C.ZIEL_GEFAHR
    annahme: str = C.ANN_OPT
    seed: int = C.DEFAULT_SEED

    @property
    def fam_key(self) -> str:
        return C.FAM_KEY[self.family]

    @property
    def ziel_key(self) -> str:
        return C.ZIEL_KEY[self.ziel]


@lru_cache(maxsize=1)
def tables() -> dict:
    """Die eingefrorenen Tabellen (data/fgf_tables.json)."""
    return json.loads(TABLES_PATH.read_text(encoding="utf-8"))


def net_cell(fam_key: str, k: int) -> dict | None:
    """Tabellenzelle (Kosten 1..9, Z1) einer Familie bei Budget k, sonst None (z. B. Gitter 8×8 bei k = 3, Umgehung)."""
    return tables()["netze"].get(f"{fam_key}|k{k}")


def below_half_text() -> str:
    """Die Tabellenzellen, in denen der High-Point-Wert in weniger als der Hälfte der Instanzen unter dem Optimum liegt, je Familie: „Gitter 5×5 (k = 3), Zufallsnetz (k = 1, 2, 3)“."""
    groups: dict = {}
    for c in tables()["netze"].values():
        if c["gap_pos_pct"] < 50:
            groups.setdefault(c["family"], []).append(c["k"])
    if not groups:
        return "keine Zelle"
    return ", ".join(f"{C.FAM_SHORT[f]} (k = {', '.join(str(k) for k in sorted(ks))})" for f, ks in groups.items())


def lam_range(fam_key: str) -> str:
    """Kantenzusammenhang λ über die Tabellen-Instanzen der Familie, als Text („5“ oder „5 bis 8“); die Umgehung hat λ = 3 (von Hand)."""
    if fam_key == "umgehung":
        return "3"
    cells = [c for c in tables()["netze"].values() if c["family"] == fam_key]
    lo, hi = min(c["lam_min"] for c in cells), max(c["lam_max"] for c in cells)
    return str(lo) if lo == hi else f"{lo} bis {hi}"


def gap_range() -> tuple:
    """Kleinster und größter Anteil „High-Point-Wert zu gut“ über alle Zellen der Tabelle: ((Anteil, Familie, k), (Anteil, Familie, k))."""
    cells = [(c["gap_pos_pct"], c["family"], c["k"]) for c in tables()["netze"].values()]
    return min(cells), max(cells)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Rechnung für eine Instanz
# ---------------------------------------------------------------------------------------------------------------------------------------------

def build_instance(s: Settings) -> N.Net:
    return N.make_net(s.fam_key, s.seed, s.cmax)


def effective_k(net: N.Net, k: int) -> tuple:
    """(k_eff, λ): größtes zulässiges Budget ist Kantenzusammenhang − 1; ein größeres k wird auf k_eff gekürzt und so ausgewiesen."""
    lam = N.edge_connectivity(net)
    return min(k, lam - 1), lam


def run(s: Settings) -> dict:
    """Instanz, Vollaufzählung (falls höchstens LIVE_LIMIT Sperrungen) und Kennzahlen für das gewählte Ziel."""
    net = build_instance(s)
    k_eff, lam = effective_k(net, s.k)
    n_sets = K.count_subsets(net.E, k_eff)
    out = {"net": net, "lam": lam, "k_eff": k_eff, "n_sets": n_sets, "too_big": n_sets > C.LIVE_LIMIT, "resp": None, "ana": None, "ana_z1": None}
    if out["too_big"]:
        return out
    resp = K.enumerate_responses(net, k_eff)
    out["resp"] = resp
    out["ana"] = AN.analyse_instance(resp, k_eff, s.ziel_key)
    out["ana_z1"] = AN.analyse_instance(resp, k_eff, "Z1")
    return out


def blocked_response(net: N.Net, blocked, ziel_key: str) -> dict:
    """Antwort der Spedition auf EINE Sperrung (Menge von Straßennummern) in der Einheit des Ziels (Exposition w bzw. bei Z0 Fahrzeit c).
    Optimistisch = der für den Führer beste der zeitgleich kürzesten Wege, pessimistisch = der schlechteste."""
    sign_o, sign_p = {"Z1": (+1, -1), "Z2": (-1, +1), "Z0": (+1, +1)}[ziel_key]
    po = K.follower_path(net, set(blocked), sign_o)
    pp = K.follower_path(net, set(blocked), sign_p)
    idx = 2 if ziel_key != "Z0" else 1
    return {"path_o": po, "path_p": pp, "value_o": None if po is None else po[idx], "value_p": None if pp is None else pp[idx]}


def optimal_blockings(resp: dict, k: int, ziel_key: str, annahme: str) -> list:
    """Zeilen (Indizes in resp) aller Sperrungen mit höchstens k Straßen, die unter der Annahme optimal sind."""
    m = resp["sizes"] <= k
    Fo, Fp = AN.leader_objectives(resp, ziel_key)
    F = Fo if annahme == C.ANN_OPT else Fp
    best = F[m].min()
    return [int(i) for i in np.flatnonzero(m & (F == best))]


def pick_optimal(resp: dict, E: int, k: int, ziel_key: str, annahme: str, seed: int) -> list:
    """Eine optimale Sperrung als Liste von Straßennummern (E = Zahl der Straßen = Füllwert der Matrix); unter gleich guten bricht der Zufalls-Seed den
    Gleichstand (nie die Kantenreihenfolge)."""
    rows = optimal_blockings(resp, k, ziel_key, annahme)
    j = rows[SplitMix64(seed * 7919 + 13).below(len(rows))]
    return sorted(int(e) for e in resp["subs"][j] if e < E)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# Verdikte
# ---------------------------------------------------------------------------------------------------------------------------------------------

def _unit(ziel_key: str) -> str:
    return "Fahrzeit" if ziel_key == "Z0" else "Exposition"


def verdict_main(ziel_key: str, annahme: str, k_eff: int, blocked, resp_b: dict | None, ana: dict) -> tuple:
    """Satz zur gewählten Sperrung. resp_b = blocked_response oder None (keine Sperrung gewählt zählt als leere Sperrung)."""
    unit = _unit(ziel_key)
    sperr = "{" + ", ".join(f"e{e}" for e in sorted(blocked)) + "}" if blocked else "keine"
    if resp_b is None or resp_b["path_o"] is None:
        return "error", f"Die Sperrung {sperr} trennt Quelle und Senke; das ist bei k ≤ {k_eff} nicht möglich."
    po = resp_b["path_o"]
    if ana is None:
        opt_txt = f"Das Optimum wird bei dieser Größe nicht live berechnet (mehr als {C.LIVE_LIMIT} Sperrungen)"
    elif ziel_key == "Z0":
        opt_txt = f"Das Optimum bei k ≤ {k_eff} ist {ana['val_o']} (optimistisch und pessimistisch gleich, Konstruktion)"
    else:
        opt_txt = f"Das Optimum bei k ≤ {k_eff} ist {ana['val_o']} (optimistisch) bzw. {ana['val_p']} (pessimistisch)"
    tie = resp_b["value_o"] != resp_b["value_p"]
    wert = (f"{unit} {resp_b['value_o']} (optimistisch) bzw. {resp_b['value_p']} (pessimistisch): ein Gleichstand der Fahrzeit entscheidet" if tie
            else f"{unit} {resp_b['value_o']} (beide Annahmen gleich)")
    kind = "info"
    anfang = f"Bei der Sperrung {sperr}" if blocked else "Ohne Sperrung"
    return kind, f"{anfang} fährt die Spedition in {po[1]} Fahrzeiteinheiten; {wert}. {opt_txt}."


def verdict_highpoint(ana: dict, cell: dict | None, k_eff: int, fam_short: str) -> tuple:
    """Verdikt der High-Point-Relaxation für die Live-Instanz (nur Ziel Gefahrgut) mit Gegenlage und Basisrate aus der Tabelle."""
    lo, hi = gap_range()
    live = (f"Diese Instanz (k ≤ {k_eff}): High-Point-Wert {ana['w_hp']}, Bilevel-Optimum {ana['vo']} (optimistisch), Lücke {ana['gap']}. "
            f"{ana['plan_n']} von {ana['n_exact']} Sperrungen mit genau {k_eff} Straßen lassen einen High-Point-Weg frei (Basisrate {pct(100 * ana['plan_frac'], 0)}); "
            f"davon sind {pct(100 * ana['plan_share'], 0) if ana['plan_n'] else '–'} optimal, unter allen Sperrungen mit genau {k_eff} Straßen {pct(100 * ana['all_share'], 0)}.")
    if cell is None:
        tab = "Für diese Familie und dieses k gibt es keine Tabellenzelle."
    else:
        tab = (f"Tabelle ({fam_short}, Kosten 1..9, k = {cell['k']}, {cell['n']} Instanzen): Der Wert liegt in {pct(cell['gap_pos_pct'])} der Instanzen unter dem Optimum; "
               f"Plan-Sperrungen (Basisrate {pct(cell['plan_frac_pct'], 0)}) erreichen das Optimum im Mittel je Instanz in {pct(cell['plan_share_pct'])}, "
               f"alle Sperrungen mit genau {cell['k']} Straßen in {pct(cell['all_share_pct'])}.")
    gegen = (f"Gegenlage: je nach Familie und k liegt der Wert in {pct(lo[0])} ({C.FAM_SHORT[lo[1]]}, k = {lo[2]}) bis {pct(hi[0])} ({C.FAM_SHORT[hi[1]]}, k = {hi[2]}) "
             f"der Instanzen unter dem Optimum; in weniger als der Hälfte der Instanzen: {below_half_text()}. „Zu optimistisch“ gilt nicht überall.")
    return "info", f"{live}\n\n{tab} {gegen}"


def verdict_annahme(ana: dict, cell: dict | None, ziel_key: str, k_eff: int, fam_short: str) -> tuple:
    """Optimistisch gegen pessimistisch: Live-Instanz und Tabellenzelle; auch der Fall ‚kein Unterschied‘ liefert einen Satz."""
    if ziel_key == "Z0":
        return "info", ("Nullsumme: Das Ziel der Behörde ist das Ziel des Folgers, optimistisch und pessimistisch liefern denselben Wert (Konstruktion, nicht gemessen). "
                        "Unterschiede entstehen nur bei verschiedenen Zielen.")
    unit = "Exposition"
    if ana["verschieden"]:
        live = (f"In dieser Instanz sind die Optima verschieden: optimistisch {ana['val_o']}, pessimistisch {ana['val_p']} ({unit}); "
                f"die Wahl unter {ana['nopt']} gleich guten Sperrungen kostet pessimistisch im Mittel einen Regret von {de(ana['regret'], 2)}.")
    else:
        live = (f"In dieser Instanz sind beide Optima gleich ({ana['val_o']} {unit}); unter den {ana['nopt']} optimistisch optimalen Sperrungen beträgt der mittlere Regret "
                f"{de(ana['regret'], 2)}.")
    if cell is None:
        return "info", live
    tab = (f" Tabelle ({fam_short}, Kosten 1..9, k = {cell['k']}, {cell['n']} Instanzen, Ziel Gefahrgut): In {pct(cell['verschieden_pct'])} der Instanzen sind die Optima verschieden "
           f"(mittlerer Unterschied {de(cell['diff_mean'], 2)}), der mittlere Regret beträgt {de(cell['regret_mean'], 2)}.")
    return "info", live + tab


def span_row(cell: dict) -> tuple:
    return cell["cmax"], cell["Z1"]["verschieden_pct"], cell["Z2"]["verschieden_pct"], cell["Z0"]["verschieden_pct"]


def verdict_spannweite(span: dict) -> tuple:
    """Satz aus der Spannweitenreihe (Gitter 5×5, k = 2); ohne Schwelle, Reihenfolge fallend (Test). Der Fall 0 von n nennt die Dreierregel."""
    cells = [span[f"c{c}"] for c in C.CMAX_VALUES]
    n = cells[0]["n"]
    teile = ", ".join(f"{pct(c['Z1']['verschieden_pct'], 1)} (1..{c['cmax']})" for c in cells)
    last = cells[-1]["Z1"]["verschieden_pct"]
    schluss = f"; bei 1..{cells[-1]['cmax']} waren es {round(last * n / 100)} von {n} Instanzen" + (f", also mit etwa 95 % Sicherheit höchstens etwa {pct(300 / n, 1)} (Dreierregel)" if last == 0 else "")
    ctl = span["x100"]["Z1"]["verschieden_pct"]
    base = span["c9"]["Z1"]["verschieden_pct"]
    kontrolle = (f"Alle Fahrzeiten mal 100 (Kosten 1..9): {pct(ctl)}, derselbe Wert wie ohne Faktor: Die Spannweite zufälliger Fahrzeiten wirkt, die Skala nicht."
                 if ctl == base else f"Alle Fahrzeiten mal 100 (Kosten 1..9): {pct(ctl)} gegen {pct(base)} ohne Faktor: die Skala wirkt hier mit.")
    reg = [(c["Z1"]["regret_mean"], c["cmax"]) for c in cells]
    peak = max(reg)
    regret = (f"Der Regret (Mittel je Instanz, Einheit Exposition) beträgt {de(reg[0][0], 2)} bei 1..{reg[0][1]}, erreicht seinen Höchstwert {de(peak[0], 2)} bei 1..{peak[1]} "
              f"und liegt bei 1..{reg[-1][1]} bei {de(reg[-1][0], 2)}: er fällt nicht von Anfang an, sondern erst hinter dem Höchstwert.") if peak[1] != reg[0][1] else (
              f"Der Regret (Mittel je Instanz, Einheit Exposition) beträgt {de(reg[0][0], 2)} bei 1..{reg[0][1]} und {de(reg[-1][0], 2)} bei 1..{reg[-1][1]}.")
    return "info", (f"Anteil der Instanzen mit verschiedenen Optima (Ziel Gefahrgut, Gitter 5×5, k = 2, {n} Instanzen je Spannweite): {teile}{schluss}. {regret} {kontrolle}")


def verdict_nullsumme(z0: dict, cell_gap_min: tuple) -> tuple:
    """Nullsumme und die Hoch-Punkt-Behauptung: der High-Point-Wert ist hier trivial der längste Weg."""
    return "info", (f"Nullsumme, Gitter 5×5, Kosten 1..9, {z0['n']} Instanzen: Der High-Point-Wert (längster einfacher Weg, Führer wählt Sperrung und Weg zugleich) liegt im Mittel bei {de(z0['longest_mean'])} "
                    f"(kleinster {z0['longest_min']}, größter {z0['longest_max']}), das Optimum (größte erzwingbare Fahrzeit) bei k = 1 bis 3 im Mittel bei "
                    f"{de(z0['opt_k1_mean'])} / {de(z0['opt_k2_mean'])} / {de(z0['opt_k3_mean'])}: eine triviale obere Schranke, kein Plan. "
                    f"Gegenlage bei Gefahrgut: Der Wert kann auch richtig liegen (kleinster Anteil „zu gut“ {pct(cell_gap_min[0])}, {C.FAM_SHORT[cell_gap_min[1]]}, k = {cell_gap_min[2]}).")


def verdict_linear(live: dict, cell: dict) -> tuple:
    """Lineares Mini-Beispiel: High-Point-Wert gegen Bilevel-Optimum, live und aus der Tabelle (frange = 9)."""
    return "info", (f"Diese Instanz: High-Point-Wert {de(live['vh'])}, Bilevel-Optimum {de(live['vo'])} (optimistisch), Lücke {de(live['gap'])}; "
                    f"von {live['n_hp']} High-Point-optimalen Führerentscheidungen sind {round(live['hp_share'] * live['n_hp'])} bilevel-optimal. "
                    f"Tabelle ({cell['n']} Instanzen, Folgerkosten bis {cell['frange']}): Der Wert liegt in {pct(cell['gap_pos_pct'])} der Instanzen unter dem Optimum, "
                    f"im Mittel je Instanz sind {pct(cell['hp_share_pct'])} der High-Point-optimalen Entscheidungen bilevel-optimal; in {pct(100 - cell['hp_any_pct'])} der Instanzen ist keine es.")
