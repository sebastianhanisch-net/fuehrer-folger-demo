"""Aufbau von app.py: modul_frisch.aktualisieren steht vor dem ersten und nach dem letzten Import eines Hilfsmoduls (Streamlit Cloud lädt Hilfsmodule nach einem Update sonst alt, ImportError nur im Browser)."""

import re
from pathlib import Path

APP = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")


def test_app_ruft_modul_frisch_vor_und_nach_den_hilfsimporten():
    calls = [m.start() for m in re.finditer(r"modul_frisch\.aktualisieren\(__file__\)", APP)]
    helper_imports = [m.start() for m in re.finditer(r"^(?:import|from) fgf_\w+", APP, re.M)]
    assert len(calls) == 2 and helper_imports
    assert calls[0] < min(helper_imports) and calls[1] > max(helper_imports)


def test_app_hat_genau_eine_page_config_und_den_festen_kopf():
    assert APP.count("st.set_page_config(") == 1
    assert 'st.container(key="kopf")' in APP


def test_app_kennt_keine_militaerische_sprache():
    for wort in ("Angreifer", "Angriff", "Verteidig", "Waffe"):
        assert wort not in APP, wort


def test_app_verwendet_zufalls_seed_und_keine_verbotenen_woerter():
    assert "Zufalls-Seed" in APP
    for wort in ("Saatwert", "trägt", "tragen", "Schwanz", "läuft lokal", "Reue"):
        assert wort not in APP, wort
