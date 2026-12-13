"""Eingefrorene Tabellen: die billigen Zellen werden neu gerechnet und gegen data/fgf_tables.json verglichen (der volle Vergleich: `python tools/fgf_make_tables.py --check`)."""

import importlib.util
import json
import sys
from pathlib import Path

import fgf_constants as C

ROOT = Path(__file__).resolve().parent.parent


def _tool():
    spec = importlib.util.spec_from_file_location("fgf_make_tables", ROOT / "tools" / "fgf_make_tables.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fgf_make_tables"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_cheap_cells_reproduce_the_frozen_tables_exactly():
    tool = _tool()
    stored = json.loads((ROOT / "data" / "fgf_tables.json").read_text(encoding="utf-8"))
    data = tool.build(cheap_only=True)
    assert set(data["netze"]) == {f"{f}|k{k}" for f in ("hub", "zufall") for k in (1, 2, 3)}
    diffs = tool.compare(data["netze"], {k: stored["netze"][k] for k in data["netze"]}, "/netze")
    assert diffs == []


def test_every_cell_names_family_cost_range_k_and_n():
    stored = json.loads((ROOT / "data" / "fgf_tables.json").read_text(encoding="utf-8"))
    assert set(stored) == {"meta", "netze", "spannweite", "z0hp", "linear"}
    for key, c in stored["netze"].items():
        assert key == f"{c['family']}|k{c['k']}" and c["cmax"] == 9 and c["edges"] == C.FAM_EDGES[c["family"]] and 0 < c["n"] <= c["n_requested"]
        assert c["seed0"] == C.TABLE_SEED0 and 1 <= c["k"] <= 3
        assert c["lam_min"] - 1 >= c["k"]                       # jede gezählte Instanz lässt dieses k zu
    for key, c in stored["spannweite"].items():
        if key != "x100":
            assert c["n"] == 200 and c["k"] == 2 and c["seed0"] == C.TABLE_SEED0
    assert stored["linear"]["f9"]["seed0"] == C.LINEAR_SEED0 and stored["z0hp"]["seed0"] == C.TABLE_SEED0


def test_table_seeds_and_live_seeds_do_not_overlap():
    assert C.LIVE_SEED0 + C.LIVE_INSTANCES < C.LINEAR_SEED0 < C.TABLE_SEED0 <= C.SEED_MAX   # die Live-Rechnungen der Experimente ziehen aus 100000..100099, die Tabellen ab 200001 bzw. 700001
