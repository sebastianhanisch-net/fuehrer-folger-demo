"""Führer und Folger – wenn der Gegenspieler optimal reagiert: interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Behörde (Führer) sperrt höchstens k Straßen, eine Spedition (Folger) fährt den zeitkürzesten Weg im Rest. Alle Daten sind erfunden.
Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import time

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import pandas as pd
import streamlit as st

import fgf_analysis as AN
import fgf_constants as C
import fgf_core as K
import fgf_evaluation as EV
import fgf_linear as LIN
import fgf_net as N
from fgf_evaluation import Settings, de, pct
from fgf_layout import dunkles_design, kopf_css
from fgf_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from fgf_visualization import build_gap_bars, build_net, build_plan_bars, build_span_chart

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Führer und Folger – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _run(settings):
    return EV.run(settings)


@st.cache_data(show_spinner=False)
def _span_live(cmax: int, n: int):
    """Live nachgerechnete Spannweite: Gitter 5×5, k = 2, n Instanzen aus den Live-Zufalls-Seeds (getrennt von den Tabellen-Seeds)."""
    t0 = time.perf_counter()
    rows = {z: [] for z in ("Z1", "Z2", "Z0")}
    for i in range(n):
        net = N.make_net("gitter5", C.LIVE_SEED0 + i, cmax)
        resp = K.enumerate_responses(net, 2)
        for z in rows:
            rows[z].append(AN.analyse_instance(resp, 2, z))
    return {z: AN.aggregate(r, z)["verschieden_pct"] for z, r in rows.items()} | {"seconds": time.perf_counter() - t0, "n": n, "cmax": cmax}


@st.cache_data(show_spinner=False)
def _linear_live(frange: int, n: int):
    rows = [r for r in (LIN.analyse_linear(LIN.gen_instance(C.LIVE_SEED0 + i, frange)) for i in range(n)) if r]
    return LIN.aggregate_linear(rows)


def _settings() -> Settings:
    ss = st.session_state
    return Settings(ss["family_select"], int(ss["k_slider"]), int(ss["cmax_slider"]), ss["ziel_radio"], ss["annahme_radio"], int(ss["seed_input"]))


def _show_verdict(kind_text):
    kind, text = kind_text
    getattr(st, kind)(text)


def _best_blocking(key, s: Settings):
    """Knopf „beste Sperrung zeigen“: eine optimale Sperrung unter der gewählten Annahme (unter gleich guten bricht der Zufalls-Seed den Gleichstand)."""
    res = _run(s)
    if res["resp"] is not None:
        st.session_state[key] = EV.pick_optimal(res["resp"], res["net"].E, res["k_eff"], s.ziel_key, s.annahme, s.seed)


def _clear_blocking(key):
    st.session_state[key] = []


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in fgf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚦 Führer und Folger – wenn der Gegenspieler optimal reagiert")
st.markdown(
    """
**Eine Behörde sperrt Straßen, eine Spedition fährt trotzdem ihren schnellsten Weg.** Das ist ein **Bilevel-Problem** (zwei Ebenen): Der **Führer** (die Behörde) entscheidet zuerst,
der **Folger** (die Spedition) reagiert und löst dabei sein eigenes Optimierungsproblem, den kürzesten Weg. Die Demo zählt **alle Sperrungen** durch und zeigt, wo die einfache
**High-Point-Relaxation** (die Behörde wählt Sperrung und Weg zugleich) danebenliegt und was die **Annahme beim Gleichstand** (der Folger hilft oder schadet) ändert.
Alle Daten sind erfunden; das Beispiel stammt aus Logistik und Verkehr und ist keine Beratung.

Weiter unten: **🔬 Experimente** mit Verdikt, **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fuehrer-folger-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Behörde (der **Führer**) sperrt vorab einige Straßen, danach fährt eine Spedition (der **Folger**) den zeitkürzesten Weg im Rest. Die Behörde wünscht sich einen Weg, der an wenigen Menschen vorbeiführt, kann aber nur sperren, nicht lenken. Das heißt **Bilevel-Optimierung**: zwei Ebenen, die zweite reagiert auf die erste.

