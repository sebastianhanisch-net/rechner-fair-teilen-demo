"""Rechnung der gefrorenen Tabellen (Zufallsfälle) für den Reiter „Was jede Regel aufgibt“ und die Häufigkeiten in README und App.

Eigene Messlogik; jede Häufigkeit steht mit der Zahl der Fälle und hängt am Erzeuger der Zufallsfälle (`rft_szenario.erzeuge` und Varianten), nicht an einem Rechenzentrum.
Die Roh-Zählungen je Zelle (Familie, p, n) kommen in die JSON-Dateien; Anteile werden erst beim Lesen gebildet (`rft_frozen`).
Das Werkzeug `tools/rft_make_tables.py` schreibt und prüft die Dateien (`--check`)."""

import numpy as np

import rft_constants as C
import rft_luege as L
import rft_regeln as R
import rft_szenario as S

FAKTOREN = (1.1, 1.5, 2.0)
SERVER_ZUWAECHSE = ((0.25, 0.25), (0.25, 0.30), (0.25, 0.50), (0.25, 0.75), (0.10, 0.50), (0.0, 0.25), (0.25, 0.0))
LAMBDAS = (0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)
NS_LUEGE = (2, 3, 4, 5, 10, 20)
LUEGE_LAGEN = 60          # Fälle je Lage (3 Familien x 2 Werte von p) in der Suche mit Kenntnis
BLIND_JE_LAGE = 100       # Fälle je Lage in Abstimmung und Bewertung der blinden Lüge
SCHW = 1e-3               # Gewinn ab 0,1 %
PS = (0.5, 0.8)


def faelle_zelle(seed, lage, familie, p, n, je, mit_weg=False):
    """`je` Fälle (je, n, 2) einer Zelle; mit_weg: dazu je Fall ein zufällig gewähltes Team (Index), das später geht."""
    rng = S.strom(seed, lage)
    b = np.empty((je, n, 2))
    weg = np.zeros(je, dtype=int)
    for k in range(je):
        b[k] = S.erzeuge(rng, n, familie, p)
        if mit_weg:
            weg[k] = rng.below(n)
    return b, weg


def ohne_team(b, weg):
    """Entfernt je Fall das Team `weg[k]`: (K, n, 2) -> (K, n - 1, 2)."""
    K, n, _ = b.shape
    keep = np.ones((K, n), dtype=bool)
    keep[np.arange(K), weg] = False
    return b[keep].reshape(K, n - 1, 2)


def pool_faktor(b, k1, k2):
    """Anteile bei einem Pool, der um die Faktoren k1 (Prozessor) und k2 (Speicher) wächst."""
    return b / np.array([k1, k2])


def ohne_neu(x_alt, weg):
    """Zuteilung ohne das gehende Team (K, n - 1), zum Vergleich mit der Zuteilung nach dem Abgang."""
    K, n = x_alt.shape
    keep = np.ones((K, n), dtype=bool)
    keep[np.arange(K), weg] = False
    return x_alt[keep].reshape(K, n - 1)


def lagen():
    """Die 6 Lagen (Familie, p) der Grundmischung, in fester Reihenfolge."""
    return [(f, p) for f in C.FAMILIEN for p in PS]


# ---------------------------------------------------------------- Tabelle 1: Regeln je Zelle

