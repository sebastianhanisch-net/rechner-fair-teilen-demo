# Zwei Teams, ein Server-Pool: Wer bekommt wie viel? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-rechner-fair-teilen-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Ein erfundener Online-Dienst betreibt einen gemeinsamen Server-Pool (100 Kerne, 400 GB Speicher) für mehrere Teams. Jeder Auftrag eines Teams braucht Kerne und Speicher in einem festen Verhältnis, und die Teams brauchen sie in verschiedenen Verhältnissen. Die Demo vergleicht sieben Regeln, den Pool aufzuteilen (feste Anteile, vier Regeln mit gleich hohem Maß: nur Speicher, nur Prozessor, Asset Fairness und Dominant Resource Fairness, dazu proportionale Fairness und maximale Auslastung), und stellt drei Fragen: Wer bekommt wie viel? Was ändert Nachrüsten? Und was bringt eine falsche Angabe?

**Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden.**

## Warum dieses Problem

Zwei Teams teilen sich einen Pool. Team 1 startet rechenlastige Aufträge (10 Kerne, 8 GB), Team 2 speicherlastige (5 Kerne, 40 GB). Jedem die Hälfte von allem zu geben (feste Anteile) ist einfach, lässt aber Ressourcen liegen. Teilt man nur nach einer Ressource, kann ein Team unter seinen festen Anteil fallen. Dominant Resource Fairness (DRF) und die proportionale Fairness vermeiden das; dafür zeigen sie überraschende Nebenwirkungen: Mehr Speicher im Pool kann ein Team Aufträge kosten, und unter proportionaler Fairness kann sich eine falsche Angabe des Bedarfs lohnen. Die Demo macht diese Nebenwirkungen an Zahlen sichtbar und zählt, wie oft sie in Zufallsfällen vorkommen.

