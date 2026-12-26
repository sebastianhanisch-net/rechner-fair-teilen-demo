"""Zwei Teams, ein Server-Pool: Wer bekommt wie viel? - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein gemeinsamer Server-Pool (100 Kerne, 400 GB) für mehrere Teams, deren Aufträge Kerne und Speicher in festem Verhältnis brauchen: feste Anteile, Regeln mit gleich hohem Maß
(DRF), proportionale Fairness. Drei Kernfragen (Aufteilung, Nachrüsten, falsche Angaben), vier Reiter, Methodenvergleich und eigene Rechnungen.
Aufbau nach DEMO-PLAYBOOK.md (§2): fester Kopf, Presets in der Seitenleiste, Kernfragen vor dem Methodenvergleich.

Lauffähig mit: streamlit run app.py
"""

import numpy as np
import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import rft_beweise as B
import rft_constants as C
import rft_evaluation as E
import rft_formeln as FM
import rft_frozen as F
import rft_luege as L
import rft_markt as M
import rft_pdf_export as PDF
import rft_presets as P
import rft_regeln as R
import rft_szenario as S
import rft_texts as T
import rft_visualization as V
from rft_layout import dunkles_design, kopf_css
from rft_texts import de, delta, proz, tausend, vorzeichen_proz

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Rechner fair teilen – Sebastian Hanisch", layout="wide")

TITEL = "⚖️ Zwei Teams, ein Server-Pool: Wer bekommt wie viel?"

# ---------------------------------------------------------------- Rechnungen mit Zwischenspeicher (alle Eingaben stehen im Schlüssel)

@st.cache_data(show_spinner=False)
def _teilung(s):
    return E.teilung(s)


@st.cache_data(show_spinner=False)
def _luege(teams, team, gb, regel):
    return E.luege(np.array(teams), np.array(C.POOL), team, gb, regel)


@st.cache_data(show_spinner=False)
def _kurve_nachruesten(teams, plus_kerne, regel):
    return E.kurve_nachruesten(np.array(teams), np.array(C.POOL), plus_kerne, C.PLUS_GB_MAX, regel)


@st.cache_data(show_spinner=False)
def _luege_kurve(teams, i, regel):
    b = R.anteile(np.array(teams), np.array(C.POOL))
    gbs = np.geomspace(0.5, 400.0, 160)
    wahr, X = L.kurve(regel, b, i, gbs)
    return gbs, wahr, X, L.bester_bericht(regel, b, i)


@st.cache_data(show_spinner=False)
def _schranke():
    return B.schranke_tabelle()


def _teams_key(A):
    return tuple(tuple(float(v) for v in z) for z in A)


def _verdict(art_text):
    art, text = art_text
    getattr(st, art)(text)


def _slider(label, key, step=1, help=None, fmt=None):
    lo, hi = P.bounds(key)
    if key in P.KEPT:
        P.seed_widget(key)
    kw = {"format": fmt} if fmt else {}
    return st.slider(label, lo, hi, step=step, key=key, help=help, **kw)


def _vz(v, stellen=2):
    return de(v, stellen)


# ---------------------------------------------------------------- Tabellen

def _spalten(n):
    return [f"Team {i + 1}" for i in range(n)] if n <= 6 else ["kleinste", "Median", "größte"]


def _zuteilung_zeilen(t, regeln=R.REGELN, kurz=False):
    """Zeilen (Regel, Aufträge je Team oder kleinste/Median/größte, Prozessor belegt, Speicher belegt) als Text."""
    n = len(t.namen)
    zeilen = []
    for r in regeln:
        x = t.x[r]
        name = R.KURZ_NAMEN[r] if kurz else R.REGEL_NAMEN[r]
        if x is None:
            zeilen.append([name] + ["–"] * (len(_spalten(n)) + 2))
            continue
        bel = R.belegt(t.b, x)
        werte = [de(v) for v in x] if n <= 6 else [de(x.min()), de(float(np.median(x))), de(x.max())]
        zeilen.append([name] + werte + [proz(bel[0], 0), proz(bel[1], 0)])
    return ["Regel"] + _spalten(n) + ["Prozessor belegt", "Speicher belegt"], zeilen


def _tabelle(kopf, zeilen):
    """Tabelle aus Kopfzeile und Textzeilen (Spaltenüberschriften sind verschieden)."""
    st.dataframe({k: [z[j] for z in zeilen] for j, k in enumerate(kopf)}, hide_index=True, width="stretch")


# ---------------------------------------------------------------- Kopf

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title(TITEL)
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rechner-fair-teilen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein erfundener Online-Dienst teilt einen gemeinsamen Pool aus Rechenleistung und Speicher unter mehreren Teams auf. Jeder Auftrag eines Teams braucht beides in einem festen Verhältnis, und die Teams brauchen es in verschiedenen Verhältnissen. Die Demo vergleicht mehrere Regeln, was „fair“ heißen kann, und fragt, wer wie viele Aufträge gleichzeitig bekommt, was Nachrüsten ändert und was eine falsche Angabe des Bedarfs bringt. Das Ergebnis hängt an der Regel: Bei manchen Regeln hat ein Team nach dem Nachrüsten weniger Aufträge als vorher, und bei einer Regel kann sich unter Voraussetzungen eine falsche Angabe lohnen. Alle Daten sind erfunden; es ist ein Anwendungsbeispiel, keine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/rechner-fair-teilen-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption(T.NACHBARN)
st.caption(T.LITERATUR)
st.caption(T.GRENZE_DYNAMIK)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

