"""Orakel für die eigenen Rechnungen 1 bis 7 im Formel-Teil: Zufallssuche und Brute Force, dazu eine gezielte Suche nach Gegenbeispielen (Anstieg auf den Verlust).

Die Rechnungen sind für dieses Modell von Hand hergeleitet; hier wird geprüft, dass sich ihre Aussagen an keinem der gesuchten Fälle widerlegen lassen, und dass die
Schranken an ihren Konstruktionen fast angenommen werden (die Schranke ist dann nicht zu locker)."""

import numpy as np
import pytest

pytest.importorskip("scipy")
from scipy.optimize import linprog  # noqa: E402

import rft_beweise as B  # noqa: E402
import rft_evaluation as E  # noqa: E402
import rft_luege as L  # noqa: E402
import rft_regeln as R  # noqa: E402
from conftest import anteile, gemischte_faelle, zufallsfaelle  # noqa: E402

FAELLE = gemischte_faelle(9000, 216, ns=(2, 3, 4, 6))
GLEICH_HOCH = ("fest", "nur_speicher", "nur_prozessor", "asset", "drf")


# ---------------------------------------------------------------- Rechnung 1

def test_rechnung_1_neidfrei_fuer_die_vier_regeln_gleichen_masses_und_feste_anteile():
    for b in FAELLE:
        for name in GLEICH_HOCH:
            assert not R.neid(b, R.regel(name, b)), (name, b)


def test_rechnung_1_luegen_lohnt_nie_gleich_welche_meldung_die_anderen_ehrlich():
    rng = np.random.default_rng(1)
    for b in FAELLE[::3]:
        n = len(b)
        i = int(rng.integers(n))
        meld = np.stack([rng.uniform(0.005, 0.3, 300), rng.uniform(0.005, 0.3, 300)], axis=1)
        for name in GLEICH_HOCH:
            u, _ = L.wahre_auftraege_meldung(name, b, i, meld)
            assert u.max() <= R.regel(name, b)[i] * (1 + 1e-9), (name, b, i)


def test_rechnung_1_abgang_schadet_keinem_verbleibenden_team():
    for b in FAELLE:
        for weg in range(len(b)):
            rest = np.delete(b, weg, axis=0)
            for name in GLEICH_HOCH:
                alt = np.delete(R.regel(name, b), weg)
                assert R.verlust(alt, R.regel(name, rest)) <= 1e-9, (name, b, weg)


def test_rechnung_1_nachruesten_schadet_nie_bei_nur_speicher_und_nur_prozessor_fair():
    rng = np.random.default_rng(2)
    for b in FAELLE:
        k = rng.uniform(1.0, 3.0, 2)
        for name in ("nur_speicher", "nur_prozessor"):
            assert R.verlust(R.regel(name, b), R.regel(name, b / k)) <= 1e-9, (name, b, k)


# ---------------------------------------------------------------- Rechnung 2

def test_rechnung_2_drf_gibt_mindestens_den_festen_anteil():
    for b in FAELLE:
        assert (R.drf(b) >= R.fest(b) * (1 - 1e-12)).all()
    # Gleichheit genau bei gleicher dominanter Ressource (Rechnung 6); sonst bekommt mindestens ein Team mehr (ohne Gleichstände der Anteile eines Teams)
    for b in FAELLE:
        if len(set(b.argmax(axis=1))) == 1:
            assert np.allclose(R.drf(b), R.fest(b), rtol=1e-9)
        else:
            assert (R.drf(b) > R.fest(b) * (1 + 1e-9)).any()


# ---------------------------------------------------------------- Rechnung 3

