"""Text des Expanders „Mathematische Formulierung“: Modell, Regeln und die Rechnungen 1 bis 7 (die Lesehilfe davor erzeugt tools/set_demo_explainer.py in app.py).

Die Rechnungen sind eigene Herleitungen für genau dieses Modell (zwei Ressourcen, teilbare Aufträge, unbegrenzter Bedarf, ein Pool). Sie beanspruchen keine Neuheit; die DRF-Aussagen der
Rechnungen 1 bis 3 stehen auch bei Ghodsi u. a. (NSDI 2011). Jede Rechnung ist von Hand durchgerechnet und in tests/test_oracle_beweise.py per Zufallssuche und Brute Force gegengeprüft.
Je Display-Gleichung ein eigener $$-Block."""

MODELL = r"""
**Modell.** Der Pool ist 1 (nach Normierung). Ein Team braucht je Auftrag beide Ressourcen im festen Verhältnis; die Zuteilung $x$ muss in den Pool passen:
"""
MODELL_GL = r"$$\sum_{i=1}^{n} x_i\,a_{ir}\le 1\quad (r=1,2),\qquad x_i\ge 0.$$"
FEST_TEXT = "**Feste Anteile:** Jedes Team bekommt $1/n$ von jeder Ressource."
FEST_GL = r"$$x_i^{\mathrm{fest}}=\frac{1}{n\,d_i}.$$"
GLEICH_TEXT = ("**Regeln mit gleich hohem Maß** (DRF: $w_i=d_i$; nur Speicher: $w_i=a_{i2}$; nur Prozessor: $w_i=a_{i1}$; Asset Fairness: $w_i=a_{i1}+a_{i2}$): "
               "Alle Teams haben dasselbe Maß, und $s$ ist so groß, dass eine Ressource gerade voll ist.")
GLEICH_GL = r"$$x_i\,w_i=s,\qquad s=\frac{1}{\max_{r}\sum_{j}a_{jr}/w_j}.$$"
PF_TEXT = ("**Proportionale Fairness** (Nash-Produkt) maximiert die Summe der Logarithmen. Die Bedingungen erster Ordnung sind ein Markt: Jedes Team gibt sein Budget $1/n$ aus, "
           "der Prozessor kostet $p$, der Speicher $1-p$; ist eine Ressource nicht voll, kostet sie 0.")
PF_GL = r"$$\max\ \sum_{i}\ln x_i\ \ \text{u. d. N. } \sum_i x_i\,a_{ir}\le 1,\qquad x_i=\frac{1}{n\,\bigl(p\,a_{i1}+(1-p)\,a_{i2}\bigr)}.$$"

