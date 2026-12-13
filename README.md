# Führer und Folger – wenn der Gegenspieler optimal reagiert – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-fuehrer-folger-demo.streamlit.app/)**

Stück 1 der Linie **Bilevel und Interdiktion** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Das Repo gehört zu `github.com/sebastianhanisch-net/fuehrer-folger-demo`; die App-Adresse ist `sebastianhanisch-fuehrer-folger-demo`.
Eine Behörde (der **Führer**) sperrt vorab höchstens k Straßen, eine Spedition (der **Folger**) fährt danach den zeitkürzesten Weg im Rest. Das Beispiel kommt aus Logistik und Verkehr (Gefahrguttransport), alle Daten sind erfunden. Die Demo zählt alle Sperrungen durch; das ist exakt, kostet aber Rechenzeit.
Nachbarn: `stackelberg-demo` (Führer und Folger im Marktspiel) und `maut-demo` (Preise statt Führung) stehen unabhängig daneben.

## Warum dieses Problem

Wer plant, als könnte er Weg **und** Sperrung zugleich wählen, löst die **High-Point-Relaxation**: Sie lässt die Behörde Sperrung und Weg gemeinsam wählen und liefert damit eine untere Schranke für den Wert, den die Behörde wirklich erreichen kann. Die Demo misst zwei Fragen:
**Wie oft ist dieser Wert zu gut?** Und: **Ist der Plan hinter diesem Wert (Sperrungen, die den bevorzugten Weg freilassen) besser als eine zufällige Sperrung?** Die zweite Frage hat nur mit der **Basisrate** eine Antwort: Wenn die meisten Sperrungen Plan-Sperrungen sind, kann „der Plan ist in x % optimal“ kaum etwas anderes zeigen als „eine Sperrung ist in x % optimal“.

## Befunde und Korrekturen gegenüber dem Plan

Der Plan (`PLAN-01-fuehrer-folger.md`) stützte sich auf Vormessungen mit einer anderen Zufallsquelle; diese Demo misst alles mit eigenem Erzeuger neu (Zufalls-Seeds ab 700001). Abweichungen:

* **Der Aufhänger ändert sich.** Geplant war „Plan optimal in einem von vier bis fünf Fällen“. Gemessen: Plan-Sperrungen sind 73,3 bis 94,5 % aller Sperrungen mit genau k Straßen (Basisrate); der Anteil bilevel-optimaler Plan-Sperrungen liegt nur 0,4 bis 4,8 Punkte über dem aller Sperrungen mit genau k Straßen (die Vergleichsmenge enthält die Plan-Sperrungen selbst); gegen die Sperrungen, die den High-Point-Weg treffen, ist der Plan 1,25- bis 5,2-mal so oft optimal. Der Satz „der Plan nennt fast immer eine gute Sperrung unter hunderten“ entfällt: Eine optimale Plan-Sperrung gibt es zwar fast immer (mindestens 96,0 % der Instanzen); das spricht aber nicht für den Plan, weil er 73,3 bis 94,5 % aller Sperrungen mit genau k Straßen umfasst.
* **Gitter 5×5, k = 2:** Plan optimal 29,2 % (Vormessung 27,8 %), verschiedene Optima 14,4 % (Vormessung 16,0 %), Lücke > 0 in 58,0 % (Vormessung 53,2 %). Die ersten beiden Abweichungen liegen bei etwa einem Standardfehler (1,2 und 1,1 Punkte); die Lücke weicht um 4,8 Punkte ab (Standardfehler 1,6 Punkte). Diese Standardfehler gehören zur neuen Messung (n = 1000); der Standardfehler der Vormessung (kleineres n) fehlt, die Abweichung der Differenz ist also im Verhältnis zur Streuung beider Messungen weniger auffällig, als diese Zahlen nahelegen. Die Ursache ist nicht geklärt (andere Instanzen, kleineres n der Vormessung); die Demo nutzt ihre eigene Messung.
* **Zufallsnetz, k = 3:** Der High-Point-Wert liegt in 21,5 % der Instanzen unter dem Optimum, ist also in 78,5 % richtig; der Plan erwartete 82 %. Der Wert gilt für 30 Kanten und Kantenzusammenhang 5 bis 8 über die Instanzen der Tabelle.
* **„63 bis 71 % zu gut“ gilt nur im linearen Mini-Beispiel** (Abschnitt „Ohne Netz“), nicht auf Netzen: dort 21,5 bis 89,0 % je Familie und k (je Zelle n ≥ 100).
* **„Der Folger folgt dem Plan nur zu 17,3 %“** (Vormessung mit 60 Instanzen und anderer Zufallsquelle) ist mit den neuen Zahlen nicht vergleichbar; die Ursache des Unterschieds ist nicht untersucht. In dieser Demo liegt „Plan optimal“ je Familie und k zwischen 19,0 und 66,1 % und ist ohne Basisrate nicht zu lesen.
* **Mittel je Instanz, nicht gepoolt:** Der Anteil optimaler Plan-Sperrungen wird je Instanz berechnet und über Instanzen gemittelt; gepoolt über alle Plan-Sperrungen weicht er bis zu 1,3 Punkte ab, die Verdikte nutzen das Mittel je Instanz.
* **Kein Kopf-an-Kopf der Annahmen im Nullsummenfall:** Hier sind optimistisch und pessimistisch gleich (Konstruktion, im Test nachgewiesen, nicht gemessen).
* **Presets in der Seitenleiste** (DEMO-PLAYBOOK §2) statt im Hauptbereich.

