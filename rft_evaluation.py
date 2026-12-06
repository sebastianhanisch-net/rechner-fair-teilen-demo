"""Kennzahlen und Verdikte. Jedes Verdikt ist eine reine Funktion `verdict_*(...) -> (Art, Text)`; die App ruft `getattr(st, Art)(Text)`.

Alle Zahlen in den Texten kommen aus der Rechnung oder aus den gefrorenen Tabellen (mit Zahl der Fälle); Schwellen: Verlust und Gewinn ab 0,1 % (C.SCHWELLE_VERLUST)."""

from dataclasses import dataclass

import numpy as np

import rft_constants as C
import rft_frozen as F
import rft_luege as L
import rft_regeln as R
import rft_szenario as S
from rft_texts import de, proz, vorzeichen_proz

SCHW = C.SCHWELLE_VERLUST


# ---------------------------------------------------------------- Aufteilung

@dataclass(frozen=True)
class Teilung:
    A: np.ndarray            # Bedarf je Auftrag (Kerne, GB), (n, 2)
    pool: np.ndarray         # (2,)
    b: np.ndarray            # Anteile am Pool
    namen: list
    kappe: np.ndarray        # Obergrenzen (np.inf = keine)
    mit_kappe: bool
    x: dict                  # Regel -> Aufträge je Team (None: mit Obergrenze nicht gerechnet)
    fest_ref: np.ndarray     # feste Anteile ohne Obergrenze (Bezugsgröße der Gewinne)


def teilung(s: S.Settings) -> Teilung:
    A = S.bedarf(s)
    pool = np.array(C.POOL)
    b = R.anteile(A, pool)
    n = len(A)
    kappe = S.kappen_array(s, n)
    mit = bool(np.isfinite(kappe).any())
    x = {}
    for name in R.REGELN:
        if mit:
            x[name] = R.regel_kappe(name, b, kappe) if name in R.MIT_OBERGRENZE else None
        else:
            x[name] = R.regel(name, b)
    return Teilung(A, pool, b, S.team_namen(n), kappe, mit, x, R.fest(b))


def gleicher_schwerpunkt(b):
    """Alle Teams haben dieselbe dominante Ressource."""
    return len(set(int(i) for i in b.argmax(axis=1))) == 1


def _liste(namen, werte, stellen=2):
    return ", ".join(f"{n} {de(w, stellen)}" for n, w in zip(namen, werte))


def verdict_aufteilung(t: Teilung):
    """Kernfrage 1 und Verdikt von E1: Aufträge je Team unter den vier Hauptregeln, wer unter dem festen Anteil liegt, welche Ressource voll ist."""
    n = len(t.namen)
    teile = []
    for name in C.REGLER_AUSWAHL:
        x = t.x[name]
        if x is None:
            teile.append(f"{R.KURZ_NAMEN[name]}: mit Obergrenze nicht gerechnet")
        elif n <= 3:
            teile.append(f"{R.REGEL_NAMEN[name] if name != 'drf' else 'DRF'}: {_liste(t.namen, x)}")
        else:
            teile.append(f"{R.REGEL_NAMEN[name] if name != 'drf' else 'DRF'}: {de(x.min())} bis {de(x.max())} je Team")
    satz = "; ".join(teile) + "."
    unter = []
    for name in C.REGLER_AUSWAHL:
        x = t.x[name]
        if x is None or name == "fest":
            continue
        z = [i for i in range(n) if x[i] < t.fest_ref[i] * (1 - SCHW) and not (t.mit_kappe and x[i] >= t.kappe[i] - 1e-9)]
        if z:
            unter.append(f"{R.KURZ_NAMEN[name]}: {', '.join(f'{t.namen[i]} ({de(t.x[name][i])} statt {de(t.fest_ref[i])})' for i in z[:4])}{' und weitere' if len(z) > 4 else ''}")
    satz += (" Unter dem festen Anteil liegt bei " + "; ".join(unter) + ".") if unter else " Keine dieser Regeln lässt ein Team unter seinen festen Anteil fallen."
    xd = t.x["drf"]
    bel = R.belegt(t.b, xd)
    satz += f" DRF belegt den Prozessor zu {proz(bel[0], 0)} und den Speicher zu {proz(bel[1], 0)}."
    return "info", satz + f" Zähleinheit: gleichzeitig laufende Aufträge je Team (teilbar), {n} Teams, unbegrenzt viel Arbeit" + (", mit Obergrenze." if t.mit_kappe else ".")


