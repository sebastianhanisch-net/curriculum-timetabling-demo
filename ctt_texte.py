"""Texte der App (und der README), Zahlen aus der eingefrorenen Messung (ctt_daten) oder in tests/test_claims.py geprüft."""

import ctt_daten as DA
import ctt_instanz as I
from ctt_evaluation import NAME, vz, zahl

# ------------------------------------------------------------------ Handbeispiel

FO_NACHBARSCHAFTEN = {
    "Tag 1 frei (Tag 2 samt Räumen fest)": {"tage": {0}},
    "Tag 2 frei (Tag 1 samt Räumen fest)": {"tage": {1}},
    "Curriculum {A, B} frei (C fest)": {"kurse": {0, 1}},
    "Curriculum {B, C} frei (A fest)": {"kurse": {1, 2}},
}
AUSFALL_SPERREN = ((0, 0), (2, 0))      # Lehrkraft L1 (Kurse A und C) fällt in Periode 0 aus
UMPLAN_REGELN = ("λ = 0", "λ = 1", "λ = 10", "lexikografisch")


def hand_tabelle(per, raum):
    """Plan des Handbeispiels als Tabelle: Zeilen Stunden, Spalten Tag × Raum."""
    zellen = {(p, r): "" for p in range(6) for r in range(2)}
    for l, c in enumerate(I.handbeispiel().vorl_kurs):
        zellen[per[l], raum[l]] = I.KURSNAME_HAND[c]
    return [{"Stunde": f"{s + 1}.", "Tag 1, R0 (60)": zellen[s, 0], "Tag 1, R1 (80)": zellen[s, 1],
             "Tag 2, R0 (60)": zellen[3 + s, 0], "Tag 2, R1 (80)": zellen[3 + s, 1]} for s in range(3)]


GROESSE_KURZ = {"S": "klein", "M": "mittel", "L": "groß"}


def vorlesungen(groesse):
    """Bereich der Vorlesungszahl einer Größe (aus den gemessenen Instanzen)."""
    nl = [x["nl"] for x in DA.auswahl(groesse)]
    return min(nl), max(nl)


def beweis_tabelle():
    """Je Größe: bewiesene Optima, Status von CP-SAT nach 4 s, Läufe, die das Beste dieser Messung erreichen."""
    zeilen = []
    for g in ("S", "M", "L"):
        sel = DA.auswahl(g)
        lo, hi = vorlesungen(g)
        bezug = [x["bezug"] for x in sel if x["bezug"] is not None]
        if bezug:
            b_opt = sum(b["status"] == "OPTIMAL" for b in bezug)
            bz = f"{b_opt} von {len(bezug)} OPTIMAL (Zeitgrenze {zahl(bezug[0]['budget'], 0)} s)"
        else:
            bz = "nicht gerechnet (Schranke nach 4 s überall 0)"
        st = DA.status_zahl(g, "CP")
        erreicht = "; ".join(f"{NAME[v]} {DA.bestes_erreicht(g, v)[0]} von {DA.bestes_erreicht(g, v)[1]}" for v in ("SA", "FO", "CP"))
        zeilen.append({"Größe": f"{GROESSE_KURZ[g]} ({lo} bis {hi} Vorl.)",
                       "Optimum bewiesen": f"{sum(x['bewiesen'] for x in sel)} von {len(sel)}",
                       "CP-SAT nach 4 s": ", ".join(f"{k} {v}" for k, v in sorted(st.items())),
                       "CP-SAT Bezugslauf": bz,
                       "bestes dieser Messung erreicht (Läufe)": erreicht})
    return zeilen


def falle_tabelle():
    """Je Größe: Läufe des Modells der Vormessung, deren gemeldeter Zielwert über den Prüferkosten liegt."""
    zeilen = []
    for g in ("S", "M", "L"):
        n_u, n, ueber, z = DA.falle(g)
        n_u2, n2, _, _ = DA.falle(g, "CP")
        zeilen.append({"Größe": GROESSE_KURZ[g],
                       "Modell der Vormessung: Zielwert über Prüfer": f"{n_u} von {n} Läufen",
                       "größter Fall": "–" if n_u == 0 else f"{z['inst']}: gemeldet {zahl(z['ziel'], 0)}, Prüfer {z['kosten']}",
                       "beidseitig gebunden: Zielwert über Prüfer": f"{n_u2} von {n2} Läufen"})
    return zeilen


