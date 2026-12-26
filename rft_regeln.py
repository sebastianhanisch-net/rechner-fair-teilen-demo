"""Aufteilungsregeln für zwei Ressourcen (Prozessor, Speicher) in einem gemeinsamen Pool.

Modell: n Teams, ein Auftrag von Team i braucht b[i, 0] des Prozessors und b[i, 1] des Speichers, jeweils als Anteil am Pool (Pool = 1).
Aufträge sind beliebig teilbar, ein Team hat unbegrenzt viele (Ausnahme: Obergrenze). Eine Regel gibt je Team die Zahl x[i] der
gleichzeitig laufenden Aufträge zurück. Alle Funktionen sind über führende Achsen vektorisiert: `b` hat die Form (..., n, 2).

Eigene Umsetzung für diese Demo; nichts aus anderen Demos oder Messskripten übernommen. Regeln mit gleich hohem Maß (nur Prozessor, nur Speicher,
Asset Fairness, Dominant Resource Fairness): x[i] * w[i] = s für ein gemeinsames s, w[i] = Maß eines Auftrags von Team i. Proportionale Fairness
(Nash-Produkt) über den Preis p des Prozessors (Preis des Speichers 1 - p). Maximale Auslastung über die Ecken des Programms.
"""

import numpy as np

REGELN = ("fest", "nur_speicher", "nur_prozessor", "asset", "drf", "pf", "maxnutz")
REGEL_NAMEN = {
    "fest": "Feste Anteile",
    "nur_speicher": "Nur Speicher fair",
    "nur_prozessor": "Nur Prozessor fair",
    "asset": "Asset Fairness",
    "drf": "DRF (Dominant Resource Fairness)",
    "pf": "Proportionale Fairness",
    "maxnutz": "Maximale Auslastung",
}
KURZ_NAMEN = {"fest": "feste Anteile", "nur_speicher": "nur Speicher", "nur_prozessor": "nur Prozessor", "asset": "Asset", "drf": "DRF", "pf": "PF", "maxnutz": "max. Auslastung"}
HAUPTREGELN = ("fest", "nur_speicher", "drf", "pf")  # die vier Regeln der Reiter; die übrigen stehen in der Vergleichstabelle
MIT_OBERGRENZE = ("fest", "nur_speicher", "nur_prozessor", "asset", "drf")  # proportionale Fairness und maximale Auslastung sind mit Obergrenze nicht gerechnet
PF_BISEKTION = 80


def anteile(A, pool):
    """Bedarf je Auftrag (absolute Einheiten, Form (..., n, 2)) als Anteil am Pool (Form (2,) oder (..., 2))."""
    return np.asarray(A, float) / np.asarray(pool, float)[..., None, :]


# ---------------------------------------------------------------- feste Anteile und Regeln mit gleich hohem Maß

def fest(b):
    """Jedes Team bekommt 1/n von jeder Ressource; Aufträge: 1 / (n * größter Anteil eines Auftrags)."""
    return 1.0 / (b.shape[-2] * b.max(axis=-1))


def gleich_hoch(b, w):
    """x[i] * w[i] = s für alle i, s so groß, dass eine Ressource gerade voll ist: s = 1 / max_r Summe_i b[i, r] / w[i]."""
    s = 1.0 / (b / w[..., None]).sum(axis=-2).max(axis=-1)
    return s[..., None] / w


def drf(b):
    """Dominant Resource Fairness: gleiche dominante Anteile (der größere der beiden belegten Anteile)."""
    return gleich_hoch(b, b.max(axis=-1))


def nur_speicher(b):
    return gleich_hoch(b, b[..., 1])


def nur_prozessor(b):
    return gleich_hoch(b, b[..., 0])


def asset(b):
    """Asset Fairness: gleiche Summe der belegten Anteile."""
    return gleich_hoch(b, b.sum(axis=-1))


# ---------------------------------------------------------------- proportionale Fairness (Markt mit gleichen Budgets)

def pf_preis(b):
    """Preis p des Prozessors (Speicher 1 - p) im Gleichgewicht mit Budget 1/n je Team; vektorisiert über führende Achsen.

    Die Differenz der Belastungen (Prozessor minus Speicher) ist in p fallend. Liegt die Nullstelle außerhalb von [0, 1], ist die andere Ressource nicht voll
    und hat den Preis 0: p = 0, wenn der Prozessor schon bei p = 0 nicht überlastet ist, p = 1 im umgekehrten Fall."""
    d = b[..., 0] - b[..., 1]
    lo = np.zeros(b.shape[:-2])
    hi = np.ones(b.shape[:-2])
    for _ in range(PF_BISEKTION):
        p = 0.5 * (lo + hi)
        q = p[..., None] * b[..., 0] + (1 - p[..., None]) * b[..., 1]
        ueber = (d / q).sum(axis=-1) > 0
        lo = np.where(ueber, p, lo)
        hi = np.where(ueber, hi, p)
    p = 0.5 * (lo + hi)
    steigung0 = (d / b[..., 1]).sum(axis=-1)
    steigung1 = (d / b[..., 0]).sum(axis=-1)
    p = np.where(steigung0 <= 0, 0.0, p)
    p = np.where(steigung1 >= 0, 1.0, p)
    return p