## Modell

Netz mit Straßen e, Fahrzeit c_e (ganzzahlig, 1..cmax) und Gefahrgut-Exposition w_e (1..9, unabhängig von c). Der Führer wählt eine Sperrung X mit |X| ≤ k (k höchstens Kantenzusammenhang − 1, damit die Spedition nie abgeschnitten wird); der Folger fährt einen zeitkürzesten Weg im Restnetz.
**Ziele des Führers:** Gefahrgut (minimiere die Exposition des Folgerwegs), Störung (maximiere sie, Worst Case), Nullsumme (maximiere die Fahrzeit). **Gleichstand** zwischen zeitgleich kürzesten Wegen: *optimistisch* (strong Stackelberg: der Folger wählt den für die Behörde besten) oder *pessimistisch* (weak Stackelberg: den schlechtesten), nie nach Kantenreihenfolge.
Die Bezeichnungen strong/weak Stackelberg für optimistisch/pessimistisch sind in der Literatur üblich, wurden hier aber nur nach Suchtreffern und nicht am Original geprüft. Der Name Stackelberg stammt vom Marktmodell von 1934; die Übertragung auf Optimierung auf zwei Ebenen ist eine spätere Modellierung. Die Formeln stehen im 📐-Expander der App.

**Netzfamilien dieser Demo.** Zahlen verschiedener Familien werden nie unter demselben Namen verglichen; andere Demos der Linie benutzen eigene Netze.

