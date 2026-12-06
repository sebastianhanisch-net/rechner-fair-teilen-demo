"""Zufallsgenerator: Bekannte Anfangswerte von SplitMix64 mit dem Zufalls-Seed 0 (aus der Definition des Verfahrens), Wertebereiche und die eigenen Ströme."""

import numpy as np

import rft_constants as C
import rft_szenario as S
from rft_rng import MASK, SplitMix64


def referenz(seed, k):
    """SplitMix64 nach der Definition, in der Testdatei neu geschrieben."""
    z = seed & MASK
    out = []
    for _ in range(k):
        z = (z + 0x9E3779B97F4A7C15) & MASK
        y = z
        y = ((y ^ (y >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        y = ((y ^ (y >> 27)) * 0x94D049BB133111EB) & MASK
        out.append(y ^ (y >> 31))
    return out


def test_bekannte_anfangswerte_fuer_den_zufalls_seed_0():
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [16294208416658607535, 7960286522194355700, 487617019471545679]


def test_gleich_der_neu_geschriebenen_definition():
    rng = SplitMix64(12345)
    assert [rng.next_u64() for _ in range(50)] == referenz(12345, 50)


def test_random_liegt_in_null_bis_eins_und_below_in_seinem_bereich():
    rng = SplitMix64(7)
    u = [rng.random() for _ in range(2000)]
    assert 0 <= min(u) and max(u) < 1 and abs(np.mean(u) - 0.5) < 0.03
    assert set(rng.below(5) for _ in range(500)) == {0, 1, 2, 3, 4}


def test_strom_ist_wiederholbar_und_haengt_an_jedem_teil():
    a = [S.strom(35, 1).random() for _ in range(1)]
    assert a == [S.strom(35, 1).random()]
    assert S.strom(35, 1).random() != S.strom(35, 2).random() != S.strom(36, 1).random()


def test_erzeuge_haelt_die_bereiche_der_teamarten_ein():
    for fam, (lo, hi) in C.FAMILIEN_BEREICH.items():
        b = S.erzeuge(S.strom(1, 2), 400, fam, 0.5)
        gross, klein = b.max(axis=1), b.min(axis=1)
        assert (gross >= C.GROESSE_AUFTRAG[0] - 1e-12).all() and (gross <= C.GROESSE_AUFTRAG[1] + 1e-12).all()
        assert ((klein / gross) >= lo - 1e-12).all() and ((klein / gross) <= hi + 1e-12).all()
    b = S.erzeuge(S.strom(1, 3), 2000, "gemischt", 0.8)
    assert abs((b[:, 0] > b[:, 1]).mean() - 0.8) < 0.04


def test_erzeuge_log_und_typen():
    b = S.erzeuge_log(S.strom(2, 2), 300, 0.5)
    verh = b.min(axis=1) / b.max(axis=1)
    assert verh.min() >= 0.01 - 1e-12 and verh.max() <= 1.0 + 1e-12
    t = S.erzeuge_typen(S.strom(2, 3), 50)
    assert all(any(np.allclose(z, f) for f in S.FUENF_TYPEN) for z in t)


def test_bedarf_eigene_und_zufaellige_teams():
    s = S.Settings()
    assert np.allclose(S.bedarf(s), [[10, 8], [5, 40]])
    s3 = S.Settings(n_eigene=3)
    assert S.bedarf(s3).shape == (3, 2)
    sz = S.Settings(modus="Zufällige Teams", n_zufall=7, seed=3)
    a = S.bedarf(sz)
    assert a.shape == (7, 2) and np.allclose(a, S.bedarf(sz)) and (a / np.array(C.POOL) <= 0.1 + 1e-12).all()
    assert not np.allclose(a, S.bedarf(S.Settings(modus="Zufällige Teams", n_zufall=7, seed=4)))


def test_kappen_array_und_pool_nach():
    s = S.Settings(kappen=(3.0, 100.0, 100.0))
    assert S.kappen_array(s, 2).tolist() == [3.0, np.inf]
    assert np.isinf(S.kappen_array(S.Settings(modus="Zufällige Teams", kappen=(3.0, 3.0, 3.0)), 4)).all()
    assert S.pool_nach(S.Settings(plus_kerne=25, plus_gb=200)).tolist() == [125.0, 600.0]
    assert S.team_namen(3) == ["Team 1", "Team 2", "Team 3"]


def test_standard_settings_entsprechen_dem_ersten_preset():
    p = C.PRESETS["Suche und Empfehlungen"]
    s = S.Settings()
    assert (s.n_eigene, s.plus_kerne, s.plus_gb, s.abgang, s.luege_team, s.luege_gb, s.regel, s.seed, s.n_zufall, s.p_cpu, s.familie) == \
        (p["n_eigene"], p["plus_kerne"], p["plus_gb"], p["abgang"], p["luege_team"], p["luege_gb"], p["regel"], p["seed"], p["n_zufall"], p["p_cpu"], p["familie"])