def verdict_gegenfall(t: Teilung):
    """E2: Alle brauchen dasselbe; mit Obergrenze gibt DRF den Rest weiter. Ohne Unterschied meldet die App keinen."""
    x = t.x["drf"]
    fest = t.fest_ref
    n = len(t.namen)
    if t.mit_kappe:
        nutzt_nicht = [i for i in range(n) if np.isfinite(t.kappe[i]) and t.kappe[i] < fest[i] * (1 - SCHW)]
        mehr = [i for i in range(n) if x[i] > fest[i] * (1 + SCHW)]
        if nutzt_nicht and mehr:
            a = nutzt_nicht[0]
            return "warning", (f"{t.namen[a]} nutzt seinen festen Anteil nicht aus ({de(x[a])} statt {de(fest[a])} Aufträge). DRF gibt den Rest weiter: "
                               + ", ".join(f"{t.namen[i]} {de(x[i])} statt {de(fest[i])} ({vorzeichen_proz(x[i] / fest[i] - 1, 0)})" for i in mehr[:3])
                               + ". Dass DRF jedem genau den festen Anteil gibt, gilt also nur, wenn jedes Team seinen Anteil ausschöpft.")
        return "info", "Mit dieser Obergrenze bleibt jedes Team auf oder über seinem festen Anteil; die Zuteilung unter DRF weicht nicht von den festen Anteilen ab."
    if gleicher_schwerpunkt(t.b) and np.allclose(x, fest, rtol=1e-9):
        r = "Prozessor" if int(t.b[0].argmax()) == 0 else "Speicher"
        bel = R.belegt(t.b, x)
        frei = 1 - bel.min()
        return "success", (f"Alle Teams brauchen vor allem {r}: DRF gibt jedem genau seinen festen Anteil ({_liste(t.namen, x)}); die andere Ressource bleibt zu {proz(frei, 0)} frei. "
                           "Proportionale Fairness gibt hier dasselbe. Speicher oder Kerne nachzurüsten schadet in diesem Fall niemandem.")
    mehr = [i for i in range(n) if x[i] > fest[i] * (1 + SCHW)]
    if mehr:
        return "info", ("Die Teams brauchen verschiedene Ressourcen: DRF gibt "
                        + ", ".join(f"{t.namen[i]} {de(x[i])} statt {de(fest[i])} ({vorzeichen_proz(x[i] / fest[i] - 1, 0)})" for i in mehr[:4]) + " Aufträge gegenüber festen Anteilen.")
    return "info", "Kein Unterschied zu den festen Anteilen."


# ---------------------------------------------------------------- Nachrüsten

def garantie_drf(k_kerne, k_speicher):
    """Garantierter kleinster Faktor x_neu / x_alt eines Teams unter DRF, wenn der Pool um die Faktoren k_kerne und k_speicher wächst (beide mindestens 1).

    Rechnung 4 und 5: wächst eine Ressource um f, verliert ein Team höchstens (f - 1) / (2 f - 1); mit gleichmäßigem Wachstum k_klein ergibt sich der Faktor
    k_klein * k_gross / (2 k_gross - k_klein). Ein Wert unter 1 heißt: Verlust möglich (nicht: Verlust), ein Wert von mindestens 1: niemand verliert. None bei Verkleinerung."""
    if k_kerne < 1 or k_speicher < 1:
        return None
    lo, hi = min(k_kerne, k_speicher), max(k_kerne, k_speicher)
    return float(lo * hi / (2 * hi - lo))


def verlust_schranke_drf(f):
    """Größter Verlust eines Teams unter DRF, wenn eine Ressource um den Faktor f wächst (f >= 1): (f - 1) / (2 f - 1)."""
    return (f - 1.0) / (2.0 * f - 1.0)


@dataclass(frozen=True)
class Nachrueste:
    regel: str
    pool_alt: np.ndarray
    pool_neu: np.ndarray
    x_alt: np.ndarray
    x_neu: np.ndarray
    fest_alt: np.ndarray
    fest_neu: np.ndarray
    belegt_alt: np.ndarray
    bestand: bool


