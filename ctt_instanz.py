"""Instanzen: erfundene Vorlesungspläne im Stil von ITC 2007 Track 3 (Curriculum-Based Course Timetabling).

Eine Instanz hat D Tage zu je PD Stunden (Perioden p = Tag · PD + Stunde), Kurse (Lehrkraft, Zahl der Vorlesungen,
Mindesttage, Studierende), Räume (Plätze), Curricula (Kursgruppen, die sich nicht überschneiden dürfen) und Sperrzeiten
(Kurs, Periode). Alle Instanzen sind erfunden („Kurs 7“, „Lehrkraft 3“); der Zufall kommt aus SplitMix64 (`ctt_rng.py`)."""

import math
from dataclasses import dataclass, field

from ctt_rng import SplitMix64

GROESSEN = {"S": 10, "M": 20, "L": 40}           # Zahl der Kurse je Größe
GROESSEN_NAME = {"S": "klein", "M": "mittel", "L": "groß"}
DICHTE_NAME = {False: "locker", True: "dicht"}


@dataclass
class Instanz:
    """Eine Vorlesungsplan-Aufgabe. Abgeleitete Listen (Vorlesung → Kurs, Kurs → Curricula, Sperrmatrix) entstehen im Konstruktor."""

    name: str
    D: int
    PD: int
    kurse: list            # je Kurs {"t": Lehrkraft, "L": Vorlesungen, "mwd": Mindesttage, "stud": Studierende}
    raeume: list           # Plätze je Raum
    curricula: list        # je Curriculum sortierte Liste von Kursen
    sperren: set = field(default_factory=set)   # {(Kurs, Periode)}

    def __post_init__(self):
        self.nper = self.D * self.PD
        self.nc = len(self.kurse)
        self.nt = 1 + max(k["t"] for k in self.kurse)
        self.nr = len(self.raeume)
        self.nq = len(self.curricula)
        self.lehrkraft = [k["t"] for k in self.kurse]
        self.vorl_kurs = [c for c in range(self.nc) for _ in range(self.kurse[c]["L"])]
        self.nl = len(self.vorl_kurs)
        self.kurs_curr = [[q for q in range(self.nq) if c in self.curricula[q]] for c in range(self.nc)]
        self.gesperrt = [[(c, p) in self.sperren for p in range(self.nper)] for c in range(self.nc)]


def randint(g: SplitMix64, a: int, b: int) -> int:
    """Ganzzahl in a..b (beide eingeschlossen)."""
    return a + g.below(b - a + 1)


def stichprobe(g: SplitMix64, folge, k: int) -> list:
    """k verschiedene Elemente in Ziehungsreihenfolge (ohne Zurücklegen)."""
    pool = list(folge)
    return [pool.pop(g.below(len(pool))) for _ in range(k)]


def erzeuge(n_kurse: int, dicht: bool, seed: int, D: int = 5, PD: int = 6, Lmax: int = 4) -> Instanz:
    """Erzeuger des Plans (wie die Vormessung v04): dicht = Belegung 0,8, Sperrdichte 0,2, Curricula mit 4 bis 6 Kursen;
    locker = 0,5, 0,1, 3 bis 4 Kurse. Rund zwei Kurse je Lehrkraft, Räume mit 40/60/80/120 Plätzen (der größte hat 120)."""
    g = SplitMix64(seed)
    belegung = 0.8 if dicht else 0.5
    sperrdichte = 0.2 if dicht else 0.1
    qlo, qhi = (4, 6) if dicht else (3, 4)
    nper = D * PD
    n_t = max(2, round(n_kurse / 2))
    kurse = []
    for _ in range(n_kurse):
        L = randint(g, 1, Lmax)
        kurse.append({"t": g.below(n_t), "L": L, "mwd": randint(g, 1, min(L, D)), "stud": randint(g, 10, 120)})
    benutzt = sorted({k["t"] for k in kurse})
    neu = {t: i for i, t in enumerate(benutzt)}
    for k in kurse:
        k["t"] = neu[k["t"]]
    gesamt = sum(k["L"] for k in kurse)
    R = max(1, math.ceil(gesamt / (nper * belegung)))
    raeume = sorted([40, 60, 80, 120][g.below(4)] for _ in range(R))
    raeume[-1] = 120
    nq = max(1, round(n_kurse / 2.5))
    curricula = []
    for _ in range(nq):
        k = min(n_kurse, randint(g, qlo, qhi))
        curricula.append(sorted(stichprobe(g, range(n_kurse), k)))
    sperren = set()
    k_s = round(sperrdichte * nper)
    for t in range(len(benutzt)):
        ps = stichprobe(g, range(nper), k_s)
        for c in range(n_kurse):
            if kurse[c]["t"] == t:
                for p in ps:
                    sperren.add((c, p))
    name = "n%d_%s_s%d" % (n_kurse, "dicht" if dicht else "locker", seed)
    return Instanz(name, D, PD, kurse, raeume, curricula, sperren)


def instanz_seed(groesse: str, dicht: bool, k: int) -> int:
    """Instanz-Seed der Messung (wie im Plan): 40000 + 1000 · Größenindex + 100 bei dicht + k, k = 1..5."""
    return 40000 + 1000 * list(GROESSEN).index(groesse) + (100 if dicht else 0) + k


def abstimm_seed(groesse: str, dicht: bool, k: int) -> int:
    """Instanz-Seeds der Abstimmung (getrennt von der Messung): 90000 + … wie oben."""
    return 90000 + 1000 * list(GROESSEN).index(groesse) + (100 if dicht else 0) + k


def handbeispiel(sperren_extra=()) -> Instanz:
    """Erfundene Hochschule: 2 Tage × 3 Stunden, Räume R0 (60) und R1 (80). Kurse A (Lehrkraft L1, 2 Vorlesungen,
    2 Mindesttage, 50 Studierende), B (L2, 2, 2, 70), C (L1, 1, 1, 40); Curricula {A, B}, {B, C}; B nicht in Stunde 0.
    `sperren_extra`: zusätzliche Sperren (Kurs, Periode), z. B. für das Umplanen."""
    kurse = [{"t": 0, "L": 2, "mwd": 2, "stud": 50},
             {"t": 1, "L": 2, "mwd": 2, "stud": 70},
             {"t": 0, "L": 1, "mwd": 1, "stud": 40}]
    return Instanz("handbeispiel", 2, 3, kurse, [60, 80], [[0, 1], [1, 2]], {(1, 0)} | set(sperren_extra))


KURSNAME_HAND = ("A", "B", "C")
# Startplan P0 des Handbeispiels je Vorlesung (Reihenfolge A, A, B, B, C): A0 R0, A3 R0, B1 R1, B5 R0, C2 R0
P0_PER, P0_RAUM = [0, 3, 1, 5, 2], [0, 0, 1, 0, 0]
# Plan O nach einem Zug (B von (5, R0) nach (4, R1)), ein Optimum
O_PER, O_RAUM = [0, 3, 1, 4, 2], [0, 0, 1, 1, 0]
