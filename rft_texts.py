"""Texte und Zahlenformat der App (deutsche Schreibweise). Keine Rechnung: nur Darstellung."""


def de(x, stellen=2):
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def proz(anteil, stellen=1):
    """Anteil (0 bis 1) als Prozentzahl mit Komma und Prozentzeichen."""
    return f"{100 * anteil:.{stellen}f} %".replace(".", ",")


def vorzeichen_proz(anteil, stellen=1):
    """Relative Änderung mit Vorzeichen (Minuszeichen statt Bindestrich)."""
    return f"{100 * anteil:+.{stellen}f} %".replace(".", ",").replace("-", "−")


def delta(wert, bezug, stellen=2):
    """Anzeige für st.metric: „mein Wert minus Referenz“ mit ASCII-Vorzeichen (Streamlit färbt nach dem Vorzeichen), Dezimalkomma."""
    return f"{wert - bezug:+.{stellen}f}".replace(".", ",")


def tausend(n):
    return f"{n:,}".replace(",", ".")


HINWEIS = "**Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden.**"

EINLEITUNG = (
    "Ein erfundener Online-Dienst betreibt einen **gemeinsamen Server-Pool** (100 Prozessorkerne, 400 GB Speicher) für mehrere **Teams**. Jeder Auftrag eines Teams braucht Kerne und "
    "Speicher in einem festen Verhältnis; die Teams brauchen sie in verschiedenen Verhältnissen. Die Demo stellt drei Fragen: **Wer bekommt wie viel? Was ändert Nachrüsten? "
    "Und was bringt eine falsche Angabe?** " + HINWEIS + "\n\n"
    "Weiter unten stehen die drei **Kernfragen** mit Antwort, dann die vier Reiter mit den Experimenten, der Expander **🔧 Wie wir das erreichen – vollständiger "
    "Methodenvergleich** (Regeln, Preise, Gegenprobe) und der Expander **📐 Mathematische Formulierung** mit den Rechnungen."
)

NACHBARN = (
    "**Verwandte Demos:** Die proportionale Fairness ist dasselbe Gleichgewichtskonzept wie im Markt der Demo `fisher-markt-demo` (dort mit linearen Nutzen und beliebigen Budgets, hier mit gleichen Budgets "
    "und ergänzenden Gütern; dort ersetzen sich die Güter und es geht um das Finden der Preise). `vektor-packen-demo` packt Aufträge in Behälter, `maschinen-umziehen-demo` zeigt dieselbe Kulisse mit unteilbaren virtuellen "
    "Maschinen auf vielen Servern: Hier gibt es nur einen Pool und Anteile, keine Platzierung."
)

GRENZE_DYNAMIK = "Aufträge, die kommen und gehen, rechnet die Demo nicht; die Aussagen über die Regeln gelten für den Augenblick mit fester Teamliste."

LITERATUR = (
    "Dominant Resource Fairness (DRF) stammt von Ghodsi u. a. (NSDI 2011). Dort stehen für DRF Teilungsanreiz (mindestens der feste Anteil), Neidfreiheit, kein Vorteil durch falsche Angaben, "
    "Pareto-Effizienz und dass der Abgang eines Teams keinem schadet, sowie der Satz, dass keine Regel Teilungsanreiz, Pareto-Effizienz und Ressourcenmonotonie zugleich erfüllt. "
    "Die Rechnungen im Formel-Teil sind eigene Herleitungen für genau dieses Modell, per Zufallssuche und Brute Force gegengeprüft, und beanspruchen keine Neuheit."
)