def _cfg():
    g = DA.lade()["gewaehlt"]
    return g["SA"]["cfg"], g["FO"]["cfg"]


def so_funktioniert():
    sa, fo = _cfg()
    return f"""
**Die Aufgabe (Curriculum-Based Course Timetabling).** Jede Vorlesung eines Kurses bekommt eine Stunde (5 Tage × 6 Stunden) und einen Raum.
Ein **Curriculum** ist eine Gruppe von Kursen, die dieselben Studierenden hören: Ihre Vorlesungen dürfen nicht gleichzeitig liegen.

| Regel | Art | Strafpunkte |
|---|---|---|
| jede Vorlesung genau einmal, ein Raum je Stunde nur einmal, keine Überschneidung bei Lehrkraft oder Curriculum, keine Sperrzeit | hart | 1000 je Verletzung |
| Raum zu klein | weich | 1 je fehlendem Platz |
| Kurs an weniger Tagen als vorgesehen (Mindesttage) | weich | 5 je fehlendem Tag |
| Einzelstunde: Vorlesung eines Curriculums ohne Nachbarstunde desselben Curriculums am selben Tag | weich | 2 je Vorlesung |
| Springstunde: freie Stunde einer Lehrkraft zwischen zwei ihrer Vorlesungen am selben Tag | weich | 1 je Stunde |

Die Kosten eines Plans zählt immer ein **eigener Prüfer** über alle Paare von Vorlesungen, nie der Löser.

| Verfahren | Was es tut | Eigene Zähleinheit |
|---|---|---|
| **Faustregel R2** (Startlösung aller drei) | Kurs mit den wenigsten freien Stunden zuerst, seine Vorlesung in die Stunde mit dem kleinsten Kostenzuwachs | – |
| **Lokalsuche: Simulated Annealing (SA)** | verschiebt eine zufällige Vorlesung auf eine zufällige Stunde und einen Raum (oder tauscht mit der Vorlesung dort); eine Verschlechterung um Δ nimmt sie mit Wahrscheinlichkeit $e^{{-\\Delta/T}}$ an, die Temperatur T sinkt von {zahl(sa['T0'])} auf {zahl(sa['Tend'], 2)} | Bewertungen |
| **CP-SAT** (OR-Tools, ein Worker) | löst das ganze Modell als Constraint-Programm; meldet den besten Plan und eine **untere Schranke**. Schranke = Wert heißt: bewiesen optimal | Status und Schranke |
| **Fix-and-Optimize (FO)** | hält den Plan fest bis auf ganze Curricula mit zusammen mindestens {fo['mind_kurse']} Kursen, löst diesen Teil mit CP-SAT (höchstens {zahl(fo['teilzeit_s'], 2)} s) und nimmt das Ergebnis, wenn die Kosten nicht steigen | Teilmodelle |

Alle drei bekommen dieselbe Startlösung und **4 s Wanduhr** je Lauf. Bei CP-SAT und FO zählt der Modellbau zur Zeit.
"""


KERNBOTSCHAFT = (
    "**Kleine Pläne löst der Löser beweisbar, große die Lokalsuche besser, ohne Beweis.** Auf diesen erfundenen Vorlesungsplänen "
    "(ein Rechenkern, 4 s je Verfahren, alle ab derselben Startlösung) beweist CP-SAT bei 22 bis 28 Vorlesungen jedes Optimum "
    "(in den Messungen höchstens 1,1 s). Bei 42 bis 60 Vorlesungen entscheidet die Dichte: Auf den 5 lockeren Plänen beweist CP-SAT "
    "jedes Optimum und liegt vor der Lokalsuche (Simulated Annealing) auf 4 von 5, einmal gleich; auf den 5 dichten liegt die Lokalsuche "
    "vor CP-SAT auf 4 von 5, und selbst mit 30 s beweist CP-SAT dort nur 2 Optima. Bei 92 bis 108 Vorlesungen ist die Lokalsuche auf "
    "10 von 10 Plänen vorn; CP-SAT kommt in 17 von 20 Läufen nicht über die Startlösung hinaus. Fix-and-Optimize in einer eigenen, "
    "einfachen Fassung gewinnt in keiner Größe: Bei 92 bis 108 Vorlesungen schlägt es CP-SAT auf 10 von 10 Plänen und liegt hinter "
    "der Lokalsuche auf 9 von 10 (einmal gleich), bei den lockeren mit 42 bis 60 liegt es hinter CP-SAT auf 4 von 5."
)

