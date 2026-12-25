# Vorlesungsplan – hart und weich – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-curriculum-timetabling-demo.streamlit.app/)**

Stück der Reihe **„Zuteilen mit Konflikten: Stunden-, Klausur- und Konferenzpläne“** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Der Klausurplan der Reihe zeigt, dass schon die Zahl der Termine schwer sein kann; hier kommen **Räume und weiche Bedingungen** dazu: ein erfundener Vorlesungsplan im Stil von ITC 2007 Track 3 (Curriculum-Based Course Timetabling). Drei Verfahren treten ab derselben Startlösung an: eine **Lokalsuche (Simulated Annealing)**, der Löser **CP-SAT** und **Fix-and-Optimize**. Die anderen Stücke der Reihe: Kantenfärbung, Vorbelegung, Klausurplan, Konferenzplan.

**Kleine Pläne löst der Löser beweisbar, große die Lokalsuche besser, ohne Beweis.** Auf diesen erfundenen Vorlesungsplänen (ein Rechenkern, 4 s je Verfahren, alle ab derselben Startlösung) beweist CP-SAT bei 22 bis 28 Vorlesungen jedes Optimum (in den Messungen höchstens 1,1 s). Bei 42 bis 60 Vorlesungen entscheidet die Dichte: Auf den 5 lockeren Plänen beweist CP-SAT jedes Optimum und liegt vor der Lokalsuche (Simulated Annealing) auf 4 von 5, einmal gleich; auf den 5 dichten liegt die Lokalsuche vor CP-SAT auf 4 von 5, und selbst mit 30 s beweist CP-SAT dort nur 2 Optima. Bei 92 bis 108 Vorlesungen ist die Lokalsuche auf 10 von 10 Plänen vorn; CP-SAT kommt in 17 von 20 Läufen nicht über die Startlösung hinaus. Fix-and-Optimize in einer eigenen, einfachen Fassung gewinnt in keiner Größe: Bei 92 bis 108 Vorlesungen schlägt es CP-SAT auf 10 von 10 Plänen und liegt hinter der Lokalsuche auf 9 von 10 (einmal gleich), bei den lockeren mit 42 bis 60 liegt es hinter CP-SAT auf 4 von 5.

## Warum dieses Problem

Ein Vorlesungsplan hat **harte Regeln** (keine Überschneidung im selben Curriculum, keine doppelt belegten Räume, keine Sperrzeiten) und **weiche Wünsche** (genug Plätze, Vorlesungen über mehrere Tage verteilt, keine einzelnen Stunden, keine Springstunden). Ein Löser kann kleine Pläne bis zum Beweis lösen, eine Lokalsuche liefert schnell gute Pläne ohne Beweis. Die Demo misst, **wo die Grenze liegt** und wie weit eine einfache Fix-and-Optimize-Fassung dazwischen kommt.

## Modell

