"""Gefrorene Tabellen rechnen: rft_tab_regeln.json und rft_tab_luege.json (vorgerechnet, nicht live).

    python tools/rft_make_tables.py             # beide Dateien neu schreiben
    python tools/rft_make_tables.py --check     # neu rechnen und mit den Dateien vergleichen (Gleitkomma relativ 1e-9, Zählungen exakt)
    python tools/rft_make_tables.py --nur luege # nur eine der Dateien (regeln | luege)

Ein Prozess, kein multiprocessing. Rechenzeit etwa 1 bis 3 Minuten je Datei (ein Kern)."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import rft_constants as C  # noqa: E402
import rft_tabellen as T  # noqa: E402


def rund(x):
    if isinstance(x, float):
        return float(f"{x:.10g}")
    if isinstance(x, dict):
        return {k: rund(v) for k, v in x.items()}
    if isinstance(x, list):
        return [rund(v) for v in x]
    return x


def rechne_regeln():
    return rund({"seeds": {"regeln": C.SEED_REGELN, "varianten": C.SEED_VARIANTEN, "server": C.SEED_SERVER},
                 "regeln": T.tabelle_regeln(), "varianten": T.tabelle_varianten(), "server": T.tabelle_server(),
                 "bestand": T.tabelle_bestand(), "kappe": T.tabelle_kappe(), "ganz": T.tabelle_ganz()})


def rechne_luege():
    return rund({"seeds": {"kenntnis": C.SEED_LUEGE_A, "abstimmung": C.SEED_LUEGE_ABSTIMM, "bewertung": C.SEED_LUEGE_BEWERT},
                 "kenntnis": T.tabelle_luege_kenntnis(), "blind": T.tabelle_luege_blind()})


def gleich(a, b, pfad=""):
    """Vergleich verschachtelter Strukturen: Ganzzahlen und Texte exakt, Gleitkomma relativ 1e-9 (absolut 1e-12)."""
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return [f"{pfad}: Schlüssel {sorted(a.keys() ^ b.keys())}"]
        return [m for k in a for m in gleich(a[k], b[k], f"{pfad}/{k}")]
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{pfad}: Länge {len(a)} gegen {len(b)}"]
        return [m for i, (x, y) in enumerate(zip(a, b)) for m in gleich(x, y, f"{pfad}[{i}]")]
    if isinstance(a, float) or isinstance(b, float):
        return [] if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12) else [f"{pfad}: {a} gegen {b}"]
    return [] if a == b else [f"{pfad}: {a} gegen {b}"]


DATEIEN = {"regeln": (C.TABELLE_REGELN, rechne_regeln), "luege": (C.TABELLE_LUEGE, rechne_luege)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--nur", choices=sorted(DATEIEN))
    args = ap.parse_args()
    fehler = 0
    for name, (datei, f) in DATEIEN.items():
        if args.nur and args.nur != name:
            continue
        start = time.perf_counter()
        neu = f()
        pfad = ROOT / datei
        dt = time.perf_counter() - start
        if args.check:
            alt = json.loads(pfad.read_text(encoding="utf-8"))
            diff = gleich(alt, neu)
            print(f"{datei}: {'gleich' if not diff else f'{len(diff)} Abweichungen'} ({dt:.0f} s)")
            for m in diff[:10]:
                print("  ", m)
            fehler += bool(diff)
        else:
            pfad.write_text(json.dumps(neu, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"{datei} geschrieben ({dt:.0f} s)")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
