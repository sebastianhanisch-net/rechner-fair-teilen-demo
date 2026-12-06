"""Orakel für die Regeln: Jede Zuteilung wird auf einem anderen Weg aus den Annahmen neu bestimmt (Lineares Programm, Rastersuche, numerische Optimierung, anderes Nullstellenverfahren).

Keine Funktion aus `rft_regeln` wird als Vergleichswert benutzt, nur als geprüfter Gegenstand."""

import numpy as np
import pytest

pytest.importorskip("scipy")
from scipy.optimize import brentq, linprog, minimize  # noqa: E402

import rft_regeln as R  # noqa: E402
from conftest import anteile, gemischte_faelle, zufallsfaelle  # noqa: E402

FAELLE = gemischte_faelle(5000, 216, ns=(2, 3, 4, 6))        # 216 Fälle mit 2 bis 6 Teams


def _lp(c, A_ub, b_ub, A_eq=None, b_eq=None):
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=(0, None), method="highs")
    assert res.status == 0, res.message
    return res


# ---------------------------------------------------------------- gleich hohes Maß: LP und Raster

MASS = {"nur_speicher": lambda b: b[:, 1], "nur_prozessor": lambda b: b[:, 0], "asset": lambda b: b.sum(axis=1), "drf": lambda b: b.max(axis=1)}


def lp_gleich_hoch(b, w):
    """max s unter x_i w_i = s (alle i) und den Poolgrenzen, als Lineares Programm in (x, s)."""
    n = len(w)
    c = np.zeros(n + 1)
    c[-1] = -1.0
    A_ub = np.hstack([b.T, np.zeros((2, 1))])
    A_eq = np.hstack([np.diag(w), -np.ones((n, 1))])
    res = _lp(c, A_ub, [1.0, 1.0], A_eq, np.zeros(n))
    return res.x[:n]


@pytest.mark.parametrize("name", list(MASS))
def test_gleich_hohes_mass_gegen_lineares_programm(name):
    for b in FAELLE:
        assert np.allclose(R.regel(name, b), lp_gleich_hoch(b, MASS[name](b)), rtol=1e-7, atol=1e-9), (name, b)


def raster_gleich_hoch(b, w, schritt=1e-4):
    """Auffüllen als Rastersuche: das größte Maß s auf einem feinen Raster, bei dem noch nichts überläuft (ohne die Formel s = 1 / max)."""
    s = np.arange(schritt, 1.0 / b.shape[0] * 4, schritt)
    last = (s[:, None, None] / w[None, :, None] * b[None]).sum(axis=1)       # (K, 2)
    ok = (last <= 1.0).all(axis=1)
    return s[ok].max() / w


@pytest.mark.parametrize("name", ["drf", "asset"])
def test_auffuellen_als_rastersuche(name):
    for b in FAELLE[::6]:
        x = R.regel(name, b)
        assert np.allclose(x, raster_gleich_hoch(b, MASS[name](b)), rtol=2e-3 * len(b)), (name, b)


def test_feste_anteile_aus_der_definition():
    for b in FAELLE[::4]:
        n = len(b)
        # jedes Team bekommt 1/n von jeder Ressource; Aufträge = Minimum über die Ressourcen von (1/n) / Anteil
        erwartet = np.array([min((1.0 / n) / b[i, 0], (1.0 / n) / b[i, 1]) for i in range(n)])
        assert np.allclose(R.fest(b), erwartet, rtol=1e-12)


# ---------------------------------------------------------------- proportionale Fairness

def pf_orakel(b):
    """Proportionale Fairness über die Preise mit brentq (anderes Nullstellenverfahren als die Halbierung im Code): x_i = 1 / (n (p a_i1 + (1 - p) a_i2))."""
    n = len(b)
    d = b[:, 0] - b[:, 1]

    def g(p):
        return float((d / (p * b[:, 0] + (1 - p) * b[:, 1])).sum())

    if g(0.0) <= 0:
        p = 0.0
    elif g(1.0) >= 0:
        p = 1.0
    else:
        p = brentq(g, 0.0, 1.0, xtol=1e-15, rtol=1e-14)
    x = 1.0 / (n * (p * b[:, 0] + (1 - p) * b[:, 1]))
    return x, p


