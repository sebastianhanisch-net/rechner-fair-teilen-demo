"""Die Regeln an Handbeispielen in Brüchen (Mini-Instanzen, jede Zahl von Hand gerechnet) und an Formen, Rändern und Randregeln."""

from fractions import Fraction as Fr

import numpy as np
import pytest

import rft_regeln as R
from conftest import POOL, anteile

# Hand-Instanz 1 (h1): Team 1 (10 Kerne, 8 GB), Team 2 (5 Kerne, 40 GB), Pool (100, 400): a1 = (1/10, 1/50), a2 = (1/20, 1/10).
H1_EXAKT = {
    "fest": (Fr(5), Fr(5)),                         # 1 / (2 * 1/10)
    "drf": (Fr(20, 3), Fr(20, 3)),                  # s = 1 / max(1 + 1/2, 1/5 + 1) = 2/3, d = 1/10
    "nur_speicher": (Fr(100, 11), Fr(20, 11)),      # s = 1 / max(11/2, 2) = 2/11, w = (1/50, 1/10)
    "nur_prozessor": (Fr(50, 11), Fr(100, 11)),     # s = 1 / max(2, 11/5) = 5/11, w = (1/10, 1/20)
    "asset": (Fr(50, 7), Fr(40, 7)),                # s = 6/7, w = (3/25, 3/20)
    "pf": (Fr(50, 9), Fr(80, 9)),                   # beide Ressourcen voll: x1/10 + x2/20 = 1 und x1/50 + x2/10 = 1
    "maxnutz": (Fr(50, 9), Fr(80, 9)),              # Ecke mit beiden Ressourcen voll: 2,0 gegen 1,2 und 1,5 für die Einzelteams
}


def _float(werte):
    return np.array([float(w) for w in werte])


@pytest.mark.parametrize("name", list(H1_EXAKT))
def test_h1_alle_regeln_gegen_brueche(h1, name):
    assert np.allclose(R.regel(name, h1), _float(H1_EXAKT[name]), rtol=1e-9, atol=0)


def test_h1_ressourcen_nach_drf_prozessor_voll_speicher_80_prozent(h1):
    assert np.allclose(R.belegt(h1, R.drf(h1)), [1.0, 0.8], rtol=1e-12)


def test_h1_proportionale_fairness_belegt_beide_ressourcen_ganz(h1):
    assert np.allclose(R.belegt(h1, R.pf(h1)), [1.0, 1.0], rtol=1e-9)


def test_h1_preis_des_prozessors_ist_der_gleichgewichtspreis(h1):
    # Budget 1/2 je Team; beide Ressourcen sind voll, also liegt der Preis strikt zwischen 0 und 1 und jedes Team gibt sein Budget aus
    p = float(R.pf_preis(h1))
    q = p * h1[:, 0] + (1 - p) * h1[:, 1]
    assert np.allclose(R.pf(h1) * q, 0.5, rtol=1e-9)           # jedes Team gibt sein Budget aus
    assert 0 < p < 1


# Hand-Instanz 2 (h2, Gegenfall): beide Teams brauchen vor allem Prozessor: a1 = (1/10, 1/50), a2 = (2/25, 1/20).
def test_h2_drf_pf_und_fest_fallen_zusammen_und_der_speicher_bleibt_frei(h2):
    fest = _float((Fr(5), Fr(25, 4)))
    assert np.allclose(R.fest(h2), fest, rtol=1e-12)
    assert np.allclose(R.drf(h2), fest, rtol=1e-12)
    assert np.allclose(R.pf(h2), fest, rtol=1e-12)
    bel = R.belegt(h2, R.drf(h2))
    assert np.allclose(bel, [1.0, 0.4125], rtol=1e-12)         # 5/50 + (25/4)/20 = 33/80


def test_h2_preis_am_rand_der_speicher_ist_gratis(h2):
    assert float(R.pf_preis(h2)) == 1.0
    assert R.preis_eindeutig(h2)


def test_h2_mit_obergrenze_gibt_drf_den_rest_weiter(h2):
    x = R.gleich_hoch_kappe(h2, h2.max(axis=1), np.array([3.0, np.inf]))
    assert np.allclose(x, [3.0, 8.75], rtol=1e-12)             # 1 - 3/10 = 7/10 Prozessor für Team 2: (7/10) / (2/25) = 35/4
    assert np.allclose(R.regel_kappe("drf", h2, np.array([3.0, np.inf])), x)


def test_obergrenze_nie_bindend_gibt_die_regel_ohne_obergrenze(h1):
    grosse = np.array([1e9, 1e9])
    for name in R.MIT_OBERGRENZE:
        assert np.allclose(R.regel_kappe(name, h1, grosse), R.regel(name, h1), rtol=1e-12), name