R1 = r"""
**Rechnung 1: Regeln mit gleich hohem Maß.** Für feste Anteile, nur Speicher fair, nur Prozessor fair, Asset Fairness und DRF gilt (die Teile gelten für alle vier Regeln des Maßes $w_i$, die Beweise stehen unten):

1. *neidfrei:* Team $i$ schafft mit dem Bündel von Team $j$ höchstens so viele Aufträge wie mit seinem eigenen.
2. *Lügen lohnt nie:* Wer einen anderen Bedarf meldet, schafft mit dem erhaltenen Bündel nie mehr Aufträge als ehrlich, gleich was die anderen melden.
3. *Der Abgang eines Teams schadet keinem anderen.*
4. *Nur Speicher fair und nur Prozessor fair:* Nachrüsten schadet nie.
"""
R1_NEID = r"""
*Neidfrei.* Mit dem Bündel $x_j a_j$ schafft Team $i$ die Aufträge
"""
R1_NEID_GL = r"$$u_{ij}=x_j\,\min_r\frac{a_{jr}}{a_{ir}}.$$"
R1_NEID_T = r"""
Für DRF wählt man $r$ als dominante Ressource von $i$: $u_{ij}\le x_j\,a_{jr}/d_i\le x_j\,d_j/d_i=s/d_i=x_i$. Für „nur Speicher“ und „nur Prozessor“ wählt man die Ressource des Maßes. Für Asset Fairness gilt, weil
das Minimum von Verhältnissen höchstens ihr Mediant ist, $\min_r a_{jr}/a_{ir}\le (a_{j1}+a_{j2})/(a_{i1}+a_{i2})=w_j/w_i$, also wieder $u_{ij}\le x_j w_j/w_i=x_i$.
"""
R1_LUEGE = r"""
*Lügen lohnt nie.* Team $i$ melde $a'_i$ statt $a_i$. Mit $v_r=a_{ir}/w_i$, $v'_r=a'_{ir}/w(a'_i)$ und $L_r=\sum_{j\ne i}a_{jr}/w_j$ ist $s=1/\max_r(L_r+v_r)$ ehrlich und $s'=1/\max_r(L_r+v'_r)$ bei der Meldung; die wahren Aufträge sind
"""
R1_LUEGE_GL = r"$$x_i^{\mathrm{wahr}}=\frac{s'}{w_i}\,\min_r\frac{v'_r}{v_r}=\frac{s'}{w_i}\,m .$$"
R1_LUEGE_T = r"""
Wegen $v'_r\ge m\,v_r$ und der Monotonie und Homogenität des Maßes ($w(v)=w(v')=1$) ist $m\le 1$. Dann gilt $L_r+v'_r\ge L_r+m\,v_r\ge m\,(L_r+v_r)$, also $1/s'\ge m/s$ und damit $s'\,m\le s$: Die wahren Aufträge
sind höchstens $s/w_i=x_i$. Der Beweis nimmt keine Annahme über die Meldungen der anderen: Ehrlichkeit ist dominant.
"""
R1_ABGANG = r"""
*Abgang.* Geht ein Team, fehlt in jeder Summe $\sum_j a_{jr}/w_j$ ein Summand: Das Maximum sinkt, $s$ steigt, und $x_i=s/w_i$ sinkt für kein verbleibendes Team.
"""
R1_NACH = r"""
*Nachrüsten bei nur einer Ressource.* Mit den absoluten Größen $d_{ir}$ je Auftrag und dem Pool $(P_1,P_2)$ ist für „nur Speicher“ $a_{ir}=d_{ir}/P_r$, $w_i=d_{i2}/P_2$ und
"""
R1_NACH_GL = r"$$x_i=\frac{1}{d_{i2}}\,\min\Bigl(\frac{P_2}{n},\ \frac{P_1}{K}\Bigr),\qquad K=\sum_j \frac{d_{j1}}{d_{j2}}.$$"
R1_NACH_T = r"""
Das ist in $P_1$ und $P_2$ nicht fallend (Minimum zweier Terme, die mit den Pools wachsen). Für „nur Prozessor“ gilt dasselbe mit vertauschten Rollen.
"""

R2 = r"""
**Rechnung 2: DRF gibt jedem Team mindestens seinen festen Anteil.** Wegen $a_{jr}/d_j\le 1$ ist $\sum_j a_{jr}/d_j\le n$ für beide Ressourcen, also $s\ge 1/n$ und
"""
R2_GL = r"$$x_i=\frac{s}{d_i}\ \ge\ \frac{1}{n\,d_i}=x_i^{\mathrm{fest}}.$$"
R2_T = "Gleichheit gilt genau dann, wenn eine Ressource für alle Teams dominant ist (siehe Rechnung 6)."

R3 = r"""
**Rechnung 3: Keine Regel kann alles zugleich.** Verlangt seien (1) *Teilungsanreiz:* jedes Team bekommt mindestens seinen festen Anteil, (2) *Pareto:* nichts bleibt liegen, was noch jemandem hilft, (3) *Ressourcenmonotonie:* Nachrüsten schadet
niemandem. Gegeben seien zwei Teams, $A$ mit $a_1>a_2$ (Prozessor dominant) und $B$ mit $b_2>b_1$ (Speicher dominant); ihre festen Anteile sind $1/(2a_1)$ und $1/(2b_2)$ Aufträge.

*Mehr Speicher.* Wächst der Speicher um mindestens $b_2/b_1$, wird für beide der Prozessor dominant. Dann ist der Prozessor bei jeder Pareto-Zuteilung voll (sonst wäre auch Speicher frei), und mit (1) bleibt nur
"""
R3_GL1 = r"$$x_A=\frac{1}{2a_1},\qquad x_B=\frac{1}{2b_1}.$$"
R3_T1 = r"""
*Mehr Prozessor.* Wächst der Prozessor um mindestens $a_1/a_2$, wird für beide der Speicher dominant, und es bleibt nur
"""
R3_GL2 = r"$$x_A=\frac{1}{2a_2},\qquad x_B=\frac{1}{2b_2}.$$"
R3_T2 = r"""
*Der kleine Pool.* Nach (3) darf die Zuteilung im ursprünglichen Pool in beiden Aufträgen nicht über dem Minimum dieser beiden Werte liegen. Das ist wegen $a_1>a_2$ und $b_2>b_1$ genau der feste Anteil:
"""
R3_GL3 = r"$$x_A\le\min\Bigl(\frac{1}{2a_1},\frac{1}{2a_2}\Bigr)=\frac{1}{2a_1},\qquad x_B\le\min\Bigl(\frac{1}{2b_1},\frac{1}{2b_2}\Bigr)=\frac{1}{2b_2}.$$"
R3_T3 = r"""
Mit (1) sind es genau die festen Anteile. Dann belegt die Zuteilung vom Prozessor nur $\tfrac12+\tfrac{b_1}{2b_2}<1$ und vom Speicher nur $\tfrac{a_2}{2a_1}+\tfrac12<1$: Es bleibt von beidem etwas frei, und ein Team könnte mehr bekommen.
Das widerspricht (2). *Also gibt es keine Regel mit allen drei Eigenschaften* (gerechnet für dieses Modell mit zwei Ressourcen und zwei Teams; für mehr Teams ist es hier nicht ausgeführt; bekannt als Satz 6 bei Ghodsi u. a., NSDI 2011).
"""