* **Kulisse:** erfundene Hochschule, 5 Tage × 6 Stunden. Kurs = Lehrkraft, Zahl der Vorlesungen (1 bis 4), Mindesttage, Studierende; Curricula = Kursgruppen, die sich nicht überschneiden dürfen; Räume mit 40, 60, 80 oder 120 Plätzen (der größte hat immer 120); Sperrzeiten je Lehrkraft. Alle Instanzen sind erfunden („Kurs 7“, „Lehrkraft 3“).
* **Hart** (je 1000 Strafpunkte): jede Vorlesung genau einmal, Raum doppelt (je Paar), Konflikt (dieselbe Lehrkraft oder je gemeinsames Curriculum in derselben Stunde, je Paar), Sperrzeit.
* **Weich** mit Gewichten 1/5/2/1: Plätze zu wenig (je Platz), fehlender Mindesttag (je Tag), Einzelstunde eines Curriculums (Vorlesung ohne Nachbarstunde desselben Curriculums am selben Tag), Springstunde einer Lehrkraft (nicht Teil von ITC 2007). Die Raumstabilität aus ITC 2007 fehlt bewusst. Die Gewichte 1, 5, 2 sind die der ITC-2007-Fassung, wie Bellio u. a. (*Feature-based tuning of simulated annealing applied to the curriculum-based course timetabling problem*, arXiv 1409.7186, Abschnitt 4.3) sie angeben (dort auch Raumstabilität mit Gewicht 1).
* **Kosten** = 1000 × harte Verletzungen + gewichtete weiche Strafpunkte, **immer vom eigenen Prüfer** (`ctt_pruefer.py`, über alle Paare von Vorlesungen). Eine Lücke (Wert − Optimum) ÷ Optimum gibt es nur, wo das Optimum bewiesen und größer als 0 ist; die meisten Optima sind hier 0, darum steht jeder Vergleich in **Strafpunkten**.
* **Erzeuger** (`ctt_instanz.erzeuge`, SplitMix64): Familien *locker* (Räume zur Hälfte belegt, 10 % Sperrzeiten, Curricula mit 3 bis 4 Kursen) und *dicht* (80 %, 20 %, 4 bis 6 Kurse); Größen klein/mittel/groß = 10/20/40 Kurse. Instanz-Seeds der Messung 40001 ff., der Abstimmung 90001 ff.
* Das vollständige CP-SAT-Modell steht im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

* **Startlösung** aller Verfahren: Faustregel R2 (Kurs mit den wenigsten zulässigen Stunden zuerst, billigste Stunde; Gleichstände über Zufalls-Seed 0). Ihre Zeit zählt nicht.
* **Lokalsuche: Simulated Annealing (SA)** (`ctt_sa.py`): Verschieben oder Tauschen, Metropolis-Annahme, geometrische Abkühlung; Delta-Bewertung über Belegungszähler (`ctt_zustand.py`).
* **CP-SAT** (`ctt_cpsat.py`, OR-Tools, ein Worker, Startlösung als Hinweis): je Regel eine Funktion (`add_anzahl`, `add_raum`, `add_konflikt`, `add_sperre`, `add_weich_*`). Die Hilfsgrößen der weichen Regeln sind **beidseitig gebunden**; zum Vergleich läuft das Modell der Vormessung mit nur unteren Schranken mit („CP-SAT-roh“).
* **Fix-and-Optimize (FO)** (`ctt_fo.py`): je Schritt ganze Curricula frei, bis eine Mindestzahl Kurse frei ist; der Rest samt Räumen bleibt fest; das Teilmodell löst CP-SAT mit kurzer Zeitgrenze und dem aktuellen Plan als Hinweis; angenommen wird, wenn die Prüferkosten nicht steigen. Eine einfache Fassung, kein Nachbau eines veröffentlichten Verfahrens. Frei werden nur Kurse aus Curricula: Ein Kurs ohne Curriculum bleibt für den ganzen Lauf auf seinem Platz aus der Startlösung. In den Plänen der Messung sind das bei den kleinen 0 bis 2 von 10, bei den mittleren 0 bis 6 von 20 und bei den großen 4 bis 10 von 40 Kursen (`test_kurse_ohne_curriculum`); wie viel das Ergebnis davon abhängt, ist nicht gemessen.
* **Zähleinheit:** Prüferkosten nach **4 s Wanduhr** je Lauf, ein Worker; dazu je Verfahren die eigene Einheit (SA: Bewertungen, FO: Teilmodelle, CP-SAT: Status und Schranke). Modellbau zählt bei CP-SAT und FO zum Budget. Der Rechner war während der Messung durch andere Rechnungen belastet: Sekunden sind Bänder.
* **Entscheidungsregel** (vor der Messung im Kopf von `tools/ctt_messung.py` festgelegt): gepaarte Differenz der Mittel je Instanz; „vorn“ bei Mittel < −2 Standardfehler **und** besser auf mindestens 2/3 der Instanzen mit verschiedenem Wert; „gleichauf“ bei |Mittel| ≤ 1 Standardfehler oder lauter Gleichständen; sonst „nicht entschieden“. Je Größe 10 Instanzen, je Zelle (Größe × Dichte) 5; SA und FO je 3 Lauf-Seeds, CP-SAT 2.
* **Abstimmung** auf getrennten Instanzen (Seeds 9xxxx, Lauf-Seed 9001): SA T0 ∈ {0,5; 1; 3; 10} × Tend ∈ {0,02; 0,1}, FO mindestens {4, 8, 12, 16} Kurse frei × Teilzeit {0,15; 0,3; 1,0} s; Wahl nach mittlerem Rang.

