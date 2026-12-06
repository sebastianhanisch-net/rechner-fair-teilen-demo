"""Eigenschaftstabelle (Reiter „Was jede Regel aufgibt“): Jedes ✓ hat in vielen Zufallsfällen keine Verletzung, jedes ✗ mindestens ein Gegenbeispiel.

Die Zeilen „nur Speicher fair“ und „nur Prozessor fair“ sind in der Tabelle zusammengefasst und werden beide geprüft."""

import numpy as np
import pytest

import rft_luege as L
import rft_regeln as R
import rft_texts as T
from conftest import gemischte_faelle

FAELLE = gemischte_faelle(7000, 216, ns=(2, 3, 4, 6))
LUEGE_FAELLE = [b for b in FAELLE if len(b) <= 3][::3]
REGELN_JE_ZEILE = {"fest": ["fest"], "nur_ressource": ["nur_speicher", "nur_prozessor"], "asset": ["asset"], "drf": ["drf"], "pf": ["pf"], "maxnutz": ["maxnutz"]}
WACHSTUM = ((1.0, 1.5), (1.5, 1.0), (1.25, 1.5), (1.0, 2.0), (2.0, 1.0), (1.3, 1.3))


def verletzt_fest_anteil(name, b):
    return bool((R.regel(name, b) < R.fest(b) * (1 - 1e-9)).any())


def verletzt_nichts_liegt(name, b):
    return bool(R.belegt(b, R.regel(name, b)).max() < 1 - 1e-9)           # keine Ressource ist voll: ein Team könnte noch mehr starten


def verletzt_neidfrei(name, b):
    return bool(R.neid(b, R.regel(name, b)))


def verletzt_luegen(name, b):
    return max(L.bester_bericht(name, b, i)["gewinn"] for i in range(len(b))) > 1e-6


def verletzt_abgang(name, b):
    x = R.regel(name, b)
    return any(R.verlust(np.delete(x, weg), R.regel(name, np.delete(b, weg, axis=0))) > 1e-9 for weg in range(len(b)))


def verletzt_nachruesten(name, b):
    return any(R.verlust(R.regel(name, b), R.regel(name, b / np.array(k))) > 1e-9 for k in WACHSTUM)


PRUEFER = {"fest_anteil": verletzt_fest_anteil, "nichts_liegt": verletzt_nichts_liegt, "neidfrei": verletzt_neidfrei, "luegen": verletzt_luegen, "abgang": verletzt_abgang, "nachruesten": verletzt_nachruesten}
FAELLE_JE = {"luegen": LUEGE_FAELLE}


@pytest.mark.parametrize("zeile", list(T.TABELLE_EIGENSCHAFTEN))
@pytest.mark.parametrize("eigenschaft", list(PRUEFER))
def test_tabelle_stimmt_mit_den_zufallsfaellen_ueberein(zeile, eigenschaft):
    gilt = T.TABELLE_EIGENSCHAFTEN[zeile][eigenschaft]
    faelle = FAELLE_JE.get(eigenschaft, FAELLE)
    for name in REGELN_JE_ZEILE[zeile]:
        verletzungen = sum(PRUEFER[eigenschaft](name, b) for b in faelle)
        if gilt:
            assert verletzungen == 0, (zeile, name, eigenschaft, verletzungen)
        else:
            assert verletzungen >= 1, (zeile, name, eigenschaft)


def test_tabelle_hat_alle_zeilen_und_spalten():
    spalten = {k for k, _ in T.EIGENSCHAFTEN}
    assert spalten == set(PRUEFER)
    assert set(T.TABELLE_EIGENSCHAFTEN) == set(T.TABELLE_NAMEN) == set(REGELN_JE_ZEILE)
    for zeile in T.TABELLE_EIGENSCHAFTEN.values():
        assert set(zeile) == spalten


def test_keine_regel_hat_in_der_tabelle_alle_sechs_haken():
    for zeile, werte in T.TABELLE_EIGENSCHAFTEN.items():
        assert not all(werte.values()), zeile


def test_drf_ist_nie_schlechter_als_fest_und_pf_auch_nicht():
    for b in FAELLE:
        for name in ("drf", "pf"):
            assert (R.regel(name, b) >= R.fest(b) * (1 - 1e-9)).all()


def test_pf_gibt_mindestens_so_viele_summe_der_logarithmen_wie_drf_und_fest():
    for b in FAELLE:
        w = np.log(R.pf(b)).sum()
        assert w >= np.log(R.drf(b)).sum() - 1e-9 and w >= np.log(R.fest(b)).sum() - 1e-9
