"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Der Test unten stellt
sicher, dass wirklich JEDER Regler der Seitenleiste dort steht und jeder Regler aus SETTING_SPECS (außer dem Reiter, einer Ansicht) in irgendeinem Modus gezeichnet wird:
sonst bliebe das Preset trotz Änderung markiert."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rft_constants as C
import rft_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
ZUFALLS_REGLER = {"n_zufall_slider", "p_slider", "familie_select", "seed_input"}
DRITTES_TEAM = {"t3k_slider", "t3g_slider", "kappe3_slider"}
PRESET_ZUFALL, PRESET_DREI = "10 zufällige Teams", "Ein Team geht"


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _schluessel(at):
    return {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)  # die ersten Buttons der Seitenleiste
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))  # das Stylesheet setzt an der Klasse des Containers an
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs_und_jeder_regler_wird_irgendwo_gezeichnet():
    gesehen = set()
    at = _app()
    gesehen |= _schluessel(at)
    at.sidebar.button(key=f"preset_{PRESET_DREI}").click().run()
    gesehen |= _schluessel(at)
    at.sidebar.button(key=f"preset_{PRESET_ZUFALL}").click().run()
    gesehen |= _schluessel(at)
    fehlt = gesehen - set(P.SETTING_SPECS)
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS: ihre Änderung hebt das aktive Preset nicht auf"
    unsichtbar = set(P.SETTING_SPECS) - gesehen - set(P.ANSICHT_KEYS)
    assert not unsichtbar, f"Regler {sorted(unsichtbar)} aus SETTING_SPECS erscheinen nie in der Seitenleiste"


def test_der_reiter_steht_im_hauptbereich_und_zaehlt_nicht_zum_preset():
    at = _app()
    assert at.segmented_control(key="reiter_control").value == C.REITER[0]
    assert "reiter_control" in P.ANSICHT_KEYS
    at.segmented_control(key="reiter_control").set_value(C.REITER[2]).run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [next(iter(C.PRESETS))]       # ein Reiterwechsel hebt das Preset nicht auf


@pytest.mark.parametrize("state_key", [k for k in P.SETTING_SPECS if k not in P.ANSICHT_KEYS])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    start = PRESET_ZUFALL if state_key in ZUFALLS_REGLER else (PRESET_DREI if state_key in DRITTES_TEAM else next(iter(C.PRESETS)))
    at.sidebar.button(key=f"preset_{start}").click().run()
    assert _typen(at)[start] == "primary"
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    if spec.lo is None:
        neu = next(o for o in regler.options if o != regler.value)
    else:
        neu = spec.hi if regler.value != spec.hi else spec.lo
    regler.set_value(neu).run()
    assert not at.exception, [str(e) for e in at.exception]
    # das Preset ist nicht mehr hervorgehoben (beim Wechsel des Modus kann ein anderes Preset genau passen: „10 zufällige Teams“ unterscheidet sich vom ersten nur im Modus)
    assert _typen(at)[start] != "primary"
    assert list(_typen(at).values()).count("primary") <= 1
    # erneutes Anklicken markiert wieder
    at.sidebar.button(key=f"preset_{start}").click().run()
    assert _typen(at)[start] == "primary"