def pf_aus_preis(b, p):
    """Aufträge, die jedes Team mit dem Budget 1/n zum Preis p kauft; auf den Pool zurückgeschnitten, falls Rundungsreste ihn knapp überschreiten."""
    n = b.shape[-2]
    q = p[..., None] * b[..., 0] + (1 - p[..., None]) * b[..., 1]
    x = 1.0 / (n * q)
    last = (x[..., None] * b).sum(axis=-2).max(axis=-1)
    return x / np.maximum(last, 1.0)[..., None]


def pf(b):
    """Proportionale Fairness: max Summe log x[i] unter den Poolgrenzen (Nash-Produkt), gelöst über den Preis des Prozessors."""
    return pf_aus_preis(b, pf_preis(b))


def preis_eindeutig(b, tol=1e-12):
    """Der Preis ist nur bestimmt, wenn mindestens ein Team ungleiche Anteile hat; bei lauter ausgeglichenen Teams (a1 = a2) füllen beide Ressourcen
    sich gleichzeitig, und jeder Preis erklärt dieselbe Zuteilung."""
    return bool((np.abs(b[..., 0] - b[..., 1]) > tol * b.max(axis=-1)).any())


# ---------------------------------------------------------------- maximale Auslastung

def maxnutz(b):
    """Maximale Summe der belegten Anteile über die Ecken des Programms (höchstens zwei Teams mit x > 0). b: (n, 2).

    Gleichstandsregel: Bei mehreren optimalen Ecken gilt die erste in dieser Reihenfolge: ein einzelnes Team (kleinster Index), danach Paare (lexikografisch).
    Eine Ecke mit zwei Teams ersetzt eine einzelne nur, wenn sie um mehr als 1e-12 besser ist."""
    n = b.shape[-2]
    c = b.sum(axis=1)
    einzel = 1.0 / b.max(axis=1)
    k = int(np.argmax(c * einzel))
    best, x = c[k] * einzel[k], np.zeros(n)
    x[k] = einzel[k]
    i, j = np.triu_indices(n, 1)
    det = b[i, 0] * b[j, 1] - b[j, 0] * b[i, 1]
    ok = np.abs(det) > 1e-15
    i, j, det = i[ok], j[ok], det[ok]
    zi = (b[j, 1] - b[j, 0]) / det
    zj = (b[i, 0] - b[i, 1]) / det
    zul = (zi >= 0) & (zj >= 0)
    if zul.any():
        i, j, zi, zj = i[zul], j[zul], zi[zul], zj[zul]
        wert = c[i] * zi + c[j] * zj
        m = int(np.argmax(wert))
        if wert[m] > best + 1e-12:
            x = np.zeros(n)
            x[i[m]], x[j[m]] = zi[m], zj[m]
    return x


def maxnutz_stapel(b):
    """`maxnutz` für Stapel von Fällen (Form (K, n, 2))."""
    return np.stack([maxnutz(z) for z in b])


# ---------------------------------------------------------------- Regeln mit Obergrenze (Aufträge je Team höchstens kappe[i])

def gleich_hoch_kappe(b, w, kappe):
    """Wie `gleich_hoch`, aber kein Team bekommt mehr als kappe[i] Aufträge (np.inf: keine Grenze). b: (n, 2).

    Auffüllen: x[i] = min(kappe[i], s / w[i]) mit dem größten s, bei dem keine Ressource überläuft. Die Belastung ist stückweise linear in s; die Knicke sind
    kappe[i] * w[i]. Hat jedes Team eine Grenze und reicht der Pool, bleibt Kapazität frei."""
    kappe = np.asarray(kappe, float)
    t = kappe * w
    grenzen = sorted(set(float(v) for v in t[np.isfinite(t)]))
    vorher = 0.0
    for ende in grenzen + [np.inf]:
        gedeckelt = t <= vorher
        frei = ~gedeckelt
        fest_last = (b[gedeckelt] * kappe[gedeckelt][:, None]).sum(axis=0)
        steigung = (b[frei] / w[frei][:, None]).sum(axis=0)
        if not frei.any():
            return np.minimum(kappe, vorher / w)
        s_r = np.where(steigung > 0, (1.0 - fest_last) / np.where(steigung > 0, steigung, 1.0), np.inf)
        s = float(s_r.min())
        if s <= ende:
            return np.minimum(kappe, max(s, vorher) / w)
        vorher = ende
    return np.minimum(kappe, vorher / w)