# ---------------------------------------------------------------- Seitenleiste

with st.sidebar:
    P.sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Teams**")
    modus = st.radio("Welche Teams?", C.MODI, key="modus_radio", help="Eigene Teams: zwei oder drei Teams mit selbst gewählten Aufträgen. Zufällige Teams: bis zu 20 erfundene Teams aus einem Zufalls-Seed.")
    if modus == "Eigene Teams":
        n_eigene = _slider("Zahl der Teams", "n_eigene_slider")
        for i in range(1, int(n_eigene) + 1):
            st.markdown(f"*Team {i}: ein Auftrag braucht*")
            _slider(f"Team {i}: Kerne je Auftrag", f"t{i}k_slider", help="Die Aufträge eines Teams sind gleich; der Pool hat 100 Kerne.")
            _slider(f"Team {i}: GB je Auftrag", f"t{i}g_slider", help="Der Pool hat 400 GB.")
            _slider(f"Team {i}: Obergrenze (Aufträge)", f"kappe{i}_slider", step=C.KAPPE_SCHRITT,
                    help="Mehr Aufträge will das Team nicht starten. Der Höchstwert (100) heißt: keine Obergrenze. Obergrenzen wirken nur im Reiter „Aufteilung“ und im Ergebnis, nicht in den anderen Reitern.")
    else:
        _slider("Zahl der Teams", "n_zufall_slider")
        _slider("Anteil prozessorlastiger Teams (%)", "p_slider", step=C.P_SCHRITT, help="Bei diesem Anteil der Teams ist der Prozessor die größere Last eines Auftrags, bei den übrigen der Speicher.")
        P.seed_widget("familie_select")
        st.selectbox("Teamart", C.FAMILIEN, key="familie_select", help="  \n".join(f"**{k}:** {v}" for k, v in C.FAMILIEN_HILFE.items()))
        P.seed_widget("seed_input")
        st.number_input("Zufalls-Seed", *P.bounds("seed_input"), key="seed_input", step=1, help="Startwert des Zufallsgenerators (SplitMix64): gleiche Zufalls-Seeds geben dieselben Teams.")
        st.button("🎲 Neue Teams würfeln", width="stretch", on_click=P.randomize_seed)
    st.markdown("**Nachrüsten**")
    _slider("Zusätzliche Kerne", "plus_kerne_slider", help="Der Pool wächst von 100 Kernen um diese Zahl.")
    _slider("Zusätzlicher Speicher (GB)", "plus_gb_slider", step=C.PLUS_GB_SCHRITT, help="Der Pool wächst von 400 GB um diese Zahl.")
    st.markdown("**Ein Team geht**")
    st.number_input("Nummer des gehenden Teams (0 = niemand)", *P.bounds("abgang_input"), key="abgang_input", step=1, help="Reiter „Nachrüsten“: dieses Team verlässt den Pool; der Pool selbst ändert sich nicht.")
    st.markdown("**Falsche Angabe**")
    st.number_input("Nummer des Teams, das falsch meldet", *P.bounds("luege_team_input"), key="luege_team_input", step=1, help="Wird auf die Zahl der Teams begrenzt.")
    _slider("Gemeldeter Speicher je Auftrag (GB)", "luege_gb_slider", step=C.LUEGE_GB_SCHRITT, help="Die Kerne meldet das Team wahr; die anderen Teams melden ehrlich.")
    st.markdown("**Regel**")
    st.selectbox("Regel für Ergebnis, Nachrüsten und falsche Angaben", C.REGLER_AUSWAHL, key="regel_select", format_func=lambda r: R.REGEL_NAMEN[r],
                 help="  \n".join(f"**{T.REGELN_ERKLAERT[r][0]}:** {T.REGELN_ERKLAERT[r][1]}" for r in C.REGLER_AUSWAHL))

s = P.einstellungen()
t = _teilung(s)
n = len(t.namen)
namen = t.namen
regel = s.regel
teams_key = _teams_key(t.A)

# ---------------------------------------------------------------- Ergebnis

st.markdown("## 🎯 Ergebnis")
x_regel = t.x[regel]
if x_regel is None:
    st.info(f"Mit Obergrenze ist „{R.REGEL_NAMEN[regel]}“ nicht gerechnet; die Kennzahlen zeigen DRF.")
    anzeige = "drf"
    x_regel = t.x["drf"]
else:
    anzeige = regel
bel = R.belegt(t.b, x_regel)
if n <= 3:
    spalten = st.columns(n + 2)
    for i in range(n):
        spalten[i].metric(f"Aufträge {namen[i]}", de(x_regel[i]), delta=delta(x_regel[i], t.fest_ref[i]) + " gegen festen Anteil")
    spalten[n].metric("Prozessor belegt", proz(bel[0], 0), delta="Anteil am Pool", delta_color="off")
    spalten[n + 1].metric("Speicher belegt", proz(bel[1], 0), delta="Anteil am Pool", delta_color="off")
else:
    unter = int((x_regel < t.fest_ref * (1 - C.SCHWELLE_VERLUST)).sum())
    spalten = st.columns(5)
    spalten[0].metric("Kleinste Zuteilung", de(x_regel.min()), delta="Aufträge", delta_color="off")
    spalten[1].metric("Größte Zuteilung", de(x_regel.max()), delta="Aufträge", delta_color="off")
    spalten[2].metric("Teams unter festem Anteil", f"{unter} von {n}", delta="mehr als 0,1 % darunter", delta_color="off")
    spalten[3].metric("Prozessor belegt", proz(bel[0], 0), delta="Anteil am Pool", delta_color="off")
    spalten[4].metric("Speicher belegt", proz(bel[1], 0), delta="Anteil am Pool", delta_color="off")