## Befunde (gemessen im Modell)

Quelle: `tools/ctt_auswertung.txt` (aus `ctt_eingefroren.json`). Je Zelle 5 Pläne; gepaarte Differenz der Mittel je Plan in Strafpunkten, Mittel ± Standardfehler, in Klammern besser/gleich/schlechter in Plänen.

| Zelle | Lokalsuche − CP-SAT | Fix-and-Optimize − Lokalsuche | Fix-and-Optimize − CP-SAT |
|---|---|---|---|
| klein locker | +0,2 ± 0,1 (0/3/2) | 0,0 ± 0,2 (1/3/1) | +0,2 ± 0,2 (0/4/1) |
| klein dicht | +0,1 ± 0,1 (0/4/1) | +0,1 ± 0,1 (0/4/1) | +0,1 ± 0,1 (0/4/1) |
| mittel locker | +3,3 ± 1,2 (0/1/4) | −1,3 ± 0,9 (3/1/1) | +2,1 ± 0,5 (0/1/4) |
| mittel dicht | −60,4 ± 24,2 (4/0/1) | +64,3 ± 34,2 (0/0/5) | +3,9 ± 34,8 (3/0/2) |
| groß locker | −25,3 ± 6,9 (5/0/0) | +5,1 ± 2,6 (0/1/4) | −20,2 ± 5,7 (5/0/0) |
| groß dicht | −244,8 ± 43,6 (5/0/0) | +200,1 ± 45,3 (0/0/5) | −44,7 ± 9,6 (5/0/0) |
| **groß gesamt** | −135,0 ± 42,1 (10/0/0), vorn | +102,6 ± 38,9 (0/1/9), zurück | −32,4 ± 6,7 (10/0/0), vorn |

* **Klein (22 bis 28 Vorlesungen):** CP-SAT beweist in allen 20 Läufen das Optimum (längster Lauf 1,08 s; Bezugslauf mit 10 s: alle 10 bewiesen, höchstens 1,03 s). Die Lokalsuche erreicht es in 27 von 30 Läufen, Fix-and-Optimize in 26 von 30. Neun der zehn Optima sind 0.
* **Mittel (42 bis 60):** locker beweist CP-SAT jedes der 5 Optima (Bezugslauf 30 s, höchstens 2,87 s) und liegt nach der Regel vor beiden anderen. Dicht liegt die Lokalsuche vor CP-SAT (4 von 5); gegen Fix-and-Optimize ist sie trotz 5 von 5 „nicht entschieden“, weil das Mittel unter 2 Standardfehlern bleibt. Mit 30 s beweist CP-SAT auf den dichten Plänen 2 Optima (beide 0), auf 2 Plänen liegt die Lokalsuche nach 4 s vor CP-SAT nach 30 s (9,0 gegen 13; 71,3 gegen 108).
* **Groß (92 bis 108):** keine Schranke über 0, kein Beweis. CP-SAT liefert in 17 von 20 Läufen die Startlösung zurück. Die Lokalsuche liegt auf 10 von 10 Plänen vorn und erreicht in 11 von 30 Läufen den besten Wert dieser Messung; Fix-and-Optimize und CP-SAT in keinem.
* **Zielwert-Falle:** Mit dem Modell der Vormessung (Hilfsgrößen nur nach unten gebunden) meldet CP-SAT in 20 von 20 großen Läufen und 7 von 20 mittleren einen höheren Zielwert, als der Prüfer zählt; der größte Abstand: 671 gemeldet gegen 321 gezählt (`n40_dicht_s42101`). Beidseitig gebunden: in 0 von 60 Läufen. Ob die Bindung zu besseren Plänen führt, bleibt offen: groß −14,4 ± 9,5 (4/6/0), nicht entschieden; mittel +6,9 ± 6,9, gleichauf.
* **Eigene Einheiten:** Lokalsuche 133.376 bis 232.704 Bewertungen je 4-s-Lauf; Fix-and-Optimize im Median 95,5 / 58 / 32,5 Teilmodelle je Lauf (klein/mittel/groß), 97 bis 99 % davon bewiesen gelöst.
* **Längere Zeit (20 s, drei große dichte Pläne, je ein Lauf):** Lokalsuche 146 / 275 / 138, Fix-and-Optimize 243 / 629 / 352.
* **Handbeispiel:** siehe Verifikation; die Zielwert-Falle steht dort mit 52 gemeldet gegen 3 gezählt am kleinsten Fall.