def test_pf_gegen_das_preisverfahren_mit_brentq_und_komplementaritaet():
    for b in FAELLE:
        x, p = pf_orakel(b)
        assert np.allclose(R.pf(b), x, rtol=1e-8), b
        bel = (x[:, None] * b).sum(axis=0)
        assert (bel <= 1 + 1e-9).all()
        if 0 < p < 1:
            assert np.allclose(bel, [1.0, 1.0], rtol=1e-8)        # beide Ressourcen kosten etwas: beide sind voll
        elif p == 0.0:
            assert bel[1] > 1 - 1e-9                              # der Prozessor ist gratis: der Speicher ist voll
        else:
            assert bel[0] > 1 - 1e-9


def test_pf_ist_das_maximum_des_nash_produkts_slsqp():
    for b in FAELLE[::9]:
        n = len(b)
        x0 = R.fest(b)
        res = minimize(lambda x: -np.log(x).sum(), x0, jac=lambda x: -1.0 / x, method="SLSQP", bounds=[(1e-9, None)] * n,
                       constraints=[{"type": "ineq", "fun": lambda x: 1.0 - b.T @ x, "jac": lambda x: -b.T}], options={"ftol": 1e-15, "maxiter": 1000})
        x = R.pf(b)
        assert np.log(x).sum() >= -res.fun - 1e-7, (b, res.message)          # nie schlechter als das numerische Optimum
        assert np.allclose(x, res.x, rtol=1e-3), b


def test_pf_erfuellt_die_definition_kein_anderes_zulaessiges_y_verbessert_die_summe_der_relativen_aenderungen():
    for b in FAELLE:
        n = len(b)
        x = R.pf(b)
        res = _lp(-1.0 / x, b.T, [1.0, 1.0])
        assert -res.fun <= n * (1 + 1e-9), b                                  # Summe y_i / x_i <= n
    rng = np.random.default_rng(3)
    for b in FAELLE[::10]:
        x = R.pf(b)
        for _ in range(20):
            y = rng.random(len(b)) * R.fest(b) * 3
            y = y / max(1.0, float((y[:, None] * b).sum(axis=0).max()))
            assert (y / x).sum() <= len(b) * (1 + 1e-9)


# ---------------------------------------------------------------- maximale Auslastung

def test_maximale_auslastung_gegen_lineares_programm():
    for b in FAELLE[::3]:
        c = b.sum(axis=1)
        res = _lp(-c, b.T, [1.0, 1.0])
        x = R.maxnutz(b)
        assert np.isclose(float(c @ x), -res.fun, rtol=1e-9), b
        assert (R.belegt(b, x) <= 1 + 1e-9).all()


# ---------------------------------------------------------------- Obergrenzen: Folge von Linearen Programmen

def lp_kappe(b, w, kappe):
    """Auffüllen mit Obergrenzen: LP mit gleichem Maß für die freien Teams; überschreitet eines seine Grenze, wird das mit der kleinsten Grenze (kappe * w) festgesetzt, dann neu."""
    n = len(w)
    fix = {}
    while True:
        frei = [i for i in range(n) if i not in fix]
        if not frei:
            return np.array([fix[i] for i in range(n)])
        last_fix = sum((fix[i] * b[i] for i in fix), np.zeros(2))
        k = len(frei)
        c = np.zeros(k + 1)
        c[-1] = -1.0
        A_ub = np.hstack([b[frei].T, np.zeros((2, 1))])
        res = _lp(c, A_ub, 1.0 - last_fix, np.hstack([np.diag(w[frei]), -np.ones((k, 1))]), np.zeros(k))
        s = res.x[-1]
        ueber = [i for i in frei if s / w[i] > kappe[i] + 1e-12]
        if not ueber:
            x = np.zeros(n)
            for i in fix:
                x[i] = fix[i]
            for pos, i in enumerate(frei):
                x[i] = res.x[pos]
            return x
        j = min(ueber, key=lambda i: kappe[i] * w[i])
        fix[j] = kappe[j]