| Familie | Knoten | Sperrbare Straßen | Fahrzeit c | Exposition w | Quelle und Senke | Kantenzusammenhang λ |
|---|---|---|---|---|---|---|
| Umgehung (Handbeispiel) | 4 | 6 | fest 1..4 | fest 1..7 | s und t, direkt | 3 |
| Gitter 5×5 | 25 + s, t | 40 | 1..cmax | 1..9 | s speist die linke Spalte, die rechte Spalte speist t (Zuführungen nicht sperrbar) | 5 |
| Gitter 6×6 | 36 + s, t | 60 | 1..cmax | 1..9 | wie Gitter 5×5 | 6 |
| Gitter 8×8 | 64 + s, t | 112 | 1..cmax | 1..9 | wie Gitter 5×5 | 8 |
| Hub-Netz | 4 Hubs, 8 Terminals + s, t | 22 | Hub–Hub 1..max(1, cmax // 3), Terminal–Hub 1..cmax | 1..9 | s speist 4 Terminals, die anderen 4 speisen t | 7 bis 8 |
| Zufallsnetz | 12 | 30 | 1..cmax | 1..9 | erstes von höchstens 40 Zufallspaaren mit λ ≥ 5, sonst das beste | 5 bis 8 |

λ: Spanne über die Instanzen der Tabellen. Das Handbeispiel hat die Straßen e0 (s–t, 3/7), e1 (s–a, 3/3), e2 (a–t, 1/2), e3 (s–b, 4/1), e4 (b–t, 2/1), e5 (a–b, 1/1) mit Fahrzeit/Exposition.

## Methodik

* **Wahrheit = Vollaufzählung** aller Sperrungen mit höchstens k Straßen. Für alle Sperrungen zugleich läuft ein vektorisiertes Bellman-Ford mit ganzzahligen lexikographischen Gewichten c·10⁴ + w (optimistisch), c·10⁴ − w (pessimistisch) und w (High-Point). Kein Löser, kein MILP, kein Zufall im Verfahren.
* **High-Point-Relaxation** = kleinste Exposition über alle Wege des unversehrten Netzes; **Lücke** = optimistisches Optimum − High-Point-Wert (Einheit Exposition). **Plan-Sperrung** = Sperrung mit genau k Straßen, die einen High-Point-Weg freilässt. **Basisrate** = Anteil der Plan-Sperrungen an allen Sperrungen mit genau k Straßen.
* **Regret** (eigene Kennzahl dieser Demo, kein Literaturbegriff): Mittel über alle optimistisch optimalen Sperrungen von (pessimistischer Wert − pessimistisches Optimum).
* **Zähleinheiten:** „Anteil der Instanzen“ (Zufallsnetze je Zelle); „Plan optimal“ und „alle optimal“ sind Mittel je Instanz über den Anteil der Sperrungen mit genau k Straßen, deren optimistischer Wert das Optimum ist. Nie vermischt.
* **Zufalls-Seeds:** Tabellen ab 700001, lineares Beispiel ab 200001, live nachgerechnete Experimente 100000 bis 100099; SplitMix64 aus einer unveränderten Kopie der Vorlage.
* **Live-Grenze:** höchstens 40 000 Sperrungen je Instanz (Gitter 5×5 und 6×6 bis k = 3, Gitter 8×8 bis k = 2, Hub- und Zufallsnetz bis k = 4). Größere Fälle bietet die App nicht an; die Tabellen decken sie ab, wo sie gerechnet wurden. Rechenzeiten sind nicht gemessen (Cloud), nur lokal grob unter einer Sekunde.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Ziel Gefahrgut, optimistisch, Fahrzeiten 1..9, Exposition 1..9, Gitter 5×5 mit 40 Kanten, n = 1000 Instanzen (Zufalls-Seeds ab 700001). Jede Zeile steht in `data/fgf_tables.json` und wird in `tests/test_claims.py` gegen die Datei geprüft; `python tools/fgf_make_tables.py --check` rechnet sie neu.

| k | Sperrungen mit genau k | Plan-Sperrungen im Mittel (Basisrate) | Plan optimal | alle Sperrungen optimal | treffen den HP-Weg, optimal | verschiedene Optima | Wert zu gut | mittlere Lücke | Regret |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 40 | 36,2 (90,5 %) | 45,0 % | 43,7 % | 31,3 % | 19,5 % | 73,9 % | 4,25 | 2,14 |
| 2 | 780 | 636,5 (81,6 %) | 29,2 % | 26,7 % | 14,0 % | 14,4 % | 58,0 % | 2,50 | 3,54 |
| 3 | 9880 | 7237,3 (73,3 %) | 22,4 % | 18,6 % | 6,6 % | 12,4 % | 42,6 % | 1,43 | 4,50 |

„Plan optimal“, „alle optimal“ und „treffen den HP-Weg, optimal“ sind Mittel je Instanz über den Anteil der Sperrungen mit genau k Straßen (Spalte 2), deren optimistischer Wert das Optimum ist. „Wert zu gut“ ist der Anteil der Instanzen, in denen der High-Point-Wert unter dem Optimum liegt (Lücke > 0). „HP-Weg“ = High-Point-Weg.

**Alle Familien** (jede Zelle mit eigenem n; je Zelle Ziel Gefahrgut, optimistisch, Fahrzeiten 1..9):

| Familie | λ | k | n | Wert zu gut | verschiedene Optima | Basisrate Plan | Plan optimal | alle optimal |
|---|---|---|---|---|---|---|---|---|
| Gitter 5×5 (40 Kanten) | 5 | 1 | 1000 | 73,9 % | 19,5 % | 90,5 % | 45,0 % | 43,7 % |
| Gitter 5×5 (40 Kanten) | 5 | 2 | 1000 | 58,0 % | 14,4 % | 81,6 % | 29,2 % | 26,7 % |
| Gitter 5×5 (40 Kanten) | 5 | 3 | 1000 | 42,6 % | 12,4 % | 73,3 % | 22,4 % | 18,6 % |
| Gitter 6×6 (60 Kanten) | 6 | 1 | 100 | 81,0 % | 20,0 % | 92,0 % | 48,2 % | 47,0 % |
| Gitter 6×6 (60 Kanten) | 6 | 2 | 100 | 74,0 % | 16,0 % | 84,4 % | 29,8 % | 27,6 % |
| Gitter 6×6 (60 Kanten) | 6 | 3 | 100 | 62,0 % | 17,0 % | 77,2 % | 22,5 % | 19,7 % |
| Gitter 8×8 (112 Kanten) | 8 | 1 | 100 | 89,0 % | 34,0 % | 93,9 % | 34,9 % | 34,5 % |
| Gitter 8×8 (112 Kanten) | 8 | 2 | 100 | 87,0 % | 23,0 % | 88,1 % | 19,0 % | 18,2 % |
| Hub-Netz (22 Kanten) | 7 bis 8 | 1 | 200 | 81,0 % | 31,5 % | 93,1 % | 49,1 % | 48,4 % |
| Hub-Netz (22 Kanten) | 7 bis 8 | 2 | 200 | 69,5 % | 32,0 % | 86,1 % | 30,1 % | 28,7 % |
| Hub-Netz (22 Kanten) | 7 bis 8 | 3 | 200 | 58,0 % | 29,0 % | 79,2 % | 22,1 % | 20,0 % |
| Zufallsnetz (30 Kanten) | 5 bis 8 | 1 | 200 | 42,5 % | 7,0 % | 94,5 % | 66,1 % | 64,6 % |
| Zufallsnetz (30 Kanten) | 5 bis 8 | 2 | 200 | 32,0 % | 5,5 % | 89,2 % | 58,7 % | 55,5 % |
| Zufallsnetz (30 Kanten) | 5 bis 8 | 3 | 200 | 21,5 % | 7,0 % | 84,0 % | 51,7 % | 46,9 % |

Gelesen:

* **Der High-Point-Wert ist nicht überall „zu gut“:** je nach Familie und k liegt er in 21,5 bis 89,0 % der Instanzen unter dem Optimum. In 4 von 14 Zellen (Gitter 5×5 bei k = 3 und das Zufallsnetz bei k = 1 bis 3) ist er in weniger als der Hälfte der Instanzen zu gut. Aussage nur für diese Familien, diese Zufalls-Seeds und diese Kosten (je Zelle n ≥ 100).
* **Der Plan ist ohne Basisrate nicht zu lesen:** Plan-Sperrungen sind 73,3 bis 94,5 % aller Sperrungen mit genau k Straßen; „Plan optimal“ liegt 0,4 bis 4,8 Punkte über „alle optimal“ (Verhältnis 1,01 bis 1,21). Sperrungen, die den High-Point-Weg treffen, sind seltener optimal (6,6 bis 39,4 % je Zelle), aber sie machen nur 5,5 bis 26,7 % der Sperrungen mit genau k Straßen aus.
* **Optimistisch und pessimistisch unterscheiden sich auf diesen Netzen in 5,5 bis 34,0 % der Instanzen** (Ziel Gefahrgut, Kosten 1..9; je Familie und k verschieden). Der Regret (Gitter 5×5) steigt mit k von 2,14 über 3,54 auf 4,50.

### Kostenspannweite als Regler (Gitter 5×5, k = 2, n = 200 je Zeile, Zufalls-Seeds ab 700001)

| Fahrzeiten | verschiedene Optima Gefahrgut | verschiedene Optima Störung | verschiedene Optima Nullsumme | Regret Gefahrgut | Wert zu gut |
|---|---|---|---|---|---|
| 1..1 | 100,0 % | 99,0 % | 0,0 % | 5,52 | 32,5 % |
| 1..2 | 36,0 % | 76,0 % | 0,0 % | 8,09 | 44,5 % |
| 1..3 | 31,5 % | 66,0 % | 0,0 % | 6,87 | 51,0 % |
| 1..5 | 22,0 % | 52,0 % | 0,0 % | 5,92 | 56,0 % |
| 1..9 | 15,5 % | 29,0 % | 0,0 % | 3,66 | 60,5 % |
| 1..30 | 5,5 % | 14,0 % | 0,0 % | 1,47 | 62,5 % |
| 1..100 | 0,5 % | 4,0 % | 0,0 % | 0,53 | 62,5 % |
| 1..1000 | 0,0 % | 1,0 % | 0,0 % | 0,00 | 66,5 % |

Bei Fahrzeiten 1..1000 waren es 0 von 200 Instanzen mit verschiedenen Optima (Gefahrgut), also mit etwa 95 % Sicherheit höchstens etwa 1,5 % (Dreierregel, 3/n). Mal 100 genommene Fahrzeiten (Kosten 1..9) geben denselben Anteil wie ohne Faktor (15,5 %): Die Spannweite wirkt, die Skala nicht. Der Regret steigt nicht von Anfang an, sondern von 5,52 (1..1) auf 8,09 (1..2) und fällt erst dahinter.
Die Nullsumme zeigt in jeder Zeile 0,0 % (Konstruktion). Die Reihe „Regret“ ist nicht monoton, „verschiedene Optima“ (Gefahrgut und Störung) fallen streng; die Demo hängt ihr Verdikt an keine Schwelle, sondern nennt die Zahlen.

### Ohne Netz: das lineare Mini-Beispiel (n = 400 je Zeile, Zufalls-Seeds ab 200001)

Führer wählt drei ganzzahlige Größen x ∈ {0..4}, der Folger löst ein lineares Programm (3 stetige Variablen, 4 Zeilen); Wahrheit: Vollaufzählung aller 125 Führerentscheidungen, der Folger je x über alle Ecken seines Polyeders. Handbeispiel: Folger min −y unter y ≤ 6 − x, Führer min 2x + y: Bilevel-Optimum 6, High-Point-Wert 0, Lücke 6.

| Folgerkosten | n | Wert zu gut | verschiedene Optima | HP-Entscheidungen bilevel-optimal | mindestens eine HP-Entscheidung optimal |
|---|---|---|---|---|---|
| bis 1 | 400 | 67,5 % | 26,00 % | 63,3 % | 65,5 % |
| bis 3 | 400 | 63,0 % | 16,25 % | 60,7 % | 64,8 % |
| bis 9 | 400 | 68,5 % | 8,50 % | 61,1 % | 65,5 % |
| bis 99 | 400 | 70,0 % | 1,25 % | 57,4 % | 62,5 % |
| bis 999 | 400 | 71,2 % | 0,25 % | 58,6 % | 62,5 % |

Der High-Point-Wert ist hier in 63,0 bis 71,2 % der Instanzen zu gut. Das gilt für diese lineare Familie (ganzzahliger Führer, stetiger linearer Folger, x nur auf der rechten Seite der Folgerzeilen) und ist **nicht** auf Netze übertragbar (dort 21,5 bis 89,0 %).

### Nullsumme: der High-Point-Wert ist trivial

Maximiert die Behörde die Fahrzeit, ist die High-Point-Relaxation der **längste einfache Weg** (Tiefensuche über alle einfachen Wege), eine triviale obere Schranke, kein Plan:

| Instanzen (Gitter 5×5, Kosten 1..9) | längster einfacher Weg im Mittel (kleinster bis größter) | Optimum k = 1 | Optimum k = 2 | Optimum k = 3 |
|---|---|---|---|---|
| 15 | 137,7 (121 bis 160) | 16,5 | 18,9 | 21,2 |

## Ehrliche Grenzen

* **Erfundene Netze, drei Familien plus Handbeispiel.** Aussagen gelten je Familie, Kostenspannweite und k; echte Karten, größere Netze und andere Verteilungen sind nicht gemessen. Fahrzeit und Exposition sind unabhängig gezogen; Korrelation (kurze Wege durch Wohngebiete) ist nicht gemessen.
* **Der Folger fährt streng den zeitkürzesten Weg.** Ausweichen, Verteilung auf Wege und Kostenabwägung kennt die Demo nicht.
* **Die Aufzählung wächst schnell:** Gitter 5×5 bei k = 4 hat 102 091 Sperrungen und ist live gesperrt; Gitter 8×8 bei k = 3 steht weder live noch in der Tabelle.
* **Die Tabelle gilt für Fahrzeiten 1..9** (Spannweitenreihe: Gitter 5×5, k = 2). Die Standardfehler stehen in `data/fgf_tables.json`; für „Plan optimal“ liegen sie bei 1,1 bis 4,4 Punkten.
* **„Plan optimal“ gegen „alle optimal“ ist ein Vergleich je Instanz,** kein Test auf Signifikanz. Standardfehler der Differenzen wurden nicht berechnet; die Spanne 0,4 bis 4,8 Punkte beschreibt diese Zellen und sagt nichts über andere Familien.
* **Keine Browser- und Cloud-Messung:** Die Rechenzeiten in der Cloud sind nicht gemessen; die App nennt die Zeit am Spinner. Die Netzbilder sind nur im Rechner getestet (AppTest), nicht mit echtem Mausklick; die Sperrung wird über eine Auswahlliste gesetzt.
* **Überlappende Stichproben:** Die Zeile 1..9 der Spannweitenreihe (n = 200, Zufalls-Seeds 700001 bis 700200) gehört zu den 1000 Instanzen von Gitter 5×5 bei k = 2 (Zufalls-Seeds 700001 bis 701000); sie ist keine unabhängige Wiederholung. Die Netzzellen anderer Familien ziehen aus denselben Zufalls-Seeds andere Netze.
* **Der High-Point-Weg bei Gleichstand der Exposition** ist einer von mehreren möglichen (kürzeste Fahrzeit unter gleichen).
* **Literatur nur zur Orientierung:** S. Dempe, *Foundations of Bilevel Programming*, Springer 2002 (nicht eindeutige Reaktion der unteren Ebene: optimistisch gegen pessimistisch) und B. Colson, P. Marcotte, G. Savard, „An overview of bilevel optimization“, Annals of Operations Research 153 (2007), 235–256. Beide nach Zusammenfassungen genannt, nicht im Volltext gelesen; Angaben vor Veröffentlichung am Original prüfen. Optimistisch/pessimistisch und die High-Point-Relaxation sind Lehrbuchstoff; gemessen sind hier die Anteile auf diesen erfundenen Netzen.

## Tests

159 Tests (pytest); das Wichtigste:

* **Handbeispiel von Hand:** 22 Sperrungen mit Fahrzeit und Exposition je Annahme, Optima 5/5 (k = 1) und 2/4 (k = 2), Lücken, Regret 0,5, Plan-Kennzahlen und Basisraten (`tests/test_algorithm.py`).
* **Orakel (`tests/test_oracle_fuehrer_folger.py`):** Aufzählung aller einfachen Wege auf 3×3-Mininetzen, Dijkstra mit Rückwärts-DAG auf Gitter, Hub und Zufallsnetz, Fluss-LP und `scipy`-Mindestschnitt (Kantenzusammenhang), längster Weg; eine absichtlich falsche Auswertung (Gleichstand nach Kantenreihenfolge) wird gefunden.
* **Eigenschaften und Randfälle:** High-Point ≤ optimistisch ≤ pessimistisch, das Optimum von Gefahrgut (Minimierung) wird mit k nie schlechter (der Wert steigt nicht), Kantenreihenfolge und Skala ändern nichts, k = 0, k = λ − 1, k ≥ λ (Fehler), leere Plan-Menge, Live-Grenze.
* **Linear:** Handbeispiel, Ecken gegen `scipy.optimize.linprog`, die Tabellenzeilen „bis 9“ und „bis 999“ neu gerechnet.
* **Tabellen und Aussagen:** billige Zellen neu gerechnet gegen die Datei, `tests/test_claims.py` prüft jede Zahl dieser README gegen `data/fgf_tables.json`; `python tools/fgf_make_tables.py --check` rechnet alles neu (etwa drei Minuten).
* **Verdikte** an von Hand gesetzten Werten, **Presets**, **Layout**, **AppTest** (Standard, jedes Preset, jeder Knopf, jeder Regler an den Grenzen, Eckfall-Matrix aller Familien, Ziele und Annahmen).
* Rechenzeiten werden nicht getestet.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App (Kopf, Hauptansicht, Experimente, Grenzen, 📐-Expander) |
| `fgf_constants.py` | Familien, Regler-Grenzen, Annahmen, Farben, Presets |
| `fgf_net.py` | Netzfamilien, Kantenzusammenhang (eigener Fluss), Sperrgrenze k ≤ λ − 1 |
| `fgf_core.py` | Vollaufzählung (Bellman-Ford über alle Sperrungen), Weg zu einer Sperrung, längster Weg |
| `fgf_analysis.py` | Kennzahlen je Instanz (Lücke, Plan, Basisrate, Regret) und ihre Verdichtung |
| `fgf_linear.py` | Lineares Mini-Beispiel (Eckenaufzählung) |
| `fgf_evaluation.py` | Einstellungen, Rechnung, eingefrorene Tabellen, Verdikte (reine Funktionen) |
| `fgf_visualization.py` | Plotly-Abbildungen (Netzbild, Balken, Spannweite; Achsen gesperrt) |
| `fgf_presets.py` | Permalink, Presets (Schnellstart oben in der Seitenleiste), Zufalls-Seed-Knopf |
| `fgf_layout.py` | Fester Kopf (Stylesheet) |
| `fgf_rng.py` | SplitMix64, unveränderte Kopie der Vorlage |
| `modul_frisch.py` | Neuladen der Hilfsmodule nach einem Update in der Cloud |
| `data/fgf_tables.json` | eingefrorene Tabellen (Erzeuger `tools/fgf_make_tables.py`) |
| `tools/fgf_make_tables.py` | Erzeuger und Prüfer der Tabellen (Entscheidungskriterien im Kopf) |
| `tests/` | Hand- und Orakeltests, Eigenschaften, Linear, Tabellen, Aussagen, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit (streamlit, numpy, pandas, plotly) bzw. plus pytest und scipy (nur Tests) |
| `.github/workflows/tests.yml`, `.streamlit/config.toml` | CI und Streamlit-Einstellungen |

## Bewusst nicht umgesetzt

* **Kein Löser im Laufzeitpfad** (kein scipy, kein MILP): Die Wahrheit ist die Aufzählung; für größere Netze braucht es ein anderes Verfahren (Folgestück der Linie).
* **Keine Wardrop-/Verkehrsfluss-Folger** (Ausweichen mit Staukosten) und keine Mehrebenen-Härtung.
* **Keine Sperrung per Mausklick im Netzbild:** Die Auswahlliste ist testbar und berührungsfreundlich; ein Klick im Diagramm wäre von AppTest nicht prüfbar.
* **Keine Rechenzeit-Messung in der Cloud** und keine Rechenzeit-Tests.

## Lokal ausführen

```
pip install -r requirements-dev.txt
streamlit run app.py
pytest tests -q
```

Die App läuft in der Cloud auf Python 3.14, die CI auf Linux mit Python 3.12; die Tests sind für beide gedacht. Für die Tabellen: `python tools/fgf_make_tables.py --check` (alles) oder `--check --cheap` (Sekunden).

Gebaut mit Streamlit, Plotly und NumPy; die Tests nutzen zusätzlich SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