def fest_kappe(b, kappe):
    return np.minimum(fest(b), np.asarray(kappe, float))


def regel_kappe(name, b, kappe):
    """Regel `name` für einen Fall (n, 2) mit Obergrenzen; nur für MIT_OBERGRENZE."""
    if name == "fest":
        return fest_kappe(b, kappe)
    w = {"nur_speicher": lambda: b[:, 1], "nur_prozessor": lambda: b[:, 0], "asset": lambda: b.sum(axis=1), "drf": lambda: b.max(axis=1)}[name]()
    return gleich_hoch_kappe(b, w, kappe)


# ---------------------------------------------------------------- Aufruf nach Namen

def regel(name, b):
    """Zahl der Aufträge je Team nach der Regel `name`; b: (..., n, 2) (maximale Auslastung nur für einen Fall)."""
    if name == "fest":
        return fest(b)
    if name == "maxnutz":
        return maxnutz(b) if b.ndim == 2 else maxnutz_stapel(b.reshape(-1, *b.shape[-2:])).reshape(b.shape[:-1])
    return {"nur_speicher": nur_speicher, "nur_prozessor": nur_prozessor, "asset": asset, "drf": drf, "pf": pf}[name](b)


# ---------------------------------------------------------------- Kennzahlen

def belegt(b, x):
    """Belegter Anteil von Prozessor und Speicher: (..., 2)."""
    return (x[..., None] * b).sum(axis=-2)


def auslastung(b, x):
    """Mittel der beiden belegten Anteile (sagt über kein einzelnes Team etwas)."""
    return belegt(b, x).mean(axis=-1)


def wahre_auftraege(buendel, b_wahr):
    """Aufträge, die ein Team mit dem erhaltenen Bündel (Anteile am Pool) wirklich schafft: Minimum über die Ressourcen von Bündel / wahrer Bedarf."""
    return (buendel / b_wahr).min(axis=-1)


def verlust(alt, neu, schwelle=1e-9):
    """Größter relativer Verlust eines Teams (0, wenn niemand verliert): max_i (1 - neu_i / alt_i) über Teams mit alt_i > schwelle. (..., n) -> (...)."""
    alt = np.asarray(alt, float)
    neu = np.asarray(neu, float)
    rel = np.where(alt > schwelle, 1.0 - neu / np.where(alt > schwelle, alt, 1.0), 0.0)
    return np.maximum(rel.max(axis=-1), 0.0)


def neid(b, x, tol=1e-7):
    """Beneidet ein Team das Bündel eines anderen? Team i schafft mit dem Bündel von j x[j] * min_r b[j, r] / b[i, r] Aufträge; Neid, wenn das mehr ist als x[i]."""
    buendel = x[..., :, None] * b                                              # (j, r)
    u = (buendel[..., None, :, :] / b[..., :, None, :]).min(axis=-1)           # u[i, j]
    return (u > x[..., :, None] * (1 + tol) + 1e-12).any(axis=(-2, -1))


# ---------------------------------------------------------------- ganze Aufträge (nur für eine Robustheitszahl)

def drf_ganz(b, grenze=100000):
    """DRF Auftrag für Auftrag: Das Team mit dem kleinsten dominanten Anteil (Gleichstand: kleinster Index) startet einen Auftrag. Passt dessen Auftrag nicht mehr,
    scheidet es aus, und die übrigen füllen weiter. Das ist eine Umsetzung dieser Demo; Algorithmus 1 bei Ghodsi u. a. (NSDI 2011) beendet die Zuteilung dagegen beim ersten Auftrag, der nicht passt.
    Ergebnis: ganze Aufträge je Team (Ganzzahlen). b: (n, 2)."""
    n = b.shape[0]
    x = np.zeros(n, dtype=np.int64)
    frei = np.ones(2)
    offen = np.ones(n, dtype=bool)
    dom = b.max(axis=1)
    for _ in range(grenze):
        if not offen.any():
            break
        i = int(np.argmin(np.where(offen, x * dom, np.inf)))
        if (b[i] <= frei + 1e-12).all():
            x[i] += 1
            frei = frei - b[i]
        else:
            offen[i] = False
    return x


def drf_boden(b, boden):
    """Bestandsschutz: x[i] = max(boden[i], s / d[i]) mit dem größten s, bei dem nichts überläuft (Bisektion). `boden` muss in den Pool passen. b: (n, 2)."""
    d = b.max(axis=1)
    assert (belegt(b, boden) <= 1 + 1e-9).all(), "der Boden passt nicht in den Pool"
    lo, hi = 0.0, 2.0
    for _ in range(80):
        s = 0.5 * (lo + hi)
        if (belegt(b, np.maximum(boden, s / d)) <= 1).all():
            lo = s
        else:
            hi = s
    return np.maximum(boden, lo / d)