Plant man so, als dürfe die Behörde Sperrung und Weg zugleich wählen (**High-Point-Relaxation**), verspricht die Rechnung eine geringere Belastung, als erreichbar ist. Wie oft das vorkommt, hängt vom Netz ab. Ist eine Sperrung, die diesen Wunschweg freilässt, öfter bestmöglich als eine beliebige? Das zeigt erst der Vergleich mit allen Sperrungen. Dazu gehört die **Basisrate**, der Anteil solcher Sperrungen an allen: Ist sie hoch, kann sich der Plan kaum vom Rest abheben. Bei gleich schnellen Wegen entscheidet die Annahme, ob der Folger hilft (optimistisch) oder schadet (pessimistisch).

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/fuehrer-folger-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Führer und Folger", expanded=True):
    um_net = N.umgehung_net()
    hand_rows = []
    for blocked in ((), (0,), (0, 1), (0, 2), (0, 3)):
        r = EV.blocked_response(um_net, blocked, "Z1")
        po, pp = r["path_o"], r["path_p"]
        hand_rows.append({"Sperrung": "{" + ", ".join(f"e{e}" for e in blocked) + "}" if blocked else "keine", "Fahrzeit der Spedition": po[1],
                          "Exposition, Folger hilft (optimistisch)": po[2], "Exposition, Folger schadet (pessimistisch)": pp[2]})
    h = {row["Sperrung"]: row for row in hand_rows}
    st.markdown(
        f"""
1. **Das Netz:** Jede Straße hat eine **Fahrzeit c** und eine **Gefahrgut-Exposition w** (Menschen entlang der Strecke, Einheiten 1..9). Die Behörde (Führer) will, dass die Spedition (Folger) einen Weg mit kleiner Exposition fährt.
2. **Der Führer** sperrt vorab höchstens **k Straßen** für Gefahrgut. Die Spedition fährt danach den **zeitkürzesten Weg** im Rest (ihr eigenes Optimierungsproblem); die Behörde kann nur sperren, nicht lenken.
3. **Gleichstand:** Gibt es mehrere gleich schnelle Wege, entscheidet die **Annahme**: *optimistisch* (strong Stackelberg: der Folger wählt den für die Behörde besten) oder *pessimistisch* (weak Stackelberg: den schlechtesten). Nie nach Kantenreihenfolge.
4. **Wahrheit:** Die Demo probiert **alle** Sperrungen mit höchstens k Straßen aus (Vollaufzählung, exakt, ganzzahlig; kein MILP). Die **High-Point-Relaxation** lässt die Behörde Sperrung **und** Weg zugleich wählen: ihr Wert ist eine untere Schranke, aber kein Plan.

**Handbeispiel „Umgehung“** (vier Orte, sechs Straßen, von Hand nachrechenbar; Fahrzeit c / Exposition w: e0 s–t 3/7, e1 s–a 3/3, e2 a–t 1/2, e3 s–b 4/1, e4 b–t 2/1, e5 a–b 1/1): Ohne Sperrung fährt die Spedition die direkte Straße e0 (Exposition {h['keine']['Exposition, Folger hilft (optimistisch)']}).
Sperrt die Behörde nur e0, fährt sie über a (Exposition {h['{e0}']['Exposition, Folger hilft (optimistisch)']}). Mit e0 und e1 gesperrt bleiben zwei gleich schnelle Wege (Fahrzeit {h['{e0, e1}']['Fahrzeit der Spedition']}): Die Exposition ist {h['{e0, e1}']['Exposition, Folger hilft (optimistisch)']} (optimistisch) oder {h['{e0, e1}']['Exposition, Folger schadet (pessimistisch)']} (pessimistisch).
        """
    )
    st.dataframe(pd.DataFrame(hand_rows), hide_index=True, width="stretch")
    st.caption("Alle Zeilen live berechnet (Dijkstra mit lexikographischen Gewichten); die vollständige Tabelle der 22 Sperrungen steht in tests/test_algorithm.py, von Hand gerechnet.")

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Netz**")
    family = st.selectbox("Netzfamilie", C.FAMILIES, key="family_select", help="Jede Familie nennt ihre Straßenzahl; Zahlen verschiedener Familien werden nie unter demselben Namen verglichen.")
    fixed_net = family == C.FAM_UMGEHUNG
    cmax = st.select_slider("Fahrzeiten 1..cmax", options=list(C.CMAX_VALUES), key="cmax_slider", disabled=fixed_net,
                            help="Spannweite der zufälligen Fahrzeiten (ganzzahlig). Beim Handbeispiel sind alle Zahlen fest.")
    st.markdown("**Behörde (Führer)**")
    k = st.slider("Budget k (höchstens k Straßen sperren)", *bounds("k_slider"), key="k_slider", help="Wird auf Kantenzusammenhang − 1 gekürzt, damit die Spedition nie abgeschnitten wird.")
    ziel = st.radio("Ziel der Behörde", C.ZIELE, key="ziel_radio",
                    help="Gefahrgut: kleine Exposition. Störung: große Exposition (Worst Case, etwa eine Baustelle, die ungünstig liegt). Nullsumme: die Fahrzeit der Spedition maximieren.")
    st.markdown("**Spedition (Folger)**")
    annahme = st.radio("Verhalten bei Gleichstand", C.ANNAHMEN, key="annahme_radio", disabled=ziel == C.ZIEL_NULL,
                       help="Bei der Nullsumme ohne Wirkung: das Ziel der Behörde ist das Ziel des Folgers (Konstruktion).")
    st.markdown("**Instanz**")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1, disabled=fixed_net)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed, disabled=fixed_net)

sync_query_params({"family_select": family, "k_slider": int(k), "cmax_slider": int(cmax), "ziel_radio": ziel, "annahme_radio": annahme, "seed_input": int(seed)})

s = Settings(family, int(k), int(cmax), ziel, annahme, int(seed))
fam_key, ziel_key = s.fam_key, s.ziel_key
fam_short = C.FAM_SHORT[fam_key]
net0 = EV.build_instance(s)
k_eff_pre, lam_pre = EV.effective_k(net0, s.k)
n_sets_pre = K.count_subsets(net0.E, k_eff_pre)
with st.spinner(f"Vollaufzählung aller {n_sets_pre} Sperrungen (Zeit: lokal unter einer Sekunde gemessen, Cloud-Zeit nicht gemessen) …"):
    res = _run(s)
