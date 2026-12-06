"""Szenario: Teams, Pool und Zufallsfälle (alles erfunden).

Ein Team ist ein Paar (Kerne, GB) je Auftrag. Zufallsfälle kommen aus einem eigenen SplitMix64-Strom (`rft_rng`), nie aus `hash()`: gleiche Zufalls-Seeds geben auf jeder
Plattform dieselben Fälle."""

from dataclasses import dataclass

import numpy as np

import rft_constants as C
from rft_rng import MASK, SplitMix64


def strom(*teile: int) -> SplitMix64:
    """Eigener Zufallsstrom je Zweck: die Teile (Zufalls-Seed, Zweck, Lage ...) werden ganzzahlig gemischt."""
    s = 0x2545F4914F6CDD1D
    for t in teile:
        s = SplitMix64((s ^ ((int(t) + 1) * 0x9E3779B97F4A7C15 & MASK)) & MASK).next_u64()
    return SplitMix64(s)


def gleichverteilt(rng: SplitMix64, lo: float, hi: float, n: int) -> np.ndarray:
    return np.array([lo + (hi - lo) * rng.random() for _ in range(n)])


def erzeuge(rng: SplitMix64, n: int, familie: str, p_cpu: float, gross=C.GROESSE_AUFTRAG) -> np.ndarray:
    """Bedarf je Auftrag als Anteil am Pool (n, 2): das größte Maß ist gleichverteilt in `gross`, das andere relativ dazu gleichverteilt im Bereich der Familie;
    mit Wahrscheinlichkeit p_cpu ist der Prozessor das größte Maß."""
    lo, hi = C.FAMILIEN_BEREICH[familie]
    s = gleichverteilt(rng, gross[0], gross[1], n)
    r = gleichverteilt(rng, lo, hi, n)
    cpu = np.array([rng.random() < p_cpu for _ in range(n)])
    return np.where(cpu[:, None], np.stack([s, s * r], axis=1), np.stack([s * r, s], axis=1))


def erzeuge_log(rng: SplitMix64, n: int, p_cpu: float) -> np.ndarray:
    """Wie `erzeuge`, aber das Verhältnis ist log-gleichverteilt zwischen 0,01 und 1."""
    s = gleichverteilt(rng, *C.GROESSE_AUFTRAG, n)
    r = 10.0 ** gleichverteilt(rng, -2.0, 0.0, n)
    cpu = np.array([rng.random() < p_cpu for _ in range(n)])
    return np.where(cpu[:, None], np.stack([s, s * r], axis=1), np.stack([s * r, s], axis=1))


FUENF_TYPEN = np.array([[0.04, 0.01], [0.01, 0.04], [0.02, 0.02], [0.08, 0.02], [0.02, 0.08]])


def erzeuge_typen(rng: SplitMix64, n: int) -> np.ndarray:
    """Jedes Team zieht einen von fünf festen Auftragstypen (Anteile am Pool)."""
    return FUENF_TYPEN[[rng.below(len(FUENF_TYPEN)) for _ in range(n)]]


@dataclass(frozen=True)
class Settings:
    """Alle Regler der Seitenleiste (hashbar, damit st.cache_data sie als Schlüssel nimmt)."""
    modus: str = "Eigene Teams"
    n_eigene: int = 2
    teams: tuple = ((10, 8), (5, 40), (8, 20))        # (Kerne, GB) je Auftrag; nur die ersten n_eigene zählen
    kappen: tuple = C.KAPPE_AUS                       # Obergrenze in Aufträgen je Team; KAPPE_MAX = keine
    n_zufall: int = C.DEFAULT_N_ZUFALL
    p_cpu: int = C.DEFAULT_P
    familie: str = "gemischt"
    seed: int = C.DEFAULT_SEED
    plus_kerne: int = 0
    plus_gb: int = 200
    abgang: int = 0                                   # 1-basiert; 0 = niemand geht
    luege_team: int = 1
    luege_gb: float = 33.5
    regel: str = C.DEFAULT_REGEL


def bedarf(s: Settings) -> np.ndarray:
    """Bedarf je Auftrag in absoluten Einheiten (Kerne, GB), Form (n, 2)."""
    if s.modus == "Eigene Teams":
        return np.array(s.teams[: s.n_eigene], dtype=float)
    anteil = erzeuge(strom(s.seed, 1), s.n_zufall, s.familie, s.p_cpu / 100.0)
    return anteil * np.array(C.POOL)


def kappen_array(s: Settings, n: int) -> np.ndarray:
    """Obergrenzen als Zahlen (np.inf = keine); im Modus „Zufällige Teams“ gibt es keine."""
    if s.modus != "Eigene Teams":
        return np.full(n, np.inf)
    return np.array([np.inf if k >= C.KAPPE_MAX else float(k) for k in s.kappen[:n]])


def pool_nach(s: Settings, plus_kerne=None, plus_gb=None) -> np.ndarray:
    """Pool nach dem Nachrüsten (absolute Einheiten)."""
    pk = s.plus_kerne if plus_kerne is None else plus_kerne
    pg = s.plus_gb if plus_gb is None else plus_gb
    return np.array([C.POOL[0] + pk, C.POOL[1] + pg], dtype=float)


def team_namen(n: int) -> list[str]:
    return [f"Team {i + 1}" for i in range(n)]


def abgang_index(s: Settings, n: int):
    """0-basierter Index des gehenden Teams oder None (0 oder außerhalb der Teamzahl: niemand geht; mindestens ein Team bleibt)."""
    if s.abgang < 1 or s.abgang > n or n < 2:
        return None
    return s.abgang - 1
