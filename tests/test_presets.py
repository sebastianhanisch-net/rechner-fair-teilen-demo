"""Presets: Vollständigkeit, gültige Werte innerhalb der Reglergrenzen, Standard-Preset = Standardeinstellungen, Permalink-Schlüssel eindeutig."""

import rft_constants as C
import rft_presets as P
import rft_szenario as S


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_reglergrenzen_und_auswahllisten():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            wert = preset[key]
            if spec.lo is not None:
                assert spec.lo <= wert <= spec.hi, (name, key, wert)
            else:
                assert spec.caster(wert) == wert, (name, key, wert)       # Auswahlwerte (Modus, Teamart, Regel, Reiter)


def test_standard_preset_entspricht_den_standardeinstellungen():
    p = C.PRESETS[next(iter(C.PRESETS))]
    assert S.Settings().teams[: p["n_eigene"]] == ((p["t1k"], p["t1g"]), (p["t2k"], p["t2g"]))
    assert all(spec.default == p[key] for key, state_key in P.PRESET_KEYS.items() for spec in [P.SETTING_SPECS[state_key]])


def test_setting_specs_decken_jeden_preset_schluessel_und_die_url_parameter_sind_eindeutig():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    urls = [spec.url_param for spec in P.SETTING_SPECS.values()]
    assert len(urls) == len(set(urls))


def test_ansicht_und_kept_sind_teilmengen_der_regler():
    assert set(P.ANSICHT_KEYS) <= set(P.SETTING_SPECS) and set(P.KEPT) <= set(P.SETTING_SPECS)
    assert not set(P.ANSICHT_KEYS) & set(P.KEPT)
    for key in ("modus_radio", "regel_select", "plus_gb_slider", "abgang_input", "luege_gb_slider"):
        assert key not in P.KEPT                                                   # immer gezeichnet


def test_jedes_preset_ist_verschieden_und_die_namen_sind_kurz():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)
    assert all(len(name) <= 40 for name in C.PRESETS)


def test_der_reiter_eines_presets_ist_ein_gueltiger_reiter():
    assert all(p["reiter"] in C.REITER for p in C.PRESETS.values())
    assert C.REITER[0] == C.DEFAULT_REITER


def test_aktives_preset_ohne_sitzung_ist_none_oder_ein_name():
    # ohne laufende Sitzung greift `wert` auf die Standardwerte: das erste Preset ist aktiv
    assert P.aktives_preset() == next(iter(C.PRESETS))