net, k_eff, lam, ana, ana_z1, resp = res["net"], res["k_eff"], res["lam"], res["ana"], res["ana_z1"], res["resp"]
unit = "Fahrzeit" if ziel_key == "Z0" else "Exposition"

# --- Hauptansicht --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Eine Behörde, eine Spedition")
st.caption(
    f"{family}: {net.E} sperrbare Straßen, Kantenzusammenhang λ = {lam}; Fahrzeit 1..{s.cmax if not fixed_net else 'fest'}, Exposition 1..{C.W_MAX}. "
    + (f"Gewähltes k = {s.k} ist größer als λ − 1 = {lam - 1}: gerechnet wird mit k = {k_eff}, damit keine Sperrung die Spedition abschneidet. " if s.k > k_eff else "")
    + f"Sperrungen mit höchstens {k_eff} Straßen: {n_sets_pre}."
)
if res["too_big"]:
    st.warning(
        f"Mit k = {k_eff} gibt es {n_sets_pre} Sperrungen, mehr als die Grenze von {C.LIVE_LIMIT} für die Live-Aufzählung. Sie können Straßen sperren und die Antwort der Spedition sehen; "
        "Optimum, High-Point-Lücke und Plan-Kennzahlen werden hier nicht live berechnet, die eingefrorenen Tabellen unten gelten weiter."
    )
key = f"sperrung_{fam_key}_{k_eff}_{s.seed}_{s.cmax}"
if key in st.session_state:
    st.session_state[key] = [e for e in st.session_state[key] if e < net.E][:k_eff]


def _edge_label(e):
    u, v, c, w = net.edges[e]
    return f"e{e}: {N.node_name(net, u)}–{N.node_name(net, v)}  (c {c}, w {w})"


blocked = st.multiselect(f"Straßen sperren (höchstens {k_eff})", list(range(net.E)), format_func=_edge_label, key=key, max_selections=k_eff,
                         help="Die Nummer e steht auch im Bild an jeder Straße. Unter dem Bild zeigt sich, was die Spedition tut.")
bcol1, bcol2, _ = st.columns([2, 2, 3])
bcol1.button("🔎 Eine beste Sperrung zeigen", on_click=_best_blocking, args=(key, s), disabled=resp is None, key="best_btn",
             help="Eine optimale Sperrung unter der gewählten Annahme; unter gleich guten bricht der Zufalls-Seed den Gleichstand.")
bcol2.button("Sperrung leeren", on_click=_clear_blocking, args=(key,), key="clear_btn")

resp_b = EV.blocked_response(net, set(blocked), ziel_key)
path_show = resp_b["path_o"] if annahme == C.ANN_OPT or ziel_key == "Z0" else resp_b["path_p"]
hp_path = K.follower_path(net, set(), +1, primary="w") if ziel_key == "Z1" else None
m1, m2, m3 = st.columns(3)
m1.metric("Fahrzeit der Spedition", f"{path_show[1]}" if path_show else "–")
m2.metric(f"{unit} auf diesem Weg", f"{path_show[1] if ziel_key == 'Z0' and path_show else (path_show[2] if path_show else '–')}",
          delta=f"optimistisch {resp_b['value_o']} / pessimistisch {resp_b['value_p']}" if ziel_key != "Z0" else "beide Annahmen gleich", delta_color="off")
m3.metric(f"Optimum der Behörde (k ≤ {k_eff})", f"{ana['val_o'] if annahme == C.ANN_OPT or ziel_key == 'Z0' else ana['val_p']}" if ana else "nicht live",
          delta="bei dieser Annahme" if ana else None, delta_color="off")
st.plotly_chart(build_net(net, blocked, path_show[0] if path_show else (), hp_path[0] if hp_path else (), labels=net.E <= 45), width="stretch", key="net_chart")
st.caption("Grün: Weg der Spedition (nach der gewählten Annahme), rot gestrichelt: gesperrt" + (", blau gepunktet: High-Point-Weg (kleinste Exposition aller Wege, ohne Rücksicht auf die Spedition)." if ziel_key == "Z1" else ".")
           + " An jeder Straße stehen Nummer e und Fahrzeit/Exposition (c/w); die Zuführungen von s und zu t sind nicht sperrbar.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was fährt die Spedition, und was kostet es die Behörde, das zu ignorieren?")
_show_verdict(EV.verdict_main(ziel_key, annahme, k_eff, blocked, resp_b, ana))

