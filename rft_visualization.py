"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import rft_constants as C
import rft_regeln as R
from rft_texts import de


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380, legend_unten=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.22) if legend_unten else None)
    return lock_axes(fig)


def farbe(i):
    return C.TEAM_FARBEN[i % len(C.TEAM_FARBEN)]


def build_belegung(b, x, namen, titel="", key_regel=""):
    """Gestapelte Balken je Ressource: belegter Anteil am Pool je Team, der Rest ist frei."""
    fig = go.Figure()
    for i, nm in enumerate(namen):
        anteile = x[i] * b[i]
        fig.add_trace(go.Bar(x=["Prozessor", "Speicher"], y=[100 * anteile[0], 100 * anteile[1]], name=nm, marker_color=farbe(i),
                             hovertemplate=nm + ": %{y:.1f} % des Pools<extra></extra>"))
    bel = R.belegt(b, x)
    fig.add_trace(go.Bar(x=["Prozessor", "Speicher"], y=[max(0.0, 100 * (1 - bel[0])), max(0.0, 100 * (1 - bel[1]))], name="frei", marker_color=C.COLOR_FREI,
                         hovertemplate="frei: %{y:.1f} %<extra></extra>"))
    fig.update_layout(barmode="stack", title=dict(text=titel, font=dict(size=14)) if titel else None)
    fig.update_yaxes(title_text="belegt (% des Pools)", range=[0, 100.5])
    return _base(fig, height=340)


def build_regeln_belegung(b, x_je_regel, namen, regeln):
    """Vier Regeln nebeneinander: je Regel zwei gestapelte Balken (Prozessor, Speicher)."""
    regeln = [r for r in regeln if x_je_regel.get(r) is not None]
    fig = make_subplots(rows=1, cols=max(1, len(regeln)), shared_yaxes=True, subplot_titles=[R.KURZ_NAMEN[r] for r in regeln])
    for c, r in enumerate(regeln, start=1):
        x = x_je_regel[r]
        for i, nm in enumerate(namen):
            a = x[i] * b[i]
            fig.add_trace(go.Bar(x=["Kerne", "GB"], y=[100 * a[0], 100 * a[1]], name=nm, marker_color=farbe(i), legendgroup=nm, showlegend=(c == 1),
                                 hovertemplate=nm + ": %{y:.1f} %<extra></extra>"), row=1, col=c)
        bel = R.belegt(b, x)
        fig.add_trace(go.Bar(x=["Kerne", "GB"], y=[max(0.0, 100 * (1 - bel[0])), max(0.0, 100 * (1 - bel[1]))], name="frei", marker_color=C.COLOR_FREI, legendgroup="frei",
                             showlegend=(c == 1), hovertemplate="frei: %{y:.1f} %<extra></extra>"), row=1, col=c)
    fig.update_layout(barmode="stack")
    fig.update_yaxes(range=[0, 100.5], title_text="belegt (% des Pools)", col=1)
    return _base(fig, height=360)