tt, text, formel = T.REGELN_ERKLAERT[anzeige]
st.caption(f"**{tt}:** {text} Die Abbildung zeigt die belegten Anteile des Pools je Team unter den vier Regeln; grau ist frei. Aufträge sind teilbar und unbegrenzt viele vorhanden.")
st.plotly_chart(V.build_regeln_belegung(t.b, {r: t.x[r] for r in R.HAUPTREGELN}, namen, R.HAUPTREGELN), width="stretch", key="chart_ergebnis")

if st.button("📄 Ergebnis als PDF vorbereiten", key="pdf_start"):
    kopf_pdf, zeilen_pdf = _zuteilung_zeilen(t, R.HAUPTREGELN, kurz=True)
    if n <= 6:
        teams_text = ", ".join(nm + " (" + de(a[0], 0) + " Kerne, " + de(a[1], 0) + " GB je Auftrag)" for nm, a in zip(namen, t.A))
    else:
        teams_text = f"{n} zufällige Teams (Zufalls-Seed {s.seed}, Teamart {s.familie}, {s.p_cpu} % prozessorlastig)"
    einstell = ["Teams: " + teams_text,
                f"Pool: {C.POOL_KERNE} Kerne, {C.POOL_GB} GB; Nachrüsten: +{s.plus_kerne} Kerne, +{s.plus_gb} GB; Regel: {R.REGEL_NAMEN[regel]}"]
    verd = [E.verdict_aufteilung(t)[1]]
    nr0 = E.nachruesten(t.A, t.pool, s.plus_kerne, s.plus_gb, regel)
    verd.append(E.verdict_nachruesten(nr0, namen)[1])
    st.session_state["pdf_bytes"] = (s, PDF.erzeuge_pdf(TITEL.replace("⚖️ ", ""), einstell, (kopf_pdf, zeilen_pdf), verd))
pdf = st.session_state.get("pdf_bytes")
if pdf and pdf[0] == s:
    st.download_button("⬇️ PDF herunterladen", data=pdf[1], file_name="fair_teilen.pdf", mime="application/pdf", key="pdf_download")

# ---------------------------------------------------------------- Kernfragen

st.markdown("## ❓ Kernfragen")
st.markdown("**1. Wer bekommt wie viel?**")
_verdict(E.verdict_aufteilung(t))
st.markdown("**2. Schadet Nachrüsten einem Team?**")
nr = E.nachruesten(t.A, t.pool, s.plus_kerne, s.plus_gb, regel)
_verdict(E.verdict_nachruesten(nr, namen))
st.markdown("**3. Lohnt sich eine falsche Angabe?**")
lg = _luege(teams_key, s.luege_team, s.luege_gb, regel)
_verdict(E.verdict_luege(lg, t.A, n))
st.caption("Die drei Antworten gelten für die Teams und die Einstellungen links; die Zahlen aus Zufallsfällen (gefroren) stehen im vierten Reiter und im Methodenvergleich mit der Zahl der Fälle.")

st.markdown("---")

# ---------------------------------------------------------------- Reiter

st.segmented_control("Ansicht", options=list(C.REITER), key="reiter_control", selection_mode="single", label_visibility="collapsed")
reiter = st.session_state.get("reiter_control") or C.REITER[0]


def reiter_aufteilung():
    st.markdown("## 🧮 Aufteilung: Wer bekommt wie viel?")
    st.subheader("🔬 E1: Die vier Regeln im Vergleich")
    st.caption("Aufträge je Team unter den vier Regeln; der dunkle Strich ist der feste Anteil (jedes Team bekommt ein n-tel von jeder Ressource). Lesehilfe: Liegt ein Balken unter dem Strich, steht das Team schlechter da als bei festen Anteilen.")
    st.plotly_chart(V.build_auftraege(t.x, namen, R.HAUPTREGELN, t.fest_ref), width="stretch", key="chart_auftraege")
    kopf, zeilen = _zuteilung_zeilen(t)
    _tabelle(kopf, zeilen)
    if t.mit_kappe:
        st.caption("Mit Obergrenze sind proportionale Fairness und maximale Auslastung nicht gerechnet („–“). Bei den übrigen Regeln gibt jedes Team, das seine Obergrenze erreicht, den Rest an die anderen ab.")
    st.subheader("🔬 E2: Der Gegenfall: alle Teams brauchen vor allem dasselbe")
    _verdict(E.verdict_gegenfall(t))
    st.caption("Lesehilfe: Brauchen alle Teams vor allem Prozessor (oder alle vor allem Speicher), gibt DRF jedem genau den festen Anteil. Dass DRF jedem mindestens den festen Anteil gibt, ist Rechnung 2; Rechnung 6 zeigt den Gegenfall.")