with st.expander("📋 Netzfamilien dieser Demo", expanded=False):
    fam_rows = [
        {"Familie": C.FAM_UMGEHUNG, "Knoten": "4", "Sperrbare Straßen": 6, "Fahrzeit c": "fest 1..4", "Exposition w": "fest 1..7", "Quelle und Senke": "s und t, direkt", "Kantenzusammenhang λ": "3"},
        {"Familie": C.FAM_G5, "Knoten": "25 + s, t", "Sperrbare Straßen": 40, "Fahrzeit c": "1..cmax", "Exposition w": "1..9", "Quelle und Senke": "s speist die linke, die rechte Spalte speist t", "Kantenzusammenhang λ": "5"},
        {"Familie": C.FAM_G6, "Knoten": "36 + s, t", "Sperrbare Straßen": 60, "Fahrzeit c": "1..cmax", "Exposition w": "1..9", "Quelle und Senke": "wie Gitter 5×5", "Kantenzusammenhang λ": "6"},
        {"Familie": C.FAM_G8, "Knoten": "64 + s, t", "Sperrbare Straßen": 112, "Fahrzeit c": "1..cmax", "Exposition w": "1..9", "Quelle und Senke": "wie Gitter 5×5", "Kantenzusammenhang λ": "8"},
        {"Familie": C.FAM_HUB, "Knoten": "4 Hubs + 8 Terminals + s, t", "Sperrbare Straßen": 22, "Fahrzeit c": "Hub–Hub 1..max(1, cmax // 3), Terminal–Hub 1..cmax", "Exposition w": "1..9",
         "Quelle und Senke": "s speist 4 Terminals, die anderen 4 speisen t", "Kantenzusammenhang λ": "8"},
        {"Familie": C.FAM_ZUFALL, "Knoten": "12", "Sperrbare Straßen": 30, "Fahrzeit c": "1..cmax", "Exposition w": "1..9",
         "Quelle und Senke": "erstes von höchstens 40 Zufallspaaren mit λ ≥ 5, sonst das beste", "Kantenzusammenhang λ": "5 bis 6 in den Tabellen-Instanzen"},
    ]
    for row_, fk_ in zip(fam_rows, C.FAM_KEY.values()):
        row_["Kantenzusammenhang λ"] = EV.lam_range(fk_)
    st.dataframe(pd.DataFrame(fam_rows), hide_index=True, width="stretch")
    st.caption("λ als Spanne über die Tabellen-Instanzen (data/fgf_tables.json); das gewählte k wird auf λ − 1 der gerade gezeigten Instanz gekürzt. Hub-Zahlen und Zufallsnetz-Zahlen gelten nur für diese Familien; andere Demos der Reihe benutzen eigene Netze unter denselben Namen.")

st.markdown("---")

# --- Experiment: High-Point-Relaxation -------------------------------------------------------------------------------------------------------

st.subheader("🔬 High-Point-Relaxation: der Wert und der Plan")
st.markdown(
    "Die **High-Point-Relaxation** (englisch High-Point-Relaxation, in deutschen Texten auch Hochpunkt-Relaxation) lässt die Behörde Sperrung **und** Weg zugleich wählen. Ihr Wert ist die kleinste Exposition aller Wege "
    "und damit eine **untere Schranke** des echten Optimums; die **Lücke** ist Optimum minus High-Point-Wert (Einheit Exposition). Eine **Plan-Sperrung** hat genau k Straßen und lässt einen High-Point-Weg frei. "
    "Eine Zahl wie „Plan-Sperrungen sind in x % optimal“ sagt erst mit der **Basisrate** etwas: wie viele aller Sperrungen mit genau k Straßen Plan-Sperrungen sind und wie viele von **allen** optimal sind."
)
if ana_z1 is None:
    st.info("Für diese Größe ist die Live-Rechnung gesperrt (siehe oben); die Tabelle unten gilt für die Netzfamilien mit Kosten 1..9.")
else:
    a1 = ana_z1
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("High-Point-Wert (Exposition)", a1["w_hp"])
    c2.metric(f"Bilevel-Optimum, k ≤ {k_eff} (optimistisch)", a1["vo"])
    c3.metric("Lücke", a1["gap"])
    c4.metric(f"Plan-Sperrungen (von {a1['n_exact']})", a1["plan_n"], delta=f"Basisrate {pct(100 * a1['plan_frac'], 0)}", delta_color="off")
    cell = EV.net_cell(fam_key, k_eff) if s.cmax == C.DEFAULT_CMAX and not fixed_net else None
    _show_verdict(EV.verdict_highpoint(a1, cell, k_eff, fam_short))
    st.caption("Live für die Instanz aus der Seitenleiste (Ziel Gefahrgut, unabhängig vom gewählten Ziel). Die Tabellenzelle gilt nur bei Fahrzeiten 1..9; sonst steht dort „keine Tabellenzelle“.")
nets_tab = EV.tables()["netze"]
tab_rows = []
for key_, c in nets_tab.items():
    tab_rows.append({"Familie": C.FAM_SHORT[c["family"]], "k": c["k"], "Instanzen n": c["n"], "Wert zu gut (% der Instanzen)": c["gap_pos_pct"], "mittlere Lücke": c["gap_mean"],
                     "Plan-Basisrate (%)": c["plan_frac_pct"], "Plan optimal (%)": c["plan_share_pct"], "alle Sperrungen optimal (%)": c["all_share_pct"], "Plan optimal, mindestens eine (% der Instanzen)": c["plan_any_pct"],
                     "treffen den High-Point-Weg, optimal (%)": c["nonplan_share_pct"]})
pct_cfg = {c: st.column_config.NumberColumn(format="%.1f %%") for c in ("Wert zu gut (% der Instanzen)", "Plan-Basisrate (%)", "Plan optimal (%)", "alle Sperrungen optimal (%)",
                                                                       "Plan optimal, mindestens eine (% der Instanzen)", "treffen den High-Point-Weg, optimal (%)")}
