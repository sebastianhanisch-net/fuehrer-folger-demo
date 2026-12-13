"""Presets: Vollständigkeit, gültige Werte, erstes Preset = Standardeinstellungen, jedes Preset setzt jeden Regler, Preset-Texte stimmen mit den Messungen."""

import fgf_constants as C
import fgf_evaluation as ev
import fgf_net as N
import fgf_presets as P


class FakeState(dict):
    """Stellt st.session_state für Tests ohne Streamlit-Lauf nach (Dictionary mit .get)."""


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid_regler_values():
    for name, p in C.PRESETS.items():
        assert p["family"] in C.FAMILIES and p["ziel"] in C.ZIELE and p["annahme"] in C.ANNAHMEN, name
        assert C.K_MIN <= p["k"] <= C.K_MAX and p["cmax"] in C.CMAX_VALUES and 0 <= p["seed"] <= C.SEED_MAX, name


def test_every_preset_stays_below_the_live_limit_and_inside_lambda():
    """Jedes Preset rechnet live: höchstens LIVE_LIMIT Sperrungen, und k überschreitet λ − 1 nicht ohne Kürzung (die App kürzt, das Preset soll es nicht brauchen)."""
    for name, p in C.PRESETS.items():
        s = ev.Settings(p["family"], p["k"], p["cmax"], p["ziel"], p["annahme"], p["seed"])
        net = ev.build_instance(s)
        k_eff, lam = ev.effective_k(net, s.k)
        assert k_eff == s.k, (name, lam)
        from fgf_core import count_subsets
        assert count_subsets(net.E, k_eff) <= C.LIVE_LIMIT, name


def test_first_preset_is_the_default_setting():
    first = next(iter(C.PRESETS.values()))
    assert ev.Settings(first["family"], first["k"], first["cmax"], first["ziel"], first["annahme"], first["seed"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_a_preset_sets_every_regler_even_those_missing_in_its_entry(monkeypatch):
    """Ein Preset ohne Eintrag für einen Regler setzt dessen Standardwert (sonst bliebe ein alter Wert und Markierung und Anzeige passten nicht zusammen)."""
    state = FakeState({k: "ALT" for k in P.SETTING_SPECS})
    monkeypatch.setattr(P.st, "session_state", state, raising=False)
    monkeypatch.setitem(C.PRESETS, "Nur Familie", {"family": C.FAM_HUB})
    P.apply_preset("Nur Familie")
    assert state["family_select"] == C.FAM_HUB
    for key, spec in P.SETTING_SPECS.items():
        if key != "family_select":
            assert state[key] == spec.default, key


def test_aktives_preset_erkennt_nur_genau_gleiche_einstellungen(monkeypatch):
    state = FakeState()
    monkeypatch.setattr(P.st, "session_state", state, raising=False)
    for name in C.PRESETS:
        P.apply_preset(name)
        assert P.aktives_preset() == name
    P.apply_preset(next(iter(C.PRESETS)))
    state["seed_input"] += 1
    assert P.aktives_preset() is None


def test_preset_texts_that_name_numbers_agree_with_the_measurements():
    """„Umgehung“: Optimum 2 / 4 (von Hand); „Fein“: kaum Gleichstände; „Zufallsnetz“ k = 3: High-Point-Wert seltener zu gut als im Gitter."""
    assert "2 (optimistisch) bzw. 4 (pessimistisch)" in C.PRESET_HELP["Umgehung (Handbeispiel)"]
    um = ev.run(ev.Settings(C.FAM_UMGEHUNG, 2, 9, C.ZIEL_GEFAHR, C.ANN_OPT, 1))["ana"]
    assert (um["val_o"], um["val_p"]) == (2, 4)
    t = ev.tables()
    assert t["netze"]["zufall|k3"]["gap_pos_pct"] < t["netze"]["gitter5|k3"]["gap_pos_pct"]
    assert t["spannweite"]["c1000"]["Z1"]["verschieden_pct"] < 2.0
    assert t["spannweite"]["c2"]["Z1"]["verschieden_pct"] > 10.0


def test_at_least_one_preset_shows_a_case_without_effect():
    """Playbook §2: mindestens ein Preset ohne Wirkung der Annahme: die Nullsumme (Konstruktion) und das feine Raster."""
    for name in ("Nullsumme (Fahrzeit maximieren)", "Fein (Kosten 1..1000)"):
        p = C.PRESETS[name]
        s = ev.Settings(p["family"], p["k"], p["cmax"], p["ziel"], p["annahme"], p["seed"])
        a = ev.run(s)["ana"]
        assert a["val_o"] == a["val_p"], name


def test_net_edge_counts_in_family_names_are_true():
    for fam, key in C.FAM_KEY.items():
        net = N.make_net(key, 1, 9)
        assert net.E == C.FAM_EDGES[key]
        assert str(net.E) in fam