def reiter_nachruesten():
    st.markdown("## 🧮 Nachrüsten und Abgang")
    st.subheader("🔬 E3: Schadet Nachrüsten?")
    bestand = False
    if regel == "drf":
        bestand = st.toggle("Bestandsschutz: kein Team fällt unter seine bisherigen Aufträge (der Rest wird nach DRF verteilt)", key="bestand_toggle")
    nr_t = E.nachruesten(t.A, t.pool, s.plus_kerne, s.plus_gb, regel, bestand)
    _verdict(E.verdict_nachruesten(nr_t, namen))
    st.plotly_chart(V.build_vorher_nachher(namen, nr_t.x_alt, nr_t.x_neu, nr_t.fest_neu), width="stretch", key="chart_vorher_nachher")
    st.caption("Lesehilfe: grau die Aufträge im alten Pool, farbig im neuen; der Strich ist der feste Anteil im neuen Pool. Ein Team verliert Aufträge, wenn sein farbiger Balken niedriger ist als der graue.")
    gbs, X, fest = _kurve_nachruesten(teams_key, s.plus_kerne, regel)
    fig = V.build_nachruest_kurve(gbs, X, fest, namen, C.POOL_GB, R.KURZ_NAMEN[regel])
    fig.add_vline(x=C.POOL_GB + s.plus_gb, line=dict(color="#555555", width=1, dash="dot"), annotation_text="gewählt", annotation_position="top")
    st.plotly_chart(fig, width="stretch", key="chart_kurve_nachruesten")
    st.caption(f"Aufträge je Team, wenn der Speicher von {C.POOL_GB} GB bis {C.POOL_GB + C.PLUS_GB_MAX} GB wächst (Kerne: {C.POOL_KERNE + s.plus_kerne}). "
               "Lesehilfe: Fällt eine Linie, verliert das Team beim Nachrüsten, obwohl der Pool größer wird.")

    st.subheader("🔬 E4: Ein Server kommt dazu: gilt eine Zusage?")
    _verdict(E.verdict_server(s.plus_kerne, s.plus_gb, C.POOL, regel))
    zeilen = []
    for z in F.server_zeilen():
        k1, k2 = 1 + z["plus_kerne"], 1 + z["plus_speicher"]
        g = E.garantie_drf(k1, k2)
        zeilen.append([f"+{de(100 * z['plus_kerne'], 0)} % Kerne, +{de(100 * z['plus_speicher'], 0)} % Speicher", "ja" if g >= 1 - 1e-12 else "nein", tausend(z["faelle"]),
                       f"{z['drf']['gt1']} ({proz(z['drf']['gt1'] / z['faelle'])})", f"{z['pf']['gt1']} ({proz(z['pf']['gt1'] / z['faelle'])})", proz(z["pf"]["groesst"])])
    _tabelle(["Pool wächst um", "DRF-Bedingung (Rechnung 5) erfüllt", "Zufallsfälle", "DRF: jemand verliert > 1 %", "Prop. Fairness: jemand verliert > 1 %", "größter Verlust (Prop. Fairness)"], zeilen)
    st.caption("Zufallsfälle: je Zeile dieselben Fälle (Zufalls-Seed 73000, drei Teamarten, zwei Anteile prozessorlastiger Teams, Teamzahlen 2, 3, 5, 10 und 20). Die Häufigkeit hängt am Erzeuger der Zufallsfälle und ist keine Häufigkeit für Rechenzentren. "
               "Wo die Bedingung erfüllt ist, ist die Zahl der Verluste unter DRF 0 – das ist aber nicht die Zusage; die Zusage ist Rechnung 5.")

    st.subheader("🔬 Ein Team geht")
    idx = S.abgang_index(s, n)
    if idx is None:
        st.info("In der Seitenleiste („Ein Team geht“) die Nummer eines Teams eintragen; 0 heißt, dass niemand geht. Mindestens ein Team muss bleiben (also mindestens zwei Teams vorhanden sein).")
    else:
        x0, x1, verl = E.abgang(t.A, t.pool, idx, regel)
        rest_namen = [nm for k, nm in enumerate(namen) if k != idx]
        _verdict(E.verdict_abgang(x0, x1, namen, idx, regel))
        st.plotly_chart(V.build_vorher_nachher(rest_namen, np.delete(x0, idx), x1, None, ("mit allen Teams", f"ohne {namen[idx]}")), width="stretch", key="chart_abgang")
        z = F.regel_zeile(regel, n=min(C.NS_TABELLE, key=lambda m: abs(m - n)))
        st.caption(f"In den gefrorenen Zufallsfällen ({tausend(z['faelle'])} Fälle mit {min(C.NS_TABELLE, key=lambda m: abs(m - n))} Teams, ein zufälliges Team geht) verliert unter {R.KURZ_NAMEN[regel]} in {proz(z['abgang_gt1'])} "
                   "der Fälle ein verbleibendes Team mehr als 1 %.")


