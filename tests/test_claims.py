"""Jede Zahl der README als Test (Spalte „Test“ der Tabelle „Zahl → Test“).

Handbeispiele sind exakt (Brüche, auf die in der README genannten Stellen gerundet); Häufigkeiten aus den gefrorenen Tabellen sind Zählungen auf dem eigenen Zufallserzeuger
und werden mit der Zahl der Fälle als Zählung geprüft. Es sind Zahlen für diesen Erzeuger, keine Häufigkeiten für Rechenzentren. Alle Zahlen laufen über dieselben
Auswertungsfunktionen wie in der App (`rft_evaluation`, `rft_luege`, `rft_frozen`)."""

from fractions import Fraction as Fr

import numpy as np
import pytest

import rft_beweise as B
import rft_constants as C
import rft_evaluation as E
import rft_frozen as F
import rft_luege as L
import rft_regeln as R
import rft_tabellen as T
from conftest import POOL

H1 = np.array([(10, 8), (5, 40)], float)
H2 = np.array([(10, 8), (8, 20)], float)
H6 = np.array([(10, 8), (8, 40)], float)
H_ABGANG = np.array([(4, 40), (8, 20), (10, 4)], float)


def rund(x, stellen=2):
    return float(np.round(x, stellen))


# ---------------------------------------------------------------- Handbeispiel 1: die Regeln

H1_ERWARTET = {"fest": (5.00, 5.00), "drf": (6.67, 6.67), "nur_speicher": (9.09, 1.82), "nur_prozessor": (4.55, 9.09), "asset": (7.14, 5.71), "pf": (5.56, 8.89), "maxnutz": (5.56, 8.89)}


@pytest.mark.parametrize("name", list(H1_ERWARTET))
def test_k1_h1_regeln_auf_zwei_stellen(name):
    x = R.regel(name, R.anteile(H1, POOL))
    assert tuple(rund(v) for v in x) == H1_ERWARTET[name]


def test_k1_h1_exakte_brueche():
    b = R.anteile(H1, POOL)
    assert np.allclose(R.drf(b), [20 / 3, 20 / 3], rtol=1e-12) and np.allclose(R.pf(b), [50 / 9, 80 / 9], rtol=1e-9)
    assert np.allclose(R.nur_speicher(b), [100 / 11, 20 / 11], rtol=1e-12) and np.allclose(R.nur_prozessor(b), [50 / 11, 100 / 11], rtol=1e-12)
    assert np.allclose(R.asset(b), [50 / 7, 40 / 7], rtol=1e-12)
    assert Fr(20, 3) * Fr(1, 10) + Fr(20, 3) * Fr(1, 20) == 1                     # DRF: Prozessor voll
    assert Fr(20, 3) * Fr(1, 50) + Fr(20, 3) * Fr(1, 10) == Fr(4, 5)              # DRF: Speicher 80 %


def test_k2_h1_belegung_unter_drf_und_pf():
    b = R.anteile(H1, POOL)
    assert np.allclose(R.belegt(b, R.drf(b)), [1.0, 0.8], rtol=1e-12)
    assert np.allclose(R.belegt(b, R.pf(b)), [1.0, 1.0], rtol=1e-9)


def test_k3_h1_nur_speicher_und_nur_prozessor_lassen_je_ein_team_unter_den_festen_anteil_asset_nicht():
    b = R.anteile(H1, POOL)
    assert (R.nur_speicher(b) < R.fest(b)).sum() == 1 and (R.nur_prozessor(b) < R.fest(b)).sum() == 1 and (R.asset(b) < R.fest(b)).sum() == 0
    assert (R.drf(b) >= R.fest(b)).all() and (R.pf(b) >= R.fest(b)).all()


# ---------------------------------------------------------------- Handbeispiel 2: Gegenfall und Obergrenze

def test_k4_h2_drf_pf_und_fest_fallen_zusammen_und_58_75_prozent_speicher_bleiben_frei():
    b = R.anteile(H2, POOL)
    for name in ("fest", "drf", "pf"):
        assert np.allclose(R.regel(name, b), [5.0, 6.25], rtol=1e-12), name
    assert np.isclose(1 - R.belegt(b, R.drf(b))[1], 0.5875, rtol=1e-12)


