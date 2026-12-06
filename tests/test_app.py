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


# ---------------------------------------------------------------- Zusatztests dieser Demo (unter der Vorlage)

import time  # noqa: E402

import pytest  # noqa: E402

import rft_constants as C  # noqa: E402

REITER = list(C.REITER)


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in query.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _reiter(at, name):
    at.segmented_control(key="reiter_control").set_value(name).run(timeout=TIMEOUT)
    assert not at.exception, (name, [str(e) for e in at.exception])


def _slider_raender(at):
    for key in [s.key for s in at.sidebar.slider]:
        s = at.sidebar.slider(key=key)
        for value in (s.min, s.max):
            at.sidebar.slider(key=key).set_value(int(value) if isinstance(s.value, int) else value).run(timeout=TIMEOUT)
            assert not at.exception, (key, value, [str(e) for e in at.exception])


@pytest.mark.parametrize("preset", list(C.PRESETS))
def test_jedes_preset_mit_jedem_reiter_laeuft_ohne_ausnahme(preset):
    at = _app()
    at.sidebar.button(key=f"preset_{preset}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    for name in REITER:
        _reiter(at, name)


def test_beim_start_zeigt_der_reiter_die_aufteilung_und_alle_drei_kernfragen_stehen_da():
    at = _app()
    assert at.segmented_control(key="reiter_control").value == C.REITER[0]
    ueberschriften = [m.value for m in at.markdown if m.value.startswith("**") and m.value[2].isdigit()]
    assert len(ueberschriften) == 3


def test_ohne_gewaehlten_reiter_rechnet_die_app_mit_dem_ersten():
    at = _app()
    at.segmented_control(key="reiter_control").set_value(None).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert any("Aufteilung: Wer bekommt wie viel" in m.value for m in at.markdown)


def test_regler_der_eigenen_teams_an_den_raendern_auch_mit_drei_teams():
    at = _app()
    at.sidebar.slider(key="n_eigene_slider").set_value(3).run(timeout=TIMEOUT)
    assert not at.exception
    _slider_raender(at)


def test_zufallsmodus_regler_an_den_raendern_und_alle_teamarten():
    at = _app()
    at.sidebar.radio(key="modus_radio").set_value("Zufällige Teams").run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    _slider_raender(at)
    for fam in C.FAMILIEN:
        at.sidebar.selectbox(key="familie_select").set_value(fam).run(timeout=TIMEOUT)
        assert not at.exception, fam
    for seed in (0, C.SEED_MAX):
        at.sidebar.number_input(key="seed_input").set_value(seed).run(timeout=TIMEOUT)
        assert not at.exception, seed


@pytest.mark.parametrize("regel", C.REGLER_AUSWAHL)
def test_jede_regel_mit_jedem_reiter_und_mit_obergrenze(regel):
    at = _app()
    at.sidebar.selectbox(key="regel_select").set_value(regel).run(timeout=TIMEOUT)
    for name in REITER:
        _reiter(at, name)
    at.sidebar.slider(key="kappe1_slider").set_value(3.0).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    for name in REITER:
        _reiter(at, name)


def test_obergrenze_null_und_hoechstwert():
    at = _app()
    for wert in (0.0, C.KAPPE_MAX):
        at.sidebar.slider(key="kappe1_slider").set_value(wert).run(timeout=TIMEOUT)
        at.sidebar.slider(key="kappe2_slider").set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, wert


def test_schlechtester_fall_20_zufaellige_teams_bleibt_unter_der_zeitgrenze():
    at = _app()
    at.sidebar.radio(key="modus_radio").set_value("Zufällige Teams").run(timeout=TIMEOUT)
    at.sidebar.slider(key="n_zufall_slider").set_value(C.N_ZUFALL_MAX).run(timeout=TIMEOUT)
    at.sidebar.number_input(key="abgang_input").set_value(5).run(timeout=TIMEOUT)
    at.sidebar.number_input(key="luege_team_input").set_value(20).run(timeout=TIMEOUT)
    assert not at.exception
    for name in REITER:
        t0 = time.time()
        _reiter(at, name)
        assert time.time() - t0 < 30, name            # Zeitgrenze großzügig: unter Last laufen mehrere Tests zugleich; gemessen wird in der README auf ruhiger Maschine


def test_abgang_und_luege_team_ausserhalb_der_teamzahl_sind_harmlos():
    at = _app()
    at.sidebar.number_input(key="abgang_input").set_value(20).run(timeout=TIMEOUT)
    at.sidebar.number_input(key="luege_team_input").set_value(20).run(timeout=TIMEOUT)
    assert not at.exception
    _reiter(at, "Nachrüsten")
    _reiter(at, "Falsche Angaben")


def test_ungueltiger_permalink_faellt_auf_die_standardwerte_zurueck():
    at = _app(m="Quatsch", ne="abc", c1="nan", seed="-5", lg="1e400", tab="gibt es nicht", r="xyz", pk="99999")
    assert at.sidebar.radio(key="modus_radio").value == C.MODI[0]
    assert at.sidebar.slider(key="n_eigene_slider").value == 2
    assert at.sidebar.slider(key="plus_kerne_slider").value == C.PLUS_KERNE_MAX          # auf die Reglergrenze begrenzt
    assert at.sidebar.selectbox(key="regel_select").value == C.DEFAULT_REGEL
    assert at.segmented_control(key="reiter_control").value == C.REITER[0]


def test_permalink_uebernimmt_gueltige_werte_auch_fuer_ausgeblendete_regler():
    at = _app(m="Zufällige Teams", nz="7", p="30", fam="ähnlich", seed="123", tab="Falsche Angaben")
    assert at.sidebar.radio(key="modus_radio").value == "Zufällige Teams"
    assert at.sidebar.slider(key="n_zufall_slider").value == 7 and at.sidebar.slider(key="p_slider").value == 30
    assert at.sidebar.selectbox(key="familie_select").value == "ähnlich" and at.sidebar.number_input(key="seed_input").value == 123
    assert at.segmented_control(key="reiter_control").value == "Falsche Angaben"


def test_zufalls_seed_knopf_setzt_einen_gueltigen_seed():
    at = _app()
    at.sidebar.radio(key="modus_radio").set_value("Zufällige Teams").run(timeout=TIMEOUT)
    knopf = next(b for b in at.sidebar.button if "würfeln" in b.label)
    knopf.click().run(timeout=TIMEOUT)
    assert not at.exception
    assert 0 <= at.sidebar.number_input(key="seed_input").value <= C.SEED_MAX


def test_ausgeblendete_regler_behalten_ihren_wert_beim_wechsel_des_modus():
    at = _app()
    at.sidebar.slider(key="t1k_slider").set_value(7).run(timeout=TIMEOUT)
    at.sidebar.radio(key="modus_radio").set_value("Zufällige Teams").run(timeout=TIMEOUT)
    at.sidebar.radio(key="modus_radio").set_value("Eigene Teams").run(timeout=TIMEOUT)
    assert at.sidebar.slider(key="t1k_slider").value == 7


def test_pdf_wird_erst_nach_dem_klick_erzeugt():
    at = _app()
    assert not at.get("download_button")
    next(b for b in at.button if "PDF" in b.label).click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.get("download_button")


def test_die_zwei_expander_tragen_die_vorgeschriebenen_titel():
    at = _app()
    titel = [e.label for e in at.expander]
    assert "🔧 Wie wir das erreichen – vollständiger Methodenvergleich" in titel and "📐 Mathematische Formulierung" in titel


def test_kernfragen_stehen_vor_dem_methodenvergleich():
    at = _app()
    reihenfolge = [(c.type, c.label if c.type == "expander" else (c.value if c.type == "markdown" else "")) for c in at.main.children.values()]
    i_kern = next(i for i, (_, text) in enumerate(reihenfolge) if "Kernfragen" in str(text))
    i_expander = next(i for i, (_, text) in enumerate(reihenfolge) if text == "🔧 Wie wir das erreichen – vollständiger Methodenvergleich")
    assert i_kern < i_expander