def test_rechnung_3_erzwungene_zuteilungen_per_linearem_programm_und_widerspruch_im_kleinen_pool():
    rng = np.random.default_rng(3)
    for _ in range(40):
        a = np.array([rng.uniform(0.04, 0.2), 0.0])
        a[1] = a[0] * rng.uniform(0.05, 0.9)                      # Team A: Prozessor dominant
        b = np.array([0.0, rng.uniform(0.04, 0.2)])
        b[0] = b[1] * rng.uniform(0.05, 0.9)                      # Team B: Speicher dominant
        res = B.unmoeglichkeit(a * np.array([100, 400]), b * np.array([100, 400]), (100, 400))
        # (a) im Pool mit viel Speicher: Pareto (Prozessor voll) und Teilungsanreiz lassen nur eine Zuteilung zu: größtes und kleinstes x_A mit x >= fest, Prozessor voll
        f = res["faktor_speicher"] * 1.0001
        a2, b2 = a / np.array([1.0, f]), b / np.array([1.0, f])
        fest = np.array([1 / (2 * a2.max()), 1 / (2 * b2.max())])
        for sgn in (1.0, -1.0):
            lp = linprog([sgn, 0.0], A_ub=np.stack([a2, b2], axis=1), b_ub=[1.0, 1.0], A_eq=[[a2[0], b2[0]]], b_eq=[1.0], bounds=[(fest[0], None), (fest[1], None)], method="highs")
            assert lp.status == 0
            assert np.isclose(lp.x[0], res["x_mehr_speicher"][0], rtol=1e-6)
        # (b) im Pool mit viel Prozessor: dasselbe mit dem Speicher
        g = res["faktor_prozessor"] * 1.0001
        a3, b3 = a / np.array([g, 1.0]), b / np.array([g, 1.0])
        fest3 = np.array([1 / (2 * a3.max()), 1 / (2 * b3.max())])
        for sgn in (1.0, -1.0):
            lp = linprog([sgn, 0.0], A_ub=np.stack([a3, b3], axis=1), b_ub=[1.0, 1.0], A_eq=[[a3[1], b3[1]]], b_eq=[1.0], bounds=[(fest3[0], None), (fest3[1], None)], method="highs")
            assert lp.status == 0
            assert np.isclose(lp.x[0], res["x_mehr_prozessor"][0], rtol=1e-6)
        # (c) im kleinen Pool: erlaubt ist höchstens das Minimum, das sind genau die festen Anteile, und davon bleibt von beiden Ressourcen etwas frei
        assert np.allclose(res["erlaubt_klein"], res["fest_klein"], rtol=1e-12)
        assert (res["frei_klein"] > 1e-6).all()


def test_rechnung_3_keine_der_regeln_hat_alle_drei_eigenschaften_im_beispiel():
    b = anteile((10, 8), (5, 40))
    fest_mehr_speicher = R.fest(b / np.array([1.0, 10.0]))
    for name in ("fest", "nur_speicher", "nur_prozessor", "asset", "drf", "pf", "maxnutz"):
        x_klein = R.regel(name, b)
        x_speicher = R.regel(name, b / np.array([1.0, 10.0]))
        x_prozessor = R.regel(name, b / np.array([10.0, 1.0]))
        teilung = (x_klein >= R.fest(b) * (1 - 1e-9)).all()
        pareto = R.belegt(b, x_klein).max() > 1 - 1e-9
        monoton = (x_speicher >= x_klein * (1 - 1e-9)).all() and (x_prozessor >= x_klein * (1 - 1e-9)).all()
        assert not (teilung and pareto and monoton), name
    assert fest_mehr_speicher.shape == (2,)


def test_rechnung_3_unmoeglichkeit_verlangt_die_richtungen():
    with pytest.raises(ValueError):
        B.unmoeglichkeit((5, 40), (10, 8), (100, 400))


# ---------------------------------------------------------------- Rechnung 4 und 5

def faktor_drf(b, k1, k2):
    """Kleinster Faktor x'/x eines Teams unter DRF, wenn die Pools um k1 und k2 wachsen."""
    return float((R.drf(b / np.array([k1, k2])) / R.drf(b)).min())


def test_rechnung_4_und_5_untere_schranke_der_zufallssuche():
    rng = np.random.default_rng(4)
    for b in FAELLE:
        for _ in range(6):
            k1, k2 = np.where(rng.random(2) < 0.8, np.exp(rng.uniform(0, np.log(4), 2)), 1.0)
            assert faktor_drf(b, k1, k2) >= E.garantie_drf(k1, k2) * (1 - 1e-9), (b, k1, k2)