EINLEITUNG = f"""
Ein Vorlesungsplan hat **harte Regeln** (keine Überschneidung im selben Curriculum, kein Raum doppelt, keine Sperrzeit) und
**weiche Wünsche** (genug Plätze, Vorlesungen über mehrere Tage, keine einzelnen Stunden, keine Springstunden). Drei Verfahren
treten auf erfundenen Plänen einer erfundenen Hochschule gegeneinander an: eine **Lokalsuche (Simulated Annealing)**, der
Löser **CP-SAT** und **Fix-and-Optimize**, das Teile festhält und den Rest mit CP-SAT neu löst.

{KERNBOTSCHAFT}
"""

EXP1_TEXT = """
Je Größe 10 Pläne (5 locker, 5 dicht), je Plan die Lokalsuche und Fix-and-Optimize mit 3 Lauf-Seeds, CP-SAT mit 2. Verglichen wird das
Mittel je Plan, **gepaart**: dieselben Pläne für alle Verfahren, die Differenz je Plan, daraus Mittel und Standardfehler.
"""

EXP1_FAZIT = (
    "Die Grenze liegt zwischen den Größen und hängt an der Dichte: Bei 10 Kursen erreichen alle drei fast immer das bewiesene Optimum "
    "(Lokalsuche in 27 von 30 Läufen, Fix-and-Optimize in 26 von 30, CP-SAT in 20 von 20). Bei 20 Kursen liegt CP-SAT auf den lockeren "
    "Plänen vorn, die Lokalsuche auf den dichten. Bei 40 Kursen liegt die Lokalsuche auf allen 10 Plänen vor CP-SAT und auf 9 vor "
    "Fix-and-Optimize (einmal gleich).")

EXP2_TEXT = """
CP-SAT liefert neben dem Plan eine **untere Schranke**: Weniger Strafpunkte als diese kann kein Plan haben. Ist die Schranke gleich dem Wert,
ist der Plan **bewiesen optimal**. Die Lokalsuche liefert nie eine Schranke; ihr Plan ist nur „der beste in dieser Messung“, wenn kein
Verfahren besser war. Für den Bezugslauf bekam CP-SAT mehr Zeit (10 s bei kleinen, 30 s bei mittleren Plänen); bei großen Plänen blieb die
Schranke nach 4 s überall 0.
"""

EXP2_GEGENFALL = (
    "**Gegenfall, mittel und dicht:** Auch mit 30 s beweist CP-SAT nur auf 2 der 5 Pläne das Optimum (0, das die Lokalsuche nach 4 s "
    "dort nicht fand). Auf 2 Plänen liegt die Lokalsuche nach 4 s vor CP-SAT nach 30 s (9,0 gegen 13 und 71,3 gegen 108 Strafpunkte im "
    "Mittel), auf einem liegt CP-SAT nach 30 s vorn, ohne Beweis (27 gegen 34,3).")

EXP4_MESSUNG = """
**Eingefroren** (4 s, Fix-and-Optimize mit mindestens 4 freien Kursen und höchstens 0,3 s je Teilmodell, nach der Abstimmung):

| Größe | Fix-and-Optimize − CP-SAT | Fix-and-Optimize − Lokalsuche | Teilmodelle je Lauf (Median) |
|---|---|---|---|
| klein | +0,2 ± 0,1 (0/8/2), nicht entschieden | 0,0 ± 0,1 (1/7/2), gleichauf | 95,5 |
| mittel | +3,0 ± 16,4 (3/1/6), gleichauf | +31,5 ± 19,5 (3/1/6), nicht entschieden | 58 |
| groß | −32,4 ± 6,7 (10/0/0), vorn | +102,6 ± 38,9 (0/1/9), zurück | 32,5 |

In Klammern besser/gleich/schlechter, gezählt in Plänen. Mit 20 statt 4 s auf drei großen, dichten Plänen bleibt der Abstand:
Lokalsuche 146, 275, 138 gegen Fix-and-Optimize 243, 629, 352 Strafpunkte (je ein Lauf).
"""

