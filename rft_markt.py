"""Proportionale Fairness als Markt: Preise, Budgets und die Gegenprobe (Definition, Preis-Zertifikat, Dualität).

Mit Budget 1/n je Team und Preis p (Prozessor) und 1 - p (Speicher) kauft Team i genau x[i] = (1/n) / (p b[i,0] + (1-p) b[i,1]) Aufträge. Das ist der Markt mit
gleichen Budgets und ergänzenden Gütern (Leontief-Nutzen); in der Literatur heißt das Ergebnis auch CEEI. Verwandt ist `fisher-markt-demo` (dasselbe Gleichgewichtskonzept, dort mit linearen Nutzen und beliebigen Budgets): Dort ersetzen sich die
Güter und es geht um Verfahren zum Finden der Preise; hier ergänzen sie sich, und der Preis folgt in geschlossener Form aus einer Gleichung.

Eigene Umsetzung. Gegenprobe ohne Löser: (1) die Definition der proportionalen Fairness, (2) die Ausgaben je Team, (3) die Dualität des Programms."""

import numpy as np

import rft_regeln as R


def preise_und_kosten(b):
    """Preis des Prozessors p, des Speichers 1 - p und die Kosten eines Auftrags je Team (b: (n, 2), Anteile am Pool)."""
    p = float(R.pf_preis(b))
    q = p * b[:, 0] + (1 - p) * b[:, 1]
    return p, q


def ecken_ungleichung(b):
    """Ecken von {y >= 0 : Summe_i y_i b[i] <= (1, 1)}: ein Team allein (volle Nutzung seiner knappsten Ressource) und Paare mit zwei vollen Ressourcen. (K, n)."""
    n = b.shape[0]
    ecken = [np.zeros(n)]
    for i in range(n):
        y = np.zeros(n)
        y[i] = 1.0 / b[i].max()
        ecken.append(y)
    for i in range(n):
        for j in range(i + 1, n):
            det = b[i, 0] * b[j, 1] - b[j, 0] * b[i, 1]
            if abs(det) < 1e-15:
                continue
            zi = (b[j, 1] - b[j, 0]) / det
            zj = (b[i, 0] - b[i, 1]) / det
            if zi >= 0 and zj >= 0:
                y = np.zeros(n)
                y[i], y[j] = zi, zj
                ecken.append(y)
    return np.array(ecken)


def definition_wert(b, x):
    """Größtes Summe_i y_i / x_i über alle zulässigen y (Ecken genügen: linear). Bei proportionaler Fairness höchstens n (Definition: kein y ändert die Summe der
    relativen Änderungen zum Positiven)."""
    y = ecken_ungleichung(b)
    return float((y / x).sum(axis=1).max())


def dualwert(b, p):
    """Dualfunktion g(p) = - Summe_i log(n q_i(p)) des Programms max Summe log x (Multiplikatoren n (p, 1 - p))."""
    n = b.shape[0]
    q = p * b[:, 0] + (1 - p) * b[:, 1]
    return float(-np.log(n * q).sum())


def dual_minimum(b, schritte=120):
    """Minimum der (in p konvexen) Dualfunktion auf [0, 1] per Goldenem Schnitt: ein zweiter Weg zum Preis, ohne die Nullstelle der Belastungsdifferenz."""
    phi = (np.sqrt(5.0) - 1.0) / 2.0
    lo, hi = 0.0, 1.0
    c, d = hi - phi * (hi - lo), lo + phi * (hi - lo)
    gc, gd = dualwert(b, c), dualwert(b, d)
    for _ in range(schritte):
        if gc < gd:
            hi, d, gd = d, c, gc
            c = hi - phi * (hi - lo)
            gc = dualwert(b, c)
        else:
            lo, c, gc = c, d, gd
            d = lo + phi * (hi - lo)
            gd = dualwert(b, d)
    p = 0.5 * (lo + hi)
    return p, dualwert(b, p)


def gegenprobe(b, x):
    """Gegenprobe für eine Zuteilung x nach proportionaler Fairness: Definition, Ausgaben je Team, Dualitätslücke, Preis aus dem zweiten Weg."""
    n = b.shape[0]
    p, q = preise_und_kosten(b)
    ausgaben = x * q
    primal = float(np.log(x).sum())
    p_dual, g = dual_minimum(b)
    return {
        "n": n, "p": p, "kosten": q, "ausgaben": ausgaben, "ausgaben_abweichung": float(np.abs(ausgaben - 1.0 / n).max()),
        "definition_max": definition_wert(b, x), "definition_ok": definition_wert(b, x) <= n * (1 + 1e-9),
        "primal": primal, "dual": g, "luecke": g - primal, "p_dual": p_dual,
        "belegt": R.belegt(b, x),
    }