pct_cfg["mittlere Lücke"] = st.column_config.NumberColumn(format="%.2f")
st.dataframe(pd.DataFrame(tab_rows), hide_index=True, width="stretch", column_config=pct_cfg)
st.caption("Eingefroren (data/fgf_tables.json, Erzeuger tools/fgf_make_tables.py --check): Ziel Gefahrgut, optimistisch, Fahrzeiten 1..9, Exposition 1..9, Zufalls-Seeds ab "
           f"{C.TABLE_SEED0}. Anteile sind „Anteil der Instanzen“; „Plan optimal“ und „alle Sperrungen optimal“ sind Mittel je Instanz über den Anteil der Sperrungen mit genau k Straßen, deren optimistischer Wert das Optimum ist.")
col_a, col_b = st.columns(2)
fam_rows_k = [(c["k"], c["plan_share_pct"], c["all_share_pct"], c["nonplan_share_pct"]) for c in nets_tab.values() if c["family"] == (fam_key if f"{fam_key}|k1" in nets_tab else "gitter5")]
col_a.plotly_chart(build_plan_bars(sorted(fam_rows_k)), width="stretch", key="plan_chart")
col_a.caption(f"{C.FAM_SHORT[fam_key if f'{fam_key}|k1' in nets_tab else 'gitter5']}: Anteil bilevel-optimal bei Plan-Sperrungen, bei allen Sperrungen mit genau k Straßen und bei denen, die den High-Point-Weg treffen.")
gap_cells = [(C.FAM_SHORT[c["family"]], c["k"], c["gap_pos_pct"], c["n"]) for c in nets_tab.values()]
col_b.plotly_chart(build_gap_bars(gap_cells), width="stretch", key="gap_chart")
col_b.caption("Anteil der Instanzen, in denen der High-Point-Wert unter dem Optimum liegt (je Familie und k): die Gegenlage steht im Verdikt.")

st.markdown("---")

# --- Experiment: optimistisch gegen pessimistisch -----------------------------------------------------------------------------------------------

st.subheader("🔬 Optimistisch gegen pessimistisch: was der Gleichstand kostet")
st.markdown(
    "Bei zeitgleich kürzesten Wegen wählt der Folger **optimistisch** den besten und **pessimistisch** den schlechtesten für die Behörde. **Regret** (eigene Kennzahl dieser Demo): Mittel über alle optimistisch optimalen Sperrungen "
    "von (pessimistischer Wert minus pessimistisches Optimum), also was die Wahl unter gleich guten Sperrungen kostet, wenn der Folger doch ungünstig fährt."
)
if ana is not None:
    c1, c2, c3 = st.columns(3)
    c1.metric(f"Optimum optimistisch ({unit})", ana["val_o"])
    c2.metric(f"Optimum pessimistisch ({unit})", ana["val_p"])
    c3.metric("Regret (Mittel)", de(ana["regret"], 2), delta=f"{ana['nopt']} optimistisch optimale Sperrungen", delta_color="off")
    cell3 = EV.net_cell(fam_key, k_eff) if s.cmax == C.DEFAULT_CMAX and not fixed_net else None
    _show_verdict(EV.verdict_annahme(ana, cell3, ziel_key, k_eff, fam_short))
    rows_opt = EV.optimal_blockings(resp, k_eff, ziel_key, C.ANN_OPT)[:10]
    Fo, Fp = AN.leader_objectives(resp, ziel_key)
    opt_tab = [{"Sperrung": "{" + ", ".join(f"e{int(e)}" for e in resp["subs"][j] if e < net.E) + "}" if resp["sizes"][j] else "keine", f"{unit} optimistisch": abs(int(Fo[j])),
                f"{unit} pessimistisch": abs(int(Fp[j])), "Regret": int(Fp[j]) - ana["vp"]} for j in rows_opt]
    st.dataframe(pd.DataFrame(opt_tab), hide_index=True, width="stretch")
    st.caption(f"Die ersten {len(opt_tab)} von {ana['nopt']} optimistisch optimalen Sperrungen dieser Instanz (nach Größe und Nummer geordnet, nur zur Anzeige; kein Gleichstand wird so entschieden).")
else:
    st.info("Für diese Größe ist die Live-Rechnung gesperrt; die eingefrorene Tabelle oben zeigt die Anteile je Familie.")

st.markdown("---")