## Befunde und Korrekturen

Gegen den Plan (`PLAN-04-curriculum.md`, Vormessung `v04`) neu gemessen mit den Modulen der Demo, SplitMix64 auch in Startlösung, Lokalsuche und Fix-and-Optimize, neuer Abstimmung und dem beidseitig gebundenen Modell:

| Aussage im Plan | neu gemessen | Folge |
|---|---|---|
| Klein: Optimum „in den Messungen höchstens 0,8 s“ | höchstens 1,08 s (4-s-Läufe), 1,03 s (Bezug) | Kernbotschaft: „höchstens 1,1 s“ |
| Mittel dicht, Lokalsuche − CP-SAT −57,2 ± 37,8 (4/0/1), nicht entschieden | −60,4 ± 24,2 (4/0/1), **vorn** | Verdikt „vorn“; Kernbotschaft nennt 4 von 5 |
| Mittel dicht: Lokalsuche nach 4 s vor CP-SAT nach 30 s auf 3 von 5 | auf 2 von 5; CP-SAT 30 s beweist 2 (beide 0), einer ohne Beweis vorn | Kernbotschaft und Experiment 2 umformuliert |
| Mittel locker: Fix-and-Optimize besser als Lokalsuche auf 5 von 5 (−1,4 ± 0,5) | 3 von 5, −1,3 ± 0,9 (3/1/1), nicht entschieden | „umgekehrt“ aus der Kernbotschaft genommen |
| Mittel locker, CP-SAT vor Fix-and-Optimize 4 von 5 | 4 von 5 (+2,1 ± 0,5) | bestätigt |
| Groß: Lokalsuche − CP-SAT −141,5 ± 32,2; FO − SA +97,6 ± 30,1; FO − CP −43,8 ± 14,4 | −135,0 ± 42,1; +102,6 ± 38,9; −32,4 ± 6,7; Richtungen und 10 von 10 gleich | bestätigt; FO gegen SA „9 von 10, einmal gleich“ statt „0 von 10“ besser |
| Zielwert-Falle groß 20/20, größter Fall 758 gegen 438 | 20/20, größter Fall 671 gegen 321 (andere Startlösung) | Zahlen ersetzt |
| Abstimmung SA T0 = 3, Tend = 0,02; FO mindestens 8 Kurse | T0 = 10, Tend = 0,1; mindestens 4 Kurse, 0,3 s | **T0, Tend und die Mindestzahl Kurse am Rand des Rasters** (Teilzeit 0,3 s innen): ein besseres Ergebnis außerhalb ist möglich, nicht gemessen |
| SA 192.000 bis 212.000 Bewertungen; FO 41/17/14 Teilmodelle | 133.376 bis 232.704; 95,5/58/32,5 | Folge der kleineren FO-Nachbarschaft und der Rechnerlast |
| Nachtrag 20 s: SA 160/265/145, FO 234/563/238 | SA 146/275/138, FO 243/629/352 | Richtung bestätigt |

Fehler in einer Vorlage: Die Vormessung speicherte vom Verlauf nur die letzten 40 Punkte; der Anfang der Kurven fehlte. Die Demo dünnt den Verlauf aus und behält ersten und letzten Punkt.