R4 = r"""
**Rechnung 4: Wie viel kann ein Team unter DRF höchstens verlieren, wenn eine Ressource um den Faktor $f\ge 1$ wächst?** Mit $u_j,v_j$ aus der Lesehilfe ist $s=1/\max(L_1,L_2)$, $L_1=\sum_j u_j$, $L_2=\sum_j v_j$. Wächst der Prozessor um $f$
(für den Speicher ist es symmetrisch), schreibt man $\theta_j=a_{j2}/a_{j1}$; dann ist $u_j=\min(1,1/\theta_j)$, $v_j=\min(1,\theta_j)$ und nach dem Wachsen $\theta_j\to f\theta_j$. Die Summen ändern sich so: $L_1'\le L_1$, denn $u_j$ wird
kleiner oder bleibt; und $v_j$ wächst nur bei Teams mit $\theta_j<1$ (Prozessor dominant), und zwar um höchstens $1-1/f$. Von diesen Teams hat jedes $u_j=1$, ihre Zahl ist also höchstens $L_1$:
"""
R4_GL1 = r"$$L_2'\ \le\ L_2+\Bigl(1-\frac1f\Bigr)L_1\ \le\ \Bigl(2-\frac1f\Bigr)\max(L_1,L_2).$$"
R4_T1 = r"""
Damit ist $\max(L'_1,L'_2)\le(2-1/f)\max(L_1,L_2)$, also $s'/s\ge f/(2f-1)$. Ein Team läuft mit $x_i=s/d_i$; die Anteile werden nur kleiner, $d_i'\le d_i$, also ist $x_i'/x_i=(s'/s)(d_i/d_i')\ge s'/s$:
"""
R4_GL2 = r"$$\frac{x_i'}{x_i}\ \ge\ \frac{f}{2f-1}\qquad\Longleftrightarrow\qquad \text{Verlust}\ \le\ \frac{f-1}{2f-1}<\frac12.$$"
R4_T2 = ("Die Schranke ist fast erreichbar: Mit vielen speicherlastigen Teams und passend vielen Teams mit fast keinem Speicherbedarf (Konstruktion im Code, `konstruktion_schranke`) "
         "kommt der größte Verlust nahe an die Schranke. Die Tabelle rechnet die Konstruktion hier live:")

R5 = r"""
**Rechnung 5: Wann verliert unter DRF niemand?** Wachsen beide Ressourcen, $k_1,k_2\ge 1$, setze $\ell=\min(k_1,k_2)$ und $h=\max(k_1,k_2)$. Wachsen beide um $\ell$, bleiben $u_j,v_j$ und damit $s$ gleich, aber alle $d_i$ werden durch $\ell$
geteilt: Jedes Team bekommt $\ell$-mal so viele Aufträge. Danach wächst eine Ressource um $f=h/\ell$, und Rechnung 4 gibt den Faktor $f/(2f-1)$. Zusammen ist der Faktor jedes Teams mindestens
"""
R5_GL = r"$$\frac{x_i'}{x_i}\ \ge\ \ell\cdot\frac{h/\ell}{2h/\ell-1}=\frac{\ell\,h}{2h-\ell},\qquad \frac{\ell\,h}{2h-\ell}\ge 1\ \Longleftrightarrow\ \ell\ \ge\ \frac{2h}{h+1}.$$"
R5_T = ("Ist die Bedingung rechts erfüllt, verliert unter DRF *kein* Team, gleich welche Teams es gibt. Beispiel: +25 % Kerne und +50 % Speicher ($\\ell=1{,}25$, $h=1{,}5$, Schwelle $1{,}2$): erfüllt. "
        "Wächst nur eine Ressource ($\\ell=1$), ist die Bedingung nur für $h=1$ erfüllt; dann ist ein Verlust möglich.")

