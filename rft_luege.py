"""Falsche Angaben: Was bringt es einem Team, einen anderen Bedarf zu melden als den wahren?

Ein Team meldet ein Bündel (Kerne, GB) je Auftrag. Die Regel rechnet mit der Meldung; gezählt werden die Aufträge, die das Team mit dem erhaltenen
Bündel wirklich schafft (Minimum über beide Ressourcen von Bündel / wahrer Bedarf). Für alle Regeln dieser Demo zählt an der Meldung nur das Verhältnis der beiden
Maße (ein größeres Bündel gleicher Richtung ändert die Bündel nicht): Eine einparametrige Suche über die Richtung der Meldung ist daher vollständig.

Eigene Umsetzung; Voraussetzung der Aussagen: das lügende Team kennt alle anderen Angaben (`bester_bericht`) oder keine (`blind_gewinn`); die anderen melden ehrlich.
"""

import numpy as np

import rft_constants as C
import rft_regeln as R

GROB = np.linspace(0.002, np.pi / 2 - 0.002, 361)   # Richtungen der Meldung (Winkel zur Prozessor-Achse)
VERFEINERUNGEN = 5
FEIN_PUNKTE = 41


def regel_stapel(name, B):
    """Regel `name` für einen Stapel von Fällen B: (K, n, 2) -> (K, n)."""
    return R.regel(name, B)


def wahre_auftraege_meldung(name, b, i, meld):
    """Wahre Aufträge von Team i für jede gemeldete Anteilsangabe in `meld` (K, 2); dazu die Zuteilung aller Teams (K, n). b: (n, 2)."""
    B = np.repeat(b[None, :, :], len(meld), axis=0)
    B[:, i] = meld
    X = regel_stapel(name, B)
    return (X[:, i, None] * meld / b[i]).min(axis=1), X


def meldung_aus_winkel(b, i, winkel):
    """Meldungen mit dem Verhältnis tan(Winkel) von Speicher- zu Prozessoranteil, auf den größten wahren Anteil des Teams skaliert."""
    Rr = np.stack([np.cos(winkel), np.sin(winkel)], axis=1)
    return Rr / Rr.max(axis=1)[:, None] * b[i].max()


def relativer_gewinn(wahr, ehrlich):
    """wahr / ehrlich - 1; hat das Team ehrlich keinen Auftrag (nur unter maximaler Auslastung), ist der Gewinn unendlich, sobald die Meldung ihm etwas bringt, sonst 0."""
    if ehrlich > 1e-12:
        return wahr / ehrlich - 1.0
    return float("inf") if wahr > 1e-12 else 0.0


def bester_bericht(name, b, i):
    """Bester Bericht von Team i bei voller Kenntnis der anderen Angaben: Raster über die Richtung, danach fünfmal verfeinert.

    Rückgabe: Gewinn (relativ zur ehrlichen Angabe), Meldung als Anteil (2,), wahre Aufträge ehrlich und mit Meldung, Zuteilung aller bei dieser Meldung (n,)."""
    ehrlich = float(R.regel(name, b)[i])
    u, _ = wahre_auftraege_meldung(name, b, i, meldung_aus_winkel(b, i, GROB))
    j = int(u.argmax())
    lo, hi = GROB[max(j - 1, 0)], GROB[min(j + 1, len(GROB) - 1)]
    best_u, best_w = float(u[j]), float(GROB[j])
    for _ in range(VERFEINERUNGEN):
        fein = np.linspace(lo, hi, FEIN_PUNKTE)
        v, _ = wahre_auftraege_meldung(name, b, i, meldung_aus_winkel(b, i, fein))
        m = int(v.argmax())
        if v[m] > best_u:
            best_u, best_w = float(v[m]), float(fein[m])
        lo, hi = fein[max(m - 1, 0)], fein[min(m + 1, FEIN_PUNKTE - 1)]
    if best_u < ehrlich:                       # ehrlich ist nie schlechter als das Raster: Rundungsreste der Zuteilung
        best_u, best_w = ehrlich, None
    meld = b[i] if best_w is None else meldung_aus_winkel(b, i, np.array([best_w]))[0]
    u1, X = wahre_auftraege_meldung(name, b, i, meld[None, :])
    return {"gewinn": relativer_gewinn(best_u, ehrlich), "meldung": meld, "ehrlich": ehrlich, "wahr": float(u1[0]), "x_gemeldet": X[0]}


def meldung_gb(meld, b, i, pool=C.POOL):
    """Gemeldete GB und Kerne (absolut), wenn die Kerne wie wahr gemeldet werden und nur der Speicher abweicht: gleiches Verhältnis wie `meld`."""
    kerne = b[i, 0] * pool[0]
    return float(meld[1] / meld[0] * kerne * pool[1] / pool[0]), float(kerne)


def wirkung_meldung(name, b, i, gb, pool=C.POOL):
    """Wirkung einer angegebenen Meldung (Kerne wahr, Speicher `gb`): ehrliche und gelogene Zuteilung, wahre Aufträge des lügenden Teams."""
    meld = np.array([b[i, 0], gb / pool[1]])
    ehrlich = R.regel(name, b)
    u, X = wahre_auftraege_meldung(name, b, i, meld[None, :])
    return {"ehrlich": ehrlich, "gelogen": X[0], "wahr": float(u[0]), "gewinn": relativer_gewinn(float(u[0]), float(ehrlich[i]))}


def kurve(name, b, i, gb_werte, pool=C.POOL):
    """Wahre Aufträge von Team i und die Zuteilung aller anderen über den gemeldeten GB (Kerne wahr): (wahr (K,), X (K, n))."""
    meld = np.stack([np.full(len(gb_werte), b[i, 0]), np.asarray(gb_werte, float) / pool[1]], axis=1)
    return wahre_auftraege_meldung(name, b, i, meld)


def blind_gewinn(b, i, lam, name="pf"):
    """Lüge ohne Kenntnis der anderen: Team i meldet r' = r + lam (1 - r) statt r (r = kleineres durch größeres Maß, das größere bleibt wahr). Relativer Gewinn."""
    a = b[i]
    d = int(np.argmax(a))
    r = a[1 - d] / a[d]
    m = a.copy()
    m[1 - d] = a[d] * (r + lam * (1.0 - r))
    B = np.stack([b, b])
    B[1, i] = m
    X = regel_stapel(name, B)
    wahr = float((X[1, i] * m / a).min())
    return relativer_gewinn(wahr, float(X[0, i]))