def reiter_luege():
    st.markdown("## 🧮 Falsche Angaben")
    st.subheader("🔬 E5: Was bringt eine falsche Angabe?")
    i = lg.team - 1
    b = t.b
    gbs, wahr, X, best = _luege_kurve(teams_key, i, regel)
    gb_best = None
    if best["gewinn"] >= C.SCHWELLE_VERLUST:
        gb_best, _ = L.meldung_gb(best["meldung"], b, i)
    ehrlich = float(R.regel(regel, b)[i])
    st.caption(f"Team {lg.team} braucht je Auftrag {de(lg.kerne_wahr, 0)} Kerne und {de(lg.gb_wahr, 1)} GB und meldet die Kerne wahr. Die Kurve zeigt, wie viele Aufträge es unter „{R.REGEL_NAMEN[regel]}“ wirklich schafft, wenn es verschiedene GB meldet; "
               "die anderen Teams melden ehrlich und das Team kennt ihre Angaben.")
    st.plotly_chart(V.build_luege_kurve(gbs, wahr, X, i, namen, lg.gb_wahr, ehrlich, gb_best, lg.gb_gemeldet), width="stretch", key="chart_luege")
    nm = f"Team {lg.team}"
    if gb_best is None:
        st.info(f"Unter {R.REGEL_NAMEN[regel]} fand die Suche über das Verhältnis der Angabe keine lohnende Falschmeldung für {nm} (größter Gewinn {proz(max(0.0, best['gewinn']), 2)}).")
    else:
        st.warning(f"Bester Bericht unter {R.REGEL_NAMEN[regel]}: {nm} meldet {de(gb_best, 1)} GB statt {de(lg.gb_wahr, 1)} GB und schafft {de(best['wahr'])} statt {de(best['ehrlich'])} Aufträge "
                   f"({vorzeichen_proz(best['gewinn'])}).")
    man = lg.manuell
    st.markdown(f"**Ihre Angabe ({de(lg.gb_gemeldet, 1)} GB):** unter {R.REGEL_NAMEN[regel]} schafft {nm} {de(man['wahr'])} statt {de(man['ehrlich'][i])} Aufträge ({vorzeichen_proz(man['gewinn'])}); "
                "die übrigen bekommen " + ", ".join(f"{namen[k]} {de(man['gelogen'][k])} statt {de(man['ehrlich'][k])}" for k in range(n) if k != i)[:400] + ".")
    st.caption("Lesehilfe: „wahre Aufträge“ sind die Aufträge, die das Team mit dem erhaltenen Bündel wirklich schafft: das Minimum über beide Ressourcen von Bündel durch wahren Bedarf. Rechnung 1 zeigt, dass unter DRF, nur Speicher fair, nur Prozessor fair und Asset Fairness ehrlich zu sein nie schlechter ist.")

    st.subheader("🔬 Wie oft lohnt es sich? Gefrorene Zufallsfälle")
    zk = F.kenntnis_zeilen()
    zeilen = []
    for z in zk:
        zeilen.append([str(z["n"]), tausend(z["faelle"])] + [f"{z['regeln'][r]['gt01']} ({proz(z['regeln'][r]['gt01'] / z['faelle'])})" for r in ("drf", "nur_speicher", "nur_prozessor", "asset", "pf")]
                      + [proz(z["regeln"]["pf"]["median_gewinner"]), proz(z["regeln"]["pf"]["groesst"])])
    _tabelle(["Teams", "Zufallsfälle", "DRF", "nur Speicher", "nur Prozessor", "Asset", "Prop. Fairness", "Prop. Fairness: Gewinn im Median der Gewinner", "größter Gewinn"], zeilen)
    st.caption("Je Zeile: Zahl der Zufallsfälle, in denen irgendein Team, das alle anderen Angaben kennt, mit einer Falschmeldung mehr als 0,1 % Aufträge gewinnt (Zahl und Anteil). Gesucht wurde über das Verhältnis der Meldung (361 Richtungen, fünfmal verfeinert); die Zahlen sind deshalb Untergrenzen, denn ein dichteres Raster fand in einem Fall von 360 bei 3 Teams einen Gewinn mehr (schmale Gewinnfenster kann die Suche übersehen).")
    st.plotly_chart(V.build_luege_haeufigkeit(zk), width="stretch", key="chart_luege_haeufigkeit")
    st.markdown("**Ohne Kenntnis der anderen (blind):**")
    zb = F.blind_zeilen()
    _tabelle(["Teams", "Zufallsfälle", "Übertreibung λ", "gewinnt", "verliert", "Mittel", "± zwei Standardfehler", "schlechtester Fall"],
             [[str(z["n"]), tausend(z["faelle"]), de(z["lam"], 2), f"{z['gewinnt']} ({proz(z['gewinnt'] / z['faelle'])})", f"{z['verliert']} ({proz(z['verliert'] / z['faelle'])})",
               vorzeichen_proz(z["mittel"], 3), proz(z["zwei_se"], 3), vorzeichen_proz(z["schlechtester"])] for z in zb])
    st.caption("Blind heißt: Das Team übertreibt sein kleineres Maß um einen festen Teil λ (Meldung r' = r + λ (1 − r), r = kleineres durch größeres Maß); λ wurde je Teamzahl auf anderen Zufalls-Seeds gewählt als die, mit denen bewertet wurde. "
               "Das ist ein Bewertungsgang für diesen Erzeuger und das elfstufige λ-Raster, kein Beweis, dass keine bessere blinde Strategie existiert.")