EXP4_FAZIT = (
    "**Ehrlicher Negativbefund für diese einfache Fassung:** Fix-and-Optimize gewinnt in keiner Größe. Bei großen Plänen kommt es weiter "
    "als CP-SAT, das am ganzen Modell kaum über die Startlösung hinauskommt, aber nicht so weit wie die Lokalsuche. Andere Nachbarschaften, "
    "längere Teilzeiten oder ein anderer Unterlöser sind nicht gemessen.")

EXP3_TEXT = """
Ein Löser meldet am Ende einen **Zielwert**. Ob dieser Wert die Kosten des Plans sind, hängt am Modell: Sind die Hilfsgrößen der weichen Regeln
(z. B. „Einzelstunde“) nur nach unten gebunden, darf der Löser sie höher setzen als nötig. Beim bewiesenen Optimum schadet das nicht, denn
dann drückt das Ziel jede Hilfsgröße auf ihr Minimum. Bei einem Plan, den der Löser nur gefunden, aber nicht zu Ende verbessert hat,
kann der gemeldete Wert **über den echten Kosten** liegen. Darum zählt in dieser Demo jede Zahl ein eigener Prüfer.

Das Handbeispiel: drei Kurse (A und C bei Lehrkraft L1, B bei L2), zwei Tage zu drei Stunden, zwei Räume (60 und 80 Plätze),
Curricula {A, B} und {B, C}, L2 in der ersten Stunde von Tag 1 gesperrt. Plan O ist ein Optimum mit 3 Strafpunkten.
"""

FALLE_UNTERSCHRIFT = ("Eingefroren: alle Läufe von CP-SAT nach 4 s, links mit dem Modell der Vormessung (nur untere Schranken), rechts mit dem "
                      "Modell der Demo. „Zielwert über Prüfer“ heißt: Der Löser hat einen höheren Wert gemeldet, als der Prüfer für denselben "
                      "Plan zählt.")

def exp4_text():
    from ctt_pruefer import GEWICHTE, WEICH_NAME, bewerte

    b = bewerte(I.handbeispiel(), I.P0_PER, I.P0_RAUM)
    teile = ", ".join(f"{WEICH_NAME[a]} {b['weich'][a]} × {GEWICHTE[a]}" for a in WEICH_NAME if b["weich"][a])
    return f"""
**Fix-and-Optimize** hält einen Teil des Plans fest und lässt den Löser nur den Rest neu setzen. Das Teilproblem ist klein genug für einen
Beweis in Bruchteilen einer Sekunde, aber das Ergebnis hängt davon ab, **was** frei wird: Liegt der Fehler im festgehaltenen Teil,
findet der Schritt ihn nicht. In der Messung gibt Fix-and-Optimize nur ganze Curricula frei (die Wahl „Tag frei“ unten gibt es nur am
Handbeispiel): Kurse, die in keinem Curriculum liegen (in den 10 großen Plänen 4 bis 10 von 40), bleiben auf ihrem Platz aus dem
Startplan; wie viel das ausmacht, ist nicht gemessen.
Fix-and-Optimize gehört zu den Matheuristiken. Den Wettbewerb ITC 2019 gewann nach der Übersicht von Ceschia, Di Gaspero und Schaerf (2022)
das Team DSU mit einer Fix-and-Optimize-Matheuristik, dort auf einer anderen Aufgabe (mit Zuteilung der Studierenden) und ohne Zeit- und
Technikgrenzen.

Das Handbeispiel ab dem Startplan P0 ({b['kosten']} Strafpunkte: {teile}):
"""