## Zahl → Test

| Aussage | Test |
|---|---|
| Kernbotschaft (README = App) und jede Zahl darin | `tests/test_claims.py::test_kernbotschaft_*` |
| Tabelle der Befunde, Urteile je Zelle und Größe | `test_befundtabelle_zweite_rechnung`, `test_urteile_je_groesse` |
| Beweise, Bezugsläufe, Zeiten, bestes Erreichtes | `test_beweise_und_zeiten`, `test_bestes_erreicht` |
| Gegenfall mittel dicht | `test_gegenfall_mittel_dicht` |
| CP-SAT auf der Startlösung | `test_cp_sat_auf_der_startloesung` |
| Zielwert-Falle, Z4 | `test_zielwert_falle`, `test_bindung_beidseitig_gegen_roh` |
| Eigene Einheiten, Nachtrag | `test_eigene_einheiten`, `test_nachtrag` |
| Abstimmung am Rand | `test_abstimmung_am_rand_des_rasters` |
| Befunde und Korrekturen | `test_korrekturtabelle` |
| Verdikt und Hilfetext je Preset | `test_preset_verdikte` |
| Texte der App (Experimente 1, 2, 4) | `test_app_texte` |
| Handbeispiel 17, −14, 3, 52/3, 17/3, 3,25/2/1/10 | `tests/test_kern.py`, `tests/test_umplanen.py`, `test_handbeispiel_startplan_und_optimum` |

## Ehrliche Grenzen

* Erfundene Instanzen eines eigenen Erzeugers; neun der zehn kleinen Optima sind 0. Schwer im schlimmsten Fall heißt nicht schwer im Zufall.
* Ein Worker, 4 s, belasteter Rechner: Sekunden sind Bänder, die Läufe sind nicht bitgleich wiederholbar (nachgerechnet sind die Pläne).
* Je Zelle nur 5 Pläne; die Urteile folgen der vorab festgelegten Rauschregel.
* Fix-and-Optimize ist eine eigene, einfache Fassung (Nachbarschaft aus ganzen Curricula, CP-SAT als Unterlöser; Kurse ohne Curriculum werden nie frei); kein Nachbau eines veröffentlichten Verfahrens.
* Keine Raumstabilität, Springstunde statt ITC-Regel: ITC-ähnlich, nicht ITC 2007.
* Umplanen nur am Handbeispiel.

Diese Demo ist KI-gestützt entstanden (Idee, Modell, Code und Texte); geprüft wird automatisiert durch die Tests oben.

## Verifikation