def test_obergrenze_null_laesst_das_team_leer_und_gibt_alles_weiter(h1):
    x = R.regel_kappe("drf", h1, np.array([0.0, np.inf]))
    assert x[0] == 0.0 and np.isclose(x[1], 1 / h1[1].max())


def test_obergrenzen_aller_teams_unter_dem_bedarf_lassen_kapazitaet_frei(h1):
    x = R.regel_kappe("drf", h1, np.array([1.0, 1.0]))
    assert np.allclose(x, [1.0, 1.0]) and (R.belegt(h1, x) < 0.5).all()


def test_speicher_verdoppelt_nimmt_team_1_ein_viertel(h1):
    b2 = h1 / np.array([1.0, 2.0])                              # a1 = (1/10, 1/100), a2 = (1/20, 1/20)
    assert np.allclose(R.drf(b2), [5.0, 10.0], rtol=1e-12)      # L1 = 2, L2 = 11/10, s = 1/2
    assert np.isclose(R.verlust(R.drf(h1), R.drf(b2)), 0.25, rtol=1e-12)


def test_nachruesten_nur_speicher_fair_und_nur_prozessor_fair_schadet_nie(h1):
    for name in ("nur_speicher", "nur_prozessor"):
        for k in (1.0, 1.5, 2.0, 10.0):
            for j in (1.0, 1.7):
                assert R.verlust(R.regel(name, h1), R.regel(name, h1 / np.array([j, k]))) <= 1e-12


def test_vektorisierung_gibt_dasselbe_wie_der_einzelaufruf(h1, h2):
    stapel = np.stack([h1, h2, h1[::-1]])
    for name in R.REGELN:
        gemeinsam = R.regel(name, stapel)
        assert gemeinsam.shape == (3, 2)
        for k in range(3):
            assert np.allclose(gemeinsam[k], R.regel(name, stapel[k]), rtol=1e-12), name
    assert R.fest(stapel).shape == (3, 2)


def test_alle_regeln_passen_in_den_pool_und_lassen_nichts_liegen_wenn_nicht_noetig(h1, h2):
    for b in (h1, h2):
        for name in R.REGELN:
            bel = R.belegt(b, R.regel(name, b))
            assert (bel <= 1 + 1e-9).all(), name
        for name in ("nur_speicher", "nur_prozessor", "asset", "drf", "pf", "maxnutz"):
            assert R.belegt(b, R.regel(name, b)).max() > 1 - 1e-9, name   # eine Ressource ist voll


def test_belegt_und_auslastung(h1):
    x = np.array([5.0, 5.0])
    assert np.allclose(R.belegt(h1, x), [0.75, 0.6])
    assert np.isclose(R.auslastung(h1, x), 0.675)


def test_verlust_zaehlt_nur_den_groessten_relativen_verlust():
    alt = np.array([[4.0, 2.0], [0.0, 3.0]])
    neu = np.array([[3.0, 3.0], [1.0, 3.0]])
    assert np.allclose(R.verlust(alt, neu), [0.25, 0.0])          # Team mit 0 Aufträgen vorher zählt nicht
    assert R.verlust(np.array([1.0, 1.0]), np.array([2.0, 2.0])) == 0.0


def test_wahre_auftraege_ist_das_minimum_ueber_beide_ressourcen():
    b_wahr = np.array([0.1, 0.02])
    assert np.isclose(R.wahre_auftraege(np.array([0.5, 0.5]), b_wahr), 5.0)     # Prozessor: 0,5 / 0,1
    assert np.isclose(R.wahre_auftraege(np.array([0.5, 0.01]), b_wahr), 0.5)    # Speicher: 0,01 / 0,02


def test_neid_hand_beispiel_ungleiche_zuteilung():
    # Team 1 (1/10, 1/10) und Team 2 (1/10, 1/10) gleich: Team 1 hat 9, Team 2 hat 1 Auftrag: Team 2 beneidet Team 1
    b = np.array([[0.1, 0.1], [0.1, 0.1]])
    assert R.neid(b, np.array([9.0, 1.0]))
    assert not R.neid(b, np.array([5.0, 5.0]))


def test_neidfrei_unter_den_regeln_gleichen_masses_in_h1(h1):
    for name in ("fest", "nur_speicher", "nur_prozessor", "asset", "drf", "pf"):
        assert not R.neid(h1, R.regel(name, h1)), name


# ---------------------------------------------------------------- Ränder

def test_ein_team_bekommt_den_ganzen_pool():
    b = anteile((10, 8))
    for name in ("fest", "nur_speicher", "nur_prozessor", "asset", "drf", "pf", "maxnutz"):
        assert np.allclose(R.regel(name, b), [10.0]), name        # 1 / 0,1