EXP5_TEXT = """
Lehrkraft L1 (Kurse A und C) fällt in der ersten Stunde von Tag 1 aus. Der bisherige Plan O ist dort nicht mehr zulässig. Neu planen
heißt abwägen: möglichst wenige Strafpunkte **und** möglichst wenige geänderte Vorlesungen (eine Änderung = eine Vorlesung in anderer
Stunde oder anderem Raum). Die Regel „Kosten + λ × Änderungen“ macht das Gewicht λ sichtbar; „lexikografisch“ heißt: erst die Kosten,
bei Gleichstand die Änderungen. Gerechnet wird durch vollständige Aufzählung aller zulässigen Pläne des Handbeispiels.
"""

UMPLAN_UNTERSCHRIFT = ("Bei λ = 0 sind alle gleich guten Pläne gleich gut; die Zahl der Änderungen schwankt dann zwischen ihnen. "
                       "Nur am Handbeispiel gerechnet, nicht auf den großen Plänen der Messung.")

GRENZEN = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Ein Worker, 4 s je Verfahren** | CP-SAT nutzt sonst mehrere Suchstrategien parallel; mit mehr Kernen oder mehr Zeit kann sich die Grenze verschieben (nicht gemessen; nur ein Nachtrag mit 20 s für Lokalsuche und Fix-and-Optimize). | eigene Messung mit mehr Workern |
| **Erfundene Instanzen eines Erzeugers** | Viele Optima sind hier 0: Zufallsinstanzen sind oft leichter als echte Pläne. Schwer im schlimmsten Fall heißt nicht schwer im Zufall. | Benchmark-Instanzen (ITC 2007) wären der nächste Schritt |
| **Einfache Fix-and-Optimize-Fassung** | Teilmodell mit CP-SAT, Bruchteile einer Sekunde je Schritt, Nachbarschaft aus ganzen Curricula (Kurse ohne Curriculum werden nie frei; in den großen Plänen 4 bis 10 von 40). Andere Nachbarschaften, MIP-Unterlöser oder längere Teilzeiten sind nicht gemessen. | – |
| **Keine Raumstabilität, Springstunde statt ITC-Regel** | Mit der Raumstabilität aus ITC 2007 ändern sich die Zahlen; das Modell ist ITC-ähnlich, nicht ITC. | – |
| **Prüferkosten als einzige Zahl** | Der Zielwert eines Lösers ist nur so gut wie sein Modell (Experiment „Die Zielwert-Falle“). | – |
"""

ANNAHMEN = """
**Annahmen.** Alle Pläne sind erfunden (Erzeuger mit festen Zufalls-Seeds, Handbeispiel von Hand). Kosten zählt ein eigener Prüfer aus der
Definition. Die Messung lief mit einem Rechenkern je Verfahren, 4 s Wanduhr, auf einem durch andere Rechnungen belasteten Rechner.

**Grenzen.** Je Zelle (Größe × Dichte) 5 Instanzen, je Verfahren 2 oder 3 Lauf-Seeds: Die Urteile folgen einer vorab festgelegten Rauschregel
und gelten für diese Instanzen, Zeiten und Einstellungen. Die Abstimmung von Lokalsuche und Fix-and-Optimize wählte Randzellen des Rasters
(siehe README); CP-SAT wurde nicht abgestimmt (Startlösung als Hinweis, sonst Standard).

**Bekannte Probleme und Unsicherheiten.** Die eingefrorenen Läufe hängen an der Wanduhr und lassen sich nicht bitgleich wiederholen;
nachgerechnet sind die Pläne (Prüfer), nicht die Zeiten. Die Live-Rechnung nutzt eine feste Zahl von Bewertungen statt der Wanduhr.
Die Gewichte 1, 5, 2 sind die der ITC-2007-Fassung, wie Bellio u. a. (arXiv 1409.7186, Abschnitt 4.3) sie angeben. Nur an erfundenen Beispielen geprüft.
"""

FORMULIERUNG = [
    r"""
**Lesehilfe.** Gegeben sind Kurse $c$ mit $L_c$ Vorlesungen, Mindesttagen $w_c$, Studierenden $s_c$ und Lehrkraft $t(c)$; Perioden $p$
(Tag $d(p)$, Stunde im Tag), Räume $r$ mit Plätzen $k_r$, Curricula $q$ (Kursmengen) und gesperrte Paare $(c, p) \in U$. Gesucht ist ein Plan
mit möglichst wenigen weichen Strafpunkten, ohne harte Verletzung. Das ist das Modell, das CP-SAT und Fix-and-Optimize in der Demo lösen.