R6 = r"""
**Rechnung 6: Alle Teams haben dieselbe dominante Ressource.** Ist für alle $i$ die Ressource 1 dominant ($d_i=a_{i1}$), so ist $\sum_i a_{i1}/d_i=n$, $s=1/n$ und
"""
R6_GL = r"$$x_i^{\mathrm{DRF}}=\frac{1}{n\,a_{i1}}=x_i^{\mathrm{fest}}.$$"
R6_T = r"""
Proportionale Fairness gibt dasselbe: Maximiert man $\sum_i\ln x_i$ unter der Prozessorgrenze allein, ist $x_i=1/(n\,a_{i1})$, und die Speichergrenze ist wegen $a_{i2}\le a_{i1}$ nicht verletzt. Der Speicher ist dann mit $\sum_i a_{i2}/(n\,a_{i1})\le 1$ höchstens voll (genau voll nur, wenn alle Teams $a_{i2}=a_{i1}$ haben),
und beide Regeln fallen mit den festen Anteilen zusammen.
"""

R7 = r"""
**Rechnung 7: Proportionale Fairness ändert sich nicht, wenn die freie Ressource wächst.** Ist unter proportionaler Fairness eine Ressource nicht voll (ihr Preis ist 0), dann ist $x$ schon das Maximum von $\sum_i\ln x_i$ unter der Grenze der anderen
Ressource allein (Bedingungen erster Ordnung mit Multiplikator 0). Ein größerer Pool der freien Ressource enthält $x$ weiter und liegt in dieser größeren Menge; also bleibt $x$ das Maximum:
"""
R7_GL = r"$$x(P_1,P_2')=x(P_1,P_2)\quad\text{für } P_2'\ge P_2,\ \text{wenn der Speicher bei } P_2 \text{ nicht voll ist.}$$"

OFFEN = """
**Was dieser Teil nicht zeigt.** Keine Gewichte der Teams, keine Aufträge, die kommen und gehen, keine Platzierung auf einzelnen Servern, nur zwei Ressourcen, nur ein lügendes Team zugleich und kein Gleichgewicht
mehrerer Lügner. Für proportionale Fairness mit Obergrenzen und für die maximale Auslastung mit Obergrenzen ist nichts gerechnet. Dass DRF unter den Regeln mit gleich hohem Maß ausgerechnet das Maß $d_i$ nimmt,
begründen Ghodsi u. a. (NSDI 2011) damit, dass DRF unter den von ihnen betrachteten Regeln als einzige Teilungsanreiz, Strategiesicherheit, Neidfreiheit und Pareto-Effizienz zugleich erfüllt.
"""


def bloecke():
    """Die Abschnitte in Anzeigereihenfolge als Liste von (Art, Text); Art: 'md' (Markdown), 'tabelle_schranke' (Platzhalter für die Live-Tabelle)."""
    return [
        ("md", MODELL), ("md", MODELL_GL), ("md", FEST_TEXT), ("md", FEST_GL), ("md", GLEICH_TEXT), ("md", GLEICH_GL), ("md", PF_TEXT), ("md", PF_GL),
        ("md", R1), ("md", R1_NEID), ("md", R1_NEID_GL), ("md", R1_NEID_T), ("md", R1_LUEGE), ("md", R1_LUEGE_GL), ("md", R1_LUEGE_T), ("md", R1_ABGANG),
        ("md", R1_NACH), ("md", R1_NACH_GL), ("md", R1_NACH_T),
        ("md", R2), ("md", R2_GL), ("md", R2_T),
        ("md", R3), ("md", R3_GL1), ("md", R3_T1), ("md", R3_GL2), ("md", R3_T2), ("md", R3_GL3), ("md", R3_T3),
        ("md", R4), ("md", R4_GL1), ("md", R4_T1), ("md", R4_GL2), ("md", R4_T2), ("tabelle_schranke", ""),
        ("md", R5), ("md", R5_GL), ("md", R5_T),
        ("md", R6), ("md", R6_GL), ("md", R6_T),
        ("md", R7), ("md", R7_GL),
        ("md", OFFEN),
    ]