def nachruesten(A, pool, plus_kerne, plus_gb, regel, bestand=False) -> Nachrueste:
    """Vorher/nachher je Team. `bestand`: jedes Team behält mindestens seine alten Aufträge, der Rest nach DRF (nur für DRF)."""
    A = np.asarray(A, float)
    pool_neu = np.asarray(pool, float) + np.array([plus_kerne, plus_gb], float)
    b0, b1 = R.anteile(A, pool), R.anteile(A, pool_neu)
    x0 = R.regel(regel, b0)
    x1 = R.drf_boden(b1, x0) if (bestand and regel == "drf") else R.regel(regel, b1)
    return Nachrueste(regel, np.asarray(pool, float), pool_neu, x0, x1, R.fest(b0), R.fest(b1), R.belegt(b0, x0), bool(bestand and regel == "drf"))


def kurve_nachruesten(A, pool, plus_kerne, plus_gb_max, regel, punkte=101):
    """Aufträge je Team über dem zusätzlichen Speicher 0 bis plus_gb_max (Kerne wie angegeben): (gb (K,), x (K, n), fest (K, n))."""
    A = np.asarray(A, float)
    gbs = np.linspace(0.0, plus_gb_max, punkte)
    pools = np.stack([np.full(punkte, pool[0] + plus_kerne), pool[1] + gbs], axis=1)
    B = A[None, :, :] / pools[:, None, :]
    return gbs, R.regel(regel, B), R.fest(B)


def verdict_nachruesten(nr: Nachrueste, namen):
    """Kernfrage 2 und E3: Verliert jemand durch das Nachrüsten? Meldung ab 0,1 %."""
    n = len(namen)
    nr_k, nr_g = nr.pool_neu / nr.pool_alt
    if nr_k == 1 and nr_g == 1:
        return "info", "Es ist nichts nachgerüstet (zusätzliche Kerne und GB stehen auf 0): Es gibt nichts zu vergleichen."
    name = R.REGEL_NAMEN[nr.regel] if nr.regel != "drf" else "DRF"
    verl = [i for i in range(n) if nr.x_alt[i] > 1e-9 and 1 - nr.x_neu[i] / nr.x_alt[i] > SCHW]
    art = "mit Bestandsschutz " if nr.bestand else ""
    if not verl:
        s = f"Nachrüsten ({_pool_text(nr)}): {art}unter {name} verliert kein Team Aufträge (Verlust höchstens {proz(max(0.0, float(R.verlust(nr.x_alt, nr.x_neu))))})."
        if nr.bestand:
            unter = [i for i in range(n) if nr.x_neu[i] < nr.fest_neu[i] * (1 - SCHW)]
            if unter:
                i = max(unter, key=lambda j: 1 - nr.x_neu[j] / nr.fest_neu[j])
                s += f" Dafür liegt {namen[i]} mit {de(nr.x_neu[i])} Aufträgen {proz(1 - nr.x_neu[i] / nr.fest_neu[i], 0)} unter seinem neuen festen Anteil ({de(nr.fest_neu[i])})."
        return "success", s
    i = max(verl, key=lambda j: 1 - nr.x_neu[j] / nr.x_alt[j])
    v = 1 - nr.x_neu[i] / nr.x_alt[i]
    belegt_sp = nr.belegt_alt[1]
    s = f"Nachrüsten ({_pool_text(nr)}): unter {name} läuft {namen[i]} mit {de(nr.x_neu[i])} statt {de(nr.x_alt[i])} Aufträgen ({vorzeichen_proz(-v)})"
    if nr_k == 1 and nr_g > 1 and belegt_sp < 1 - 1e-6 and nr.regel in ("drf", "pf", "asset"):
        s += f", obwohl der Speicher vorher nur zu {proz(belegt_sp, 0)} belegt war"
    s += "."
    if nr.regel in ("drf", "pf") and np.all(nr.x_neu >= nr.fest_neu * (1 - 1e-9)):
        s += " Unter den neuen festen Anteil fällt kein Team."
    g = garantie_drf(nr_k, nr_g) if nr.regel == "drf" else None
    if g is not None and g < 1:
        s += f" Unter DRF kann bei diesem Pool in keinem Fall mehr als {proz(1 - g)} verloren gehen (zwei Ressourcen, Rechnung 4 und 5)."
    return "warning", s