def test_zwei_gleiche_teams_teilen_gleich():
    b = anteile((10, 8), (10, 8))
    for name in R.REGELN:
        if name == "maxnutz":
            continue                                               # bei Gleichstand wählt die Gleichstandsregel ein Team
        assert np.allclose(R.regel(name, b), [5.0, 5.0], rtol=1e-12), name


def test_maxnutz_gleichstand_waehlt_das_team_mit_dem_kleinsten_index():
    b = anteile((10, 8), (10, 8))
    assert np.allclose(R.maxnutz(b), [10.0, 0.0])


def test_ausgeglichene_teams_beide_ressourcen_fuellen_sich_gemeinsam():
    b = anteile((10, 40), (20, 80))                                # beide Anteile gleich: a = (1/10, 1/10), (1/5, 1/5)
    assert not R.preis_eindeutig(b)
    assert np.allclose(R.belegt(b, R.pf(b)), [1.0, 1.0], rtol=1e-9)
    assert np.allclose(R.pf(b), [5.0, 2.5], rtol=1e-9)             # Budget 1/2 / Preis 1 / Anteil


def test_gleichstand_der_dominanten_ressource_bei_einem_team_hat_ein_eindeutiges_ergebnis():
    b = anteile((10, 40), (5, 40))                                 # Team 1: a = (1/10, 1/10) (Gleichstand), Team 2: (1/20, 1/10)
    x = R.drf(b)
    assert np.allclose(x, [5.0, 5.0], rtol=1e-12)                  # L1 = 1 + 1/2, L2 = 1 + 1 = 2, s = 1/2, d = (1/10, 1/10)
    assert np.allclose(R.belegt(b, x), [0.75, 1.0])


def test_gleichverteilte_skalierung_des_pools_aendert_die_anteile_nicht():
    a = R.drf(anteile((10, 8), (5, 40)))
    b = R.drf(anteile((20, 16), (10, 80), pool=POOL * 2))
    assert np.allclose(a, b, rtol=1e-12)


def test_neue_nummerierung_der_teams_aendert_nur_die_reihenfolge(h1):
    for name in ("nur_speicher", "nur_prozessor", "asset", "drf", "pf", "fest"):
        assert np.allclose(R.regel(name, h1)[::-1], R.regel(name, h1[::-1]), rtol=1e-12), name


def test_vertauschte_ressourcen_geben_dieselbe_zuteilung(h1):
    for name in ("asset", "drf", "pf", "fest", "maxnutz"):
        assert np.allclose(R.regel(name, h1), R.regel(name, h1[:, ::-1]), rtol=1e-9), name


def test_bundle_invarianz_ein_doppelt_so_grosser_auftrag_halbiert_die_zahl_der_auftraege(h1):
    b = h1.copy()
    b[0] *= 2
    for name in ("nur_speicher", "nur_prozessor", "asset", "drf", "pf"):
        x0, x1 = R.regel(name, h1), R.regel(name, b)
        assert np.isclose(x1[0], x0[0] / 2, rtol=1e-9) and np.isclose(x1[1], x0[1], rtol=1e-9), name


# ---------------------------------------------------------------- ganze Aufträge und Bestandsschutz

def test_drf_ganz_hand_beispiel():
    # Team 1 braucht (0,3; 0,1), Team 2 (0,1; 0,3), dominant je 0,3. Reihenfolge: T1, T2, T1, T2 (Gleichstand: kleinster Index); frei danach (0,2; 0,2): keiner passt mehr
    b = np.array([[0.3, 0.1], [0.1, 0.3]])
    x = R.drf_ganz(b)
    assert x.tolist() == [2, 2]
    assert np.allclose(R.belegt(b, x.astype(float)), [0.8, 0.8])


def test_drf_ganz_scheidet_aus_und_die_uebrigen_fuellen_weiter():
    b = np.array([[0.6, 0.1], [0.05, 0.05]])                       # Team 1 passt nur einmal, Team 2 sehr oft
    x = R.drf_ganz(b)
    assert x[0] == 1 and x[1] == 8                                  # 1 - 0,6 = 0,4 -> 8 Aufträge zu 0,05
    assert (R.belegt(b, x.astype(float)) <= 1 + 1e-12).all()


def test_drf_boden_behaelt_die_alten_auftraege(h1):
    alt = R.drf(h1)
    b2 = h1 / np.array([1.0, 2.0])
    neu = R.drf_boden(b2, alt)
    assert (neu >= alt - 1e-9).all() and (R.belegt(b2, neu) <= 1 + 1e-9).all()
    assert np.allclose(R.drf_boden(h1, alt), alt, rtol=1e-9)        # ohne Nachrüsten bleibt es, wie es ist