* **Handbeispiel** (`tests/test_kern.py`, `tests/test_umplanen.py`): jede Zahl von Hand gerechnet (Vorlage `stundenplan-planung/handbeispiele_04.py`): Startplan 17, ein Zug −14, Optimum 3, Zielwert-Falle 52 gegen 3, Fix-and-Optimize 17 gegen 3, Umplanen 3,25 / 2 / 1 / 10.
* **Einheiten** je Regel: jede Familie des CP-SAT-Modells lässt einen zulässigen Plan zu und lehnt einen verletzenden ab; Annahmeregel, Abkühlung und Zug der Lokalsuche mit festem Zufallsstrom; Fix-and-Optimize hält jede feste Vorlesung fest und verschlechtert nie.
* **Orakel gegen die Definition** (`tests/test_oracle_vorlesungsplan.py`): zweiter Prüfer über Belegungszahlen gegen den Paar-Prüfer auf allen 52.272 Plänen des Handbeispiels (jeder Kurs bekommt so viele verschiedene Plätze aus Periode × Raum, wie er Vorlesungen hat; Pläne mit harten Verletzungen eingeschlossen); vollständige Aufzählung kleiner Zufallsinstanzen gegen CP-SAT (beide Modellfassungen) und gegen beide Prüfer; Delta jedes Zugs gegen volle Neubewertung; höchster meldbarer Zielwert des beidseitig gebundenen Modells gleich den Prüferkosten; Fix-and-Optimize-Schritt gegen die Aufzählung der Pläne, die die Nachbarschaft erlaubt. Im Repo laufen 12 Zufallsinstanzen je Orakel; beim Bau lief die Datei mit `ORAKEL_N=200`.
* **Eingefrorene Messung** (`tests/test_eingefroren.py`): `tools/ctt_make_tables.py --check` baut jede Instanz neu (Vorlesungen, Räume, Kosten der Startlösung), bewertet jeden gespeicherten Plan mit dem Prüfer neu und vergleicht die Datei mit dem Neubau aus den Rohläufen `tools/messung/*.jsonl`; das Raster ist vollständig.
* **Oberfläche:** AppTest für jede Zelle an den Reglerrändern, jeden Knopf, jede Auswahl der Experimente, die Adresszeile; Presets, Layout, Verdikte als reine Funktionen (`tests/test_verdicts.py`).
* **Kopie der Zufallsquelle** (`tests/test_rng.py`): `ctt_rng.py` gegen eingefrorene Werte der Quelle `rr_rng.py`.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `ctt_instanz.py` | Erzeuger (Familien locker/dicht), Handbeispiel |
| `ctt_pruefer.py` | Prüfer: Kosten aus der Definition, über alle Paare |
| `ctt_zustand.py` | Belegungszähler, Delta eines Zugs |
| `ctt_regel.py` | Faustregel R2 (Startlösung) |
| `ctt_sa.py` | Simulated Annealing: Vorschlag, Annahme, Abkühlung, Lauf |
| `ctt_cpsat.py` | CP-SAT-Modell, je Regel eine Funktion; Hinweis, Zielwert-Falle |
| `ctt_fo.py` | Fix-and-Optimize: Nachbarschaft, Festhalten, Schritt, Lauf |
| `ctt_umplanen.py` | Umplanen am Handbeispiel (Aufzählung, Änderungsmaß, Regeln) |
| `ctt_evaluation.py` | Statistik und Verdikte (reine Funktionen) |
| `ctt_daten.py` | Laden und Auswerten der eingefrorenen Messung |
| `ctt_texte.py` | Texte der App |
| `ctt_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `ctt_constants.py`, `ctt_presets.py`, `ctt_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `ctt_rng.py` | SplitMix64 (Kopie von `rr_rng.py`) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `ctt_eingefroren.json` | eingefrorene Messung (aus `tools/messung/*.jsonl`) |
| `tools/ctt_messung.py` | Messung (Regeln vorab im Kopf) |
| `tools/ctt_make_tables.py` | baut und prüft `ctt_eingefroren.json` (`--check`) |
| `tools/ctt_auswertung.py`, `tools/ctt_auswertung.txt` | Auswertung als Text, Quelle der Zahlen dieser README |
| `tests/` | Handbeispiel, Einheiten, Orakel, Claims, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Reiter „Gewichte und Faustregel“:** nur mit neuer Messung über 10 Seeds je Zelle sinnvoll; nicht gemessen.
* **Umplanen auf großen Plänen:** nur am Handbeispiel (Aufzählung); die Vormessung hatte andere Instanzen.
* **CP-SAT mit mehreren Workern, Fix-and-Optimize mit HiGHS als Unterlöser, Benchmark-Instanzen von ITC 2007:** nicht gemessen.
* **Primalintegral:** steht in `fixieren-neu-loesen-demo`, hier nicht nachgebaut.

## Lokal ausführen

```bash
git clone https://github.com/sebastianhanisch-net/curriculum-timetabling-demo.git
cd curriculum-timetabling-demo

python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Für die Streamlit Community Cloud ist Python 3.14 vorgesehen (noch nicht bereitgestellt); die CI testet mit Python 3.12.

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

194 Tests (Stand 2026-12-25; die Orakel laufen im Repo mit 12 Zufallsinstanzen, `ORAKEL_N` setzt mehr).

Gebaut mit Streamlit, Plotly und OR-Tools (CP-SAT).

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