def test_k5_h2_obergrenze_drei_gibt_team_2_8_75_statt_6_25_plus_40_prozent():
    b = R.anteile(H2, POOL)
    x = R.regel_kappe("drf", b, np.array([3.0, np.inf]))
    assert np.allclose(x, [3.0, 8.75], rtol=1e-12)
    assert np.isclose(x[1] / R.fest(b)[1] - 1, 0.4, rtol=1e-12)
    art, text = E.verdict_gegenfall(E.teilung(_einstellungen("Mit Obergrenze")))
    assert art == "warning" and "8,75" in text and "+40 %" in text


def _einstellungen(preset, **kw):
    import rft_szenario as S
    p = dict(C.PRESETS[preset])
    p.update(kw)
    return S.Settings(modus=p["modus"], n_eigene=p["n_eigene"], teams=((p["t1k"], p["t1g"]), (p["t2k"], p["t2g"]), (p["t3k"], p["t3g"])), kappen=(p["kappe1"], p["kappe2"], p["kappe3"]),
                      n_zufall=p["n_zufall"], p_cpu=p["p_cpu"], familie=p["familie"], seed=p["seed"], plus_kerne=p["plus_kerne"], plus_gb=p["plus_gb"], abgang=p["abgang"],
                      luege_team=p["luege_team"], luege_gb=p["luege_gb"], regel=p["regel"])


# ---------------------------------------------------------------- Nachrüsten

def test_k6_speicher_verdoppelt_drf_team_1_verliert_25_prozent_pf_10_prozent():
    d = E.nachruesten(H1, POOL, 0, 400, "drf")
    assert np.allclose(d.x_alt, [20 / 3, 20 / 3]) and np.allclose(d.x_neu, [5.0, 10.0], rtol=1e-12)
    assert np.isclose(1 - d.x_neu[0] / d.x_alt[0], 0.25, rtol=1e-12)
    p = E.nachruesten(H1, POOL, 0, 400, "pf")
    assert np.allclose(p.x_alt, [50 / 9, 80 / 9], rtol=1e-9) and np.allclose(p.x_neu, [5.0, 10.0], rtol=1e-9)
    assert np.isclose(1 - p.x_neu[0] / p.x_alt[0], 0.10, rtol=1e-9)


def test_k7_plus_200_gb_drf_team_1_verliert_14_3_prozent_team_2_gewinnt_28_6_prozent():
    d = E.nachruesten(H1, POOL, 0, 200, "drf")
    assert np.allclose(d.x_neu, [40 / 7, 60 / 7], rtol=1e-9)
    assert np.isclose(1 - d.x_neu[0] / d.x_alt[0], 1 / 7, rtol=1e-9) and np.isclose(d.x_neu[1] / d.x_alt[1] - 1, 2 / 7, rtol=1e-9)
    p = E.nachruesten(H1, POOL, 0, 200, "pf")
    assert np.isclose(1 - p.x_neu[0] / p.x_alt[0], 0.10, rtol=1e-9)


def test_k8_bestandsschutz_team_2_bleibt_unter_dem_neuen_festen_anteil():
    nr = E.nachruesten(H1, POOL, 0, 200, "drf", bestand=True)
    assert np.allclose(nr.x_neu, nr.x_alt, rtol=1e-9) and np.allclose(nr.fest_neu, [5.0, 7.5])
    assert np.isclose(1 - nr.x_neu[1] / nr.fest_neu[1], 1 - (20 / 3) / 7.5, rtol=1e-9)         # 11,1 %


def test_k9_schranke_je_faktor_und_konstruktion():
    erwartet = {1.1: 8.33, 1.5: 25.0, 2.0: 33.33, 4.0: 42.86}
    zeilen = {z["faktor"]: z for z in B.schranke_tabelle()}
    for f, proz in erwartet.items():
        assert rund(100 * E.verlust_schranke_drf(f)) == proz
        assert np.isclose(zeilen[f]["konstruktion"], zeilen[f]["schranke"], rtol=1e-4)               # die Konstruktion erreicht die Schranke fast
        assert zeilen[f]["konstruktion"] <= zeilen[f]["schranke"] + 1e-12                              # und überschreitet sie nie
    assert [zeilen[f]["teams"] for f in (1.1, 1.5, 2.0, 4.0)] == [12, 4, 3, 7]


