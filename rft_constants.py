"""Konstanten: Pool, Regler-Grenzen, feste Annahmen, Farben, Presets und Reiter.

Alles erfunden: ein Online-Dienst mit eigenen Servern, nur zur Darstellung (Anwendungsbeispiel, keine Beratung)."""

POOL_KERNE, POOL_GB = 100, 400                 # gemeinsamer Server-Pool (Voreinstellung und einziger Pool dieser Demo)
POOL = (float(POOL_KERNE), float(POOL_GB))

MODI = ("Eigene Teams", "Zufällige Teams")
FAMILIEN = ("gemischt", "gegensätzlich", "ähnlich")
FAMILIEN_HILFE = {
    "gemischt": "Das kleinere Maß eines Auftrags liegt zwischen 1 % und 100 % des größeren.",
    "gegensätzlich": "Das kleinere Maß liegt zwischen 1 % und 30 % des größeren: Teams sind deutlich rechen- oder speicherlastig.",
    "ähnlich": "Das kleinere Maß liegt zwischen 70 % und 100 % des größeren: fast ausgeglichene Teams.",
}
FAMILIEN_BEREICH = {"gemischt": (0.01, 1.0), "gegensätzlich": (0.01, 0.3), "ähnlich": (0.7, 1.0)}
GROESSE_AUFTRAG = (0.01, 0.1)                  # größtes Maß eines Auftrags: 1 % bis 10 % des Pools

# --- Regler (Grenzen und Voreinstellungen); Komplexität am Maximum: n = 20 Teams, Auftrag und Raster der Lügenkurve je O(n * 721)
N_EIGENE = (2, 3)
KERNE_MIN, KERNE_MAX = 1, 10                   # je Auftrag
GB_MIN, GB_MAX = 1, 40
KAPPE_MAX = 100.0                              # Obergrenze in Aufträgen; der Höchstwert bedeutet „keine Obergrenze“
KAPPE_SCHRITT = 0.5
N_ZUFALL_MIN, N_ZUFALL_MAX, DEFAULT_N_ZUFALL = 2, 20, 10
P_MIN, P_MAX, P_SCHRITT, DEFAULT_P = 10, 90, 10, 50   # Prozent der Teams mit Prozessorschwerpunkt
SEED_MAX, DEFAULT_SEED = 999999, 35
PLUS_KERNE_MAX, PLUS_GB_MAX, PLUS_GB_SCHRITT = 50, 400, 10
LUEGE_GB_MIN, LUEGE_GB_MAX, LUEGE_GB_SCHRITT = 0.5, 400.0, 0.5
ABGANG_MAX = 20                                # 0 = niemand geht
SCHWELLE_VERLUST = 0.001                       # ab 0,1 % Verlust meldet die App einen Verlust, ab 0,1 % Gewinn einen Gewinn
SCHWELLE_ZAEHLUNG = 0.01                       # Zählungen „jemand verliert“ in den gefrorenen Tabellen: mehr als 1 %

REGLER_AUSWAHL = ("fest", "nur_speicher", "drf", "pf")
DEFAULT_REGEL = "drf"

REITER = ("Aufteilung", "Nachrüsten", "Falsche Angaben", "Was jede Regel aufgibt")
DEFAULT_REITER = REITER[0]

# Farben: ein Team je Farbe (gedeckt, in hellem und dunklem Design lesbar)
TEAM_FARBEN = ("#2F6B65", "#C77D2E", "#4C78A8", "#8E5EA2", "#B5483B", "#6C8C3A", "#A0905A", "#3E8EA6", "#B56B8F", "#7A7A7A")
COLOR_FREI = "rgba(150,150,150,0.35)"
COLOR_LINIE = "#4c78a8"
COLOR_FEST = "#555555"

# Eigene Teams (Kerne, GB je Auftrag) der Voreinstellung; Team 3 nur bei drei Teams
STANDARD_TEAMS = ((10, 8), (5, 40), (8, 20))
KAPPE_AUS = (KAPPE_MAX, KAPPE_MAX, KAPPE_MAX)

# Gefrorene Tabellen (Werkzeug tools/rft_make_tables.py) und ihre Zufalls-Seeds; getrennt je Zweck
TABELLE_REGELN = "rft_tab_regeln.json"
TABELLE_LUEGE = "rft_tab_luege.json"
SEED_REGELN, SEED_VARIANTEN, SEED_SERVER, SEED_ABGANG, SEED_LUEGE_A, SEED_LUEGE_ABSTIMM, SEED_LUEGE_BEWERT = 71000, 72000, 73000, 74000, 75000, 76000, 77000
NS_TABELLE = (2, 3, 5, 10, 20)
JE_ZELLE = 200                                  # Fälle je Zelle (Familie, p, n) der Grundmischung: 3 * 2 * 5 * 200 = 6000