def zelle_regeln(familie, p, n, lage, je=C.JE_ZELLE):
    """Roh-Zählungen einer Zelle der Grundmischung für alle sieben Regeln."""
    b, weg = faelle_zelle(C.SEED_REGELN, lage, familie, p, n, je, mit_weg=True)
    fest = R.fest(b)
    gleich = np.array([len(set(z.argmax(axis=1))) == 1 for z in b])
    z = {"familie": familie, "p": p, "n": n, "fall": je, "gleicher_schwerpunkt": int(gleich.sum()), "regeln": {}}
    for name in R.REGELN:
        x = R.regel(name, b)
        eintrag = {
            "auslastung_summe": float(R.auslastung(b, x).sum()),
            "unter_fest": int((x < fest * (1 - 1e-6)).any(axis=1).sum()),
            "neid": int(R.neid(b, x).sum()),
            "leer_summe": float((x < 1e-9).mean(axis=1).sum()),
        }
        for f in FAKTOREN:
            v = R.verlust(x, R.regel(name, pool_faktor(b, 1.0, f)))
            eintrag[f"speicher_{f}_gt1"] = int((v > C.SCHWELLE_ZAEHLUNG).sum())
            eintrag[f"speicher_{f}_gt5"] = int((v > 0.05).sum())
            eintrag[f"speicher_{f}_max"] = float(v.max())
        v = R.verlust(ohne_neu(x, weg), R.regel(name, ohne_team(b, weg)))
        eintrag["abgang_gt1"] = int((v > C.SCHWELLE_ZAEHLUNG).sum())
        eintrag["abgang_max"] = float(v.max())
        z["regeln"][name] = eintrag
    # Speicher x 1,5 nach dem Zustand vorher (Speicher frei / Prozessor frei / beide voll) und nach gleichem Schwerpunkt, nur DRF und PF
    z["zustand_vorher"] = {}
    for name in ("drf", "pf"):
        x = R.regel(name, b)
        last = R.belegt(b, x)
        v = R.verlust(x, R.regel(name, pool_faktor(b, 1.0, 1.5))) > C.SCHWELLE_ZAEHLUNG
        sp_frei = last[:, 1] < 1 - 1e-6
        cpu_frei = last[:, 0] < 1 - 1e-6
        gruppen = {"speicher_frei": sp_frei & ~cpu_frei, "prozessor_frei": cpu_frei & ~sp_frei, "beide_voll": ~sp_frei & ~cpu_frei}
        z["zustand_vorher"][name] = {g: [int(m.sum()), int((v & m).sum())] for g, m in gruppen.items()}
        z["zustand_vorher"][name]["gleicher_schwerpunkt"] = [int(gleich.sum()), int((v & gleich).sum())]
        z["zustand_vorher"][name]["gemischt"] = [int((~gleich).sum()), int((v & ~gleich).sum())]
    return z


def tabelle_regeln():
    zellen = []
    lage = 0
    for fam in C.FAMILIEN:
        for p in PS:
            for n in C.NS_TABELLE:
                zellen.append(zelle_regeln(fam, p, n, lage))
                lage += 1
    return {"je_zelle": C.JE_ZELLE, "faktoren": list(FAKTOREN), "zellen": zellen}


# ---------------------------------------------------------------- Tabelle 2: andere Erzeuger (Speicher x 1,5, DRF und PF)

def _verluste_15(b):
    return {nm: R.verlust(R.regel(nm, b), R.regel(nm, pool_faktor(b, 1.0, 1.5))) for nm in ("drf", "pf")}


def tabelle_varianten(je=100):
    """Dieselbe Frage mit anderen Erzeugern; Fälle je Zeile in `faelle`."""
    zeilen = []

    def eintrag(name, fall_liste):
        d = {"drf": [], "pf": []}
        for b in fall_liste:
            v = _verluste_15(b[None])
            for k in d:
                d[k].append(float(v[k][0]))
        zeilen.append({"name": name, "faelle": len(fall_liste), "drf_gt1": int((np.array(d["drf"]) > C.SCHWELLE_ZAEHLUNG).sum()),
                       "pf_gt1": int((np.array(d["pf"]) > C.SCHWELLE_ZAEHLUNG).sum())})

    def grund(ps=PS, fams=C.FAMILIEN, gross=C.GROESSE_AUFTRAG, ns=C.NS_TABELLE):
        out = []
        lage = 0
        for fam in fams:
            for p in ps:
                for n in ns:
                    rng = S.strom(C.SEED_VARIANTEN, lage)
                    lage += 1
                    for _ in range(je):
                        out.append(S.erzeuge(rng, n, fam, p, gross))
        return out

    eintrag("Grundmischung", grund())
    eintrag("p = 0,9 statt 0,5 und 0,8", grund(ps=(0.9,)))
    eintrag("p = 0,5, Familie gegensätzlich", grund(ps=(0.5,), fams=("gegensätzlich",)))
    rng = S.strom(C.SEED_VARIANTEN, 999)
    log_faelle = [S.erzeuge_log(rng, int(C.NS_TABELLE[rng.below(len(C.NS_TABELLE))]), 0.5) for _ in range(3000)]
    eintrag("Verhältnis log-gleichverteilt (0,01 bis 1), p = 0,5", log_faelle)
    rng = S.strom(C.SEED_VARIANTEN, 998)
    typ_faelle = [S.erzeuge_typen(rng, int(C.NS_TABELLE[rng.below(len(C.NS_TABELLE))])) for _ in range(3000)]
    eintrag("nur fünf feste Auftragstypen", typ_faelle)
    return {"zeilen": zeilen}


# ---------------------------------------------------------------- Tabelle 3: ein Server kommt dazu