def test_k10_server_dazu_garantierter_faktor_1_071_und_h1_gewinnt_beide():
    assert rund(E.garantie_drf(1.25, 1.5), 3) == 1.071
    nr = E.nachruesten(H1, POOL, 25, 200, "drf")
    assert np.allclose(nr.x_neu, [7.8125, 9.375], rtol=1e-12)
    assert np.allclose(nr.x_neu / nr.x_alt - 1, [0.171875, 0.40625], rtol=1e-9)
    assert rund(E.garantie_drf(1.25, 1.3), 3) == 1.204


def test_k11_bedingung_der_garantie_ab_welchem_wachstum():
    assert E.garantie_drf(1.25, 1.5) >= 1 and E.garantie_drf(1.25, 1.75) < 1                    # 2 * 1,75 / 2,75 = 1,27 > 1,25
    assert E.verdict_server(25, 200, POOL, "drf")[0] == "success" and E.verdict_server(25, 300, POOL, "drf")[0] == "warning"


# ---------------------------------------------------------------- Unmöglichkeit (Rechnung 3)

def test_k12_unmoeglichkeit_zahlen_an_h1():
    u = B.unmoeglichkeit((10, 8), (5, 40), (100, 400))
    assert (u["faktor_speicher"], u["faktor_prozessor"]) == (2.0, 5.0)
    assert np.allclose(u["x_mehr_speicher"], [5, 10]) and np.allclose(u["x_mehr_prozessor"], [25, 5]) and np.allclose(u["erlaubt_klein"], [5, 5])
    assert np.allclose(u["belegt_klein"], [0.75, 0.6]) and np.allclose(u["frei_klein"], [0.25, 0.4])


# ---------------------------------------------------------------- Abgang

def test_k13_abgang_unter_pf_team_1_verliert_ein_drittel_unter_drf_niemand():
    x0, x1, v = E.abgang(H_ABGANG, POOL, 2, "pf")
    assert np.allclose(x0, [7.5, 30 / 7, 25 / 7], rtol=1e-9) and np.allclose(x1, [5.0, 10.0], rtol=1e-9)
    assert np.isclose(v[0], 1 / 3, rtol=1e-9) and v[1] < 0
    _, _, v2 = E.abgang(H_ABGANG, POOL, 2, "drf")
    assert (v2 < 0).all()


# ---------------------------------------------------------------- falsche Angabe (Handbeispiel 6)

def test_k14_falsche_angabe_pf_gibt_20_prozent_bei_33_1_3_gb_und_das_fenster_ist_30_bis_40_gb():
    b = R.anteile(H6, POOL)
    assert np.allclose(R.pf(b), [5.0, 6.25], rtol=1e-9)
    lg = E.luege(H6, POOL, 1, 33.5, "pf")
    gb, kerne = L.meldung_gb(lg.pf_best["meldung"], b, 0)
    assert np.isclose(lg.pf_best["gewinn"], 0.2, atol=1e-6) and np.isclose(gb, 100 / 3, rtol=1e-6) and np.isclose(kerne, 10.0)
    assert np.allclose(lg.pf_best["x_gemeldet"], [6.0, 5.0], rtol=1e-6)
    assert rund(100 * lg.manuell["gewinn"], 1) == 19.4
    assert lg.drf_best["gewinn"] <= 1e-9
    assert L.wirkung_meldung("pf", b, 0, 30.0)["gewinn"] < 1e-9 and L.wirkung_meldung("pf", b, 0, 40.0)["gewinn"] < 1e-9
    assert L.wirkung_meldung("pf", b, 0, 30.25)["gewinn"] > 0 and L.wirkung_meldung("pf", b, 0, 39.75)["gewinn"] > 0
    assert L.wirkung_meldung("pf", b, 0, 45.0)["gewinn"] < 0 and rund(100 * L.wirkung_meldung("pf", b, 0, 45.0)["gewinn"], 1) == -11.1
    assert abs(L.wirkung_meldung("pf", b, 0, 20.0)["gewinn"]) < 1e-9


