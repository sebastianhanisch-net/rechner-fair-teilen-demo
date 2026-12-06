"""Gemeinsame Fixtures und Hilfen: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (Anteile am Pool, Fälle aus dem eigenen Zufallsstrom)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rft_constants as C  # noqa: E402
import rft_regeln as R  # noqa: E402
import rft_szenario as S  # noqa: E402

POOL = np.array(C.POOL)


def anteile(*teams, pool=POOL):
    """Teams als (Kerne, GB) je Auftrag -> Anteile am Pool (n, 2)."""
    return R.anteile(np.array(teams, float), pool)


@pytest.fixture
def h1():
    """Hand-Instanz 1: Team 1 rechenlastig (10 Kerne, 8 GB), Team 2 speicherlastig (5 Kerne, 40 GB), Pool 100 Kerne und 400 GB: a1 = (1/10, 1/50), a2 = (1/20, 1/10)."""
    return anteile((10, 8), (5, 40))


@pytest.fixture
def h2():
    """Hand-Instanz 2 (Gegenfall): beide Teams brauchen vor allem Prozessor: a1 = (1/10, 1/50), a2 = (2/25, 1/20)."""
    return anteile((10, 8), (8, 20))


def zufallsfaelle(seed, n, anzahl, familie="gemischt", p=0.5, zweck=0):
    """`anzahl` Zufallsfälle (anzahl, n, 2) aus dem eigenen Strom (gleiche Zufalls-Seeds, gleiche Fälle auf jeder Plattform)."""
    rng = S.strom(seed, zweck, n)
    return np.stack([S.erzeuge(rng, n, familie, p) for _ in range(anzahl)])


def gemischte_faelle(seed, anzahl, ns=(2, 3, 4, 6), zweck=0):
    """Fälle mit verschiedener Teamzahl und Teamart: Liste von (n, 2)-Feldern."""
    out = []
    for k, n in enumerate(ns):
        for fam in C.FAMILIEN:
            for p in (0.2, 0.5, 0.8):
                b = zufallsfaelle(seed + k, n, max(1, anzahl // (len(ns) * 9)), fam, p, zweck)
                out.extend(list(b))
    return out