def build_auftraege(x_je_regel, namen, regeln, fest_ref=None):
    """Aufträge je Team, eine Balkengruppe je Regel; gestrichelt der feste Anteil."""
    fig = go.Figure()
    regeln = [r for r in regeln if x_je_regel.get(r) is not None]
    pal = {"fest": "#999999", "nur_speicher": "#C77D2E", "nur_prozessor": "#A0905A", "asset": "#8E5EA2", "drf": "#2F6B65", "pf": "#4C78A8", "maxnutz": "#B5483B"}
    for r in regeln:
        fig.add_trace(go.Bar(x=namen, y=[float(v) for v in x_je_regel[r]], name=R.KURZ_NAMEN[r], marker_color=pal[r],
                             hovertemplate="%{x}: %{y:.2f} Aufträge<extra>" + R.KURZ_NAMEN[r] + "</extra>"))
    if fest_ref is not None:
        fig.add_trace(go.Scatter(x=namen, y=[float(v) for v in fest_ref], mode="markers", name="fester Anteil", marker=dict(symbol="line-ew", size=26, color=C.COLOR_FEST, line=dict(width=2, color=C.COLOR_FEST)),
                                 hovertemplate="fester Anteil: %{y:.2f}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="gleichzeitig laufende Aufträge")
    return _base(fig)


def build_nachruest_kurve(gbs, X, fest, namen, pool_gb, regel_name):
    """Aufträge je Team über dem Speicher des Pools; gestrichelt der jeweils feste Anteil im größeren Pool."""
    fig = go.Figure()
    xs = [pool_gb + g for g in gbs]
    for i, nm in enumerate(namen):
        fig.add_trace(go.Scatter(x=xs, y=X[:, i], mode="lines", name=f"{nm} ({regel_name})", line=dict(color=farbe(i), width=3),
                                 hovertemplate=nm + ": %{y:.2f} Aufträge bei %{x:.0f} GB<extra></extra>"))
        fig.add_trace(go.Scatter(x=xs, y=fest[:, i], mode="lines", name=f"{nm}, fester Anteil", line=dict(color=farbe(i), width=1.5, dash="dash"), hoverinfo="skip"))
    fig.update_xaxes(title_text="Speicher des Pools (GB)")
    fig.update_yaxes(title_text="gleichzeitig laufende Aufträge", rangemode="tozero")
    return _base(fig)


def build_vorher_nachher(namen, x_alt, x_neu, fest_neu, beschriftung=("vorher", "nachher")):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=namen, y=[float(v) for v in x_alt], name=beschriftung[0], marker_color="#999999", hovertemplate="%{x}: %{y:.2f}<extra>" + beschriftung[0] + "</extra>"))
    fig.add_trace(go.Bar(x=namen, y=[float(v) for v in x_neu], name=beschriftung[1], marker_color=C.COLOR_LINIE, hovertemplate="%{x}: %{y:.2f}<extra>" + beschriftung[1] + "</extra>"))
    if fest_neu is not None:
        fig.add_trace(go.Scatter(x=namen, y=[float(v) for v in fest_neu], mode="markers", name="neuer fester Anteil",
                                 marker=dict(symbol="line-ew", size=26, color=C.COLOR_FEST, line=dict(width=2, color=C.COLOR_FEST)), hovertemplate="neuer fester Anteil: %{y:.2f}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="gleichzeitig laufende Aufträge")
    return _base(fig)


def build_luege_kurve(gbs, wahr, X, team, namen, gb_wahr, ehrlich, gb_best=None, gb_manuell=None):
    """Wahre Aufträge des lügenden Teams über dem gemeldeten Speicher; dazu die Aufträge der anderen Teams (gestrichelt) und die Markierungen."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=gbs, y=wahr, mode="lines", name=f"{namen[team]}: wahre Aufträge", line=dict(color=farbe(team), width=3),
                             hovertemplate="gemeldet %{x:.1f} GB: %{y:.2f} wahre Aufträge<extra></extra>"))
    for k, nm in enumerate(namen):
        if k != team:
            fig.add_trace(go.Scatter(x=gbs, y=X[:, k], mode="lines", name=f"{nm}: Aufträge", line=dict(color=farbe(k), width=2, dash="dash"),
                                     hovertemplate=nm + ": %{y:.2f} bei gemeldet %{x:.1f} GB<extra></extra>"))
    fig.add_vline(x=gb_wahr, line=dict(color=C.COLOR_FEST, width=1, dash="dot"), annotation_text="wahr", annotation_position="top")
    if gb_best is not None:
        fig.add_vline(x=gb_best, line=dict(color="#B5483B", width=1, dash="dot"), annotation_text="bester Bericht", annotation_position="top right")
    if gb_manuell is not None:
        fig.add_vline(x=gb_manuell, line=dict(color="#2F6B65", width=1, dash="dot"), annotation_text="Ihre Angabe", annotation_position="bottom right")
    fig.add_hline(y=ehrlich, line=dict(color=farbe(team), width=1, dash="dot"))
    fig.update_xaxes(title_text="gemeldeter Speicher je Auftrag (GB)", type="log")
    fig.update_yaxes(title_text="Aufträge", rangemode="tozero")
    return _base(fig)


def build_luege_haeufigkeit(zeilen):
    """Gefroren: Anteil der Zufallsfälle, in denen irgendein Team mit Kenntnis der anderen Angaben mehr als 0,1 % gewinnt, über der Teamzahl (proportionale Fairness)."""
    ns = [z["n"] for z in zeilen]
    anteil = [100 * z["regeln"]["pf"]["gt01"] / z["faelle"] for z in zeilen]
    fig = go.Figure(go.Scatter(x=[str(n) for n in ns], y=anteil, mode="lines+markers", line=dict(color=C.COLOR_LINIE, width=3),
                               customdata=[z["faelle"] for z in zeilen], hovertemplate="%{x} Teams: %{y:.1f} % von %{customdata} Fällen<extra></extra>", name="proportionale Fairness"))
    fig.update_xaxes(title_text="Zahl der Teams", type="category")
    fig.update_yaxes(title_text="Anteil der Fälle mit Gewinn (%)", range=[0, 100])
    return _base(fig, height=320, legend_unten=False)


def build_unmoeglichkeit(res, namen=("A", "B")):
    """Rechnung 3 in einem Bild: erzwungene Aufträge in den beiden größeren Pools und das, was im kleinen Pool erlaubt bleibt."""
    kategorien = ["großer Speicher", "großer Prozessor", "kleiner Pool: erlaubt"]
    fig = go.Figure()
    for i, nm in enumerate(namen):
        fig.add_trace(go.Bar(x=kategorien, y=[float(res["x_mehr_speicher"][i]), float(res["x_mehr_prozessor"][i]), float(res["erlaubt_klein"][i])], name=f"Team {nm}",
                             marker_color=farbe(i), hovertemplate="Team " + nm + ": %{y:.2f} Aufträge<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Aufträge (erzwungen)", rangemode="tozero")
    return _base(fig, height=320)