# ---------------------------------------------------------------- gefrorene Häufigkeiten

def test_k20_speicher_1_5_gesamt_6000_faelle_drf_pf_asset():
    f = "speicher_1.5_gt1"
    n = 6000
    assert (round(F.regel_zeile("drf")[f] * n), round(F.regel_zeile("pf")[f] * n), round(F.regel_zeile("asset")[f] * n)) == (3480, 2954, 3932)
    assert F.regel_zeile("drf")["faelle"] == F.regel_zeile("pf")["faelle"] == n
    assert rund(100 * F.regel_zeile("drf")[f], 1) == 58.0 and rund(100 * F.regel_zeile("pf")[f], 1) == 49.2 and rund(100 * F.regel_zeile("asset")[f], 1) == 65.5
    assert (round(F.regel_zeile("fest")[f] * n), round(F.regel_zeile("nur_speicher")[f] * n)) == (0, 0)


@pytest.mark.parametrize("n,drf,pf", [(2, 31.2, 28.9), (3, 42.7, 42.2), (5, 58.6, 48.3), (10, 75.2, 59.8), (20, 82.4, 67.0)])
def test_k21_speicher_1_5_je_teamzahl_1200_faelle(n, drf, pf):
    d, p = F.regel_zeile("drf", n=n), F.regel_zeile("pf", n=n)
    assert d["faelle"] == p["faelle"] == 1200
    assert rund(100 * d["speicher_1.5_gt1"], 1) == drf and rund(100 * p["speicher_1.5_gt1"], 1) == pf


def test_k22_speicher_2_0_bei_20_teams_und_groesste_verluste():
    assert rund(100 * F.regel_zeile("drf", n=20)["speicher_2.0_gt1"], 1) == 87.6 and rund(100 * F.regel_zeile("pf", n=20)["speicher_2.0_gt1"], 1) == 67.2
    assert rund(100 * max(F.regel_zeile("drf", n=n)["speicher_1.5_max"] for n in C.NS_TABELLE), 1) == 16.6          # unter der Schranke 25 %
    assert rund(100 * F.regel_zeile("drf")["speicher_2.0_max"], 1) == 26.8 and 100 * F.regel_zeile("drf")["speicher_2.0_max"] < 100 * E.verlust_schranke_drf(2.0)
    assert rund(100 * F.regel_zeile("pf")["speicher_1.5_max"], 1) == 68.3


def test_k23_unter_festem_anteil_nach_regel_6000_faelle():
    erwartet = {"fest": 0, "drf": 0, "pf": 0, "nur_speicher": 5114, "nur_prozessor": 3379, "asset": 3696, "maxnutz": 5743}
    for name, zahl in erwartet.items():
        assert round(F.regel_zeile(name)["unter_fest"] * 6000) == zahl, name
    assert rund(100 * 5114 / 6000, 1) == 85.2 and rund(100 * 3379 / 6000, 1) == 56.3 and rund(100 * 3696 / 6000, 1) == 61.6 and rund(100 * 5743 / 6000, 1) == 95.7


def test_k24_neid_und_leerlauf_nur_bei_maximaler_auslastung():
    for name in R.REGELN:
        z = F.regel_zeile(name)
        assert (round(z["neid"] * 6000) > 0) == (name == "maxnutz")
    assert round(F.regel_zeile("maxnutz")["neid"] * 6000) == 5743                       # „Neid in 5743 von 6000 Fällen“ (README)
    assert rund(100 * F.regel_zeile("maxnutz")["leer"], 1) == 61.9 and F.regel_zeile("drf")["leer"] == 0.0


def test_k25_mittlere_auslastung_je_regel():
    erwartet = {"fest": 75.1, "nur_speicher": 76.5, "nur_prozessor": 79.9, "asset": 84.8, "drf": 85.6, "pf": 91.8, "maxnutz": 95.3}
    for name, v in erwartet.items():
        assert rund(100 * F.regel_zeile(name)["auslastung"], 1) == v, name