@pytest.mark.parametrize("name", ["drf", "asset", "nur_speicher", "nur_prozessor"])
def test_obergrenzen_gegen_folge_von_linearen_programmen(name):
    rng = np.random.default_rng(11)
    for b in FAELLE[::5]:
        n = len(b)
        fest = R.fest(b)
        kappe = np.where(rng.random(n) < 0.6, fest * rng.uniform(0.2, 2.5, n), np.inf)
        w = MASS[name](b)
        assert np.allclose(R.regel_kappe(name, b, kappe), lp_kappe(b, w, kappe), rtol=1e-7, atol=1e-9), (name, b, kappe)


def test_obergrenze_fest_ist_das_minimum_aus_festem_anteil_und_grenze():
    b = FAELLE[7]
    kappe = np.full(len(b), 2.0)
    assert np.allclose(R.regel_kappe("fest", b, kappe), np.minimum(R.fest(b), 2.0))


# ---------------------------------------------------------------- wahre Aufträge, Bestandsschutz

def test_wahre_auftraege_zweite_definition_lineares_programm():
    rng = np.random.default_rng(5)
    for b in FAELLE[::8]:
        buendel = rng.random(2) * 0.4
        res = _lp([-1.0], b[0][:, None], buendel)               # max y: y * b_r <= Bündel_r für beide Ressourcen
        assert np.isclose(R.wahre_auftraege(buendel, b[0]), -res.fun, rtol=1e-9)


def test_bestandsschutz_gegen_lineares_programm():
    for b in FAELLE[::6]:
        n = len(b)
        alt = R.drf(b)
        b2 = b / np.array([1.0, 1.5])
        d = b2.max(axis=1)
        c = np.zeros(n + 1)
        c[-1] = -1.0
        A_ub = np.vstack([np.hstack([b2.T, np.zeros((2, 1))]), np.hstack([-np.eye(n), (1.0 / d)[:, None]])])     # Poolgrenzen; s / d_i - x_i <= 0
        res = linprog(c, A_ub=A_ub, b_ub=np.concatenate([[1.0, 1.0], np.zeros(n)]), bounds=[(a, None) for a in alt] + [(0, None)], method="highs")
        assert res.status == 0
        erwartet = np.maximum(alt, res.x[-1] / d)
        assert np.allclose(R.drf_boden(b2, alt), erwartet, rtol=1e-7, atol=1e-9)


# ---------------------------------------------------------------- ganze Aufträge: Eigenschaften der Folge

def test_drf_ganz_passt_in_den_pool_und_kein_team_kann_noch_einen_auftrag_starten():
    rng = np.random.default_rng(2)
    for k in range(30):
        n = int(rng.integers(2, 6))
        b = zufallsfaelle(6100 + k, n, 1, "gemischt", 0.5)[0] * rng.uniform(1.0, 3.0)
        x = R.drf_ganz(b)
        bel = R.belegt(b, x.astype(float))
        assert (bel <= 1 + 1e-9).all()
        frei = 1.0 - bel
        assert not (b <= frei + 1e-12).all(axis=1).any()          # jedes Team ist ausgeschieden, weil sein nächster Auftrag nicht mehr passt


def test_drf_ganz_nahe_an_der_teilbaren_loesung_bei_kleinen_auftraegen():
    for b in FAELLE[::12]:
        klein = b / 100.0
        x = R.drf_ganz(klein)
        assert np.allclose(x, R.drf(klein), rtol=0.03)


def test_h1_gegen_brentq():
    b = anteile((10, 8), (5, 40))
    assert np.allclose(R.pf(b), pf_orakel(b)[0], rtol=1e-12)
