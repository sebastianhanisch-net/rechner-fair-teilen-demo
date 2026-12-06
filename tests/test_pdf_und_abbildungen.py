"""PDF-Export (nur nach Klick) und Plotly-Abbildungen: gesperrte Achsen, Beschriftung der Teams, Umlaute im Kernzeichensatz."""

import numpy as np
import pytest

import rft_beweise as B
import rft_constants as C
import rft_evaluation as E
import rft_frozen as F
import rft_luege as L
import rft_pdf_export as PDF
import rft_regeln as R
import rft_visualization as V
from conftest import POOL, anteile

NAMEN = ["Team 1", "Team 2"]


def _gesperrt(fig):
    assert fig.data, "Abbildung ohne Daten"
    for ax in list(fig.select_xaxes()) + list(fig.select_yaxes()):
        assert ax.fixedrange is True


def test_pdf_beginnt_mit_pdf_kopf_und_verkraftet_sonderzeichen():
    daten = PDF.erzeuge_pdf("Zwei Teams, ein Server-Pool: Wer bekommt wie viel?", ["Pool: 100 Kerne, 400 GB", "Regel: DRF ≥ fest → größer, ½ Σ ⅓ ✓"],
                            (["Regel", "Team 1", "Team 2"], [["DRF", "6,67", "6,67"], ["Proportionale Fairness", "5,56", "8,89"]]), ["Die Antwort mit „Anführungszeichen“ und Umlauten äöüß."])
    assert daten[:5] == b"%PDF-" and daten.rstrip().endswith(b"%%EOF") and len(daten) > 1000


def test_latin1_ersetzt_zeichen_ausserhalb_des_zeichensatzes():
    assert PDF.latin1("a → b ≥ c − d") == "a -> b >= c - d" and PDF.latin1("äöüß") == "äöüß"
    PDF.latin1("😀").encode("latin-1")


def test_abbildungen_haben_gesperrte_achsen():
    b = anteile((10, 8), (5, 40))
    x = {r: R.regel(r, b) for r in R.REGELN}
    _gesperrt(V.build_belegung(b, x["drf"], NAMEN, "DRF"))
    _gesperrt(V.build_regeln_belegung(b, x, NAMEN, C.REGLER_AUSWAHL))
    _gesperrt(V.build_auftraege(x, NAMEN, C.REGLER_AUSWAHL, R.fest(b)))
    gbs, X, fest = E.kurve_nachruesten(np.array([(10, 8), (5, 40)], float), POOL, 0, 400, "drf", punkte=21)
    _gesperrt(V.build_nachruest_kurve(gbs, X, fest, NAMEN, 400, "DRF"))
    nr = E.nachruesten(np.array([(10, 8), (5, 40)], float), POOL, 0, 200, "drf")
    _gesperrt(V.build_vorher_nachher(NAMEN, nr.x_alt, nr.x_neu, nr.fest_neu))
    b6 = anteile((10, 8), (8, 40))
    gb = np.geomspace(2.0, 400.0, 31)
    wahr, XX = L.kurve("pf", b6, 0, gb)
    _gesperrt(V.build_luege_kurve(gb, wahr, XX, 0, NAMEN, 8.0, 5.0, gb_best=100 / 3, gb_manuell=33.5))
    _gesperrt(V.build_luege_haeufigkeit(F.kenntnis_zeilen()))
    _gesperrt(V.build_unmoeglichkeit(B.unmoeglichkeit((10, 8), (5, 40), (100, 400))))


def test_belegung_stapelt_zu_hoechstens_100_prozent():
    b = anteile((10, 8), (5, 40))
    for name in R.REGELN:
        fig = V.build_belegung(b, R.regel(name, b), NAMEN)
        summen = np.sum([np.asarray(t.y, float) for t in fig.data], axis=0)
        assert (summen <= 100 + 1e-6).all() and (summen >= 100 - 1e-6).all(), name              # belegt plus frei ergibt den ganzen Pool


def test_auftraege_zeigt_je_regel_eine_balkengruppe_und_den_festen_anteil():
    b = anteile((10, 8), (5, 40))
    x = {r: R.regel(r, b) for r in R.REGELN}
    fig = V.build_auftraege(x, NAMEN, C.REGLER_AUSWAHL, R.fest(b))
    assert len(fig.data) == len(C.REGLER_AUSWAHL) + 1
    assert any("fester Anteil" == t.name for t in fig.data)


def test_farben_wiederholen_sich_nach_zehn_teams():
    assert V.farbe(0) == V.farbe(len(C.TEAM_FARBEN)) and len(set(C.TEAM_FARBEN)) == len(C.TEAM_FARBEN)


@pytest.mark.parametrize("name", ["DRF", "Proportionale Fairness"])
def test_pdf_aus_zwanzig_teams_wird_nicht_leer(name):
    kopf = ["Regel"] + [f"Team {i + 1}" for i in range(20)]
    daten = PDF.erzeuge_pdf(name, ["20 Teams"], (kopf, [[name] + ["1,00"] * 20]), ["Ein Satz."] * 5)
    assert daten[:5] == b"%PDF-"