Dominant Resource Fairness (DRF) stammt von Ghodsi u. a. ([NSDI 2011](https://www.usenix.org/legacy/event/nsdi11/tech/full_papers/Ghodsi.pdf)). Dort steht für DRF, dass jedes Team mindestens seinen festen Anteil bekommt (*sharing incentive*, Satz 10), keines ein anderes beneidet (Satz 11), falsche Angaben nichts bringen (Satz 12), nichts Nützliches liegen bleibt (Satz 9) und der Abgang eines Teams keinem schadet (Satz 14, bei Bedarf an jeder Ressource), außerdem dass keine Regel Teilungsanreiz, Pareto-Effizienz und Ressourcenmonotonie zugleich erfüllt (Satz 6). Die Rechnungen im Formel-Teil sind eigene Herleitungen für genau dieses Modell und beanspruchen keine Neuheit.

Zur Praxis: Die Voreinstellung des Hadoop Fair Schedulers teilt nur nach Speicher, DRF ist dort wählbar ([Fair Scheduler 3.4.0](https://hadoop.apache.org/docs/r3.4.0/hadoop-yarn/hadoop-yarn-site/FairScheduler.html)). Die Demo bildet den Scheduler nicht nach.

**Nachbar-Demos.** Die proportionale Fairness ist dasselbe Gleichgewichtskonzept wie im Markt der Demo [`fisher-markt-demo`](https://github.com/sebastian-hanisch/fisher-markt-demo), dort mit linearen Nutzen und beliebigen Budgets, hier mit gleichen Budgets und ergänzenden Gütern. Dort ersetzen sich die Güter (lineare Nutzen), und es geht um Verfahren, die Preise zu finden; hier ergänzen sich Kerne und Speicher (feste Auftragsform), und der Preis folgt aus einer Gleichung. Titel, Reiter und Fragen sind verschieden gewählt. [`maschinen-umziehen-demo`](https://github.com/sebastianhanisch-net/maschinen-umziehen-demo) zeigt dieselbe Kulisse mit unteilbaren virtuellen Maschinen auf vielen Servern; hier gibt es nur einen Pool und Anteile, keine Platzierung. `vektor-packen-demo` packt Aufträge in Behälter.

## Modell

* **Ein Pool, zwei Ressourcen:** 100 Kerne und 400 GB. Ein Auftrag von Team i braucht den Anteil a<sub>ir</sub> des Pools von Ressource r (Kerne bzw. GB je Auftrag geteilt durch die Poolgröße).
* **Feste Auftragsform (Leontief-Bedarf):** Ein Auftrag braucht beide Ressourcen im festen Verhältnis; mehr von nur einer Ressource nützt nichts. Aufträge sind teilbar, der Bedarf ist unbegrenzt (Ausnahme: die Obergrenze je Team im Reiter „Aufteilung“).
* **Zähleinheit:** x<sub>i</sub> ist die Zahl der gleichzeitig laufenden Aufträge von Team i, nicht ganzzahlig gerundet. Ein Verlust ist die relative Abnahme von x<sub>i</sub>.
* **Regler:** 2 oder 3 eigene Teams (1 bis 10 Kerne und 1 bis 40 GB je Auftrag) oder 2 bis 20 zufällige Teams; Nachrüsten von bis zu 50 Kernen und 400 GB; ein Team, das geht; die Angabe eines Teams zu seinem Speicherbedarf.
* **Formeln:** Der Expander „📐 Mathematische Formulierung“ in der App enthält das Modell, die Regeln und die Rechnungen 1 bis 7 (jede mit Lesehilfe).

## Methodik

* **Regeln mit gleich hohem Maß:** Jedes Team bekommt ein Maß je Auftrag (nur Speicher, nur Prozessor, Summe beider Anteile oder der größere Anteil, bei DRF der „dominante Anteil“); alle Teams belegen gleich viel davon, bis eine Ressource voll ist: x<sub>i</sub>·w<sub>i</sub> = s.
* **Proportionale Fairness:** Maximiert die Summe der Logarithmen der Aufträge. Als Markt: Jedes Team hat das Budget 1/n, der Prozessor kostet p, der Speicher 1 − p; der Preis folgt aus einer Nullstellensuche (Halbieren) mit den Randfällen p = 0 und p = 1. Die Gegenprobe im Expander „🔧 Wie wir das erreichen – vollständiger Methodenvergleich“ prüft die Zuteilung dreifach (Definition, Ausgaben, Dualität).
* **Maximale Auslastung:** über die Ecken des Zulässigkeitsbereichs.
* **Obergrenzen:** Gleich hohes Maß mit Obergrenzen füllt Reste auf („scheidet aus, übrige füllen weiter“); mit Obergrenzen sind nur die Regeln mit gleich hohem Maß und die festen Anteile gerechnet.
* **Bestandsschutz** (nur DRF): jedes Team behält mindestens seine alten Aufträge, der Rest wird nach DRF verteilt.
* **Falsche Angaben:** Ein Team meldet einen anderen Speicherbedarf, die wahren Aufträge sind das Minimum über beide Ressourcen. Für die Regeln dieser Demo zählt nur das Verhältnis der gemeldeten Maße; die Suche läuft deshalb über einen Winkel (361 Werte, fünfmal verfeinert auf 41 Werte) und ist ein eindimensionales Raster, kein Beweis des Optimums.
* **Zufallsfälle:** eigener ganzzahliger SplitMix64 (`rft_rng.py`), nie Python-`hash()`; gleiche Zufalls-Seeds sollen auf jeder Plattform dieselben Fälle geben (nachgerechnet unter Windows; auf Linux prüft es die CI der Demo). Die Häufigkeiten stehen in gefrorenen Tabellen (`rft_tab_regeln.json`, `rft_tab_luege.json`, vorgerechnet mit `tools/rft_make_tables.py`, `--check` rechnet nach und vergleicht) mit Roh-Zählungen je Zelle; Anteile entstehen erst beim Lesen. Zählt „jemand verliert“, gilt die Schwelle von mehr als 1 %.
* **Live-Rechnung:** Ziel unter etwa zwei Sekunden je Eingabe (Zwischenspeicher; von den Reitern rechnet nur der gewählte, die Kernfragen rechnen immer, sind aber billig); der Rechenanteil (Teilung, Nachrüsten, falsche Angabe mit Kurve, Abgang für 3, 10 und 20 Teams) lag in einer Messung bei 0,04 bis 0,06 Sekunden ohne Zwischenspeicher, Seitenaufbau und Darstellung sind darin nicht enthalten. Die Zufallsfälle werden nicht live gerechnet.

## Befunde (gemessen, keine Behauptungen)

Alle Handbeispiele sind exakt gerechnet (Brüche), alle Häufigkeiten sind **Zählungen auf dem eigenen Zufallserzeuger** mit der Zahl der Fälle als Bezugsmenge. Sie hängen an diesem Erzeuger (Teamzahl, Auftragsform, Anteil prozessorlastiger Teams) und sind **keine Häufigkeiten für Rechenzentren**; die Spanne über andere Erzeuger steht unten. Die Zahlen der Befunde haben einen Test (Tabelle „Zahl → Test“); ausgenommen sind die Laufzeitangaben (Messung dieser README, nicht im Test).

### Handbeispiele

Team 1 (10 Kerne, 8 GB) und Team 2 (5 Kerne, 40 GB), Pool 100 Kerne und 400 GB, Aufträge je Team gleichzeitig:

| Regel | Team 1 | Team 2 |
|---|---|---|
| Feste Anteile | 5,00 | 5,00 |
| DRF | 6,67 | 6,67 |
| Nur Speicher fair | 9,09 | 1,82 |
| Nur Prozessor fair | 4,55 | 9,09 |
| Asset Fairness | 7,14 | 5,71 |
| Proportionale Fairness (und maximale Auslastung) | 5,56 | 8,89 |

* DRF belegt den Prozessor zu 100 % und den Speicher zu 80 %; proportionale Fairness belegt beide ganz. Unter nur Speicher fair und unter nur Prozessor fair liegt je ein Team unter seinem festen Anteil, bei Asset Fairness keines.
* **Gegenfall** (Team 2 mit 8 Kernen und 20 GB): DRF, proportionale Fairness und feste Anteile geben beide 5,00 und 6,25 Aufträge; 58,75 % des Speichers bleiben frei. Mit der Obergrenze von 3 Aufträgen für Team 1 gibt DRF Team 2 den Rest: 8,75 statt 6,25 Aufträge (+40 %).
* **Speicher verdoppeln** (+400 GB): Unter DRF läuft Team 1 danach mit 5,00 statt 6,67 Aufträgen (−25 %), Team 2 mit 10,00; unter proportionaler Fairness fällt Team 1 von 5,56 auf 5,00 (−10 %). Mit +200 GB: DRF −14,3 % für Team 1 (+28,6 % für Team 2), proportionale Fairness −10 %. Mit +200 GB und Bestandsschutz behält Team 1 seine 6,67, Team 2 liegt mit 6,67 Aufträgen um 11,1 % des neuen festen Anteils (7,50) darunter.
* **Größter Verlust unter DRF** (Rechnung 4): Wächst eine Ressource um den Faktor f, verliert ein Team höchstens (f − 1) / (2f − 1): 8,33 % bei f = 1,1; 25 % bei 1,5; 33,33 % bei 2; 42,86 % bei 4. Die Konstruktion mit 12, 4, 3 und 7 Teams erreicht diese Werte auf relativ 10<sup>−4</sup> und überschreitet sie nie.
* **Server dazu** (Rechnung 5, +25 % Kerne, +50 % Speicher, also +25 Kerne und +200 GB): Der garantierte Faktor je Team unter DRF ist 1,071, also verliert niemand; im Beispiel gewinnen beide (6,67 → 7,81 und 6,67 → 9,38). Die Bedingung ist hinreichend. Knapp außerhalb von ihr ist ein Verlust möglich (siehe „Hinreichend“ unter „Ehrliche Grenzen“).
* **Unmöglichkeit** (Rechnung 3, Beispiel oben): Wächst der Speicher mindestens um den Faktor 2, bleibt nur die Zuteilung 5 und 10 Aufträge; wächst der Prozessor mindestens um den Faktor 5, nur 25 und 5. Im ursprünglichen Pool dürfte deshalb keines der Teams mehr als 5 und 5 Aufträge bekommen, wenn Nachrüsten nie schaden soll; das sind die festen Anteile, und 25 % des Prozessors und 40 % des Speichers bleiben frei. Feste Mindestanteile, nichts liegen lassen und „Nachrüsten schadet nie“ gehen also nicht zusammen.
* **Ein Team geht:** Teams (4 Kerne, 40 GB), (8 Kerne, 20 GB), (10 Kerne, 4 GB). Geht Team 3, fällt Team 1 unter proportionaler Fairness von 7,50 auf 5,00 Aufträge (−33,3 %), obwohl sich der Pool nicht ändert; unter DRF verliert niemand.
* **Falsche Angabe:** Team 1 (10 Kerne, 8 GB) und Team 2 (8 Kerne, 40 GB); ehrlich gibt proportionale Fairness 5,00 und 6,25. Meldet Team 1 genau 100/3 GB (33⅓ GB) bei Kenntnis der Angabe des anderen Teams, bekommt es 6 statt 5 Aufträge (+20 %), und Team 2 bekommt 5. Die Angabe 33,5 GB (Voreinstellung) gibt +19,4 %. Das Fenster, in dem sich eine Übertreibung lohnt, liegt zwischen 30 und 40 GB (bei Meldungen über den wahren 8 GB hinaus ist der Gewinn unterhalb von 30 GB und bei 40 GB 0, oberhalb von 40 GB ein Verlust: −11,1 % bei 45 GB). Unter DRF und den Regeln mit gleich hohem Maß fand die Suche in allen Fällen keine lohnende Angabe.

### Häufigkeiten in Zufallsfällen (gefroren, vorgerechnet)

**Speicher ×1,5, mehr als 1 % Verlust für mindestens ein Team** (Grundmischung: 3 Auftragsformen × 2 Anteile prozessorlastiger Teams × 5 Teamzahlen × 200 Fälle = 6000 Fälle):

| Teams | Fälle | DRF | Proportionale Fairness |
|---|---|---|---|
| 2 | 1200 | 31,2 % | 28,9 % |
| 3 | 1200 | 42,7 % | 42,2 % |
| 5 | 1200 | 58,6 % | 48,3 % |
| 10 | 1200 | 75,2 % | 59,8 % |
| 20 | 1200 | 82,4 % | 67,0 % |
| alle | 6000 | 58,0 % | 49,2 % |

Bei 20 Teams und Speicher ×2 sind es 87,6 % (DRF) und 67,2 % (proportionale Fairness). Asset Fairness: 65,5 % (3932 von 6000); feste Anteile und nur Speicher fair: 0. Der größte beobachtete Verlust unter DRF bei ×1,5 ist 16,6 % (Schranke 25 %), bei ×2 26,8 % (Schranke 33,3 %); unter proportionaler Fairness bei ×1,5 bis zu 68,3 %.

**Andere Erzeuger** (Speicher ×1,5, Zahl der Fälle in Klammern, Anteil mit mehr als 1 % Verlust für DRF / proportionale Fairness):

| Erzeuger | DRF | Proportionale Fairness |
|---|---|---|
| Grundmischung auf anderen Zufalls-Seeds (3000) | 57 % | 48 % |
| 90 % der Teams prozessorlastig (1500) | 33 % | 15 % |
| nur gegensätzliche Teams (500) | 45 % | 81 % |
| Verhältnis log-gleichverteilt (3000) | 43 % | 74 % |
| nur fünf feste Auftragstypen (3000) | 49 % | 73 % |

Die Reihenfolge der beiden Regeln kehrt sich also mit dem Erzeuger um; eine einzelne Zahl nennt weder die Demo noch diese README als „die“ Häufigkeit.

**Unter dem festen Anteil** (Zahl der Fälle, in denen mindestens ein Team darunter liegt, von 6000): feste Anteile, DRF und proportionale Fairness 0; nur Speicher fair 5114 (85,2 %); nur Prozessor fair 3379 (56,3 %); Asset Fairness 3696 (61,6 %); maximale Auslastung 5743 (95,7 %). Neid zwischen Teams kommt nur bei der maximalen Auslastung vor (5743 von 6000); sie lässt im Mittel 61,9 % der Teams ganz leer ausgehen.

**Mittlere Auslastung** (Mittel der beiden belegten Anteile, 6000 Fälle): feste Anteile 75,1 %, nur Speicher 76,5 %, nur Prozessor 79,9 %, Asset 84,8 %, DRF 85,6 %, proportionale Fairness 91,8 %, maximale Auslastung 95,3 %.

**Ein Team geht** (mehr als 1 % Verlust eines verbleibenden Teams, 6000 Fälle): proportionale Fairness 1096 (18,3 %; bei 2 Teams nie, bei 10 Teams 29,7 %, bei 20 Teams 33,4 %); DRF, Asset und feste Anteile 0.

**Zustand vor dem Nachrüsten** (Speicher ×1,5, Verlust über 1 %): Ist der Speicher unter DRF vorher nicht voll, verlieren 66 % von 4187 Fällen; ist der Prozessor nicht voll, 39 % von 1813. Unter proportionaler Fairness verlor in keinem der 2621 Fälle mit freiem Speicher jemand (Rechnung 7). Haben alle Teams dieselbe dominante Ressource, verlor in 1454 Fällen unter beiden Regeln niemand (Rechnung 6); sind beide Ressourcen unter proportionaler Fairness voll (2493 Fälle), verlieren 98,8 %.

**Server kommt dazu** (je 3000 Fälle, Verlust über 1 %; größter Verlust in Klammern):

| Zuwachs | DRF | Proportionale Fairness |
|---|---|---|
| +25 % Kerne, +25 % Speicher | 0 | 0 |
| +25 % Kerne, +30 % Speicher | 0 | 24 (0,8 %; höchstens 11,1 %) |
| +25 % Kerne, +50 % Speicher | 0 | 172 (höchstens 36,9 %) |
| +25 % Kerne, +75 % Speicher | 0 | 303 (höchstens 43,5 %) |
| +10 % Kerne, +50 % Speicher | 48 (höchstens 6,9 %) | 744 (höchstens 48,6 %) |
| +0 % Kerne, +25 % Speicher | 1534 (51,1 %; höchstens 12,5 %) | 1454 (48,5 %; höchstens 49,5 %) |
| +25 % Kerne, +0 % Speicher | 1141 (höchstens 12,8 %) | 1736 (höchstens 55,6 %) |

**Bestandsschutz** (DRF, Speicher ×f, je 3000 Fälle): Ohne Schutz verlieren bei ×1,1 1009 Fälle, bei ×1,5 1724, bei ×2 1850 (mehr als 1 %). Mit Schutz liegt danach mindestens ein Team unter dem neuen festen Anteil in 667, 1626 und 1834 Fällen; der Rückstand ist im Median 4,2 %, 16,4 % und 23,3 % (größter 8,4 %, 31,6 %, 48,6 %). Der Schutz hält also die alten Aufträge, kann aber die Zusage des neuen festen Anteils brechen (in 667, 1626 und 1834 von je 3000 Fällen, also in 22 bis 61 %; der alte feste Anteil bleibt gehalten).

**Obergrenzen** (je Team Obergrenze = u × fester Anteil, u gleichverteilt, 3000 Fälle, Speicher ×1,5): u in [0,2; 1]: 0 Fälle mit Verlust über 1 %; [0,5; 2]: 671; [1; 4]: 1641; ohne wirksame Obergrenze: 1766. Bei u in [0,5; 2] belegt DRF mit Obergrenze in 433 von 703 Fällen mit derselben dominanten Ressource aller Teams mehr als die festen Anteile mit derselben Obergrenze (Median +3,5 % der belegten Anteile); bei gemischten Schwerpunkten (2297 Fälle) im Median +20,4 %.

**Ganze Aufträge** (DRF Auftrag für Auftrag, Speicher ×1,5, 600 Fälle je Zeile, jemand verliert mindestens einen ganzen Auftrag): Aufträge von 1 % bis 10 % des Pools: 151 bei 2 Teams, 329 bei 5 Teams; von 5 % bis 25 %: 83 und 233.

### Falsche Angaben in Zufallsfällen

**Mit Kenntnis aller anderen Angaben** (Zahl der Fälle mit lohnender Angabe, die die Suche fand, mehr als 0,1 % Gewinn für mindestens ein Team, von 360 Fällen je Teamzahl, proportionale Fairness; die Zahlen sind Untergrenzen, siehe „Ehrliche Grenzen“): 2 Teams mindestens 160 (44,4 %); 3 Teams mindestens 185 (51,4 %); 4 Teams mindestens 162 (45,0 %); 5 Teams mindestens 142 (39,4 %); 10 Teams mindestens 70 (19,4 %); 20 Teams mindestens 33 (9,2 %). Der größte gefundene Gewinn ist 48,4 % (3 Teams); bei 2 Teams beträgt der Gewinn der Gewinner im Median 10,7 %. Unter DRF, nur Speicher, nur Prozessor und Asset Fairness: **0 Fälle in jeder Zeile**.

**Ohne Kenntnis der anderen** (blind übertreiben, λ je Teamzahl auf anderen Zufalls-Seeds gewählt, auf getrennten Zufalls-Seeds bewertet, je 600 Fälle):

| Teams | λ | mittlerer Gewinn (± zwei Standardfehler) | gewinnt / verliert (mehr als 0,1 %) | schlechtester Fall |
|---|---|---|---|---|
| 2 | 0,30 | +0,518 % ± 0,301 % | 19,2 % / 11,7 % | −21,8 % |
| 3 | 0,01 | −0,005 % ± 0,012 % | 11,0 % / 13,7 % | −1,3 % |
| 4 | 0,01 | −0,054 % ± 0,017 % | 8,8 % / 21,5 % | −2,3 % |
| 5 | 0,01 | −0,097 % ± 0,020 % | 5,3 % / 28,5 % | −2,6 % |
| 10 | 0,01 | −0,217 % ± 0,036 % | 1,0 % / 41,0 % | −4,2 % |
| 20 | 0,01 | −0,308 % ± 0,047 % | 0,0 % / 47,0 % | −4,8 % |

Nur zu zweit gibt es einen kleinen mittleren Gewinn bei großer Streuung. Ab drei Teams wählte die Abstimmung den kleinsten Wert des Rasters (λ = 0,01, am Rand): Das Raster fand keine blinde Übertreibung mit Gewinn; bei drei Teams ist der Mittelwert von 0 nicht zu unterscheiden, ab vier Teams liegt er darunter. Das gilt für diesen Erzeuger und das elfstufige λ-Raster; der Gewinn zu zweit liegt nur knapp außerhalb des Bandes von zwei Standardfehlern und ist nicht für die Wahl unter elf λ-Werten korrigiert (Auswahl und Bewertung auf getrennten Zufalls-Seeds). Wer stattdessen blind einen ausgeglichenen Bedarf behauptet (λ = 1), gewinnt bei 2 Teams in 0 von 600 Fällen und verliert in 178 (Mittel −8,7 %).

### Eigenschaftstabelle

Für jede Regel und jede Eigenschaft (mindestens der feste Anteil, nichts Nützliches bleibt liegen, neidfrei, Lügen lohnt nie, Abgang eines Teams schadet nie, Nachrüsten schadet nie) zeigt der Reiter „Was jede Regel aufgibt“ ✓ oder ✗. Jedes ✓ hat in den Tests keine Verletzung in mehreren Tausend Zufallsfällen; für viele steht eine Rechnung im Formel-Teil, bei proportionaler Fairness teils nur das Marktargument, nicht zu jedem ✓ gibt es eine eigene Rechnung. Jedes ✗ hat mindestens ein Gegenbeispiel. Keine Regel hat alle sechs Haken.

## Befunde und Korrekturen gegenüber der ersten Rechnung

* **Zufallserzeuger:** Die erste Rechnung benutzte `numpy.random.default_rng`; die Demo benutzt SplitMix64, damit gleiche Zufalls-Seeds auf jeder Plattform dieselben Fälle geben. Die Häufigkeiten verschieben sich dadurch etwas gegenüber der ersten Rechnung (Größenordnung gleich); deshalb steht jede Häufigkeit mit der Zahl der Fälle und als Teil einer Spanne über Erzeuger.
* **Blind übertreiben:** Die erste Rechnung ging davon aus, dass blindes Übertreiben nur zu zweit lohnt und ab drei Teams verliert. Die neue Messung: Bei drei Teams ist der Mittelwert von 0 nicht zu unterscheiden (−0,005 % ± 0,012 %), ab vier Teams ist er negativ; für n ≥ 3 liegt das gewählte λ am Rand des Rasters. Der Satz in der App und hier lautet entsprechend.
* **Handbeispiel zur falschen Angabe:** bestätigt (33⅓ GB, +20 %), mit dem Fenster zwischen 30 und 40 GB; das dichte Raster im Orakel trifft den Gipfel nicht ganz (Toleranz des Tests: 0,5 Prozentpunkte), die Suche im Code liegt bei diesem Beispiel nicht darunter (für andere Fälle siehe „Ehrliche Grenzen“).
* **Neu gegenüber der ersten Rechnung:** die Tabelle der Obergrenzen und der Bestandsschutz mit Rückstand; „Ein Team geht“ ist ein Teilexperiment im Reiter „Nachrüsten“ und kein eigener Reiter.

## Ehrliche Grenzen

* **Modell:** ein Pool, zwei Ressourcen, teilbare Aufträge, unbegrenzter Bedarf, gleiche Aufträge je Team, keine Gewichte der Teams. Aufträge, die kommen und gehen, rechnet die Demo nicht; die Aussagen gelten für den Augenblick mit fester Teamliste.
* **Häufigkeiten:** Sie hängen am Erzeuger der Zufallsfälle (die Tabelle „Andere Erzeuger“ zeigt 33 % bis 57 % für DRF und 15 % bis 81 % für proportionale Fairness bei Speicher ×1,5) und sind keine Aussage über echte Rechenzentren. Die Teamzahl ändert sie stark (31 % bis 82 % bei DRF).
* **Falsche Angaben:** Nur ein lügendes Team zugleich, kein Gleichgewicht mehrerer Lügner. Die Suche über das Verhältnis ist ein Raster, kein Beweis des besten Berichts; sie stimmt in den Zählungen bis auf einen Fall von 360 mit einem dichten Raster aus einem anderen Verfahren überein; schmale Gewinnfenster nahe der ehrlichen Angabe kann sie übersehen (nächster Punkt). „Unter DRF keine lohnende Angabe“ gilt für die Fälle der Suche und folgt für dieses Modell aus Rechnung 1.
* **Auflösung der Suche (Befund der unabhängigen Prüfung, nicht behoben):** Die Suche `bester_bericht` (Winkelraster mit 361 Werten, Verfeinerung nur um den besten Rasterpunkt) übersieht schmale Gewinnfenster. Ein dichteres Raster (12001 Verhältnisse von 10<sup>−3</sup> bis 10<sup>3</sup>) fand auf denselben Zufallsfällen in 2 von 1800 Paaren aus Fall und Team einen Gewinn, den die Suche nicht fand: bei 2 Teams 0,58 Prozentpunkte, bei 3 Teams 0,69. Deshalb sind die Zählungen der Tabelle „Mit Kenntnis aller anderen Angaben“ Untergrenzen: bei 3 Teams sind es mit dem dichteren Raster 186 statt 185 Fälle von 360, bei 2 Teams ging ein Fall in der Gegenrichtung (Suche 0,108 %, dichtes Raster 0). Auch „größter Gewinn“ und die Mediane dieser Tabelle hängen an der Suche. Das ist ein Näherungsfehler der Suche unter dem Vorbehalt „kein Beweis“, kein Rechenfehler der Regeln; die Zahlen der Tabelle sind nicht neu gerechnet.
* **Eigene Rechnungen:** Die Rechnungen 1 bis 7 sind von Hand durchgerechnet und per Zufallssuche, Brute Force und eine gezielte Suche nach Gegenbeispielen geprüft; ein Dritter hat sie nicht geprüft. Die DRF-Aussagen der Rechnungen 1 und 2 und die Rechnung 3 stehen auch bei Ghodsi u. a. (Sätze 10, 11, 12, 14 und 6). Die zwei Schranken (Rechnung 4 und 5) sind eine Rechnung für dieses Modell, keine Neuheitsaussage.
* **Hinreichend:** Die Bedingung der Rechnung 5 garantiert, dass niemand verliert. Knapp außerhalb von ihr ist ein Verlust möglich: bei +25 % Kernen und +75 % Speicher (garantierter Faktor 0,972) verliert unter DRF ein Team in einer gezielt gebauten Teamliste mit einem prozessorlastigen und drei speicherlastigen Teams 1,6 % (Messung der unabhängigen Prüfung, nicht im Test). In den 3000 Zufallsfällen dieser Zeile trat kein Verlust auf; die Zufallsfälle zeigen also nicht, dass außerhalb der Bedingung nie etwas verloren geht.
* **Ganze Aufträge:** Die Umsetzung „ein Team scheidet aus, wenn sein nächster Auftrag nicht mehr passt, die übrigen füllen weiter“ ist eine Entscheidung dieser Demo und weicht von Ghodsi u. a. ab: Deren Algorithmus 1 beendet die Zuteilung beim ersten Auftrag, der nicht mehr passt.
* **Hadoop:** Nur die Aussage der Dokumentation (Voreinstellung nach Speicher, DRF wählbar) wird genannt; der Scheduler ist nicht nachgebaut.
* **Blinde Übertreibung:** Das Raster für λ hat elf Werte; ein Gewinn bei ≥ 3 Teams unterhalb von λ = 0,01 ist damit weder gezeigt noch ausgeschlossen (er wäre dort vermutlich klein, da λ = 0 keine Wirkung hat; nicht gemessen).

## Zahl → Test

| Zahl oder Aussage | Test |
|---|---|
| Tabelle der Handbeispiele, Brüche, DRF-Belegung 100 % / 80 % | `tests/test_claims.py` (k1, k2), `tests/test_regeln.py` |
| Unter dem festen Anteil im Handbeispiel (nur Speicher, nur Prozessor; nicht Asset) | `tests/test_claims.py` (k3) |
| Gegenfall 5,00 / 6,25, 58,75 % frei; Obergrenze 3: 8,75 (+40 %) | `tests/test_claims.py` (k4, k5) |
| Speicher ×2: −25 % (DRF), −10 % (proportionale Fairness); +200 GB: −14,3 %, +28,6 % | `tests/test_claims.py` (k6, k7) |
| Bestandsschutz im Handbeispiel (11,1 % unter dem neuen festen Anteil) | `tests/test_claims.py` (k8) |
| Schranke (f − 1) / (2f − 1) und Konstruktion mit 12, 4, 3, 7 Teams | `tests/test_claims.py` (k9), `tests/test_oracle_beweise.py` (Rechnung 4) |
| Server +25 Kerne, +200 GB: Faktor 1,071; Bedingung der Rechnung 5 | `tests/test_claims.py` (k10, k11), `tests/test_oracle_beweise.py` (Rechnung 5) |
| Unmöglichkeit: 5 / 10, 25 / 5, 5 / 5, 25 % und 40 % frei | `tests/test_claims.py` (k12), `tests/test_oracle_beweise.py` (Rechnung 3, per Linearem Programm) |
| Ein Team geht: −33,3 % (proportionale Fairness), DRF kein Verlust | `tests/test_claims.py` (k13) |
| Falsche Angabe: +20 % bei 33⅓ GB, +19,4 % bei 33,5 GB, Fenster 30 bis 40 GB | `tests/test_claims.py` (k14), `tests/test_oracle_luege.py` |
| Speicher ×1,5 und ×2 je Teamzahl, größte Verluste | `tests/test_claims.py` (k20, k21, k22) |
| Unter festem Anteil, Neid, Leerlauf, Auslastung | `tests/test_claims.py` (k23, k24, k25) |
| Abgang (6000 Fälle), Zustand vor dem Nachrüsten | `tests/test_claims.py` (k26, k27) |
| Serverzeilen und Schranke der DRF-Verluste | `tests/test_claims.py` (k28, k28b, k29) |
| Andere Erzeuger, Bestandsschutz, ganze Aufträge, Obergrenzen | `tests/test_claims.py` (k30, k31, k32, k33) |
| Falsche Angaben mit Kenntnis: Zählungen je Teamzahl, 0 unter DRF | `tests/test_claims.py` (k40, k41) |
| Blind übertreiben: Zeile für 2 Teams, ab 3 Teams am Rand des Rasters | `tests/test_claims.py` (k42, k43, k44), `tests/test_frozen.py` |
| Gefrorene Tabellen rechnen sich nach (einzelne Zellen exakt; ganz mit `RFT_VOLL=1`) | `tests/test_frozen.py` |
| Eigenschaftstabelle (✓ ohne Verletzung, ✗ mit Gegenbeispiel) | `tests/test_eigenschaften.py` |

## Verifikation

365 Tests (`pytest tests/`; einer davon, die ganze Neurechnung der gefrorenen Tabellen, läuft nur mit `RFT_VOLL=1`).

* **Handbeispiele von Hand:** Jede Regel an den Beispielen in Brüchen (`tests/test_regeln.py`), dazu Formen, Ränder und Randregeln.
* **Orakel gegen einen unabhängigen Rechenweg** (`tests/test_oracle_*.py`, Funktionen aus `rft_regeln` werden geprüft und nur als Eingabe benutzt, etwa als Boden, Obergrenze oder Startwert, nie als Vergleichswert der geprüften Größe): Regeln mit gleich hohem Maß gegen ein Lineares Programm (`scipy.optimize.linprog`) und gegen eine Rastersuche; proportionale Fairness gegen ein anderes Nullstellenverfahren (`brentq`) mit Komplementarität, gegen das Nash-Produkt per `SLSQP` und gegen die Definition (kein zulässiges Bündel verbessert die Summe der relativen Änderungen); maximale Auslastung und Bestandsschutz gegen Lineare Programme; Obergrenzen gegen eine Folge Linearer Programme; ganze Aufträge als Eigenschaften der Folge; falsche Angaben gegen ein dichtes Raster mit `brentq`; die Rechnungen 1 bis 7 per Zufallssuche, Brute Force und gezielter Suche nach Gegenbeispielen.
* **Eigenschaften:** die Eigenschaftstabelle gegen Zufallsfälle (`tests/test_eigenschaften.py`); Zweig-Tests (je zwei Regeln unterscheiden sich irgendwo, die erwarteten Gleichheiten stehen als eigene Tests).
* **Zufall:** SplitMix64 gegen bekannte Anfangswerte aus der Definition (`tests/test_rng.py`).
* **Gefrorene Tabellen:** Aufbau, innere Stimmigkeit und exakte Neuberechnung einzelner Zellen; `tools/rft_make_tables.py --check` rechnet beide Dateien ganz nach.
* **Oberfläche:** AppTest über alle acht Voreinstellungen und vier Reiter, alle Regeln, beide Modi, Randwerte der Regler, 20 Teams und ungültige Adressparameter; Footer-Test, Laufzeit-Importe, Layout (Schnellstart oben, fester Kopf), Zustand ausgeblendeter Regler; PDF nur nach Klick.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Seitenleiste, Ergebnis, Kernfragen, vier Reiter, Methodenvergleich, Formel-Teil |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt): Streamlit, NumPy, Plotly, fpdf2 |
| `requirements-dev.txt` | Laufzeit plus pytest und SciPy (nur für die Orakel) |
| `rft_regeln.py` | Kern: sieben Regeln, Obergrenzen, Bestandsschutz, ganze Aufträge, Neid, Verlust |
| `rft_constants.py` | Pool, Regler-Grenzen, Farben, Voreinstellungen, Reiter |
| `rft_szenario.py` | Einstellungen, Teams und Zufallsfälle |
| `rft_rng.py` | SplitMix64 (ganzzahlig) |
| `rft_luege.py` | beste Angabe, Wirkung einer Angabe, blinde Übertreibung |
| `rft_markt.py` | Preise, Kosten und Gegenprobe der proportionalen Fairness |
| `rft_beweise.py` | Zahlen zu den Rechnungen 3 bis 5 |
| `rft_formeln.py` | Text des Formel-Teils |
| `rft_evaluation.py` | Kennzahlen und Verdikte (reine Funktionen) |
| `rft_tabellen.py`, `rft_frozen.py` | Rechnung und Lesen der gefrorenen Tabellen |
| `rft_tab_regeln.json`, `rft_tab_luege.json` | gefrorene Roh-Zählungen |
| `tools/rft_make_tables.py` | schreibt und prüft (`--check`) die gefrorenen Tabellen |
| `rft_texts.py` | Texte und Zahlenformat |
| `rft_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `rft_pdf_export.py` | PDF-Export nach Klick |
| `rft_layout.py` | fester Kopf (Stylesheet) |
| `rft_presets.py` | Permalink, Voreinstellungen (Schnellstart in der Seitenleiste), Zufalls-Seed-Button, Zustand ausgeblendeter Regler |
| `tests/` | Handbeispiele, Orakel, Eigenschaften, Claims, gefrorene Tabellen, AppTest, Layout, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Gewichte der Teams** (ein Team zählt doppelt): ändert die Regeln, nicht die Fragen der Demo.
* **Aufträge, die kommen und gehen** (Warteschlangen, Zeitverlauf): würde eine Simulation verlangen; die Demo zeigt den Augenblick mit fester Teamliste.
* **Mehr als zwei Ressourcen:** Die Rechnungen 3 bis 5 sind für zwei Ressourcen hergeleitet.
* **Platzierung auf einzelnen Servern und unteilbare Maschinen:** siehe `maschinen-umziehen-demo`.
* **Gleichgewicht mehrerer Lügner:** Die Demo prüft ein lügendes Team bei ehrlichen anderen.
* **Proportionale Fairness und maximale Auslastung mit Obergrenzen:** nicht gerechnet; die App sagt es.
* **Nachbau des Hadoop Fair Schedulers:** nur die dokumentierte Voreinstellung wird genannt.
* **Verfahren, Marktpreise zu finden** (Dual-Verfahren, Proportional Response): Das zeigt `fisher-markt-demo`; hier folgt der Preis aus einer Nullstellensuche.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die ganze Neurechnung der gefrorenen Tabellen (einige Minuten): `RFT_VOLL=1 pytest tests/test_frozen.py` oder `python tools/rft_make_tables.py --check`.

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zum Thema: [IT-Systeme und Rechenzentren](https://sebastianhanisch.net/it-systeme-rechenzentren-optimierung.html).