| Symbol | Bedeutung |
|---|---|
| $y_{cp} \in \{0, 1\}$ | Kurs $c$ hat in Periode $p$ eine Vorlesung (nur für $(c, p) \notin U$) |
| $z_{cpr} \in \{0, 1\}$ | diese Vorlesung liegt in Raum $r$ |
| $u_{cd}$, $m_c$ | Kurs $c$ hat am Tag $d$ eine Vorlesung; fehlende Mindesttage |
| $o_{qp}$, $e_{qp}$ | Vorlesungen des Curriculums $q$ in $p$; Einzelstunde |
| $a_{tp}$, $b_{tp}$, $f_{tp}$, $g_{tp}$ | Vorlesungen der Lehrkraft $t$ in $p$; vorher belegt; nachher belegt; Springstunde |

**Harte Regeln.**
""",
    r"""
$$\sum_{r} z_{cpr} = y_{cp}, \qquad \sum_{p} y_{cp} = L_c \qquad \text{für alle } c, p$$
""",
    r"""
$$\sum_{c} z_{cpr} \le 1, \qquad \sum_{c \in q} y_{cp} \le 1, \qquad \sum_{c:\, t(c) = t} y_{cp} \le 1 \qquad \text{für alle } p, r, q, t$$
""",
    r"""
**Weiche Regeln, Hilfsgrößen beidseitig gebunden** (so meldet der Löser für jeden Plan genau die Prüferkosten). Mindesttage:
""",
    r"""
$$u_{cd} = \max_{p \in d} y_{cp}, \qquad m_c = \max\Big(0,\; w_c - \sum_{d} u_{cd}\Big)$$
""",
    r"""
Einzelstunde mit $o_{qp} = \sum_{c \in q} y_{cp}$ und den Nachbarperioden $p \pm 1$ desselben Tages:
""",
    r"""
$$e_{qp} \ge o_{qp} - o_{q,p-1} - o_{q,p+1}, \qquad e_{qp} \le o_{qp}, \qquad e_{qp} \le 1 - o_{q,p\pm 1}$$
""",
    r"""
Springstunde der Lehrkraft $t$ in einer inneren Stunde $p$ mit $a_{tp} = \sum_{c:\, t(c) = t} y_{cp}$ ($p' < p$ und $p' > p$ am selben Tag):
""",
    r"""
$$b_{tp} = \max_{p' < p} a_{tp'}, \qquad f_{tp} = \max_{p' > p} a_{tp'}, \qquad g_{tp} \ge b_{tp} + f_{tp} - 1 - a_{tp}, \qquad g_{tp} \le \min(b_{tp}, f_{tp}, 1 - a_{tp})$$
""",
    r"""
**Ziel.**
""",
    r"""
$$\min \; \sum_{c, p, r} \max(0, s_c - k_r)\, z_{cpr} \;+\; 5 \sum_{c} m_c \;+\; 2 \sum_{q, p} e_{qp} \;+\; \sum_{t, p} g_{tp}$$
""",
    r"""
Der Prüfer zählt dieselben vier Strafen aus der Definition (über alle Paare von Vorlesungen) und dazu 1000 je harter Verletzung;
im Modell sind harte Verletzungen ausgeschlossen. **Modell der Vormessung:** dieselben Regeln, aber nur die unteren Schranken
($u_{cd} \le \sum_{p \in d} y_{cp}$, $m_c \ge w_c - \sum_d u_{cd}$, $e_{qp} \ge \dots$, $g_{tp} \ge \dots$): Beim Optimum stimmt der Zielwert,
bei einem Plan unter der Zeitgrenze kann er über den Prüferkosten liegen (Experiment „Die Zielwert-Falle“).
Die Gewichte 1, 5, 2 sind die der ITC-2007-Fassung, wie Bellio u. a. (arXiv 1409.7186, Abschnitt 4.3) sie angeben; die
Springstunde ist nicht Teil von ITC 2007, die dortige Raumstabilität (Gewicht 1) fehlt hier bewusst.
""",
]