def reiter_regeln():
    st.markdown("## 🧮 Was jede Regel aufgibt")
    st.subheader("🔬 E6: Eigenschaften der Regeln")
    spalten_namen = [lab for _, lab in T.EIGENSCHAFTEN]
    zeilen = [[T.TABELLE_NAMEN[r]] + ["✓" if T.TABELLE_EIGENSCHAFTEN[r][k] else "✗" for k, _ in T.EIGENSCHAFTEN] for r in T.TABELLE_EIGENSCHAFTEN]
    _tabelle(["Regel"] + spalten_namen, zeilen)
    st.caption("✓: in den Tests ohne Verletzung, dazu eine Rechnung im Formel-Teil oder, für proportionale Fairness, ein Marktargument (nicht zu jedem ✓ gibt es eine eigene Rechnung), ✗: es gibt ein Gegenbeispiel (Tests; die Häufigkeiten stehen darunter). "
               "Keine Regel hat in allen sechs Spalten ✓; warum das nicht gelingen kann, zeigt der Abschnitt weiter unten (Rechnung 3).")
    n_tab = st.select_slider("Teamzahl der Zufallsfälle", options=list(C.NS_TABELLE), value=min(C.NS_TABELLE, key=lambda m: abs(m - n)))
    z0 = F.regel_zeile("drf", n=n_tab)
    zeilen = []
    for r in R.REGELN:
        z = F.regel_zeile(r, n=n_tab)
        zeilen.append([R.REGEL_NAMEN[r], proz(z["auslastung"], 0), proz(z["unter_fest"], 0), proz(z["neid"], 0), proz(z["abgang_gt1"], 0), proz(z["speicher_1.5_gt1"], 0), proz(z["speicher_2.0_gt1"], 0)])
    _tabelle(["Regel", "Auslastung (Mittel beider Anteile)", "ein Team unter festem Anteil", "Neid", "Abgang: jemand verliert > 1 %", "Speicher × 1,5: jemand verliert > 1 %", "Speicher × 2: jemand verliert > 1 %"], zeilen)
    st.caption(f"Bezugsmenge: {tausend(z0['faelle'])} Zufallsfälle mit {n_tab} Teams (Zufalls-Seed 71000, drei Teamarten, zwei Anteile prozessorlastiger Teams, je Zelle 200). Die Anteile hängen am Erzeuger der Zufallsfälle, "
               "nicht an einem Rechenzentrum.")
    _verdict(E.verdict_haeufigkeit(n_tab))
    st.markdown("**Nach dem Zustand vorher** (der Speicher wächst auf das 1,5-fache; Verlust über 1 %; alle Teamzahlen und Teamarten):")
    gruppen = (("speicher_frei", "Speicher vorher nicht voll"), ("prozessor_frei", "Prozessor vorher nicht voll"), ("beide_voll", "beide voll"), ("gleicher_schwerpunkt", "alle Teams mit derselben dominanten Ressource"), ("gemischt", "gemischte Teams"))
    zeilen = []
    for g, lab in gruppen:
        zd, zp = F.zustand_zeile("drf", g), F.zustand_zeile("pf", g)
        zeilen.append([lab, tausend(zd[0]), proz(zd[1], 0), proz(zp[1], 0)])
    _tabelle(["Zustand vorher", "Zufallsfälle", "DRF: jemand verliert", "Prop. Fairness: jemand verliert"], zeilen)
    st.caption("Lesehilfe: Wächst der Speicher, und er war vorher nicht voll, verliert unter proportionaler Fairness niemand (erste Zeile, Rechnung 7); unter DRF kann es trotzdem passieren, weil sich die dominanten Anteile verschieben. War der Prozessor nicht voll, gilt das nicht.")

    st.subheader("🔬 Robustheit der Häufigkeiten")
    zv = F.varianten()
    _tabelle(["Erzeuger der Zufallsfälle", "Zufallsfälle", "DRF: jemand verliert > 1 % (Speicher × 1,5)", "Prop. Fairness: jemand verliert > 1 %"],
             [[z["name"], tausend(z["faelle"]), f"{z['drf_gt1']} ({proz(z['drf_gt1'] / z['faelle'], 0)})", f"{z['pf_gt1']} ({proz(z['pf_gt1'] / z['faelle'], 0)})"] for z in zv])
    zb = F.bestand_zeilen()
    _tabelle(["Speicher wächst um Faktor", "Zufallsfälle", "DRF: jemand verliert", "mit Bestandsschutz: ein Team unter dem neuen festen Anteil", "Rückstand im Median", "größter Rückstand"],
             [[de(z["faktor"], 1), tausend(z["faelle"]), f"{z['ohne_schutz_gt1']} ({proz(z['ohne_schutz_gt1'] / z['faelle'], 0)})", f"{z['unter_fest']} ({proz(z['unter_fest'] / z['faelle'], 0)})",
               proz(z["rueckstand_median"]), proz(z["rueckstand_max"])] for z in zb])
    zg = F.ganz_zeilen()
    _tabelle(["Größe eines Auftrags (Anteil am Pool)", "Teams", "Zufallsfälle", "jemand verliert mindestens einen ganzen Auftrag (Speicher × 1,5)"],
             [[f"{de(100 * z['auftrag_lo'], 0)} % bis {de(100 * z['auftrag_hi'], 0)} %", str(z["n"]), tausend(z["faelle"]), f"{z['verliert_ganzen']} ({proz(z['verliert_ganzen'] / z['faelle'], 0)})"] for z in zg])
    zk = F.kappe_zeilen()
    _tabelle(["Obergrenze je Team (Vielfaches des festen Anteils, gleichverteilt zwischen)", "Zufallsfälle", "gleiche dominante Ressource: DRF belegt mehr als die Teams mit Obergrenze allein",
              "Mehrbelegung im Median (gleiche dominante Ressource)", "Mehrbelegung im Median (gemischte Teams)", "Speicher × 1,5: jemand verliert > 1 %"],
             [[f"{de(z['u_lo'], 1)} bis {de(z['u_hi'], 1)}" if z["u_lo"] < 50 else "50 (praktisch keine Obergrenze)", tausend(z["alle_faelle"]), f"{z['gleich_mehr']} von {z['gleich_faelle']}", proz(z["gleich_median"]),
               proz(z["gemischt_median"]), f"{z['speicher_15_gt1']} ({proz(z['speicher_15_gt1'] / z['alle_faelle'], 0)})"] for z in zk])
    st.caption("Zweite Tabelle: DRF mit Bestandsschutz (jedes Team behält mindestens seine alten Aufträge) hält niemanden unter seinen alten Aufträgen, kann dafür aber Teams unter den neuen festen Anteil drücken. "
               "Dritte Tabelle: ganze Aufträge, DRF Auftrag für Auftrag (Umsetzung dieser Demo: Passt der nächste Auftrag eines Teams nicht mehr, scheidet es aus, und die übrigen füllen weiter; bei Ghodsi u. a. endet die Zuteilung dort für alle). "
               "Vierte Tabelle: DRF mit Obergrenzen; Mehrbelegung heißt: belegte Anteile beider Ressourcen zusammen, geteilt durch die Belegung, wenn jedes Team nur den kleineren Wert aus festem Anteil und Obergrenze bekäme.")

    st.subheader("🔬 Warum es keine Regel geben kann")
    st.markdown(T.UNMOEGLICHKEIT)
    cpu = [k for k in range(n) if t.A[k, 0] / C.POOL[0] > t.A[k, 1] / C.POOL[1]]
    mem = [k for k in range(n) if t.A[k, 1] / C.POOL[1] > t.A[k, 0] / C.POOL[0]]
    if cpu and mem:
        ka, kb = cpu[0], mem[0]
        wahl = f"{namen[ka]} (prozessorlastig) und {namen[kb]} (speicherlastig) aus den aktuellen Teams"
        a_, b_ = t.A[ka], t.A[kb]
    else:
        a_, b_ = np.array(C.STANDARD_TEAMS[0], float), np.array(C.STANDARD_TEAMS[1], float)
        wahl = "die Teams (10 Kerne, 8 GB) und (5 Kerne, 40 GB), weil die aktuellen Teams nicht beide Arten enthalten"
    res = B.unmoeglichkeit(a_, b_, C.POOL)
    st.caption(f"Gerechnet mit {wahl}.")
    st.plotly_chart(V.build_unmoeglichkeit(res), width="stretch", key="chart_unmoeglich")
    st.markdown(
        f"Wächst der Speicher mindestens um den Faktor {de(res['faktor_speicher'], 1)}, bleibt nur die Zuteilung {de(res['x_mehr_speicher'][0])} und {de(res['x_mehr_speicher'][1])} Aufträge; wächst der Prozessor mindestens um den Faktor "
        f"{de(res['faktor_prozessor'], 1)}, nur {de(res['x_mehr_prozessor'][0])} und {de(res['x_mehr_prozessor'][1])}. Im ursprünglichen Pool darf deshalb keines der beiden Teams mehr als {de(res['erlaubt_klein'][0])} bzw. "
        f"{de(res['erlaubt_klein'][1])} Aufträge bekommen; das sind genau die festen Anteile ({de(res['fest_klein'][0])} und {de(res['fest_klein'][1])}). Damit sind {proz(float(res['frei_klein'][0]), 0)} des Prozessors und "
        f"{proz(float(res['frei_klein'][1]), 0)} des Speichers frei, und die Pareto-Bedingung ist verletzt.")


