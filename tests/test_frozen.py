"""Gefrorene Tabellen: Aufbau, innere Widersprüche und Neuberechnung einzelner Zellen auf dem eigenen Zufallsstrom.

Die Dateien `rft_tab_regeln.json` und `rft_tab_luege.json` sind vorgerechnet (`tools/rft_make_tables.py`). Hier wird geprüft, dass sie zu sich selbst
und zum Code passen; die ganze Neuberechnung (`--check`) läuft als eigener, langsamer Test."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import rft_constants as C
import rft_frozen as F
import rft_luege as L
import rft_regeln as R
import rft_tabellen as T

ROOT = Path(__file__).resolve().parent.parent


def _werkzeug():
    spec = importlib.util.spec_from_file_location("rft_make_tables", ROOT / "tools" / "rft_make_tables.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- Aufbau und innere Stimmigkeit

def test_regeln_hat_alle_zellen_mit_der_zahl_der_faelle():
    zs = F.regeln_roh()["regeln"]["zellen"]
    assert len(zs) == len(C.FAMILIEN) * 2 * len(C.NS_TABELLE) == 30
    assert all(z["fall"] == C.JE_ZELLE == 200 for z in zs)
    assert sum(z["fall"] for z in zs) == 6000
    assert {z["n"] for z in zs} == set(C.NS_TABELLE) and {z["familie"] for z in zs} == set(C.FAMILIEN) and {z["p"] for z in zs} == {0.5, 0.8}
    for z in zs:
        assert set(z["regeln"]) == set(R.REGELN)


def test_zaehlungen_liegen_zwischen_null_und_der_zahl_der_faelle():
    for z in F.regeln_roh()["regeln"]["zellen"]:
        for name, e in z["regeln"].items():
            for k, v in e.items():
                if k.endswith(("_gt1", "_gt5")) or k in ("unter_fest", "neid"):
                    assert 0 <= v <= z["fall"], (name, k)
            assert 0 <= e["auslastung_summe"] <= z["fall"] + 1e-9 and 0 <= e["leer_summe"] <= z["fall"] + 1e-9
            for f in F.regeln_roh()["regeln"]["faktoren"]:
                assert e[f"speicher_{f}_gt5"] <= e[f"speicher_{f}_gt1"]
        for name, gruppen in z["zustand_vorher"].items():
            assert gruppen["speicher_frei"][0] + gruppen["prozessor_frei"][0] + gruppen["beide_voll"][0] == z["fall"]
            assert gruppen["gleicher_schwerpunkt"][0] + gruppen["gemischt"][0] == z["fall"]
            assert all(0 <= verloren <= faelle for faelle, verloren in gruppen.values())


def test_festes_aufteilen_und_drf_und_pf_liegen_nie_unter_dem_festen_anteil_in_der_tabelle():
    for name in ("fest", "drf", "pf"):
        assert F.regel_zeile(name)["unter_fest"] == 0, name
    assert F.regel_zeile("maxnutz")["unter_fest"] > 0 and F.regel_zeile("nur_speicher")["unter_fest"] > 0


def test_summen_ueber_n_stimmen_mit_der_gesamtzeile_ueberein():
    gesamt = F.regel_zeile("pf")
    assert gesamt["faelle"] == sum(F.regel_zeile("pf", n=n)["faelle"] for n in C.NS_TABELLE) == 6000
    assert np.isclose(gesamt["speicher_1.5_gt1"] * 6000, sum(F.regel_zeile("pf", n=n)["speicher_1.5_gt1"] * F.regel_zeile("pf", n=n)["faelle"] for n in C.NS_TABELLE))


def test_nebenwirkung_nachruesten_hoher_faktor_nie_weniger_verluste_bei_drf():
    for n in C.NS_TABELLE:
        z = F.regel_zeile("drf", n=n)
        assert z["speicher_1.1_gt1"] <= z["speicher_1.5_gt1"] + 0.02 and z["speicher_1.5_gt1"] <= z["speicher_2.0_gt1"] + 0.02, n


def test_server_zeilen_bedingung_der_schranke_und_zaehlungen():
    for z in F.server_zeilen():
        assert z["faelle"] == 3000
        assert z["drf"]["gt1"] <= z["drf"]["gt0"] <= z["faelle"] and z["pf"]["gt1"] <= z["pf"]["gt0"] <= z["faelle"]
    zeile = F.server_zeile(0.25, 0.30)
    assert zeile["drf"]["gt0"] == 0                       # +25 % Kerne, +30 % Speicher: ein Verlust ist nach Rechnung 5 ausgeschlossen (1,25 >= 2 * 1,3 / 2,3)
    assert F.server_zeile(0.25, 0.25)["drf"]["gt0"] == 0
    assert F.server_zeile(0.0, 0.25)["drf"]["gt1"] > 0


def test_luege_tabellen_aufbau():
    zs = F.kenntnis_zeilen()
    assert [z["n"] for z in zs] == [2, 3, 4, 5, 10, 20] and all(z["faelle"] == 360 for z in zs)
    for z in zs:
        for name, e in z["regeln"].items():
            assert e["gt10"] <= e["gt1"] <= e["gt01"] <= z["faelle"], (z["n"], name)
        assert all(z["regeln"][nm]["gt01"] == 0 for nm in ("drf", "nur_prozessor", "nur_speicher", "asset")), z["n"]
        assert z["regeln"]["pf"]["gt01"] > 0
    bl = F.blind_zeilen()
    assert [z["n"] for z in bl] == [2, 3, 4, 5, 10, 20] and all(z["faelle"] == 600 == z["abstimm_faelle"] for z in bl)
    for z in bl:
        assert z["gewinnt"] + z["verliert"] <= z["faelle"] and z["lam"] in T.LAMBDAS


# ---------------------------------------------------------------- Neuberechnung einzelner Zellen (exakt)

@pytest.mark.parametrize("familie,p,n,lage", [("gemischt", 0.5, 2, 0), ("gegensätzlich", 0.8, 5, 17)])
def test_zelle_der_regeltabelle_rechnet_sich_exakt_nach(familie, p, n, lage):
    werkzeug = _werkzeug()
    neu = werkzeug.rund(T.zelle_regeln(familie, p, n, lage))
    alt = [z for z in F.regeln_roh()["regeln"]["zellen"] if (z["familie"], z["p"], z["n"]) == (familie, p, n)]
    assert len(alt) == 1
    assert werkzeug.gleich(alt[0], neu) == []


def test_lage_je_zelle_folgt_der_reihenfolge_der_tabelle():
    zs = F.regeln_roh()["regeln"]["zellen"]
    folge = [(fam, p, n) for fam in C.FAMILIEN for p in T.PS for n in C.NS_TABELLE]
    assert [(z["familie"], z["p"], z["n"]) for z in zs] == folge


def test_blinde_zeile_n2_rechnet_sich_nach():
    z = F.blind_zeile(2)
    bew = T.blind_stichprobe(C.SEED_LUEGE_BEWERT, 2)
    v = np.array([L.blind_gewinn(b, i, z["lam"]) for b, i in bew])
    assert len(v) == z["faelle"] == 600
    assert int((v > T.SCHW).sum()) == z["gewinnt"] and int((v < -T.SCHW).sum()) == z["verliert"]
    assert np.isclose(v.mean(), z["mittel"], rtol=1e-8, atol=1e-12) and np.isclose(v.min(), z["schlechtester"], rtol=1e-8)
    assert np.isclose(2 * v.std(ddof=1) / np.sqrt(len(v)), z["zwei_se"], rtol=1e-8)


def test_blind_abstimmung_und_bewertung_nutzen_getrennte_zufalls_seeds():
    assert C.SEED_LUEGE_ABSTIMM != C.SEED_LUEGE_BEWERT
    a = T.blind_stichprobe(C.SEED_LUEGE_ABSTIMM, 2, je=3)
    b = T.blind_stichprobe(C.SEED_LUEGE_BEWERT, 2, je=3)
    assert not np.allclose(a[0][0], b[0][0])


# ---------------------------------------------------------------- ganze Neuberechnung (langsam, eigener Aufruf)

@pytest.mark.skipif(os.environ.get("RFT_VOLL") != "1", reason="rechnet beide Dateien ganz neu (einige Minuten); mit RFT_VOLL=1 einschalten")
def test_beide_dateien_rechnen_sich_ganz_nach():
    res = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "rft_make_tables.py"), "--check"], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=1500)
    assert res.returncode == 0, res.stdout + res.stderr