def test_k26_abgang_pf_1096_von_6000_drf_nie():
    assert round(F.regel_zeile("pf")["abgang_gt1"] * 6000) == 1096 and rund(100 * 1096 / 6000, 1) == 18.3
    assert F.regel_zeile("drf")["abgang_gt1"] == 0 and F.regel_zeile("asset")["abgang_gt1"] == 0 and F.regel_zeile("fest")["abgang_gt1"] == 0
    assert F.regel_zeile("pf", n=2)["abgang_gt1"] == 0
    assert rund(100 * F.regel_zeile("pf", n=10)["abgang_gt1"], 1) == 29.7 and rund(100 * F.regel_zeile("pf", n=20)["abgang_gt1"], 1) == 33.4


def test_k27_zustand_vorher_speicher_1_5():
    assert F.zustand_zeile("drf", "speicher_frei")[0] == 4187 and rund(100 * F.zustand_zeile("drf", "speicher_frei")[1], 0) == 66
    assert F.zustand_zeile("pf", "speicher_frei") == (2621, 0.0)
    assert F.zustand_zeile("drf", "gleicher_schwerpunkt") == (1454, 0.0) and F.zustand_zeile("pf", "gleicher_schwerpunkt") == (1454, 0.0)
    assert F.zustand_zeile("drf", "beide_voll")[0] == 0
    n_voll, anteil = F.zustand_zeile("pf", "beide_voll")
    assert n_voll == 2493 and rund(100 * anteil, 1) == 98.8
    assert F.zustand_zeile("drf", "prozessor_frei")[0] == 1813 and rund(100 * F.zustand_zeile("drf", "prozessor_frei")[1], 0) == 39


def test_k28_server_zeilen():
    z = F.server_zeile(0.25, 0.30)
    assert z["faelle"] == 3000 and z["drf"]["gt1"] == 0 and z["pf"]["gt1"] == 24 and z["pf"]["gt0"] == 27 and rund(100 * z["pf"]["gt1"] / 3000, 1) == 0.8 and rund(100 * z["pf"]["groesst"], 1) == 11.1
    assert F.server_zeile(0.25, 0.25)["pf"]["gt1"] == 0 and F.server_zeile(0.25, 0.25)["drf"]["gt1"] == 0
    z = F.server_zeile(0.0, 0.25)
    assert (z["drf"]["gt1"], z["pf"]["gt1"]) == (1534, 1454) and (rund(100 * 1534 / 3000, 1), rund(100 * 1454 / 3000, 1)) == (51.1, 48.5)
    z = F.server_zeile(0.25, 0.0)
    assert (z["drf"]["gt1"], z["pf"]["gt1"]) == (1141, 1736)
    z = F.server_zeile(0.10, 0.50)
    assert z["drf"]["gt1"] == 48 and rund(100 * z["drf"]["groesst"], 1) == 6.9


# (plus Kerne, plus Speicher) -> (DRF mit Verlust über 1 %, größter DRF-Verlust in %, PF mit Verlust über 1 %, größter PF-Verlust in %); 3000 Fälle je Zeile
SERVER_ERWARTET = {(0.25, 0.25): (0, 0.0, 0, 0.0), (0.25, 0.30): (0, 0.0, 24, 11.1), (0.25, 0.50): (0, 0.0, 172, 36.9), (0.25, 0.75): (0, 0.0, 303, 43.5),
                   (0.10, 0.50): (48, 6.9, 744, 48.6), (0.0, 0.25): (1534, 12.5, 1454, 49.5), (0.25, 0.0): (1141, 12.8, 1736, 55.6)}


@pytest.mark.parametrize("zuwachs", list(SERVER_ERWARTET))
def test_k28b_alle_serverzeilen_und_drf_bleibt_unter_der_schranke(zuwachs):
    drf, drf_max, pf, pf_max = SERVER_ERWARTET[zuwachs]
    z = F.server_zeile(*zuwachs)
    assert z["faelle"] == 3000 and (z["drf"]["gt1"], z["pf"]["gt1"]) == (drf, pf)
    assert (rund(100 * z["drf"]["groesst"], 1), rund(100 * z["pf"]["groesst"], 1)) == (drf_max, pf_max)
    g = E.garantie_drf(1 + zuwachs[0], 1 + zuwachs[1])
    assert z["drf"]["groesst"] <= max(0.0, 1 - g) + 1e-9                               # der größte beobachtete DRF-Verlust liegt unter der Schranke aus Rechnung 4 und 5


