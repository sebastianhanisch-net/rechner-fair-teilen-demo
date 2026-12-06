"""Markt und Gegenprobe (rft_markt), Zahlen der Rechnungen (rft_beweise) und Texthilfen."""

import numpy as np
import pytest

import rft_beweise as B
import rft_markt as M
import rft_regeln as R
import rft_texts as T
from conftest import anteile, gemischte_faelle


def test_preise_und_kosten_h1():
    b = anteile((10, 8), (5, 40))
    p, q = M.preise_und_kosten(b)
    assert 0 < p < 1
    assert np.allclose(R.pf(b) * q, 0.5, rtol=1e-9)
    # beide Ressourcen sind voll: p/10 und (1 - p)/50 ... : Kosten sind positiv und der Preis ist eindeutig bestimmt
    assert (q > 0).all()


def test_gegenprobe_h1_definition_ausgaben_und_dualitaet():
    b = anteile((10, 8), (5, 40))
    gp = M.gegenprobe(b, R.pf(b))
    assert gp["definition_ok"] and np.isclose(gp["definition_max"], 2.0, rtol=1e-9)
    assert gp["ausgaben_abweichung"] < 1e-9
    assert abs(gp["luecke"]) < 1e-9
    assert np.isclose(gp["p_dual"], gp["p"], atol=1e-6)


def test_gegenprobe_erkennt_eine_falsche_zuteilung():
    b = anteile((10, 8), (5, 40))
    gp = M.gegenprobe(b, R.drf(b))                                   # DRF ist nicht proportional fair
    assert not gp["definition_ok"] and gp["definition_max"] > 2.0 and gp["ausgaben_abweichung"] > 1e-3


def test_gegenprobe_am_rand_ein_preis_null():
    b = anteile((10, 8), (8, 20))                                    # Gegenfall: der Speicher ist gratis (p = 1)
    gp = M.gegenprobe(b, R.pf(b))
    assert gp["p"] == 1.0 and gp["definition_ok"] and abs(gp["luecke"]) < 1e-9 and gp["p_dual"] > 1 - 1e-6


def test_gegenprobe_ueber_viele_faelle():
    for b in gemischte_faelle(4000, 108, ns=(2, 3, 5)):
        gp = M.gegenprobe(b, R.pf(b))
        assert gp["definition_ok"] and gp["ausgaben_abweichung"] < 1e-8 and abs(gp["luecke"]) < 1e-8


def test_ecken_enthalten_nullpunkt_einzelteams_und_paare():
    b = anteile((10, 8), (5, 40))
    e = M.ecken_ungleichung(b)
    assert len(e) == 4 and np.allclose(e[0], 0) and np.allclose(e[3], [50 / 9, 80 / 9])


def test_dual_minimum_und_dualwert_sind_konsistent():
    b = anteile((10, 8), (5, 40))
    p, g = M.dual_minimum(b)
    assert g <= M.dualwert(b, 0.0) and g <= M.dualwert(b, 1.0) and g <= M.dualwert(b, p + 0.01) and g <= M.dualwert(b, p - 0.01)


def test_unmoeglichkeit_zahlen_im_standardbeispiel():
    res = B.unmoeglichkeit((10, 8), (5, 40), (100, 400))
    assert np.allclose(res["x_mehr_speicher"], [5.0, 10.0]) and np.allclose(res["x_mehr_prozessor"], [25.0, 5.0]) and np.allclose(res["erlaubt_klein"], [5.0, 5.0])
    assert np.isclose(res["faktor_speicher"], 2.0) and np.isclose(res["faktor_prozessor"], 5.0)
    assert np.allclose(res["belegt_klein"], [0.75, 0.6]) and np.allclose(res["frei_klein"], [0.25, 0.4])


def test_schranke_tabelle_hand_werte():
    t = {r["faktor"]: r for r in B.schranke_tabelle()}
    assert np.isclose(t[1.1]["schranke"], 1 / 12) and np.isclose(t[1.5]["schranke"], 1 / 4) and np.isclose(t[2.0]["schranke"], 1 / 3) and np.isclose(t[4.0]["schranke"], 3 / 7)
    for r in t.values():
        assert r["konstruktion"] <= r["schranke"] + 1e-9 and r["konstruktion"] >= r["schranke"] * (1 - 1e-4)
    assert t[2.0]["teams"] == 3 and t[1.5]["teams"] == 4


def test_zahlenformat():
    assert T.de(3.14159) == "3,14" and T.de(2.0, 0) == "2"
    assert T.proz(0.1234) == "12,3 %" and T.proz(0.5, 0) == "50 %"
    assert T.vorzeichen_proz(-0.25) == "−25,0 %" and T.vorzeichen_proz(0.2) == "+20,0 %"
    assert T.delta(5.0, 3.5) == "+1,50" and T.delta(3.0, 5.0) == "-2,00"
    assert T.tausend(1234567) == "1.234.567"


@pytest.mark.parametrize("name", ["fest", "nur_speicher", "nur_prozessor", "asset", "drf", "pf", "maxnutz"])
def test_jede_regel_hat_eine_erklaerung(name):
    titel, text, formel = T.REGELN_ERKLAERT[name]
    assert titel and text and formel
    assert name in R.REGEL_NAMEN and name in R.KURZ_NAMEN
