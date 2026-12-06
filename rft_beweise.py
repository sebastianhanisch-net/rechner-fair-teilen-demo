"""Zahlen zu den eigenen Rechnungen im Formel-Teil (Rechnung 3: Unmöglichkeit, Rechnung 4: größter Verlust unter DRF).

Das sind Herleitungen für genau dieses Modell (zwei Ressourcen, teilbare Aufträge, unbegrenzter Bedarf), keine Literaturzitate. Sie sind im Bau von Hand durchgerechnet und per
Zufallssuche und Brute Force gegengeprüft (tests/test_oracle_beweise.py)."""

import numpy as np

import rft_regeln as R


def unmoeglichkeit(A, B, pool):
    """Rechnung 3 mit Zahlen. A: Bedarf (Kerne, GB) eines prozessorlastigen, B eines speicherlastigen Teams; pool: (Kerne, GB).

    Gibt die erzwungenen Zuteilungen im Pool mit genug zusätzlichem Speicher und im Pool mit genug zusätzlichem Prozessor zurück, das erlaubte Maximum im kleinen Pool
    (Minimum beider, wenn Nachrüsten niemandem schaden darf) und die dann frei bleibenden Anteile des kleinen Pools. Voraussetzung: A hat größeren Prozessor- als Speicheranteil,
    B größeren Speicher- als Prozessoranteil (sonst gilt der Beweis so nicht)."""
    a = np.asarray(A, float) / np.asarray(pool, float)
    b = np.asarray(B, float) / np.asarray(pool, float)
    if not (a[0] > a[1] and b[1] > b[0]):
        raise ValueError("A muss prozessorlastig und B speicherlastig sein")
    f_speicher = b[1] / b[0]        # Speicher mindestens so viel mal größer: dann sind beide prozessorlastig
    f_prozessor = a[0] / a[1]       # Prozessor mindestens so viel mal größer: dann sind beide speicherlastig
    x_mehr_speicher = np.array([1 / (2 * a[0]), 1 / (2 * b[0])])        # Prozessor ist voll, feste Anteile sind die einzige Lösung mit Teilungsanreiz
    x_mehr_prozessor = np.array([1 / (2 * a[1]), 1 / (2 * b[1])])
    erlaubt = np.minimum(x_mehr_speicher, x_mehr_prozessor)
    fest = R.fest(np.stack([a, b]))
    belegt = R.belegt(np.stack([a, b]), erlaubt)
    return {"faktor_speicher": float(f_speicher), "faktor_prozessor": float(f_prozessor), "x_mehr_speicher": x_mehr_speicher, "x_mehr_prozessor": x_mehr_prozessor,
            "erlaubt_klein": erlaubt, "fest_klein": fest, "belegt_klein": belegt, "frei_klein": 1 - belegt}


def konstruktion_schranke(f, m=None, eps=1e-6):
    """Fast tiefster Fall der Schranke (f - 1) / (2 f - 1) unter DRF: M speicherlastige Teams mit a1 / a2 = 1 / f und C prozessorlastige mit fast keinem Speicher,
    C / M = 1 - 1 / f (ganzzahlig angenähert, m = Zahl M). Gibt (Teams b (n, 2), größter Verlust, Zahl der Teams) für Speicher × f zurück."""
    if m is None:
        m = 1
        while abs(round(m * (1 - 1 / f)) - m * (1 - 1 / f)) > 0.02 * (1 - 1 / f) and m < 700:
            m += 1
    c = max(1, round(m * (1 - 1 / f)))
    sp = [(0.02 / f, 0.02)] * m          # speicherlastig: Prozessor / Speicher = 1 / f
    cp = [(0.02, 0.02 * eps)] * c        # prozessorlastig, Speicherbedarf fast null
    b = np.array(cp + sp)
    b = b / (len(b) * 0.02)              # Pool so groß, dass die Aufträge klein gegen den Pool sind (nur das Verhältnis zählt)
    alt = R.drf(b)
    neu = R.drf(b / np.array([1.0, f]))
    return b, float(R.verlust(alt, neu)), len(b)


def schranke_tabelle(faktoren=(1.1, 1.5, 2.0, 4.0)):
    out = []
    for f in faktoren:
        _, v, n = konstruktion_schranke(f)
        out.append({"faktor": f, "schranke": (f - 1) / (2 * f - 1), "konstruktion": v, "teams": n})
    return out