def _pool_text(nr):
    teile = []
    if nr.pool_neu[0] != nr.pool_alt[0]:
        teile.append(f"{de(nr.pool_alt[0], 0)} auf {de(nr.pool_neu[0], 0)} Kerne")
    if nr.pool_neu[1] != nr.pool_alt[1]:
        teile.append(f"{de(nr.pool_alt[1], 0)} auf {de(nr.pool_neu[1], 0)} GB")
    return ", ".join(teile)


def verdict_server(plus_kerne, plus_gb, pool, regel):
    """E4: Ampel aus der Bedingung (Rechnung 5) für DRF; für proportionale Fairness die gefrorene Häufigkeit. Art und Text."""
    k1, k2 = 1 + plus_kerne / pool[0], 1 + plus_gb / pool[1]
    if regel == "pf":
        z = F.server_zeile(0.25, 0.30)
        n = z["faelle"]
        return "warning", (f"Für proportionale Fairness gibt es diese Zusage nicht: Bei +25 % Kernen und +30 % Speicher verlor in {z['pf']['gt1']} von {n} Zufallsfällen "
                           f"({proz(z['pf']['gt1'] / n)}) jemand mehr als 1 % (höchstens {proz(z['pf']['groesst'])}); unter DRF in {z['drf']['gt1']} von {n}.")
    if regel != "drf":
        return "info", "Für diese Regel gibt es hier keine Zusage und keine Ampel; die Reiter zeigen den Fall."
    if k1 == 1 and k2 == 1:
        return "info", "Es ist nichts nachgerüstet."
    g = garantie_drf(k1, k2)
    if g is None:
        return "info", "Die Bedingung gilt für wachsende Pools."
    if g >= 1 - 1e-12:
        return "success", (f"Bedingung erfüllt (+{de(100 * (k1 - 1), 0)} % Kerne, +{de(100 * (k2 - 1), 0)} % Speicher): Unter DRF verliert hier kein Team, gleich welche Teams es sind "
                           f"(der garantierte Faktor je Team ist {de(g, 3)}).")
    return "warning", (f"Bedingung verletzt (+{de(100 * (k1 - 1), 0)} % Kerne, +{de(100 * (k2 - 1), 0)} % Speicher): Unter DRF ist ein Verlust möglich, höchstens {proz(1 - g)} "
                       "(der garantierte Faktor je Team liegt unter 1). Ob ein Team in diesem Fall verliert, zeigt die Tabelle.")


# ---------------------------------------------------------------- Abgang

def abgang(A, pool, idx, regel):
    """Ein Team geht: Zuteilung vorher (alle) und nachher (ohne Team idx). Gibt x_alt (n,), x_neu (n - 1,) und die Verluste der Verbleibenden."""
    b = R.anteile(A, pool)
    x0 = R.regel(regel, b)
    rest = np.delete(b, idx, axis=0)
    x1 = R.regel(regel, rest)
    return x0, x1, 1 - x1 / np.delete(x0, idx)


def verdict_abgang(x0, x1, namen, idx, regel):
    rest = [nm for k, nm in enumerate(namen) if k != idx]
    verl = 1 - x1 / np.delete(x0, idx)
    name = R.REGEL_NAMEN[regel] if regel != "drf" else "DRF"
    if (verl > SCHW).any():
        i = int(np.argmax(verl))
        return "warning", (f"{namen[idx]} geht: unter {name} verliert {rest[i]} {de(x0[np.delete(np.arange(len(namen)), idx)[i]])} → {de(x1[i])} Aufträge ({vorzeichen_proz(-float(verl[i]))}), "
                           "obwohl sich der Pool nicht ändert und niemand mehr verlangt.")
    if regel in ("drf", "asset", "nur_speicher", "nur_prozessor", "fest"):
        return "success", f"{namen[idx]} geht: unter {name} verliert kein verbleibendes Team (Rechnung 1: das gemeinsame Maß s steigt)."
    return "success", f"{namen[idx]} geht: unter {name} verliert hier kein verbleibendes Team."


# ---------------------------------------------------------------- Falsche Angaben

@dataclass(frozen=True)
class Luege:
    team: int
    namen: list
    gb_wahr: float
    kerne_wahr: float
    pf_best: dict
    drf_best: dict
    manuell: dict          # Wirkung der angegebenen Meldung unter der gewählten Regel
    regel: str
    gb_gemeldet: float