def tabelle_server(je=100):
    zeilen = []
    cells = []
    lage = 0
    for fam in C.FAMILIEN:
        for p in PS:
            for n in C.NS_TABELLE:
                b, _ = faelle_zelle(C.SEED_SERVER, lage, fam, p, n, je)
                cells.append(b)
                lage += 1
    for dk, dg in SERVER_ZUWAECHSE:
        z = {"plus_kerne": dk, "plus_speicher": dg, "faelle": 0}
        for nm in ("drf", "pf"):
            gt1 = gt0 = 0
            groesst = 0.0
            for b in cells:
                v = R.verlust(R.regel(nm, b), R.regel(nm, pool_faktor(b, 1 + dk, 1 + dg)))
                gt1 += int((v > C.SCHWELLE_ZAEHLUNG).sum())
                gt0 += int((v > 1e-6).sum())
                groesst = max(groesst, float(v.max()))
            z[nm] = {"gt1": gt1, "gt0": gt0, "groesst": groesst}
        z["faelle"] = sum(len(b) for b in cells)
        zeilen.append(z)
    return {"zeilen": zeilen}


# ---------------------------------------------------------------- Tabelle 4: Bestandsschutz, Obergrenze, ganze Aufträge

def tabelle_bestand(je=100):
    """DRF nach Speicher x f ohne und mit Bestandsschutz (jeder behält mindestens seine alten Aufträge)."""
    zeilen = []
    for f in FAKTOREN:
        n_fall = ohne_schutz = unter = 0
        rueckstand = []
        lage = 0
        for fam in C.FAMILIEN:
            for p in PS:
                for n in C.NS_TABELLE:
                    b, _ = faelle_zelle(C.SEED_VARIANTEN + 3, lage, fam, p, n, je)
                    lage += 1
                    for z in b:
                        alt = R.drf(z)
                        bn = z / np.array([1.0, f])
                        ohne = R.drf(bn)
                        neu = R.drf_boden(bn, alt)
                        fest_neu = R.fest(bn)
                        q = float(np.min(neu / fest_neu))
                        n_fall += 1
                        ohne_schutz += int(R.verlust(alt, ohne) > C.SCHWELLE_ZAEHLUNG)
                        if q < 1 - C.SCHWELLE_ZAEHLUNG:
                            unter += 1
                            rueckstand.append(1 - q)
        zeilen.append({"faktor": f, "faelle": n_fall, "ohne_schutz_gt1": ohne_schutz, "unter_fest": unter,
                       "rueckstand_median": float(np.median(rueckstand)) if rueckstand else 0.0, "rueckstand_max": float(max(rueckstand)) if rueckstand else 0.0})
    return {"zeilen": zeilen}


def tabelle_kappe(je=100):
    """Begrenzter Bedarf: Obergrenze = u x feste Anteile (u gleichverteilt in [lo, hi] je Team), nur Fälle mit gleichem und mit gemischtem Schwerpunkt."""
    zeilen = []
    for lo, hi in ((0.2, 1.0), (0.5, 2.0), (1.0, 4.0), (50.0, 50.0)):
        rng = S.strom(C.SEED_VARIANTEN + 4, int(lo * 10))
        gl, mi, harm = [], [], []
        lage = 0
        for fam in C.FAMILIEN:
            for p in PS:
                for n in C.NS_TABELLE:
                    b, _ = faelle_zelle(C.SEED_VARIANTEN + 4, lage, fam, p, n, je)
                    lage += 1
                    for z in b:
                        fest = R.fest(z)
                        kappe = fest * gleichverteilt_vec(rng, lo, hi, n)
                        x = R.gleich_hoch_kappe(z, z.max(axis=1), kappe)
                        q = float(R.belegt(z, x).sum() / R.belegt(z, np.minimum(fest, kappe)).sum())
                        (gl if len(set(z.argmax(axis=1))) == 1 else mi).append(q)
                        x2 = R.gleich_hoch_kappe(z / np.array([1.0, 1.5]), (z / np.array([1.0, 1.5])).max(axis=1), kappe)
                        harm.append(float(R.verlust(x, x2)))
        gl, mi, harm = np.array(gl), np.array(mi), np.array(harm)
        zeilen.append({"u_lo": lo, "u_hi": hi, "gleich_faelle": len(gl), "gleich_mehr": int((gl > 1.001).sum()), "gleich_median": float(np.median(gl) - 1),
                       "gemischt_faelle": len(mi), "gemischt_median": float(np.median(mi) - 1), "alle_faelle": len(harm), "speicher_15_gt1": int((harm > C.SCHWELLE_ZAEHLUNG).sum())})
    return {"zeilen": zeilen}