def test_k29_server_bedingung_gilt_in_der_tabelle_fuer_drf():
    for dk, dg in ((0.25, 0.25), (0.25, 0.30), (0.25, 0.50)):
        assert E.garantie_drf(1 + dk, 1 + dg) >= 1 and F.server_zeile(dk, dg)["drf"]["gt0"] == 0
    for dk, dg in ((0.1, 0.5), (0.0, 0.25), (0.25, 0.0)):
        z = F.server_zeile(dk, dg)
        assert (E.garantie_drf(1 + dk, 1 + dg) < 1 or dk == 0 or dg == 0) and z["drf"]["gt0"] > 0


def test_k30_andere_erzeuger_speicher_1_5():
    z = {r["name"]: r for r in F.varianten()}
    erwartet = {"Grundmischung": (3000, 1711, 1444), "p = 0,9 statt 0,5 und 0,8": (1500, 502, 223), "p = 0,5, Familie gegensätzlich": (500, 227, 404),
                "Verhältnis log-gleichverteilt (0,01 bis 1), p = 0,5": (3000, 1298, 2220), "nur fünf feste Auftragstypen": (3000, 1482, 2193)}
    assert set(z) == set(erwartet)
    for name, (n, d, p) in erwartet.items():
        assert (z[name]["faelle"], z[name]["drf_gt1"], z[name]["pf_gt1"]) == (n, d, p), name
    assert [round(100 * z[k]["drf_gt1"] / z[k]["faelle"]) for k in erwartet] == [57, 33, 45, 43, 49]
    assert [round(100 * z[k]["pf_gt1"] / z[k]["faelle"]) for k in erwartet] == [48, 15, 81, 74, 73]


def test_k31_bestandsschutz():
    z = {r["faktor"]: r for r in F.bestand_zeilen()}
    assert all(r["faelle"] == 3000 for r in z.values())
    assert (z[1.5]["ohne_schutz_gt1"], z[1.5]["unter_fest"]) == (1724, 1626) and rund(100 * z[1.5]["rueckstand_median"], 1) == 16.4 and rund(100 * z[1.5]["rueckstand_max"], 1) == 31.6
    assert (z[1.1]["ohne_schutz_gt1"], z[1.1]["unter_fest"]) == (1009, 667) and rund(100 * z[1.1]["rueckstand_median"], 1) == 4.2
    assert rund(100 * z[1.1]["rueckstand_max"], 1) == 8.4                                # „größter Rückstand 8,4 %“ bei ×1,1 (README)
    assert (z[2.0]["ohne_schutz_gt1"], z[2.0]["unter_fest"]) == (1850, 1834) and rund(100 * z[2.0]["rueckstand_median"], 1) == 23.3 and rund(100 * z[2.0]["rueckstand_max"], 1) == 48.6


def test_k32_ganze_auftraege():
    z = {(r["auftrag_lo"], r["n"]): r for r in F.ganz_zeilen()}
    assert all(r["faelle"] == 600 for r in z.values())
    assert [z[k]["verliert_ganzen"] for k in ((0.01, 2), (0.01, 5), (0.05, 2), (0.05, 5))] == [151, 329, 83, 233]


def test_k33_obergrenzen():
    z = {(r["u_lo"], r["u_hi"]): r for r in F.kappe_zeilen()}
    assert all(r["alle_faelle"] == 3000 for r in z.values())
    assert z[(0.2, 1.0)]["speicher_15_gt1"] == 0 and z[(0.5, 2.0)]["speicher_15_gt1"] == 671 and z[(1.0, 4.0)]["speicher_15_gt1"] == 1641 and z[(50.0, 50.0)]["speicher_15_gt1"] == 1766
    assert z[(0.2, 1.0)]["gleich_mehr"] == 0 and z[(0.5, 2.0)]["gleich_mehr"] == 433 and z[(0.5, 2.0)]["gleich_faelle"] == 703 and rund(100 * z[(0.5, 2.0)]["gemischt_median"], 1) == 20.4
    assert z[(0.5, 2.0)]["gemischt_faelle"] == 2297 and rund(100 * z[(0.5, 2.0)]["gleich_median"], 1) == 3.5