def luege(A, pool, team, gb, regel):
    A = np.asarray(A, float)
    b = R.anteile(A, pool)
    i = int(min(max(team, 1), len(A))) - 1
    pf_best = L.bester_bericht("pf", b, i)
    drf_best = L.bester_bericht("drf", b, i)
    man = L.wirkung_meldung(regel if regel != "maxnutz" else "pf", b, i, gb, pool)
    return Luege(i + 1, S.team_namen(len(A)), float(A[i, 1]), float(A[i, 0]), pf_best, drf_best, man, regel, float(gb))


def blind_satz(n):
    """Satz zur Lüge ohne Kenntnis der anderen aus der gefrorenen Tabelle (Teamzahl n; ohne Eintrag: der nächstliegende Wert wird genannt)."""
    z2, z3 = F.blind_zeile(2), F.blind_zeile(3)
    if z2 is None or z3 is None:
        return ""
    ns = [z["n"] for z in F.blind_zeilen()]
    wahl = min(ns, key=lambda m: abs(m - n))
    z = F.blind_zeile(wahl)
    return (f"Blind übertreiben, also ohne Kenntnis der anderen Angaben, unter proportionaler Fairness (Übertreibung λ = {de(z['lam'], 2)}, je Teamzahl auf anderen Zufalls-Seeds gewählt): in {z['faelle']} Zufallsfällen mit {wahl} Teams "
            f"im Mittel {vorzeichen_proz(z['mittel'], 3)} (± {proz(z['zwei_se'], 3)} bei zwei Standardfehlern); es gewann in {proz(z['gewinnt'] / z['faelle'])}, verlor in {proz(z['verliert'] / z['faelle'])} "
            f"der Fälle (schlechtester Fall {vorzeichen_proz(z['schlechtester'])}).")


def verdict_luege(lg: Luege, A, n):
    """Kernfrage 3 und E5. Unter proportionaler Fairness ist der beste Bericht mit Kenntnis der anderen Angaben gemeint."""
    best = lg.pf_best
    nm = f"Team {lg.team}"
    gb_best, kerne = L.meldung_gb(best["meldung"], R.anteile(np.asarray(A, float), np.array(C.POOL)), lg.team - 1)
    if best["gewinn"] < SCHW:
        satz = f"Unter proportionaler Fairness fand die Suche über das Verhältnis keine lohnende Angabe für {nm} (größter Gewinn {proz(max(0.0, best['gewinn']), 2)} bei Kenntnis aller Angaben)."
        return "info", satz + " " + blind_satz(n)
    anderen = [(k, best["x_gemeldet"][k]) for k in range(n) if k != lg.team - 1]
    satz = (f"{nm} meldet statt {de(lg.gb_wahr, 1)} GB {de(gb_best, 1)} GB (bei {de(kerne, 0)} Kernen): unter proportionaler Fairness schafft {nm} {de(best['wahr'])} statt {de(best['ehrlich'])} Aufträgen "
            f"({vorzeichen_proz(best['gewinn'])}), wenn es die Angaben aller anderen kennt. ")
    if n == 2:
        k, xv = anderen[0]
        satz += f"Das andere Team bekommt {de(xv)} Aufträge. "
    else:
        satz += "Die anderen bekommen zusammen weniger. "
    if lg.drf_best["gewinn"] < SCHW:
        satz += "Unter DRF fand die Suche keine lohnende Angabe. "
    satz += blind_satz(n)
    return "warning", satz


# ---------------------------------------------------------------- Was jede Regel aufgibt (gefrorene Zahlen)

def verdict_haeufigkeit(n, faktor=1.5):
    z = F.regel_zeile("drf", n=n)
    q = F.regel_zeile("pf", n=n)
    f = faktor
    return "info", (f"Mit {n} Teams verliert beim Speicher × {de(f, 1)} unter DRF in {proz(z[f'speicher_{f}_gt1'])} von {z['faelle']} Zufallsfällen jemand mehr als 1 %, unter proportionaler Fairness in "
                    f"{proz(q[f'speicher_{f}_gt1'])}. Die Zahl hängt an der Teamzahl und am Erzeuger der Zufallsfälle; sie ist keine Häufigkeit für Rechenzentren.")
