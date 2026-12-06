"""Orakel für falsche Angaben: der beste Bericht aus einer dichten Rastersuche mit einem unabhängigen Preisverfahren (brentq statt Halbierung), und die Handbeispiele.

Für die Regeln dieser Demo zählt an der Meldung nur das Verhältnis der beiden Maße; das Orakel durchsucht deshalb den gemeldeten Speicher bei wahr gemeldeten Kernen über vier Zehnerpotenzen
(6001 Punkte, andere Parametrisierung als die Winkelsuche im Code)."""

import numpy as np
import pytest

pytest.importorskip("scipy")
from scipy.optimize import brentq  # noqa: E402

import rft_luege as L  # noqa: E402
import rft_regeln as R  # noqa: E402
from conftest import POOL, anteile, zufallsfaelle  # noqa: E402


def pf_x(b):
    n = len(b)
    d = b[:, 0] - b[:, 1]

    def g(p):
        return float((d / (p * b[:, 0] + (1 - p) * b[:, 1])).sum())

    p = 0.0 if g(0.0) <= 0 else (1.0 if g(1.0) >= 0 else brentq(g, 0.0, 1.0, xtol=1e-15, rtol=1e-14))
    return 1.0 / (n * (p * b[:, 0] + (1 - p) * b[:, 1]))


def drf_x(b):
    d = b.max(axis=1)
    return (1.0 / (b / d[:, None]).sum(axis=0).max()) / d


def bester_gewinn_orakel(regel_x, b, i, punkte=6001):
    ehrlich = regel_x(b)[i]
    best = 0.0
    for r in np.geomspace(1e-2, 1e2, punkte):
        meld = b.copy()
        meld[i] = [b[i, 0], b[i, 0] * r]
        x = regel_x(meld)[i]
        wahr = min(x * meld[i, 0] / b[i, 0], x * meld[i, 1] / b[i, 1])
        best = max(best, wahr / ehrlich - 1.0)
    return best


def test_pf_bester_bericht_gegen_dichte_rastersuche_mit_brentq():
    for k in range(10):
        b = zufallsfaelle(8100 + k, 2 + k % 3, 1, "gemischt", 0.5)[0]
        for i in range(len(b)):
            code = L.bester_bericht("pf", b, i)["gewinn"]
            orakel = bester_gewinn_orakel(pf_x, b, i)
            assert code >= orakel - 1e-9, (b, i, code, orakel)               # die Suche im Code ist nie schlechter als das dichte Raster
            assert code <= orakel + 2e-3 * max(orakel, 1e-3) + 1e-6, (b, i, code, orakel)   # und nicht unplausibel besser (Raster 0,15 % je Schritt)


def test_drf_bester_bericht_ist_nie_ein_gewinn():
    for k in range(10):
        b = zufallsfaelle(8200 + k, 2 + k % 4, 1, "gemischt", 0.5)[0]
        for i in range(len(b)):
            assert L.bester_bericht("drf", b, i)["gewinn"] <= 1e-9
            assert bester_gewinn_orakel(drf_x, b, i, punkte=801) <= 1e-9


def test_handbeispiel_falsche_angabe_team_1_in_h6():
    """Team 1 (10 Kerne, 8 GB) und Team 2 (8 Kerne, 40 GB). Ehrlich gibt proportionale Fairness (5; 6,25). Meldet Team 1 genau 100/3 GB, bekommt es 6 Aufträge (+20 %) und Team 2 genau 5:
    Beide Ressourcen sind dann voll: 6/10 + 5 * 8/100 = 1 Prozessor und 6 * (100/3)/400 + 5 * 40/400 = 1 Speicher. Das Orakel-Raster (0,15 % je Schritt) trifft den Gipfel nicht ganz."""
    b = anteile((10, 8), (8, 40))
    assert np.allclose(pf_x(b), [5.0, 6.25], rtol=1e-12)
    best = L.bester_bericht("pf", b, 0)
    gb, kerne = L.meldung_gb(best["meldung"], b, 0)
    assert np.isclose(best["gewinn"], 0.2, atol=1e-6) and np.isclose(gb, 100 / 3, rtol=1e-6) and np.isclose(kerne, 10.0)
    assert np.allclose(best["x_gemeldet"], [6.0, 5.0], rtol=1e-6)
    orakel = bester_gewinn_orakel(pf_x, b, 0)
    assert 0 <= best["gewinn"] - orakel <= 5e-3
    assert abs(L.wirkung_meldung("pf", b, 0, 30.0)["gewinn"]) < 1e-9 and abs(L.wirkung_meldung("pf", b, 0, 40.0)["gewinn"]) < 1e-9     # außerhalb des Fensters zwischen 30 und 40 GB lohnt es nicht
    assert L.bester_bericht("drf", b, 0)["gewinn"] <= 1e-9


def test_wirkung_meldung_ehrlich_und_gelogen_sind_konsistent():
    b = anteile((10, 8), (8, 40))
    w = L.wirkung_meldung("pf", b, 0, 8.0)                                    # wahre Angabe: keine Wirkung
    assert abs(w["gewinn"]) < 1e-9 and np.allclose(w["ehrlich"], w["gelogen"])
    w2 = L.wirkung_meldung("pf", b, 0, 33.5)
    meld = b.copy()
    meld[0] = [b[0, 0], 33.5 / 400.0]
    x = pf_x(meld)
    assert np.allclose(w2["gelogen"], x, rtol=1e-8)
    assert np.isclose(w2["wahr"], min(x[0] * meld[0, 0] / b[0, 0], x[0] * meld[0, 1] / b[0, 1]), rtol=1e-8)


def test_kurve_stimmt_mit_einzelwirkungen_ueberein():
    b = anteile((10, 8), (8, 40))
    gbs = np.array([2.0, 8.0, 33.5, 100.0])
    wahr, X = L.kurve("pf", b, 0, gbs)
    for k, gb in enumerate(gbs):
        w = L.wirkung_meldung("pf", b, 0, gb)
        assert np.isclose(wahr[k], w["wahr"], rtol=1e-12) and np.allclose(X[k], w["gelogen"], rtol=1e-12)


def test_blinde_luege_lam_null_ist_ehrlich_und_ohne_wirkung():
    for b in list(zufallsfaelle(8300, 3, 5, "gemischt", 0.5)):
        for i in range(3):
            assert abs(L.blind_gewinn(b, i, 0.0)) < 1e-9


def test_meldung_ist_massstabsfrei_gleiches_verhaeltnis_gleiche_wirkung():
    b = anteile((10, 8), (8, 40))
    for name in ("pf", "drf"):
        meld1 = np.array([0.1, 0.0833])
        w1, _ = L.wahre_auftraege_meldung(name, b, 0, meld1[None, :])
        w2, _ = L.wahre_auftraege_meldung(name, b, 0, (meld1 * 3.0)[None, :])
        assert np.isclose(w1[0], w2[0], rtol=1e-9), name


def test_wahre_auftraege_der_ehrlichen_meldung_sind_die_regel_zuteilung():
    for b in zufallsfaelle(8400, 4, 6, "gemischt", 0.5):
        for name in ("drf", "pf", "asset"):
            u, _ = L.wahre_auftraege_meldung(name, b, 1, b[1][None, :])
            assert np.isclose(u[0], R.regel(name, b)[1], rtol=1e-9)
    assert POOL[0] == 100.0
