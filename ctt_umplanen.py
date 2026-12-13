"""Umplanen nach einem Ausfall am Handbeispiel: Kosten des neuen Plans gegen die Zahl der Änderungen am alten Plan.

Änderung = Vorlesung des alten Plans, deren (Periode, Raum) im neuen Plan nicht mehr vom selben Kurs belegt ist.
Alle Pläne werden aufgezählt (nur für winzige Instanzen: je Kurs L verschiedene Plätze (Periode, Raum)); die Wahl folgt einer
Regel: λ = 0 „irgendein bester Plan“ (alle gleich guten zählen gleich), λ > 0 „Kosten + λ · Änderungen“, „lexikografisch“
erst Kosten, dann Änderungen."""

from itertools import combinations, product

from ctt_pruefer import bewerte


def alle_plaene(inst):
    """Alle Pläne als (per, raum) in Vorlesungsreihenfolge; je Kurs eine Menge von L verschiedenen Plätzen."""
    plaetze = [(p, r) for p in range(inst.nper) for r in range(inst.nr)]
    je_kurs = [list(combinations(plaetze, inst.kurse[c]["L"])) for c in range(inst.nc)]
    for wahl in product(*je_kurs):
        per, raum = [], []
        for c in range(inst.nc):
            for p, r in wahl[c]:
                per.append(p)
                raum.append(r)
        yield per, raum


def zulaessige_plaene(inst):
    """(Kosten, per, raum) aller hart zulässigen Pläne."""
    aus = []
    for per, raum in alle_plaene(inst):
        e = bewerte(inst, per, raum)
        if e["hart_summe"] == 0:
            aus.append((e["kosten"], per, raum))
    return aus


def aenderungen(inst, alt_per, alt_raum, neu_per, neu_raum) -> int:
    """Zahl der Vorlesungen des alten Plans, deren Platz im neuen Plan nicht mehr derselbe Kurs belegt."""
    neu = {(c, neu_per[l], neu_raum[l]) for l, c in enumerate(inst.vorl_kurs)}
    return sum(1 for l, c in enumerate(inst.vorl_kurs) if (c, alt_per[l], alt_raum[l]) not in neu)


REGELN = ("λ = 0", "λ = 1", "λ = 10", "lexikografisch")


def waehle(inst, plaene, alt_per, alt_raum, regel):
    """Ergebnis einer Regel über die aufgezählten Pläne: Kosten und Änderungen der gewählten Pläne.
    Gibt {"kosten", "aend_min", "aend_max", "aend_mittel", "anzahl"} zurück (bei mehreren gleich guten Plänen alle)."""
    werte = [(k, aenderungen(inst, alt_per, alt_raum, per, raum)) for k, per, raum in plaene]
    if regel == "λ = 0":
        best = min(k for k, a in werte)
        gew = [(k, a) for k, a in werte if k == best]
    elif regel == "lexikografisch":
        best = min(werte)
        gew = [w for w in werte if w == best]
    else:
        lam = {"λ = 1": 1, "λ = 10": 10}[regel]
        best = min(k + lam * a for k, a in werte)
        gew = [(k, a) for k, a in werte if k + lam * a == best]
    ks = {k for k, a in gew}
    aend = [a for k, a in gew]
    return {"kosten": min(ks), "kosten_max": max(ks), "aend_min": min(aend), "aend_max": max(aend),
            "aend_mittel": sum(aend) / len(aend), "anzahl": len(gew)}
