"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Regler, die je nach Modus oder Teamzahl ausgeblendet sind (KEPT), bekommen ihren Wert nur über `seed_widget`: Streamlit löscht den Zustand eines Reglers, sobald er nicht gezeichnet wird;
Permalink und Preset legen die Werte deshalb nur in KEPT ab (sonst zeigt der Regler später den Mindestwert, während die App mit dem geschriebenen Wert rechnet)."""

import math
import random
from dataclasses import dataclass
from typing import Callable, Optional

import streamlit as st

import rft_constants as C
import rft_szenario as S


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: Optional[float] = None
    hi: Optional[float] = None


def _choice(options):
    def cast(value):
        value = str(value)
        if value not in options:
            raise ValueError(value)
        return value
    return cast


P0 = C.PRESETS["Suche und Empfehlungen"]

SETTING_SPECS = {
    "modus_radio": SettingSpec("m", _choice(C.MODI), P0["modus"]),
    "n_eigene_slider": SettingSpec("ne", int, P0["n_eigene"], 2, 3),
    "t1k_slider": SettingSpec("t1k", int, P0["t1k"], C.KERNE_MIN, C.KERNE_MAX),
    "t1g_slider": SettingSpec("t1g", int, P0["t1g"], C.GB_MIN, C.GB_MAX),
    "t2k_slider": SettingSpec("t2k", int, P0["t2k"], C.KERNE_MIN, C.KERNE_MAX),
    "t2g_slider": SettingSpec("t2g", int, P0["t2g"], C.GB_MIN, C.GB_MAX),
    "t3k_slider": SettingSpec("t3k", int, P0["t3k"], C.KERNE_MIN, C.KERNE_MAX),
    "t3g_slider": SettingSpec("t3g", int, P0["t3g"], C.GB_MIN, C.GB_MAX),
    "kappe1_slider": SettingSpec("c1", float, P0["kappe1"], 0.0, C.KAPPE_MAX),
    "kappe2_slider": SettingSpec("c2", float, P0["kappe2"], 0.0, C.KAPPE_MAX),
    "kappe3_slider": SettingSpec("c3", float, P0["kappe3"], 0.0, C.KAPPE_MAX),
    "n_zufall_slider": SettingSpec("nz", int, P0["n_zufall"], C.N_ZUFALL_MIN, C.N_ZUFALL_MAX),
    "p_slider": SettingSpec("p", int, P0["p_cpu"], C.P_MIN, C.P_MAX),
    "familie_select": SettingSpec("fam", _choice(C.FAMILIEN), P0["familie"]),
    "seed_input": SettingSpec("seed", int, P0["seed"], 0, C.SEED_MAX),
    "plus_kerne_slider": SettingSpec("pk", int, P0["plus_kerne"], 0, C.PLUS_KERNE_MAX),
    "plus_gb_slider": SettingSpec("pg", int, P0["plus_gb"], 0, C.PLUS_GB_MAX),
    "abgang_input": SettingSpec("ab", int, P0["abgang"], 0, C.ABGANG_MAX),
    "luege_team_input": SettingSpec("lt", int, P0["luege_team"], 1, C.N_ZUFALL_MAX),
    "luege_gb_slider": SettingSpec("lg", float, P0["luege_gb"], C.LUEGE_GB_MIN, C.LUEGE_GB_MAX),
    "regel_select": SettingSpec("r", _choice(C.REGLER_AUSWAHL), P0["regel"]),
    "reiter_control": SettingSpec("tab", _choice(C.REITER), P0["reiter"]),
}
PRESET_KEYS = {
    "modus": "modus_radio", "n_eigene": "n_eigene_slider", "t1k": "t1k_slider", "t1g": "t1g_slider", "t2k": "t2k_slider", "t2g": "t2g_slider", "t3k": "t3k_slider",
    "t3g": "t3g_slider", "kappe1": "kappe1_slider", "kappe2": "kappe2_slider", "kappe3": "kappe3_slider", "n_zufall": "n_zufall_slider", "p_cpu": "p_slider",
    "familie": "familie_select", "seed": "seed_input", "plus_kerne": "plus_kerne_slider", "plus_gb": "plus_gb_slider", "abgang": "abgang_input",
    "luege_team": "luege_team_input", "luege_gb": "luege_gb_slider", "regel": "regel_select", "reiter": "reiter_control",
}
ANSICHT_KEYS = ("reiter_control",)    # Ansicht, kein Szenario: ein Wechsel des Reiters hebt das aktive Preset nicht auf
# Regler, die je nach Modus oder Teamzahl nicht gezeichnet werden
KEPT = {key: f"_kept_{key}" for key in (
    "n_eigene_slider", "t1k_slider", "t1g_slider", "t2k_slider", "t2g_slider", "t3k_slider", "t3g_slider", "kappe1_slider", "kappe2_slider", "kappe3_slider",
    "n_zufall_slider", "p_slider", "familie_select", "seed_input")}
STEPS = {"kappe1_slider": C.KAPPE_SCHRITT, "kappe2_slider": C.KAPPE_SCHRITT, "kappe3_slider": C.KAPPE_SCHRITT,
         "plus_gb_slider": C.PLUS_GB_SCHRITT, "p_slider": C.P_SCHRITT, "luege_gb_slider": C.LUEGE_GB_SCHRITT}


def wert(state_key):
    """Aktueller Wert eines Reglers: Zustand, sonst zuletzt gewählter Wert (KEPT), sonst Standard."""
    spec = SETTING_SPECS[state_key]
    if state_key in st.session_state:
        return st.session_state[state_key]
    if state_key in KEPT:
        return st.session_state.get(KEPT[state_key], spec.default)
    return spec.default


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-) Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def stash_kept_widget_state():
    """Am Ende eines Laufs: die gezeichneten Werte sichern (ein Regler, der im nächsten Lauf nicht gezeichnet wird, verliert sonst seinen Wert). Der Zustand des Reglers bleibt stehen
    (AppTest liest ihn beim nächsten Lauf aus dem Baum der gezeichneten Regler)."""
    for state_key, kept in KEPT.items():
        if state_key in st.session_state:
            st.session_state[kept] = st.session_state[state_key]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def _einrasten(state_key, value):
    step = STEPS.get(state_key)
    spec = SETTING_SPECS[state_key]
    if step and spec.lo is not None and isinstance(value, (int, float)):
        value = spec.lo + round((value - spec.lo) / step) * step
        value = int(value) if spec.caster is int else float(value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt und auf die Reglerschritte eingerastet."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
                if isinstance(value, float) and not math.isfinite(value):
                    continue
                if spec.lo is not None:
                    value = max(spec.lo, value)
                if spec.hi is not None:
                    value = min(spec.hi, value)
                value = _einrasten(state_key, value)
                st.session_state[KEPT.get(state_key, state_key)] = value
            except (ValueError, TypeError):
                continue
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        v = C.PRESETS[name][key]
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = v
            st.session_state.pop(state_key, None)          # der Regler nimmt den Wert aus KEPT, sobald er gezeichnet wird
        else:
            st.session_state[state_key] = v


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (die Ansicht, also der Reiter, zählt nicht mit)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(wert(state_key) == preset[preset_key_of[state_key]] for state_key in SETTING_SPECS if state_key not in ANSICHT_KEYS):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    v = random.randint(0, C.SEED_MAX)
    st.session_state["seed_input"] = v
    st.session_state[KEPT["seed_input"]] = v


def einstellungen() -> S.Settings:
    """Settings aus den aktuellen Reglerwerten (Zustand oder KEPT)."""
    g = wert
    return S.Settings(
        modus=g("modus_radio"), n_eigene=int(g("n_eigene_slider")),
        teams=((int(g("t1k_slider")), int(g("t1g_slider"))), (int(g("t2k_slider")), int(g("t2g_slider"))), (int(g("t3k_slider")), int(g("t3g_slider")))),
        kappen=(float(g("kappe1_slider")), float(g("kappe2_slider")), float(g("kappe3_slider"))),
        n_zufall=int(g("n_zufall_slider")), p_cpu=int(g("p_slider")), familie=g("familie_select"), seed=int(g("seed_input")),
        plus_kerne=int(g("plus_kerne_slider")), plus_gb=int(g("plus_gb_slider")), abgang=int(g("abgang_input")),
        luege_team=int(g("luege_team_input")), luege_gb=float(g("luege_gb_slider")), regel=g("regel_select"),
    )