REGELN_ERKLAERT = {
    "fest": ("Feste Anteile", "Jedes Team bekommt genau 1/n von jeder Ressource und startet so viele Aufträge, wie hineinpassen.",
             "x_i = 1 / (n · max(a_i1, a_i2))"),
    "nur_speicher": ("Nur Speicher fair", "Alle Teams belegen gleich viel Speicher, bis eine Ressource voll ist. So verfährt die Voreinstellung des Hadoop Fair Scheduler (nur nach Speicher); die Demo bildet den Scheduler nicht nach.",
                     "x_i · a_i2 = s"),
    "nur_prozessor": ("Nur Prozessor fair", "Alle Teams belegen gleich viele Kerne, bis eine Ressource voll ist.", "x_i · a_i1 = s"),
    "asset": ("Asset Fairness", "Alle Teams belegen dieselbe Summe der beiden Anteile.", "x_i · (a_i1 + a_i2) = s"),
    "drf": ("DRF (Dominant Resource Fairness)", "Alle Teams belegen denselben dominanten Anteil: den größeren der beiden belegten Anteile.", "x_i · max(a_i1, a_i2) = s"),
    "pf": ("Proportionale Fairness (Nash-Produkt)", "Maximiert die Summe der Logarithmen der Aufträge. Als Markt: Jedes Team hat das Budget 1/n, Prozessor und Speicher haben Preise p und 1 − p, jedes Team kauft so viele Aufträge wie möglich.",
           "max Σ log x_i;  x_i = (1/n) / (p·a_i1 + (1 − p)·a_i2)"),
    "maxnutz": ("Maximale Auslastung", "Maximiert die Summe der belegten Anteile beider Ressourcen. Nur in der Vergleichstabelle; bei mehreren optimalen Ecken gilt die in `rft_regeln.maxnutz` genannte Reihenfolge.",
                "max Σ x_i (a_i1 + a_i2)"),
}

EIGENSCHAFTEN = (
    ("fest_anteil", "mindestens der feste Anteil"),
    ("nichts_liegt", "nichts Nützliches bleibt liegen"),
    ("neidfrei", "neidfrei"),
    ("luegen", "Lügen lohnt nie"),
    ("abgang", "Abgang eines Teams schadet nie"),
    ("nachruesten", "Nachrüsten schadet nie"),
)
# Eigenschaftstabelle: ja = Rechnung im Formel-Teil (für proportionale Fairness teils als Marktargument), nein = Gegenbeispiel (Tests und gefrorene Häufigkeiten).
# Die Zeilen fassen „nur Speicher fair“ und „nur Prozessor fair“ zusammen (beide haben dieselben Antworten).
TABELLE_EIGENSCHAFTEN = {
    "fest":          {"fest_anteil": True, "nichts_liegt": False, "neidfrei": True, "luegen": True, "abgang": True, "nachruesten": True},
    "nur_ressource": {"fest_anteil": False, "nichts_liegt": True, "neidfrei": True, "luegen": True, "abgang": True, "nachruesten": True},
    "asset":         {"fest_anteil": False, "nichts_liegt": True, "neidfrei": True, "luegen": True, "abgang": True, "nachruesten": False},
    "drf":           {"fest_anteil": True, "nichts_liegt": True, "neidfrei": True, "luegen": True, "abgang": True, "nachruesten": False},
    "pf":            {"fest_anteil": True, "nichts_liegt": True, "neidfrei": True, "luegen": False, "abgang": False, "nachruesten": False},
    "maxnutz":       {"fest_anteil": False, "nichts_liegt": True, "neidfrei": False, "luegen": False, "abgang": False, "nachruesten": False},
}
TABELLE_NAMEN = {"fest": "Feste Anteile", "nur_ressource": "Nur Speicher / nur Prozessor fair", "asset": "Asset Fairness", "drf": "DRF", "pf": "Proportionale Fairness", "maxnutz": "Maximale Auslastung"}

UNMOEGLICHKEIT = (
    "**Warum es keine Regel geben kann.** Gegeben seien zwei Teams, A braucht je Auftrag (1; a), B braucht (b; 1) mit a, b < 1 (Einheit: Anteile am Pool, bis auf die Größe). "
    "Verlangt sind drei Dinge: (1) jedes Team bekommt mindestens seinen festen Anteil (die Hälfte von jeder Ressource, in Aufträgen gerechnet), (2) nichts bleibt liegen, was noch jemandem hilft "
    "(Pareto-Effizienz), (3) Nachrüsten schadet niemandem (Ressourcenmonotonie)."
)