if reiter == C.REITER[0]:
    reiter_aufteilung()
elif reiter == C.REITER[1]:
    reiter_nachruesten()
elif reiter == C.REITER[2]:
    reiter_luege()
else:
    reiter_regeln()

st.markdown("---")

# ---------------------------------------------------------------- Methodenvergleich

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_regeln, tab_preise, tab_probe = st.tabs(["Regeln", "Preise (Markt)", "Gegenprobe"])
    with tab_regeln:
        st.markdown("**Die sieben Regeln.** Alle Regeln außer proportionaler Fairness und maximaler Auslastung sind „gleich hohes Maß“: ein Maß je Auftrag, alle Teams gleich hoch, bis eine Ressource voll ist.")
        _tabelle(["Regel", "Verfahren", "Formel"], [[T.REGELN_ERKLAERT[r][0], T.REGELN_ERKLAERT[r][1], T.REGELN_ERKLAERT[r][2]] for r in R.REGELN])
        st.caption("Zur Praxis: Die Voreinstellung des Hadoop Fair Schedulers teilt nur nach Speicher, DRF ist dort wählbar ([Fair Scheduler 3.4.0](https://hadoop.apache.org/docs/r3.4.0/hadoop-yarn/hadoop-yarn-site/FairScheduler.html)). "
                   "Diese Demo bildet den Scheduler nicht nach.")
        kopf, zeilen = _zuteilung_zeilen(t)
        st.markdown("**Aufträge je Team unter allen sieben Regeln (aktuelle Teams):**")
        _tabelle(kopf, zeilen)
    with tab_preise:
        st.markdown(
            "**Proportionale Fairness als Markt mit gleichen Budgets.** Jedes Team hat das Budget 1/n. Der Prozessor kostet p, der Speicher 1 − p; ein Team kauft so viele Aufträge, wie sein Budget hergibt. "
            "Der Preis ist die Nullstelle der Differenz der Belastungen (Prozessor minus Speicher), die in p fällt; sie wird durch Halbieren gesucht. Liegt die Nullstelle außerhalb von [0, 1], ist eine Ressource nicht voll und kostet 0.")
        p_, q_ = M.preise_und_kosten(t.b)
        xp = t.x["pf"] if t.x["pf"] is not None else R.pf(t.b)
        st.markdown(f"Preis des Prozessors **{de(p_, 3)}**, des Speichers **{de(1 - p_, 3)}** (die beiden Preise ergeben zusammen 1; das Budget je Team ist 1/n).")
        _tabelle(["Team", "Kosten eines Auftrags", "Aufträge", "Ausgaben (Aufträge × Kosten)", "Budget 1/n"],
                 [[namen[k], de(q_[k], 4), de(xp[k]), de(xp[k] * q_[k], 4), de(1 / n, 4)] for k in range(n)] if n <= 8 else
                 [[f"{n} Teams", f"{de(q_.min(), 4)} bis {de(q_.max(), 4)}", f"{de(xp.min())} bis {de(xp.max())}", f"{de((xp * q_).min(), 4)} bis {de((xp * q_).max(), 4)}", de(1 / n, 4)]])
        if not R.preis_eindeutig(t.b):
            st.info("Alle Teams haben ausgeglichene Aufträge (gleiche Anteile an beiden Ressourcen): Beide Ressourcen füllen sich gleichzeitig, und jeder Preis erklärt dieselbe Zuteilung.")
        if t.mit_kappe:
            st.info("Mit Obergrenze ist proportionale Fairness nicht gerechnet; die Tabelle gilt für die Teams ohne Obergrenze.")
        st.caption("Die Nähe zur Demo `fisher-markt-demo`: Es ist dasselbe Gleichgewichtskonzept, dort mit linearen Nutzen und beliebigen Budgets, hier mit gleichen Budgets und ergänzenden Gütern. Dort ersetzen sich die Güter, und es geht um Verfahren, die Preise zu finden; hier ergänzen sich Prozessor und Speicher (feste Auftragsform), und der Preis folgt aus einer Gleichung.")
    with tab_probe:
        st.markdown("**Gegenprobe ohne Löser.** Drei unabhängige Prüfungen der proportionalen Fairness, dazu die Prüfung der DRF-Zuteilung.")
        x_pf = R.pf(t.b)
        gp = M.gegenprobe(t.b, x_pf)
        st.markdown(f"1. *Definition:* Für jede Zuteilung y im Pool ist die Summe der relativen Änderungen höchstens n. Größter Wert über alle Ecken: **{de(gp['definition_max'], 4)}** bei n = {gp['n']} (erfüllt: {'ja' if gp['definition_ok'] else 'nein'}).")
        st.markdown(f"2. *Ausgaben:* Jedes Team gibt 1/n aus; größte Abweichung **{gp['ausgaben_abweichung']:.1e}**.")
        st.markdown(f"3. *Dualität:* Primalwert (Summe der Logarithmen der Aufträge) {de(gp['primal'], 6)}, Dualwert {de(gp['dual'], 6)}, Lücke **{gp['luecke']:.1e}**; der Preis aus dem zweiten Weg (Minimum der Dualfunktion) ist {de(gp['p_dual'], 4)}, der aus der Nullstellensuche {de(gp['p'], 4)}.")
        xd = R.drf(t.b)
        dom = (xd * t.b.max(axis=1))
        st.markdown(f"**DRF:** alle dominanten Anteile sind gleich ({de(100 * dom.min(), 2)} % bis {de(100 * dom.max(), 2)} %), und eine Ressource ist voll (Prozessor {proz(R.belegt(t.b, xd)[0], 1)}, Speicher {proz(R.belegt(t.b, xd)[1], 1)}).")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/rechner-fair-teilen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Zahl der Teams, der Anteil des Pools, den ein Auftrag jedes Teams an Prozessor und Speicher braucht, und eine Regel zum Teilen. Gesucht ist, wie viele Aufträge jedes Team gleichzeitig laufen lassen darf.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Teams |