def test_rechnung_4_und_5_gezielte_suche_nach_dem_groessten_verlust_findet_nichts_ueber_der_schranke():
    """Anstieg auf den Verlust: Start bei zufälligen Teams, kleine Änderungen der Anteile werden behalten, wenn der Faktor sinkt."""
    rng = np.random.default_rng(5)
    for f in (1.1, 1.5, 2.0, 4.0):
        schranke = E.garantie_drf(1.0, f)
        for start in range(4):
            n = int(rng.integers(3, 8))
            b = zufallsfaelle(9500 + start, n, 1, "gemischt", 0.5)[0]
            best = faktor_drf(b, 1.0, f)
            for _ in range(400):
                cand = b * np.exp(rng.normal(0, 0.15, b.shape))
                v = faktor_drf(cand, 1.0, f)
                if v < best:
                    b, best = cand, v
            assert best >= schranke * (1 - 1e-9), (f, best, schranke)
            assert 1 - best >= 0.4 * (1 - schranke), (f, best, schranke)      # die Suche kommt der Schranke nahe (sonst sagt sie nichts)


@pytest.mark.parametrize("f", [1.1, 1.5, 2.0, 4.0])
def test_rechnung_4_konstruktion_erreicht_die_schranke_fast(f):
    b, verlust, teams = B.konstruktion_schranke(f)
    schranke = (f - 1) / (2 * f - 1)
    assert verlust <= schranke + 1e-9
    assert verlust >= schranke * (1 - 1e-4)
    assert teams == len(b)


def test_rechnung_5_bedingung_und_garantie_hand_werte():
    assert np.isclose(E.garantie_drf(1.25, 1.5), 1.25 * 1.5 / (2 * 1.5 - 1.25))
    assert E.garantie_drf(1.25, 1.5) > 1.0                       # +25 % Kerne, +50 % Speicher: niemand verliert
    assert E.garantie_drf(1.0, 1.25) < 1.0
    assert np.isclose(E.garantie_drf(1.0, 2.0), 2.0 / 3.0)       # Speicher verdoppelt: höchstens ein Drittel Verlust
    assert np.isclose(E.verlust_schranke_drf(2.0), 1 / 3)
    assert E.garantie_drf(0.9, 1.5) is None                      # Verkleinern: keine Aussage
    for k1, k2 in ((1.25, 1.5), (1.3, 1.3), (2.0, 3.0), (1.2, 1.2)):                 # Bedingung l >= 2h/(h+1) <=> garantierter Faktor >= 1
        lo, hi = sorted((k1, k2))
        assert (E.garantie_drf(k1, k2) >= 1 - 1e-12) == (lo >= 2 * hi / (hi + 1) - 1e-12)


def test_rechnung_5_wo_die_bedingung_gilt_verliert_unter_drf_niemand():
    rng = np.random.default_rng(6)
    for b in FAELLE:
        for _ in range(3):
            hi = rng.uniform(1.0, 3.0)
            lo = rng.uniform(2 * hi / (hi + 1), hi)
            for k1, k2 in ((lo, hi), (hi, lo)):
                assert R.verlust(R.drf(b), R.drf(b / np.array([k1, k2]))) <= 1e-9, (b, k1, k2)


# ---------------------------------------------------------------- Rechnung 6 und 7

def test_rechnung_6_gleiche_dominante_ressource_drf_pf_und_fest_fallen_zusammen():
    treffer = 0
    for b in FAELLE:
        if len(set(b.argmax(axis=1))) == 1:
            treffer += 1
            assert np.allclose(R.drf(b), R.fest(b), rtol=1e-9)
            assert np.allclose(R.pf(b), R.fest(b), rtol=1e-9)
            assert R.belegt(b, R.drf(b)).min() <= 1 + 1e-12
    assert treffer >= 15


def test_rechnung_7_pf_aendert_sich_nicht_wenn_die_freie_ressource_waechst():
    rng = np.random.default_rng(7)
    treffer = 0
    for b in FAELLE:
        x = R.pf(b)
        bel = R.belegt(b, x)
        for r in (0, 1):
            if bel[r] < 1 - 1e-6:                                   # diese Ressource ist nicht voll
                treffer += 1
                k = np.ones(2)
                k[r] = rng.uniform(1.0, 5.0)
                assert np.allclose(R.pf(b / k), x, rtol=1e-8), (b, r)
    assert treffer >= 10
