"""Zweig-Tests: Jede Regel unterscheidet sich irgendwo von jeder anderen (sonst wäre eine überflüssig), und die erwarteten Gleichheiten stehen als eigene Tests."""

import itertools

import numpy as np

import rft_regeln as R
from conftest import anteile, gemischte_faelle

FAELLE = [anteile((10, 8), (5, 40)), anteile((10, 8), (8, 20))] + gemischte_faelle(3000, 108, ns=(2, 3, 4))


def test_je_zwei_regeln_geben_irgendwo_verschiedene_zuteilungen():
    for a, b in itertools.combinations(R.REGELN, 2):
        unterschied = max(float(np.abs(R.regel(a, f) - R.regel(b, f)).max()) for f in FAELLE)
        assert unterschied > 1e-3, (a, b)


def test_h1_nur_pf_und_maxnutz_fallen_zusammen():
    h1 = FAELLE[0]
    gleich = [(a, b) for a, b in itertools.combinations(R.REGELN, 2) if np.allclose(R.regel(a, h1), R.regel(b, h1), rtol=1e-9)]
    assert gleich == [("pf", "maxnutz")]


def test_h2_drf_pf_nur_prozessor_und_fest_fallen_zusammen_asset_und_nur_speicher_nicht():
    """Im Gegenfall ist der Prozessor für beide Teams die dominante Ressource: Das Maß von DRF ist dann das von „nur Prozessor“."""
    h2 = FAELLE[1]
    fest = R.fest(h2)
    for name in ("drf", "pf", "nur_prozessor"):
        assert np.allclose(R.regel(name, h2), fest), name
    for name in ("nur_speicher", "asset"):
        assert not np.allclose(R.regel(name, h2), fest), name


def test_zwei_gleiche_ressourcen_gewichte_nur_speicher_und_nur_prozessor_fallen_bei_gleichen_anteilen_zusammen():
    b = anteile((10, 40), (20, 80))                                  # beide Teams ausgeglichen (a1 = a2)
    assert np.allclose(R.nur_speicher(b), R.nur_prozessor(b)) and np.allclose(R.nur_speicher(b), R.drf(b)) and np.allclose(R.drf(b), R.asset(b) * 1.0, rtol=1e-12)


def test_pf_und_drf_geben_bei_gleichem_schwerpunkt_dasselbe():
    for f in FAELLE:
        if len(set(f.argmax(axis=1))) == 1:
            assert np.allclose(R.pf(f), R.drf(f), rtol=1e-9)
