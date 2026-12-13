"""Faustregel R2 (Startlösung aller Verfahren): engster Kurs zuerst, billigste zulässige Periode.

Je Schritt: unter den Kursen mit offenen Vorlesungen der mit den wenigsten zulässigen Perioden (Gleichstand: mehr offene
Vorlesungen zuerst, dann Zufall); seine nächste Vorlesung kommt in die Periode mit dem kleinsten Kostenzuwachs, im
passendsten freien Raum (kleinster Raum mit genug Plätzen, sonst der größte)."""

from ctt_rng import SplitMix64
from ctt_zustand import Zustand


def bester_raum(z: Zustand, p: int, c: int) -> int:
    """Kleinster freie Raum mit genug Plätzen für Kurs c in Periode p; gibt es keinen, der größte freie; −1 wenn alles belegt."""
    caps = z.caps
    stud = z.stud[c]
    best = -1
    for r in range(len(caps)):
        if z.belegt[p][r] < 0:
            if caps[r] >= stud:
                if best < 0 or caps[best] < stud or caps[r] < caps[best]:
                    best = r
            elif best < 0 or (caps[best] < stud and caps[r] > caps[best]):
                best = r
    return best


def zulaessig(z: Zustand, c: int, p: int) -> bool:
    """Kann eine Vorlesung von Kurs c in Periode p ohne harte Verletzung stehen (frei, nicht gesperrt, kein Konflikt)?"""
    if z.unav[c][p] or z.frei[p] == 0 or z.ct[z.tch[c]][p]:
        return False
    return all(not z.cq[q][p] for q in z.cc[c])


def wahl(rng: SplitMix64, kandidaten: list):
    """Gleichstand per Zufall auflösen (ein Zug aus dem Generator)."""
    return kandidaten[rng.below(len(kandidaten))]


def faustregel_r2(inst, rng: SplitMix64):
    """Startplan nach R2; gibt (per, raum) zurück. Findet ein Kurs keine zulässige Periode, kommt er in eine mit freiem Raum
    (dann mit harter Verletzung, der Prüfer zählt sie)."""
    z = Zustand(inst)
    offen = [inst.kurse[c]["L"] for c in range(inst.nc)]
    vorl = [[] for _ in range(inst.nc)]
    for l, c in enumerate(inst.vorl_kurs):
        vorl[c].append(l)
    while True:
        kand = [c for c in range(inst.nc) if offen[c] > 0]
        if not kand:
            break
        bestkey, bestc, fs_von = None, [], {}
        for c in kand:
            fs = [p for p in range(inst.nper) if zulaessig(z, c, p)]
            fs_von[c] = fs
            key = (len(fs), -offen[c])
            if bestkey is None or key < bestkey:
                bestkey, bestc = key, [c]
            elif key == bestkey:
                bestc.append(c)
        c = wahl(rng, bestc)
        l = vorl[c][inst.kurse[c]["L"] - offen[c]]
        offen[c] -= 1
        fs = fs_von[c] or [p for p in range(inst.nper) if z.frei[p] > 0]
        best, bestp = None, []
        for p in fs:
            r = bester_raum(z, p, c)
            d = z.einfuegen(l, p, r)
            z.entfernen(l)
            if best is None or d < best:
                best, bestp = d, [(p, r)]
            elif d == best:
                bestp.append((p, r))
        p, r = wahl(rng, bestp)
        z.einfuegen(l, p, r)
    return z.per, z.raum


def startplan(inst):
    """R2 mit dem festen Zufalls-Seed 0 für Gleichstände (die Startlösung aller Verfahren in Messung und App)."""
    return faustregel_r2(inst, SplitMix64(0))