def gleichverteilt_vec(rng, lo, hi, n):
    return S.gleichverteilt(rng, lo, hi, n)


def tabelle_ganz(je=600):
    """Ganze Aufträge: DRF Auftrag für Auftrag, Speicher x 1,5; jemand verliert mindestens einen ganzen Auftrag."""
    zeilen = []
    for lo, hi in ((0.01, 0.1), (0.05, 0.25)):
        for n in (2, 5):
            rng = S.strom(C.SEED_VARIANTEN + 5, n, int(lo * 100))
            zahl = 0
            for _ in range(je):
                b = S.erzeuge(rng, n, "gemischt", 0.5, (lo, hi))
                alt = R.drf_ganz(b)
                neu = R.drf_ganz(b / np.array([1.0, 1.5]))
                zahl += int((neu < alt).any())
            zeilen.append({"auftrag_lo": lo, "auftrag_hi": hi, "n": n, "faelle": je, "verliert_ganzen": zahl})
    return {"zeilen": zeilen}


# ---------------------------------------------------------------- Tabelle 5: falsche Angaben

REGELN_LUEGE = ("drf", "nur_prozessor", "nur_speicher", "asset", "pf")


def tabelle_luege_kenntnis(lagen_je=LUEGE_LAGEN):
    """Lügner mit voller Kenntnis: alle Teams als Lügner geprüft; je Teamzahl und Regel Zählungen."""
    zeilen = []
    for n in NS_LUEGE:
        je_regel = {nm: [] for nm in REGELN_LUEGE}
        lage = 0
        for fam in C.FAMILIEN:
            for p in PS:
                rng = S.strom(C.SEED_LUEGE_A, n, lage)
                lage += 1
                for _ in range(lagen_je):
                    b = S.erzeuge(rng, n, fam, p)
                    for nm in REGELN_LUEGE:
                        je_regel[nm].append(max(L.bester_bericht(nm, b, i)["gewinn"] for i in range(n)))
        z = {"n": n, "faelle": len(je_regel["pf"]), "regeln": {}}
        for nm, g in je_regel.items():
            g = np.array(g)
            gew = g[g > SCHW]
            z["regeln"][nm] = {"gt01": int((g > SCHW).sum()), "gt1": int((g > 0.01).sum()), "gt10": int((g > 0.1).sum()), "groesst": float(g.max()),
                               "median_gewinner": float(np.median(gew)) if len(gew) else 0.0}
        zeilen.append(z)
    return {"zeilen": zeilen}


def blind_stichprobe(seed, n, je=BLIND_JE_LAGE):
    out = []
    lage = 0
    for fam in C.FAMILIEN:
        for p in PS:
            rng = S.strom(seed, n, lage)
            lage += 1
            for _ in range(je):
                b = S.erzeuge(rng, n, fam, p)
                out.append((b, rng.below(n)))
    return out


def tabelle_luege_blind():
    """Lüge ohne Kenntnis der anderen (PF): lam je Teamzahl auf Abstimm-Zufalls-Seeds gewählt, auf getrennten Seeds bewertet; dazu lam = 1 (ausgeglichen behaupten)."""
    zeilen = []
    for n in NS_LUEGE:
        ab = blind_stichprobe(C.SEED_LUEGE_ABSTIMM, n)
        mittel = {lam: float(np.mean([L.blind_gewinn(b, i, lam) for b, i in ab])) for lam in LAMBDAS}
        best = max(LAMBDAS, key=lambda lam: mittel[lam])
        bew = blind_stichprobe(C.SEED_LUEGE_BEWERT, n)
        v = np.array([L.blind_gewinn(b, i, best) for b, i in bew])
        eins = np.array([L.blind_gewinn(b, i, 1.0) for b, i in bew])
        zeilen.append({
            "n": n, "lam": best, "abstimmung_mittel": mittel[best], "abstimm_faelle": len(ab),
            "faelle": len(v), "gewinnt": int((v > SCHW).sum()), "verliert": int((v < -SCHW).sum()), "mittel": float(v.mean()),
            "zwei_se": float(2 * v.std(ddof=1) / np.sqrt(len(v))), "schlechtester": float(v.min()),
            "ausgeglichen": {"gewinnt": int((eins > SCHW).sum()), "verliert": int((eins < -SCHW).sum()), "mittel": float(eins.mean())},
        })
    return {"lambdas": list(LAMBDAS), "zeilen": zeilen}