PRESETS = {
    "Suche und Empfehlungen": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=5, t2g=40, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                                   n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=200, abgang=0, luege_team=1, luege_gb=33.5,
                                   regel="drf", reiter="Aufteilung"),
    "Beide brauchen Prozessor (Gegenfall)": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=8, t2g=20, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                                                 n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=200, abgang=0, luege_team=1, luege_gb=33.5,
                                                 regel="drf", reiter="Aufteilung"),
    "Mit Obergrenze": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=8, t2g=20, t3k=8, t3g=20, kappe1=3.0, kappe2=100.0, kappe3=100.0,
                           n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=200, abgang=0, luege_team=1, luege_gb=33.5,
                           regel="drf", reiter="Aufteilung"),
    "Speicher verdoppelt": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=5, t2g=40, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                                n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=400, abgang=0, luege_team=1, luege_gb=33.5,
                                regel="drf", reiter="Nachrüsten"),
    "Server dazu (+25 Kerne, +200 GB)": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=5, t2g=40, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                                             n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=25, plus_gb=200, abgang=0, luege_team=1, luege_gb=33.5,
                                             regel="drf", reiter="Nachrüsten"),
    "Falsche Angabe": dict(modus="Eigene Teams", n_eigene=2, t1k=10, t1g=8, t2k=8, t2g=40, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                           n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=0, abgang=0, luege_team=1, luege_gb=33.5,
                           regel="pf", reiter="Falsche Angaben"),
    "Ein Team geht": dict(modus="Eigene Teams", n_eigene=3, t1k=4, t1g=40, t2k=8, t2g=20, t3k=10, t3g=4, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                          n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=0, abgang=3, luege_team=1, luege_gb=33.5,
                          regel="pf", reiter="Nachrüsten"),
    "10 zufällige Teams": dict(modus="Zufällige Teams", n_eigene=2, t1k=10, t1g=8, t2k=5, t2g=40, t3k=8, t3g=20, kappe1=100.0, kappe2=100.0, kappe3=100.0,
                               n_zufall=10, p_cpu=50, familie="gemischt", seed=35, plus_kerne=0, plus_gb=200, abgang=0, luege_team=1, luege_gb=33.5,
                               regel="drf", reiter="Was jede Regel aufgibt"),
}
PRESET_HELP = {
    "Suche und Empfehlungen": "Zwei Teams: Team 1 rechenlastig (10 Kerne, 8 GB je Auftrag), Team 2 speicherlastig (5 Kerne, 40 GB). Pool 100 Kerne und 400 GB, dazu 200 GB Speicher nachgerüstet.",
    "Beide brauchen Prozessor (Gegenfall)": "Beide Teams brauchen vor allem Prozessor (10 Kerne und 8 GB, 8 Kerne und 20 GB je Auftrag): Hier gibt DRF jedem genau seinen festen Anteil, und Speicher nachzurüsten ändert nichts.",
    "Mit Obergrenze": "Wie der Gegenfall, aber Team 1 will höchstens 3 Aufträge: Es nutzt seinen festen Anteil nicht aus, und DRF gibt den Rest an Team 2.",
    "Speicher verdoppelt": "Suche und Empfehlungen, der Speicher wächst von 400 auf 800 GB: Unter DRF läuft Team 1 danach mit weniger Aufträgen.",
    "Server dazu (+25 Kerne, +200 GB)": "Ein ähnlich gebauter Server kommt in den Pool (+25 % Kerne, +50 % Speicher): Unter DRF verliert hier niemand, wie die Bedingung im Reiter zeigt.",
    "Falsche Angabe": "Team 1 (10 Kerne, 8 GB) übertreibt seinen Speicherbedarf (33,5 GB gemeldet) und kennt die Angaben des anderen Teams (8 Kerne, 40 GB): Unter proportionaler Fairness lohnt das.",
    "Ein Team geht": "Drei Teams, Team 3 (10 Kerne, 4 GB je Auftrag) geht: Unter proportionaler Fairness verliert danach Team 1, obwohl sich der Pool nicht ändert.",
    "10 zufällige Teams": "Zehn zufällige Teams (Familie „gemischt“, Zufalls-Seed 35) und die Häufigkeiten aus den gefrorenen Zufallsfällen im Reiter „Was jede Regel aufgibt“.",
}