# --- Experiment: Kostenspannweite -----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Kostenspannweite als Regler: wann zählt der Gleichstand?")
st.markdown(
    "Gleichstände entstehen, wenn viele Wege dieselbe Fahrzeit haben. Das hängt an der **Spannweite** der zufälligen Fahrzeiten (1..cmax), nicht an ihrer Skala: Alle Fahrzeiten mal 100 ändern keinen Gleichstand (Kontrollversuch unten)."
)
span = EV.tables()["spannweite"]
st.plotly_chart(build_span_chart(span), width="stretch", key="span_chart")
_show_verdict(EV.verdict_spannweite(span))
st.caption(f"Eingefroren: Gitter 5×5, k = 2, {span['c9']['n']} Instanzen je Spannweite, Zufalls-Seeds ab {C.TABLE_SEED0}; Gefahrgut, Störung und Nullsumme (Nullkurve: Konstruktion, nicht gemessen).")
if st.button(f"▶ Spannweite 1..{s.cmax} live nachrechnen ({C.LIVE_INSTANCES} Instanzen, Zufalls-Seeds ab {C.LIVE_SEED0})", key="span_live_btn",
             help="Gitter 5×5, k = 2; dauert lokal etwa 1 bis 2 Sekunden gemessen, Cloud-Zeit nicht gemessen. Die Zufalls-Seeds sind von denen der Tabelle verschieden."):
    with st.spinner(f"{C.LIVE_INSTANCES} Instanzen mit je 821 Sperrungen …"):
        st.session_state["span_live_result"] = _span_live(s.cmax, C.LIVE_INSTANCES)
live_res = st.session_state.get("span_live_result")
if live_res:
    tab_c = span.get(f"c{live_res['cmax']}")
    tab_txt = f" Tabelle bei gleicher Spannweite ({tab_c['n']} Instanzen, andere Zufalls-Seeds): {pct(tab_c['Z1']['verschieden_pct'])}." if tab_c else ""
    st.success(f"Live, Kosten 1..{live_res['cmax']}, {live_res['n']} Instanzen: Anteil der Instanzen mit verschiedenen Optima bei Gefahrgut {pct(live_res['Z1'])}, bei Störung {pct(live_res['Z2'])}, "
               f"bei Nullsumme {pct(live_res['Z0'])}.{tab_txt} Rechenzeit dieses Laufs {de(live_res['seconds'])} s (nicht reproduzierbar, nicht in den Tests).")

st.markdown("---")

# --- Experiment: Gegenlage und Falle -------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Gegenlage und Falle: Nullsumme und die Behauptung „High-Point ist immer zu gut“")
st.markdown(
    "**Nullsumme:** Maximiert die Behörde die Fahrzeit der Spedition, ist ihr Ziel das Ziel des Folgers: optimistisch und pessimistisch geben **denselben** Zielwert, das folgt aus der Definition und wird hier live nachgewiesen. "
    "Die High-Point-Relaxation ist dort der **längste einfache Weg** (die Behörde wählt Weg und Sperrung zugleich): eine triviale obere Schranke. **Falle:** „Der High-Point-Wert ist immer zu gut“ stimmt nicht in jeder Familie."
)
if resp is not None:
    a0 = AN.analyse_instance(resp, k_eff, "Z0")
    st.metric(f"Nullsumme, diese Instanz, k ≤ {k_eff}: größte erzwingbare Fahrzeit", a0["val_o"],
              delta="optimistisch = pessimistisch" if a0["val_o"] == a0["val_p"] else "FEHLER: ungleich", delta_color="off")
z0 = EV.tables()["z0hp"]
(lo_cell, hi_cell) = EV.gap_range()
_show_verdict(EV.verdict_nullsumme(z0, lo_cell))
st.caption(f"Eingefroren: Gitter 5×5, Kosten 1..9, {z0['n']} Instanzen, Zufalls-Seeds ab {C.TABLE_SEED0}. Der längste Weg ist ein einfacher Weg von s nach t (Tiefensuche über alle einfachen Wege).")

st.markdown("---")

# --- Experiment: lineares Mini-Beispiel -----------------------------------------------------------------------------------------------------------

st.subheader("🔬 Ohne Netz: die High-Point-Relaxation im linearen Bilevel-Problem")
st.markdown(
    "Dasselbe Muster ohne Straßen: Der Führer wählt drei **ganzzahlige** Größen x ∈ {0..4}, der Folger löst darauf ein **lineares Programm** (3 stetige Variablen, 4 Zeilen, Kosten f). "
    "**Handbeispiel:** Folger min −y unter y ≤ 6 − x, y ≥ 0 (er fährt so viel wie möglich), Führer min 2x + y. Dann ist y = 6 − x, der Führerwert x + 6, das Bilevel-Optimum **6** bei x = 0; "
    "der High-Point-Wert ist **0** (x = 0, y = 0). Lücke 6, und doch ist x = 0 auch bilevel-optimal: der Wert ist falsch, der Plan trifft."
)
hand = LIN.analyse_linear(LIN.hand_instance())
fr_choice = st.select_slider("Folgerkosten bis (Spannweite von f)", options=[1, 3, 9, 99, 999], value=9, key="lin_frange")
lin_seed = st.number_input("Zufalls-Seed der Beispielinstanz", 0, C.SEED_MAX, C.LIVE_SEED0, key="lin_seed", step=1)
lin_inst = LIN.analyse_linear(LIN.gen_instance(int(lin_seed), int(fr_choice)))
lin_cell = EV.tables()["linear"][f"f{fr_choice}"]
if lin_inst is None:
    st.info("Für diesen Zufalls-Seed ist kein x zulässig; bitte einen anderen wählen.")
else:
    _show_verdict(EV.verdict_linear(lin_inst, lin_cell))
