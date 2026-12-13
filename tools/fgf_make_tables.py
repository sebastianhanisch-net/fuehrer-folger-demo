"""Erzeugt data/fgf_tables.json (die eingefrorenen Tabellen der Demo) und prüft sie.

    python tools/fgf_make_tables.py            # alles neu rechnen und data/fgf_tables.json schreiben (einige Minuten)
    python tools/fgf_make_tables.py --check    # alles neu rechnen und mit der Datei vergleichen (ganze Zahlen exakt, Mittel mit Toleranz 1e-9)
    python tools/fgf_make_tables.py --check --cheap   # nur die billigen Zellen (Sekunden), so ruft sie tests/test_tables.py auf

ENTSCHEIDUNGSKRITERIEN (vor dem Lauf festgelegt, DEMO-PLAYBOOK §4 und AUFTRAG-BAU):
* Wahrheit ist die Vollaufzählung aller Sperrungen mit höchstens k Straßen (fgf_core.enumerate_responses), gegen ein zweites Verfahren in tests/ geprüft.
* Instanzen: Zufalls-Seeds ab 700001 (Tabellen) – getrennt von den Zufalls-Seeds der Live-Regler (ab 100000). Nichts wurde abgestimmt.
* Jede Zelle nennt Familie, Kosten 1..cmax, k, Zahl der Instanzen n; Instanzen, deren Kantenzusammenhang k nicht zulässt (k ≥ λ), zählen nicht (n steht in der Zelle).
* Anteile heißen „Anteil der Instanzen“, außer plan_pooled („Anteil der Plan-Sperrungen, gepoolt“); die Basisrate steht neben jeder Plan-Kennzahl.
* Aussagen über eine Zelle gelten für diese Zelle; „0 von n“ heißt mit etwa 95 % Sicherheit höchstens etwa 3/n (Dreierregel).
* Eine Kernbotschaft, die in der Messung nicht hält, wird geändert, nicht die Messung zurechtgesucht."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import fgf_analysis as AN  # noqa: E402
import fgf_constants as C  # noqa: E402
import fgf_core as K  # noqa: E402
import fgf_linear as LIN  # noqa: E402
import fgf_net as N  # noqa: E402

JSON_PATH = ROOT / "data" / "fgf_tables.json"
SEED0 = C.TABLE_SEED0

# (Schlüssel, Familie, Kosten-Obergrenze, Zahl der Instanzen, ks, billig?)
NET_CELLS = (
    ("gitter5", "gitter5", 9, 1000, (1, 2, 3), False),
    ("hub", "hub", 9, 200, (1, 2, 3), True),
    ("zufall", "zufall", 9, 200, (1, 2, 3), True),
    ("gitter6", "gitter6", 9, 100, (1, 2, 3), False),
    ("gitter8", "gitter8", 9, 100, (1, 2), False),
)
SPANNEN = (1, 2, 3, 5, 9, 30, 100, 1000)
SPANNE_N = 200


def run_net_cell(fam, cmax, n, ks, ziele=("Z1",), scale=1, seed0=SEED0):
    """Je k und Ziel die Zeilen von analyse_instance über n Instanzen; Rückgabe {(k, ziel): [Zeilen]}."""
    kcap = max(ks)
    rows = {(k, z): [] for k in ks for z in ziele}
    for i in range(n):
        net = N.make_net(fam, seed0 + i, cmax, scale)
        lam_k = N.k_limit(net)
        kmax = min(kcap, lam_k)
        resp = K.enumerate_responses(net, kmax)
        for k in ks:
            if k > kmax:
                continue
            for z in ziele:
                rows[(k, z)].append({**AN.analyse_instance(resp, k, z), "lam": lam_k + 1})
    return rows


def build_spannen():
    out = {}
    for cmax in SPANNEN:
        rows = run_net_cell("gitter5", cmax, SPANNE_N, (2,), ("Z1", "Z2", "Z0"))
        cell = {"cmax": cmax, "n": SPANNE_N, "seed0": SEED0, "k": 2}
        for z in ("Z1", "Z2", "Z0"):
            ag = AN.aggregate(rows[(2, z)], z)
            cell[z] = {"verschieden_pct": ag["verschieden_pct"], "diff_mean": ag["diff_mean"], "regret_mean": ag["regret_mean"], "vo_mean": ag["vo_mean"]}
            if z == "Z1":
                cell[z].update(gap_pos_pct=ag["gap_pos_pct"], plan_share_pct=ag["plan_share_pct"], all_share_pct=ag["all_share_pct"])
        out[f"c{cmax}"] = cell
    # Kontrollversuch: alle Fahrzeiten mal 100 (gleiche Instanzen wie cmax = 9)
    rows = run_net_cell("gitter5", 9, SPANNE_N, (2,), ("Z1", "Z2", "Z0"), scale=100)
    ctl = {"scale": 100, "cmax": 9, "n": SPANNE_N}
    for z in ("Z1", "Z2", "Z0"):
        ctl[z] = {"verschieden_pct": AN.aggregate(rows[(2, z)], z)["verschieden_pct"]}
    out["x100"] = ctl
    return out


def build_z0hp():
    """Z0: High-Point = längster einfacher Weg (Führer wählt Sperrung und Weg zugleich) gegen das Optimum (größte erzwingbare Fahrzeit), Gitter 5×5, n = 15."""
    n = 15
    res = {"n": n, "seed0": SEED0, "cmax": 9}
    lp, opt = [], {1: [], 2: [], 3: []}
    t0 = time.perf_counter()
    for i in range(n):
        net = N.make_net("gitter5", SEED0 + i, 9)
        resp = K.enumerate_responses(net, 3)
        lp.append(K.best_simple_path(net, "c"))
        for k in (1, 2, 3):
            opt[k].append(AN.analyse_instance(resp, k, "Z0")["val_o"])
    res["longest_mean"] = sum(lp) / n
    res["longest_min"], res["longest_max"] = min(lp), max(lp)
    for k in (1, 2, 3):
        res[f"opt_k{k}_mean"] = sum(opt[k]) / n
        res[f"opt_k{k}_min"], res[f"opt_k{k}_max"] = min(opt[k]), max(opt[k])
    res["seconds"] = time.perf_counter() - t0
    return res


def build_linear():
    out = {}
    for fr in (1, 3, 9, 99, 999):
        rows = []
        for i in range(400):
            r = LIN.analyse_linear(LIN.gen_instance(C.LINEAR_SEED0 + i, fr))
            if r:
                rows.append(r)
        ag = LIN.aggregate_linear(rows)
        ag.update(frange=fr, seed0=C.LINEAR_SEED0, n_requested=400)
        out[f"f{fr}"] = ag
    return out


def build(cheap_only=False):
    t0 = time.perf_counter()
    data = {"meta": {"seed0": SEED0, "linear_seed0": C.LINEAR_SEED0, "span_n": SPANNE_N}}
    cheap = {key for (key, _f, _c, _n, _ks, ch) in NET_CELLS if ch}
    nets = build_nets_subset(cheap if cheap_only else None)
    data["netze"] = nets
    if not cheap_only:
        data["spannweite"] = build_spannen()
        data["z0hp"] = build_z0hp()
        data["linear"] = build_linear()
    data["meta"]["seconds"] = round(time.perf_counter() - t0, 1)
    return data


def build_nets_subset(only):
    out = {}
    for key, fam, cmax, n, ks, _cheap in NET_CELLS:
        if only is not None and key not in only:
            continue
        rows = run_net_cell(fam, cmax, n, ks)
        for k in ks:
            ag = AN.aggregate(rows[(k, "Z1")])
            ag.update(family=fam, cmax=cmax, k=k, n_requested=n, seed0=SEED0, edges=C.FAM_EDGES[fam])
            out[f"{key}|k{k}"] = ag
    return out


def compare(a, b, path=""):
    """Unterschiede zweier verschachtelter Strukturen: ganze Zahlen und Texte exakt, Gleitkommazahlen mit relativer Toleranz 1e-9."""
    diffs = []
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                diffs.append(f"{path}/{key}: fehlt auf einer Seite")
            else:
                diffs += compare(a[key], b[key], f"{path}/{key}")
    elif isinstance(a, float) or isinstance(b, float):
        if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
            return diffs
        if not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12):
            diffs.append(f"{path}: {a} gegen {b}")
    elif a != b:
        diffs.append(f"{path}: {a} gegen {b}")
    return diffs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--cheap", action="store_true")
    args = ap.parse_args()
    data = build(cheap_only=args.cheap)
    if args.check:
        stored = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        diffs = []
        for sec in data:
            if sec == "meta":
                continue
            if sec == "netze":
                diffs += compare(data["netze"], {k: stored["netze"][k] for k in data["netze"]}, "/netze")
            else:
                diffs += compare(data[sec], stored[sec], f"/{sec}")
        # Rechenzeit einer Messung gehört nicht zum Vergleich
        diffs = [d for d in diffs if "seconds" not in d]
        print(f"GESAMT: {len(diffs)} Abweichungen" if diffs else "GESAMT: Tabellen stimmen mit data/fgf_tables.json überein, 0 Abweichungen")
        for d in diffs[:20]:
            print(" ", d)
        sys.exit(1 if diffs else 0)
    JSON_PATH.parent.mkdir(exist_ok=True)
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"geschrieben: {JSON_PATH} ({data['meta']['seconds']} s)")


if __name__ == "__main__":
    main()
