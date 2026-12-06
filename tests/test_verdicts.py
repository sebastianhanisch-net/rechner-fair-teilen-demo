"""Verdikte als reine Funktionen: Art und Text an handgesetzten Werten und an den Voreinstellungen (jede Zahl im Text steht mit der Rechnung in test_regeln und test_oracle_*)."""

import numpy as np
import pytest

import rft_constants as C
import rft_evaluation as E
import rft_regeln as R
import rft_szenario as S

KOPF = ["Team 1", "Team 2"]


def einstellungen(name, **kw):
    p = dict(C.PRESETS[name])
    p.update(kw)
    return S.Settings(modus=p["modus"], n_eigene=p["n_eigene"], teams=((p["t1k"], p["t1g"]), (p["t2k"], p["t2g"]), (p["t3k"], p["t3g"])), kappen=(p["kappe1"], p["kappe2"], p["kappe3"]),
                      n_zufall=p["n_zufall"], p_cpu=p["p_cpu"], familie=p["familie"], seed=p["seed"], plus_kerne=p["plus_kerne"], plus_gb=p["plus_gb"], abgang=p["abgang"],
                      luege_team=p["luege_team"], luege_gb=p["luege_gb"], regel=p["regel"])


STANDARD = "Suche und Empfehlungen"
GEGENFALL = "Beide brauchen Prozessor (Gegenfall)"


def test_jede_art_ist_eine_streamlit_art():
    for name in C.PRESETS:
        s = einstellungen(name)
        t = E.teilung(s)
        for art, text in (E.verdict_aufteilung(t), E.verdict_gegenfall(t)):
            assert art in {"info", "success", "warning", "error"} and text


def test_aufteilung_nennt_die_zahlen_der_regeln_und_wer_unter_dem_festen_anteil_liegt():
    art, text = E.verdict_aufteilung(E.teilung(einstellungen(STANDARD)))
    assert art == "info"
    for teil in ("Feste Anteile: Team 1 5,00, Team 2 5,00", "Nur Speicher fair: Team 1 9,09, Team 2 1,82", "DRF: Team 1 6,67, Team 2 6,67", "Proportionale Fairness: Team 1 5,56, Team 2 8,89",
                 "Unter dem festen Anteil liegt bei nur Speicher: Team 2 (1,82 statt 5,00)", "DRF belegt den Prozessor zu 100 % und den Speicher zu 80 %"):
        assert teil in text, teil


def test_aufteilung_mit_vielen_teams_nennt_nur_die_spanne():
    t = E.teilung(einstellungen("10 zufällige Teams"))
    art, text = E.verdict_aufteilung(t)
    assert "bis" in text and "je Team" in text and "10 Teams" in text
    assert "Team 4" in text                                      # wer unter dem festen Anteil liegt, wird namentlich genannt


def test_aufteilung_mit_obergrenze_nennt_nicht_gerechnete_regel():
    art, text = E.verdict_aufteilung(E.teilung(einstellungen("Mit Obergrenze")))
    assert "PF: mit Obergrenze nicht gerechnet" in text and "mit Obergrenze" in text.split("Zähleinheit")[1]


def test_gegenfall_ohne_obergrenze_ist_ein_erfolg_mit_freiem_speicher():
    art, text = E.verdict_gegenfall(E.teilung(einstellungen(GEGENFALL)))
    assert art == "success"
    assert "genau seinen festen Anteil (Team 1 5,00, Team 2 6,25)" in text and "zu 59 % frei" in text


def test_gegenfall_mit_obergrenze_ist_eine_warnung_mit_dem_weitergegebenen_rest():
    art, text = E.verdict_gegenfall(E.teilung(einstellungen("Mit Obergrenze")))
    assert art == "warning"
    assert "Team 1 nutzt seinen festen Anteil nicht aus (3,00 statt 5,00 Aufträge)" in text and "Team 2 8,75 statt 6,25 (+40 %)" in text


def test_gegenfall_bei_verschiedenen_ressourcen_nennt_die_gewinne_gegen_die_festen_anteile():
    art, text = E.verdict_gegenfall(E.teilung(einstellungen(STANDARD)))
    assert art == "info" and "Team 1 6,67 statt 5,00 (+33 %)" in text


def test_gegenfall_ohne_unterschied_meldet_keinen():
    s = einstellungen(STANDARD, t1k=10, t1g=8, t2k=10, t2g=8)
    # zwei gleiche Teams: gleicher Schwerpunkt, DRF = fest; der Gegenfall-Text gilt (alle brauchen dasselbe)
    art, text = E.verdict_gegenfall(E.teilung(s))
    assert art == "success"


