"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Ergänzungen dieser Demo (der Anfang der Datei ist unverändert die Vorlage tools/templates/test_app_smoke.py) ---------------------------------
# ruff: noqa: E402
import pytest

import fgf_constants as C


def _texts(at) -> str:
    parts = [e.value for kind in ("info", "success", "warning", "error", "markdown", "caption") for e in getattr(at, kind)]
    return "\n".join(str(p) for p in parts)


def _set(at, key, value):
    for art in ("selectbox", "radio", "slider", "select_slider", "number_input"):
        try:
            getattr(at.sidebar, art)(key=key).set_value(value)
            return
        except KeyError:
            continue
    raise AssertionError(key)


def test_app_loads_without_exception_and_shows_the_default_case():
    at = _fresh_app()
    assert at.sidebar.selectbox(key="family_select").value == C.FAM_G5
    t = _texts(at)
    assert "Basisrate" in t and "Gegenlage" in t and "Regret" in t and "Dreierregel" in t
    assert len(at.sidebar.button) >= len(C.PRESETS)
    assert len(at.metric) >= 8
    assert "mit etwa 95 % Sicherheit höchstens etwa 1,5 % (Dreierregel)" in t
    # Seed-Satz der Grenzen: nur der Bereich der Tabelleninstanzen gehört zur Tabelle (Aussagenprüfung P1)
    assert f"zwischen {C.TABLE_SEED0} und {C.TABLE_SEED0 - 1} + n" in t and "gehört der Zufalls-Seed zu keiner Tabelleninstanz" in t


def test_every_preset_runs_and_names_its_family():
    for name, p in C.PRESETS.items():
        at = _fresh_app()
        at.sidebar.button(key=f"preset_{name}").click().run()
        assert not at.exception, (name, [str(e) for e in at.exception])
        assert at.sidebar.selectbox(key="family_select").value == p["family"]
        assert at.sidebar.slider(key="k_slider").value == p["k"]


def test_every_button_by_key_does_not_raise():
    labels = [(b.key, b.label) for b in _fresh_app().button]
    assert labels
    for key, label in labels:
        at = _fresh_app()
        btn = [b for b in at.button if b.key == key][0]
        btn.click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_sidebar_sliders_by_key_at_min_and_max_do_not_raise():
    labels = [s.key for s in _fresh_app().sidebar.slider]
    assert "k_slider" in labels
    for key in labels:
        for edge in ("min", "max"):
            at = _fresh_app()
            sl = at.sidebar.slider(key=key)
            sl.set_value(int(sl.min if edge == "min" else sl.max)).run()
            assert not at.exception, (key, edge, [str(e) for e in at.exception])


@pytest.mark.parametrize("cmax", C.CMAX_VALUES)
def test_every_cost_span_runs(cmax):
    at = _fresh_app()
    _set(at, "cmax_slider", cmax)
    at.run()
    assert not at.exception, (cmax, [str(e) for e in at.exception])


def test_seed_at_its_limits():
    for seed in (0, C.SEED_MAX):
        at = _fresh_app()
        _set(at, "seed_input", seed)
        at.run()
        assert not at.exception, (seed, [str(e) for e in at.exception])


def test_corner_case_matrix_every_family_goal_assumption():
    """Jede Familie × jedes Ziel × beide Annahmen bei größtem zulässigem k und den Kostengrenzen 1 und 1000."""
    for fam in C.FAMILIES:
        for ziel in C.ZIELE:
            for cmax, ann in ((1, C.ANN_PES), (1000, C.ANN_OPT)):
                at = _fresh_app()
                _set(at, "family_select", fam)
                _set(at, "ziel_radio", ziel)
                _set(at, "annahme_radio", ann)
                _set(at, "cmax_slider", cmax)
                _set(at, "k_slider", C.K_MAX)
                at.run()
                assert not at.exception, (fam, ziel, cmax, ann, [str(e) for e in at.exception])


def test_k_above_lambda_minus_one_is_clamped_and_said():
    at = _fresh_app()
    _set(at, "family_select", C.FAM_UMGEHUNG)
    _set(at, "k_slider", 4)
    at.run()
    assert not at.exception
    assert "ist größer als λ − 1 = 2: gerechnet wird mit k = 2" in _texts(at)


def test_too_big_instance_gives_the_hint_and_keeps_running():
    at = _fresh_app()
    _set(at, "family_select", C.FAM_G8)
    _set(at, "k_slider", 4)
    at.run()
    assert not at.exception
    assert "mehr als die Grenze von 40000" in _texts(at)
    btn = at.button(key="best_btn")
    assert btn.disabled


def test_choose_blockings_and_show_a_best_one():
    at = _fresh_app()
    key = [m.key for m in at.multiselect][0]
    at.multiselect(key=key).set_value([0, 1]).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "Bei der Sperrung {e0, e1}" in _texts(at)
    at.button(key="best_btn").click().run()
    assert not at.exception
    assert len(at.multiselect(key=key).value) == 2     # k = 2: die beste Sperrung hat zwei Straßen (oder weniger, falls eine reicht)
    at.button(key="clear_btn").click().run()
    assert at.multiselect(key=key).value == [] and "Ohne Sperrung" in _texts(at)


def test_hand_example_shows_the_hand_numbers():
    at = _fresh_app()
    at.sidebar.button(key="preset_Umgehung (Handbeispiel)").click().run()
    t = _texts(at)
    assert "Optimum bei k ≤ 2 ist 2 (optimistisch) bzw. 4 (pessimistisch)" in t
    assert "High-Point-Wert 2, Bilevel-Optimum 2 (optimistisch), Lücke 0" in t   # k = 2: der Weg über b mit Exposition 2 bleibt frei


def test_span_live_button_runs_and_names_the_table_value():
    at = _fresh_app()
    at.button(key="span_live_btn").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Rechenzeit dieses Laufs" in str(s.value) for s in at.success)
    assert any("Live, Kosten 1..9, 100 Instanzen" in str(s.value) for s in at.success)
