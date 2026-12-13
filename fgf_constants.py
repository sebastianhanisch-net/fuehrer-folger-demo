"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Alle Daten der Demo sind erfunden. Das Straßennetz gehört einem fiktiven Lieferverkehr; Fahrzeit c und Gefahrgut-Exposition w jeder Straße sind
Zufallszahlen oder (Umgehung) von Hand gesetzt."""

# --- Netzfamilien (jede Familie nennt ihre Kantenzahl; Zahlen verschiedener Familien werden nie unter demselben Namen verglichen) -------------------
FAM_UMGEHUNG = "Umgehung (Handbeispiel, 6 Kanten)"
FAM_G5 = "Gitter 5×5 (40 Kanten)"
FAM_G6 = "Gitter 6×6 (60 Kanten)"
FAM_G8 = "Gitter 8×8 (112 Kanten)"
FAM_HUB = "Hub-Netz (22 Kanten)"
FAM_ZUFALL = "Zufallsnetz (30 Kanten)"
FAMILIES = (FAM_UMGEHUNG, FAM_G5, FAM_G6, FAM_G8, FAM_HUB, FAM_ZUFALL)
# kurze Schlüssel (Tabellen, JSON, Permalink)
FAM_KEY = {FAM_UMGEHUNG: "umgehung", FAM_G5: "gitter5", FAM_G6: "gitter6", FAM_G8: "gitter8", FAM_HUB: "hub", FAM_ZUFALL: "zufall"}
FAM_BY_KEY = {v: k for k, v in FAM_KEY.items()}
FAM_EDGES = {"umgehung": 6, "gitter5": 40, "gitter6": 60, "gitter8": 112, "hub": 22, "zufall": 30}
FAM_SHORT = {"umgehung": "Umgehung", "gitter5": "Gitter 5×5", "gitter6": "Gitter 6×6", "gitter8": "Gitter 8×8", "hub": "Hub-Netz", "zufall": "Zufallsnetz"}

# Zufallsnetz: 12 Knoten, 30 Kanten; Hub-Netz: 4 Hubs, 8 Terminals (je 2 Kanten zu verschiedenen Hubs), 6 Hub-Hub-Kanten
RANDOM_NODES, RANDOM_EDGES = 12, 30
HUBS, TERMINALS = 4, 8
W_MAX = 9                      # Exposition w liegt in 1..9 (unabhängig von der Fahrzeit c)
BIG = 10000                    # größer als jede Wege-Exposition (ein einfacher Weg im 8x8-Gitter hat höchstens 65 Kanten x 9 = 585); lexikographische Gewichte c*BIG +- w
INF = 1 << 60

# --- Führerziele und Annahmen ------------------------------------------------------------------------------------------------------------------
ZIEL_GEFAHR, ZIEL_STOER, ZIEL_NULL = "Gefahrgut (Behörde minimiert die Exposition)", "Störer (maximiert die Exposition)", "Nullsumme (maximiert die Fahrzeit)"
ZIELE = (ZIEL_GEFAHR, ZIEL_STOER, ZIEL_NULL)
ZIEL_KEY = {ZIEL_GEFAHR: "Z1", ZIEL_STOER: "Z2", ZIEL_NULL: "Z0"}
ANN_OPT, ANN_PES = "optimistisch (Folger hilft bei Gleichstand)", "pessimistisch (Folger schadet bei Gleichstand)"
ANNAHMEN = (ANN_OPT, ANN_PES)

# --- Regler ------------------------------------------------------------------------------------------------------------------------------------
K_MIN, K_MAX, DEFAULT_K = 1, 4, 2
CMAX_VALUES = (1, 2, 3, 5, 9, 30, 100, 1000)
DEFAULT_CMAX = 9
SEED_MAX, DEFAULT_SEED = 999999, 35
LIVE_LIMIT = 40000             # so viele Sperrungen zählt die Vollaufzählung live höchstens (lokal unter etwa 0,4 s gemessen, Cloud-Zeit nicht gemessen)
LIVE_INSTANCES = 100           # Instanzen der live nachgerechneten Spannweite

# --- Zufalls-Seeds: Tabellen und Live-Regler getrennt (kein gemeinsamer Zufalls-Seed) -------------------------------------------------------------
TABLE_SEED0 = 700001           # alle eingefrorenen Tabellen ziehen ihre Instanzen aus 700001, 700002, ...
LIVE_SEED0 = 100000            # die live nachgerechnete Spannweite und die Beispiele der Experimente: 100000, 100001, ...
LINEAR_SEED0 = 200001          # lineares Mini-Beispiel (Tabelle)

# --- Farben ------------------------------------------------------------------------------------------------------------------------------------
COLOR_EDGE = "rgba(130,130,130,0.55)"
COLOR_BLOCKED = "#c0392b"
COLOR_PATH = "#2F6B65"
COLOR_HP = "#4c78a8"
COLOR_NODE = "#555555"
COLOR_OPT, COLOR_PES = "#2F6B65", "#c0392b"

PRESETS = {   # das erste Preset ist die Voreinstellung (tests/test_presets.py)
    "Gitter 5×5, k = 2": {"family": FAM_G5, "k": 2, "cmax": DEFAULT_CMAX, "ziel": ZIEL_GEFAHR, "annahme": ANN_OPT, "seed": DEFAULT_SEED},
    "Umgehung (Handbeispiel)": {"family": FAM_UMGEHUNG, "k": 2, "cmax": DEFAULT_CMAX, "ziel": ZIEL_GEFAHR, "annahme": ANN_OPT, "seed": DEFAULT_SEED},
    "Hub-Netz": {"family": FAM_HUB, "k": 2, "cmax": DEFAULT_CMAX, "ziel": ZIEL_GEFAHR, "annahme": ANN_OPT, "seed": DEFAULT_SEED},
    "Zufallsnetz": {"family": FAM_ZUFALL, "k": 3, "cmax": DEFAULT_CMAX, "ziel": ZIEL_GEFAHR, "annahme": ANN_OPT, "seed": DEFAULT_SEED},
    "Gleichstände (Kosten 1..2)": {"family": FAM_G5, "k": 2, "cmax": 2, "ziel": ZIEL_GEFAHR, "annahme": ANN_PES, "seed": DEFAULT_SEED},
    "Fein (Kosten 1..1000)": {"family": FAM_G5, "k": 2, "cmax": 1000, "ziel": ZIEL_GEFAHR, "annahme": ANN_PES, "seed": DEFAULT_SEED},
    "Nullsumme (Fahrzeit maximieren)": {"family": FAM_G5, "k": 2, "cmax": DEFAULT_CMAX, "ziel": ZIEL_NULL, "annahme": ANN_OPT, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Umgehung (Handbeispiel)": "Vier Orte, sechs Straßen, von Hand nachrechenbar: Die Behörde sperrt zwei Straßen; das Optimum ist 2 (optimistisch) bzw. 4 (pessimistisch), weil ein Gleichstand der Fahrzeit entscheidet.",
    "Gitter 5×5, k = 2": "Das gemessene Standardnetz: Gitter 5×5, Fahrzeiten 1..9, Exposition 1..9, die Behörde sperrt höchstens zwei Straßen.",
    "Hub-Netz": "Vier Hubs, acht Terminals, 22 Straßen, Fahrzeiten 1..9; Hub-Hub-Straßen sind kürzer (1..3).",
    "Zufallsnetz": "Zufälliges Netz mit 12 Orten und 30 Straßen; bei k = 3 liegt der High-Point-Wert hier seltener unter dem Optimum als im Gitter (Tabelle im Experiment zur High-Point-Relaxation).",
    "Gleichstände (Kosten 1..2)": "Fahrzeiten nur 1 oder 2: viele zeitgleiche Wege, die Annahme des Folgers (hier pessimistisch) ändert das Optimum in einem erheblichen Teil der Instanzen (Experiment zur Kostenspannweite).",
    "Fein (Kosten 1..1000)": "Fahrzeiten 1..1000: kaum Gleichstände, optimistisch und pessimistisch geben fast immer denselben Wert (ein Fall ohne Effekt der Annahme).",
    "Nullsumme (Fahrzeit maximieren)": "Die Behörde maximiert die Fahrzeit der Spedition: ihr Ziel ist das Ziel des Folgers, optimistisch und pessimistisch sind gleich (Konstruktion).",
}