@pytest.mark.parametrize("n,zahl,anteil,groesst", [(2, 160, 44.4, 38.8), (3, 185, 51.4, 48.4), (4, 162, 45.0, 44.0), (5, 142, 39.4, 41.2), (10, 70, 19.4, 17.1), (20, 33, 9.2, 3.5)])
def test_k40_luege_mit_kenntnis_pf_je_teamzahl_360_faelle(n, zahl, anteil, groesst):
    z = next(r for r in F.kenntnis_zeilen() if r["n"] == n)
    assert z["faelle"] == 360 and z["regeln"]["pf"]["gt01"] == zahl
    assert rund(100 * zahl / 360, 1) == anteil and rund(100 * z["regeln"]["pf"]["groesst"], 1) == groesst


def test_k41_luege_mit_kenntnis_unter_drf_und_gleich_hohem_mass_nie():
    for z in F.kenntnis_zeilen():
        for name in ("drf", "nur_speicher", "nur_prozessor", "asset"):
            assert z["regeln"][name]["gt01"] == 0 and z["regeln"][name]["groesst"] < 1e-6, (z["n"], name)
    assert rund(100 * F.kenntnis_zeilen()[0]["regeln"]["pf"]["median_gewinner"], 1) == 10.7


def test_k42_blinde_luege_zu_zweit():
    z = F.blind_zeile(2)
    assert (z["faelle"], z["lam"], z["gewinnt"], z["verliert"]) == (600, 0.3, 115, 70)
    assert rund(100 * z["mittel"], 3) == 0.518 and rund(100 * z["zwei_se"], 3) == 0.301 and rund(100 * z["schlechtester"], 1) == -21.8
    assert (rund(100 * 115 / 600, 1), rund(100 * 70 / 600, 1)) == (19.2, 11.7)
    assert abs(z["mittel"]) > z["zwei_se"]                                              # der Mittelwert liegt außerhalb des Bandes um 0
    assert (z["ausgeglichen"]["gewinnt"], z["ausgeglichen"]["verliert"]) == (0, 178) and rund(100 * z["ausgeglichen"]["mittel"], 1) == -8.7


@pytest.mark.parametrize("n,mittel,zwei_se,gewinnt,verliert,schlecht", [(3, -0.005, 0.012, 11.0, 13.7, -1.3), (4, -0.054, 0.017, 8.8, 21.5, -2.3), (5, -0.097, 0.020, 5.3, 28.5, -2.6),
                                                                   (10, -0.217, 0.036, 1.0, 41.0, -4.2), (20, -0.308, 0.047, 0.0, 47.0, -4.8)])
def test_k43_blinde_luege_ab_drei_teams_kein_gewinn_lambda_am_gitterrand(n, mittel, zwei_se, gewinnt, verliert, schlecht):
    z = F.blind_zeile(n)
    assert z["lam"] == 0.01 == min(T.LAMBDAS)                                           # das kleinste Raster-λ wurde gewählt: eine lohnende Übertreibung fand das Raster nicht
    assert rund(100 * z["mittel"], 3) == mittel and rund(100 * z["zwei_se"], 3) == zwei_se and z["faelle"] == 600
    assert (rund(100 * z["gewinnt"] / 600, 1), rund(100 * z["verliert"] / 600, 1), rund(100 * z["schlechtester"], 1)) == (gewinnt, verliert, schlecht)
    if n >= 4:
        assert z["mittel"] < -z["zwei_se"]                                              # ab vier Teams liegt das Mittel klar unter 0
    else:
        assert abs(z["mittel"]) < z["zwei_se"]                                          # bei drei Teams ist es von 0 nicht zu unterscheiden


def test_k44_blind_gewinn_bei_lambda_null_ist_null():
    b = R.anteile(H6, POOL)
    assert abs(L.blind_gewinn(b, 0, 0.0)) < 1e-12

