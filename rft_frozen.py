"""Gefrorene Tabellen lesen und zu Anteilen verdichten (vorgerechnet mit tools/rft_make_tables.py, nicht live).

Die Dateien enthalten Roh-Zählungen je Zelle (Familie, p, n); hier entstehen daraus die Anteile mit der Zahl der Fälle als Bezugsmenge."""

import json
from functools import lru_cache
from pathlib import Path

import rft_constants as C

HIER = Path(__file__).resolve().parent


@lru_cache(maxsize=None)
def _lade(datei):
    return json.loads((HIER / datei).read_text(encoding="utf-8"))


def regeln_roh():
    return _lade(C.TABELLE_REGELN)


def luege_roh():
    return _lade(C.TABELLE_LUEGE)


def _zellen(n=None, familie=None, p=None):
    return [z for z in regeln_roh()["regeln"]["zellen"]
            if (n is None or z["n"] == n) and (familie is None or z["familie"] == familie) and (p is None or z["p"] == p)]


def regel_zeile(name, n=None, familie=None, p=None):
    """Verdichtete Kennzahlen einer Regel über die gewählten Zellen (None: alle). Anteile in 0 bis 1; `faelle` = Zahl der Zufallsfälle."""
    zs = _zellen(n, familie, p)
    faelle = sum(z["fall"] for z in zs)
    e = [z["regeln"][name] for z in zs]
    out = {"faelle": faelle,
           "auslastung": sum(x["auslastung_summe"] for x in e) / faelle,
           "unter_fest": sum(x["unter_fest"] for x in e) / faelle,
           "neid": sum(x["neid"] for x in e) / faelle,
           "leer": sum(x["leer_summe"] for x in e) / faelle,
           "abgang_gt1": sum(x["abgang_gt1"] for x in e) / faelle,
           "abgang_max": max(x["abgang_max"] for x in e)}
    for f in regeln_roh()["regeln"]["faktoren"]:
        out[f"speicher_{f}_gt1"] = sum(x[f"speicher_{f}_gt1"] for x in e) / faelle
        out[f"speicher_{f}_gt5"] = sum(x[f"speicher_{f}_gt5"] for x in e) / faelle
        out[f"speicher_{f}_max"] = max(x[f"speicher_{f}_max"] for x in e)
    return out


def zustand_zeile(name, gruppe, n=None, familie=None, p=None):
    """(Fälle, Anteil mit Verlust über 1 %) der Gruppe: speicher_frei, prozessor_frei, beide_voll, gleicher_schwerpunkt, gemischt (nur DRF und PF, Speicher x 1,5)."""
    zs = _zellen(n, familie, p)
    fall = sum(z["zustand_vorher"][name][gruppe][0] for z in zs)
    verl = sum(z["zustand_vorher"][name][gruppe][1] for z in zs)
    return fall, (verl / fall if fall else 0.0)


def varianten():
    return regeln_roh()["varianten"]["zeilen"]


def server_zeilen():
    return regeln_roh()["server"]["zeilen"]


def server_zeile(plus_kerne, plus_speicher):
    for z in server_zeilen():
        if abs(z["plus_kerne"] - plus_kerne) < 1e-9 and abs(z["plus_speicher"] - plus_speicher) < 1e-9:
            return z
    return None


def bestand_zeilen():
    return regeln_roh()["bestand"]["zeilen"]


def kappe_zeilen():
    return regeln_roh()["kappe"]["zeilen"]


def ganz_zeilen():
    return regeln_roh()["ganz"]["zeilen"]


def kenntnis_zeilen():
    return luege_roh()["kenntnis"]["zeilen"]


def blind_zeilen():
    return luege_roh()["blind"]["zeilen"]


def blind_zeile(n):
    for z in blind_zeilen():
        if z["n"] == n:
            return z
    return None