live100 = _linear_live(int(fr_choice), C.LIVE_INSTANCES)
st.caption(f"Handbeispiel live: High-Point-Wert {de(hand['vh'], 0)}, Bilevel-Optimum {de(hand['vo'], 0)}, Lücke {de(hand['gap'], 0)}. Live über {live100['n']} Instanzen (Zufalls-Seeds ab {C.LIVE_SEED0}, Folgerkosten bis {fr_choice}): "
           f"Wert zu gut in {pct(live100['gap_pos_pct'])}. Eingefroren: {lin_cell['n']} Instanzen, Zufalls-Seeds ab {C.LINEAR_SEED0}. Gilt für diese Familie (ganzzahliger Führer, stetiger linearer Folger, x nur rechts), nicht für Netze.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

gl, gh = EV.gap_range()
sp_c9 = span["c9"]
cnt = [K.count_subsets(40, i) for i in (1, 2, 3, 4)]
st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Die Spedition fährt streng den zeitkürzesten Weg** | Echte Fahrer weichen aus, verteilen sich auf Wege oder wägen Kosten ab: nicht gemessen. | maut-setzen-demo (Preise statt Sperrungen) |
| **Fahrzeit c und Exposition w sind unabhängig und zufällig** | Ob eine Korrelation (kurze Wege durch Wohngebiete) die Anteile ändert, ist nicht gemessen. | – |
| **Wahrheit durch Aufzählung aller Sperrungen mit höchstens k Straßen** | Die Zahl der Sperrungen wächst schnell: Gitter 5×5 bei k = 1, 2, 3, 4: {cnt[0]} / {cnt[1]} / {cnt[2]} / {cnt[3]}; live nur bis {C.LIVE_LIMIT}. | einebenen-umformung-demo (aus zwei Ebenen eine machen) |
| **Der High-Point-Wert ist zu gut** | Gilt nicht überall: Anteil der Instanzen mit zu gutem Wert je Zelle von {pct(gl[0])} ({C.FAM_SHORT[gl[1]]}, k = {gl[2]}) bis {pct(gh[0])} ({C.FAM_SHORT[gh[1]]}, k = {gh[2]}). | – |
| **Die Annahme beim Gleichstand ändert das Optimum** | Bei Fahrzeiten 1..1000 war es in {round(span['c1000']['Z1']['verschieden_pct'] * span['c1000']['n'] / 100)} von {span['c1000']['n']} Instanzen so (Gitter 5×5, k = 2); bei Fahrzeiten 1..9 in {pct(sp_c9['Z1']['verschieden_pct'])}. | – |
| **k ist kleiner als der Kantenzusammenhang** | Bei k ≥ λ kann die Behörde die Spedition abschneiden; die Demo kürzt k und sagt es. | – |
| **Erfundene Netze, drei Familien** | Zahlen gelten je Familie, Spannweite und k; echte Karten und Netze über 112 Straßen sind nicht gemessen. | – |
"""
)

st.markdown("---")

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
**Annahmen.** Alle Daten sind erfunden (Fahrzeit 1..cmax, Exposition 1..9). Der Folger minimiert die Fahrzeit auf dem Restnetz; die Behörde kennt alle Zahlen. Gleichstände werden nur durch die gewählte Annahme (optimistisch oder pessimistisch) entschieden, nie nach Kantenreihenfolge.
Die Wahrheit ist die Vollaufzählung mit ganzzahligen lexikographischen Gewichten (c · {C.BIG} ± w), exakt; in den Tests zusätzlich gegen die Aufzählung aller einfachen Wege, Dijkstra mit Rückwärts-DAG und ein Fluss-LP geprüft.

**Grenzen.** Live nur bis {C.LIVE_LIMIT} Sperrungen; größere Fälle (z. B. Gitter 8×8 bei k = 3 mit {K.count_subsets(112, 3)} Sperrungen) stehen nur in der Berechnung, nicht in der Tabelle. Die Tabellen gelten für Fahrzeiten 1..9 (Spannweitenreihe: Gitter 5×5, k = 2).
Die Zufalls-Seeds der Tabellen (ab {C.TABLE_SEED0}, lineares Beispiel ab {C.LINEAR_SEED0}) und der live nachgerechneten Experimente ({C.LIVE_SEED0} bis {C.LIVE_SEED0 + C.LIVE_INSTANCES - 1}) sind getrennt. Der Regler für den Zufalls-Seed reicht bis {C.SEED_MAX}; liegt ein Zufalls-Seed dort zwischen {C.TABLE_SEED0} und {C.TABLE_SEED0 - 1} + n (n je Tabellenzelle 100 bis 1000) und passen Familie und Fahrzeiten 1..9, ist die Instanz eine der Tabelle (die Tabelle ändert sich dadurch nicht); darüber hinaus gehört der Zufalls-Seed zu keiner Tabelleninstanz.

**Bekannte Probleme und Unsicherheiten.** Die Netzbilder sind nur im Rechner getestet (AppTest), nicht mit echtem Mausklick; die Sperrung wird über eine Auswahlliste gesetzt. Der High-Point-Weg bei Gleichstand der Exposition ist einer von mehreren möglichen (kürzeste Fahrzeit unter gleichen).
Die Rechenzeit der Cloud ist nicht gemessen. Die Vormessungen der Planung (andere Zufallsquelle) liegen für „Plan optimal“ bei k = 2 niedriger als die Messung dieser Demo; die README nennt beide Werte.
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fuehrer-folger-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** *Gegeben:* ein Straßennetz mit Fahrzeit $c_e$ und Exposition $w_e$ je Straße $e$, Quelle $s$, Senke $t$, Budget $k$. *Gesucht:* die Sperrung $X$ der Behörde, die die Exposition des Weges der Spedition minimiert. Die Spedition reagiert mit einem zeitkürzesten Weg.

| Symbol | Bedeutung |
|---|---|
| $E$, $e$ | Menge der sperrbaren Straßen, eine Straße |
| $c_e \in \{1,\dots,c_{\max}\}$, $w_e \in \{1,\dots,9\}$ | Fahrzeit und Exposition der Straße $e$ |
| $X \subseteq E$, $k$ | Sperrung der Behörde, Budget ($\lvert X \rvert \le k$) |
| $P$ | einfacher Weg von $s$ nach $t$ im Netz ohne $X$ |
| $c(P)$, $w(P)$ | Summe der Fahrzeiten bzw. Expositionen auf $P$ |
| $S(X)$ | Menge der zeitkürzesten Wege nach Sperrung $X$ |
| $v^{o}$, $v^{p}$, $v^{hp}$ | optimistisches und pessimistisches Optimum, High-Point-Wert |
| $\mathcal{P}_k$ | Plan-Sperrungen: genau $k$ Straßen, die einen Weg mit kleinster Exposition freilassen |
| $\mathcal{O}$, $F^{p}(X)$ | Menge der optimistisch optimalen Sperrungen, pessimistischer Wert der Sperrung $X$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/fuehrer-folger-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Folger.** Die Spedition fährt einen zeitkürzesten Weg im Restnetz:

$$S(X) = \arg\min_{P \subseteq E \setminus X} c(P)$$

**Führer, Ziel Gefahrgut.** Optimistisch (strong Stackelberg: der Folger hilft bei Gleichstand) und pessimistisch (weak Stackelberg: er schadet):

$$v^{o} = \min_{\lvert X \rvert \le k}\ \min_{P \in S(X)} w(P)$$

$$v^{p} = \min_{\lvert X \rvert \le k}\ \max_{P \in S(X)} w(P)$$

Für jede Sperrung gilt $\min_{P \in S(X)} w(P) \le \max_{P \in S(X)} w(P)$, also $v^{o} \le v^{p}$. Bei der Nullsumme (Ziel: $\max c(P)$) ist das Ziel der Behörde das des Folgers; beide Annahmen geben denselben Wert.

**High-Point-Relaxation.** Die Behörde wählt Sperrung und Weg zugleich, der Weg muss nicht zeitkürzest sein; wegen der leeren Sperrung gilt:

$$v^{hp} = \min_{P} w(P) \le v^{o}$$

Die **Lücke** ist $v^{o} - v^{hp}$ (Einheit Exposition). Die Plan-Sperrungen $\mathcal{P}_k$ haben genau $k$ Straßen und lassen einen Weg mit $w(P) = v^{hp}$ frei:

$$\mathcal{P}_k = \{X : \lvert X \rvert = k,\ \exists P \in \arg\min w : P \cap X = \emptyset\}$$

**Regret** (eigene Kennzahl dieser Demo). Mit $\mathcal{O}$ der Menge der optimistisch optimalen Sperrungen und $F^{p}(X)$ dem pessimistischen Wert von $X$:

$$\text{Regret} = \frac{1}{\lvert \mathcal{O} \rvert} \sum_{X \in \mathcal{O}} \bigl( F^{p}(X) - v^{p} \bigr)$$

**Aufzählung.** Alle $\sum_{i \le k} \binom{\lvert E \rvert}{i}$ Sperrungen werden mit ganzzahligen Gewichten $c_e \cdot B + w_e$ (optimistisch) und $c_e \cdot B - w_e$ (pessimistisch), $B = 10^4$, durchgerechnet; $B$ ist größer als jede Wege-Exposition, also entscheidet zuerst die Fahrzeit und dann die Exposition.

**Lineares Mini-Beispiel.** Führer $\min_{x \in \{0..4\}^3} a^\top x + d^\top y$, Folger $\min_{y \ge 0} f^\top y$ unter $A y \le b - B x$; der Folger wird je $x$ über alle Ecken seines Polyeders gelöst.

$$v^{hp} = \min_{x,\ y:\ A y \le b - B x,\ y \ge 0} a^\top x + d^\top y$$

**Literatur:** T. Kleinert, M. Labbé, I. Ljubić, M. Schmidt, „A Survey on Mixed-Integer Programming Techniques in Bilevel Optimization“, EURO Journal on Computational Optimization 2021 ([HAL](https://hal.science/hal-03095139)): optimistische und pessimistische Fassung (Einleitung), High-Point-Relaxation (Abschnitt 3.1).
Die Bezeichnungen strong und weak stehen so bei L. S. Wang ([arXiv 2605.00386](https://arxiv.org/abs/2605.00386), Abschnitt 4.2). Der Name geht auf die Führer-Folger-Spiele von H. von Stackelberg (1934, 1952) zurück (nach der Übersicht). Gemessen sind hier die Anteile auf diesen erfundenen Netzen.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