| $a_{ir}$ | Anteil der Ressource $r$ am Pool, den ein Auftrag von Team $i$ braucht (1 = Prozessor, 2 = Speicher) |
| $d_i=\max_r a_{ir}$ | dominanter Anteil eines Auftrags: der größere seiner beiden Anteile am Pool |
| $x_i$ | Zahl der gleichzeitig laufenden Aufträge von Team $i$ (teilbar, nicht ganzzahlig gerundet) |
| $w_i$, $s$ | Maß eines Auftrags und gemeinsames Maß $s=x_i w_i$ der Regeln mit gleich hohem Maß |
| $p$ | Preis des Prozessors im Markt (der Speicher kostet $1-p$) |
| $k_1,k_2$ | Wachstumsfaktoren von Prozessor und Speicher beim Nachrüsten (je mindestens 1) |
| $u_j,v_j$ | Anteile von Auftrag $j$, geteilt durch $d_j$: $u_j=a_{j1}/d_j$, $v_j=a_{j2}/d_j$ (einer von beiden ist 1) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/rechner-fair-teilen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.caption(T.LITERATUR)
    for art, inhalt in FM.bloecke():
        if art == "md":
            st.markdown(inhalt)
        else:
            _tabelle(["Faktor f", "Schranke (f − 1) / (2f − 1)", "größter Verlust der Konstruktion", "Teams der Konstruktion"],
                     [[de(z["faktor"], 1), proz(z["schranke"], 3), proz(z["konstruktion"], 3), str(z["teams"])] for z in _schranke()])

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html)."
)

# Zustand: Adresszeile spiegeln, ausgeblendete Regler merken (Streamlit vergisst sonst deren Wert)
P.sync_query_params({**{k: P.wert(k) for k in P.SETTING_SPECS if k != "reiter_control"}, "reiter_control": reiter})
P.stash_kept_widget_state()