def _nachruesten(name, kerne, gb, regel="drf", bestand=False):
    s = einstellungen(name)
    t = E.teilung(s)
    return E.verdict_nachruesten(E.nachruesten(t.A, t.pool, kerne, gb, regel, bestand), t.namen)


def test_nachruesten_warnt_wenn_ein_team_verliert_und_nennt_die_schranke():
    art, text = _nachruesten(STANDARD, 0, 400)
    assert art == "warning"
    assert "Team 1 mit 5,00 statt 6,67 Aufträgen (−25,0 %)" in text and "obwohl der Speicher vorher nur zu 80 % belegt war" in text and "mehr als 33,3 % verloren gehen" in text
    art, text = _nachruesten(STANDARD, 0, 200)
    assert art == "warning" and "(−14,3 %)" in text and "mehr als 25,0 % verloren" in text


def test_nachruesten_ist_ein_erfolg_wo_niemand_verliert():
    art, text = _nachruesten(STANDARD, 25, 200)
    assert art == "success" and "verliert kein Team" in text
    art, text = _nachruesten(GEGENFALL, 0, 200)
    assert art == "success"
    art, text = _nachruesten(STANDARD, 0, 400, regel="nur_speicher")
    assert art == "success"


def test_nachruesten_ohne_aenderung_ist_eine_information():
    art, text = _nachruesten(STANDARD, 0, 0)
    assert art == "info" and "nichts nachgerüstet" in text


def test_nachruesten_mit_bestandsschutz_nennt_den_preis():
    art, text = _nachruesten(STANDARD, 0, 400, bestand=True)
    assert art == "success" and "mit Bestandsschutz" in text and "Team 2 mit 6,67 Aufträgen 33 % unter seinem neuen festen Anteil (10,00)" in text


def test_nachruesten_proportionale_fairness_verliert_team_1_bei_verdoppeltem_speicher():
    art, text = _nachruesten(STANDARD, 0, 400, regel="pf")
    assert art == "warning" and "Team 1 mit 5,00 statt 5,56 Aufträgen (−10,0 %)" in text


def test_nachruesten_handgesetzte_werte_verlust_unter_der_schwelle_gilt_nicht_als_verlust():
    nr = E.Nachrueste("drf", np.array([100.0, 400.0]), np.array([100.0, 500.0]), np.array([10.0, 5.0]), np.array([9.9999, 5.0]), np.array([4.0, 4.0]), np.array([4.0, 4.0]),
                      np.array([1.0, 0.5]), False)
    art, text = E.verdict_nachruesten(nr, KOPF)
    assert art == "success"
    nr2 = E.Nachrueste("drf", nr.pool_alt, nr.pool_neu, np.array([10.0, 5.0]), np.array([9.0, 5.0]), nr.fest_alt, nr.fest_neu, nr.belegt_alt, False)
    art, text = E.verdict_nachruesten(nr2, KOPF)
    assert art == "warning" and "Team 1 mit 9,00 statt 10,00" in text and "(−10,0 %)" in text


def test_garantie_und_schranke_hand_werte():
    assert np.isclose(E.garantie_drf(1.0, 2.0), 2 / 3) and np.isclose(E.verlust_schranke_drf(2.0), 1 / 3)
    assert np.isclose(E.garantie_drf(1.25, 1.5), 1.25 * 1.5 / 1.75)
    assert E.garantie_drf(1.0, 1.0) == 1.0 and E.garantie_drf(0.5, 1.0) is None
    assert E.verlust_schranke_drf(1.0) == 0.0 and E.verlust_schranke_drf(1e9) < 0.5


def test_server_ampel_aus_der_bedingung_und_aus_den_gefrorenen_zahlen():
    art, text = E.verdict_server(25, 200, C.POOL, "drf")
    assert art == "success" and "Bedingung erfüllt (+25 % Kerne, +50 % Speicher)" in text and "1,071" in text
    art, text = E.verdict_server(0, 100, C.POOL, "drf")
    assert art == "warning" and "Bedingung verletzt" in text and "höchstens 16,7 %" in text
    art, text = E.verdict_server(0, 0, C.POOL, "drf")
    assert art == "info"
    art, text = E.verdict_server(25, 200, C.POOL, "pf")
    assert art == "warning" and "24 von 3000" in text and "unter DRF in 0 von 3000" in text
    art, text = E.verdict_server(25, 200, C.POOL, "fest")
    assert art == "info"


def test_abgang_unter_pf_trifft_team_1_und_unter_drf_niemanden():
    s = einstellungen("Ein Team geht")
    t = E.teilung(s)
    x0, x1, verl = E.abgang(t.A, t.pool, 2, "pf")
    # Teams (4 Kerne, 40 GB), (8, 20), (10, 4): beide Ressourcen voll. Zu dritt 0,04 x1 + 0,08 x2 + 0,1 x3 = 1 und 0,1 x1 + 0,05 x2 + 0,01 x3 = 1 mit x3 = 25/7;
    # zu zweit 0,04 x1 + 0,08 x2 = 1 und 0,1 x1 + 0,05 x2 = 1, also x = (5, 10).
    assert np.allclose(x0, [7.5, 30 / 7, 25 / 7], rtol=1e-9)
    assert np.allclose(x1, [5.0, 10.0], rtol=1e-9)
    assert np.isclose(verl[0], 1 / 3, rtol=1e-9) and verl[1] < 0
    art, text = E.verdict_abgang(x0, x1, t.namen, 2, "pf")
    assert art == "warning" and "Team 3 geht" in text and "Team 1 7,50 → 5,00" in text and "−33,3 %" in text
    x0, x1, verl = E.abgang(t.A, t.pool, 2, "drf")
    art, text = E.verdict_abgang(x0, x1, t.namen, 2, "drf")
    assert art == "success" and "Rechnung 1" in text and (verl <= 1e-12).all()


def test_abgang_index_ist_none_bei_null_oder_zu_grosser_nummer():
    s = einstellungen("Ein Team geht")
    assert S.abgang_index(s, 3) == 2
    assert S.abgang_index(einstellungen("Ein Team geht", abgang=0), 3) is None
    assert S.abgang_index(einstellungen("Ein Team geht", abgang=7), 3) is None
    assert S.abgang_index(einstellungen("Ein Team geht", abgang=1), 1) is None          # ein einzelnes Team kann nicht gehen


def test_luege_nennt_gewinn_und_die_blind_zahlen_aus_der_gefrorenen_tabelle():
    s = einstellungen("Falsche Angabe")
    t = E.teilung(s)
    lg = E.luege(t.A, t.pool, s.luege_team, s.luege_gb, s.regel)
    art, text = E.verdict_luege(lg, t.A, 2)
    assert art == "warning"
    assert "Team 1 meldet statt 8,0 GB 33,3 GB (bei 10 Kernen)" in text and "6,00 statt 5,00 Aufträgen (+20,0 %)" in text and "Das andere Team bekommt 5,00 Aufträge" in text
    assert "in 600 Zufallsfällen mit 2 Teams" in text and "+0,518 %" in text and "Unter DRF fand die Suche keine lohnende Angabe" in text


def test_luege_ohne_lohnende_angabe_ist_eine_information():
    s = einstellungen(GEGENFALL)
    t = E.teilung(s)
    lg = E.luege(t.A, t.pool, 1, 33.5, "drf")
    art, text = E.verdict_luege(lg, t.A, 2)
    assert art == "info" and "keine lohnende Angabe" in text


def test_luege_team_nummer_wird_auf_die_teamzahl_begrenzt():
    t = E.teilung(einstellungen(STANDARD))
    assert E.luege(t.A, t.pool, 99, 10.0, "pf").team == 2
    assert E.luege(t.A, t.pool, 0, 10.0, "pf").team == 1


def test_blind_satz_nennt_die_naechstliegende_teamzahl_der_tabelle():
    assert "mit 5 Teams" in E.blind_satz(7)
    assert "mit 20 Teams" in E.blind_satz(20)
    assert "mit 2 Teams" in E.blind_satz(2)


def test_haeufigkeit_nennt_zahl_der_faelle_und_den_hinweis():
    art, text = E.verdict_haeufigkeit(10)
    assert art == "info" and "von 1200 Zufallsfällen" in text and "keine Häufigkeit für Rechenzentren" in text
    assert "× 2,0" in E.verdict_haeufigkeit(20, 2.0)[1]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_alle_verdikte_laufen_fuer_jedes_preset(name):
    s = einstellungen(name)
    t = E.teilung(s)
    nr = E.nachruesten(t.A, t.pool, s.plus_kerne, s.plus_gb, s.regel)
    E.verdict_nachruesten(nr, t.namen)
    E.verdict_server(s.plus_kerne, s.plus_gb, C.POOL, s.regel)
    E.verdict_luege(E.luege(t.A, t.pool, s.luege_team, s.luege_gb, s.regel), t.A, len(t.namen))
    assert R.belegt(t.b, t.x["drf"]).max() > 0.999
