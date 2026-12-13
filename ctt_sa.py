"""Simulated Annealing (SA) als Lokalsuche: zufälliger Zug (Verschieben oder Tauschen), Annahme nach Metropolis, geometrische Abkühlung.

Einheiten: `vorschlag` (Zug ziehen), `temperatur` (Abkühlplan), `annehmen` (Akzeptanzregel), `lauf` (Schleife).
Abbruch nach Wanduhr (`budget_s`, so in der Messung) oder nach einer festen Zahl Bewertungen (`max_bew`, so live in der App,
damit ein Lauf auf jedem Rechner dasselbe Ergebnis gibt, bis auf die letzte Binärstelle von `math.exp`)."""

import math
import time

from ctt_rng import SplitMix64
from ctt_zustand import Zustand


def vorschlag(rng: SplitMix64, nl: int, nper: int, nr: int):
    """Zufällige Vorlesung auf zufällige (Periode, Raum); ist der Platz belegt, wird getauscht (das macht `Zustand.zug`)."""
    return rng.below(nl), rng.below(nper), rng.below(nr)


def temperatur(T0: float, Tend: float, anteil: float) -> float:
    """Geometrisch von T0 (anteil 0) nach Tend (anteil 1)."""
    return T0 * math.exp(math.log(Tend / T0) * anteil)


def annehmen(delta: int, T: float, u: float) -> bool:
    """Metropolis: Verbesserung und Gleichstand immer, Verschlechterung mit Wahrscheinlichkeit exp(−delta / T)."""
    return delta <= 0 or u < math.exp(-delta / T)


def duenne(spur: list, k: int = 60) -> list:
    """Verlauf (Zeit, bester Wert) auf höchstens k Punkte ausdünnen; erster und letzter Punkt bleiben."""
    if len(spur) <= k:
        return list(spur)
    idx = sorted({round(i * (len(spur) - 1) / (k - 1)) for i in range(k)})
    return [spur[i] for i in idx]


def lauf(inst, per, raum, T0=3.0, Tend=0.02, seed=0, budget_s=None, max_bew=None, uhr=time.perf_counter):
    """SA ab dem Plan (per, raum). Gibt den besten Plan, seinen Wert, die Zahl der Bewertungen und den Verlauf zurück.
    `drift` = volle Neubewertung minus mitgeführter Wert am Ende (muss 0 sein)."""
    if (budget_s is None) == (max_bew is None):
        raise ValueError("genau eines von budget_s und max_bew angeben")
    z = Zustand(inst, per, raum)
    rng = SplitMix64(seed)
    nl, nper, nr = inst.nl, inst.nper, inst.nr
    cur = best = z.kosten
    best_per, best_raum = list(z.per), list(z.raum)
    t0 = uhr()
    bew = 0
    T = T0
    spur = [(0.0, best)]
    while True:
        if budget_s is None or (bew & 63) == 0:      # Wanduhr nur alle 64 Bewertungen lesen; feste Zahl genau einhalten
            if budget_s is not None:
                el = uhr() - t0
                if el >= budget_s:
                    break
                T = temperatur(T0, Tend, el / budget_s)
            else:
                if bew >= max_bew:
                    break
                T = temperatur(T0, Tend, bew / max_bew)
        l, p, r = vorschlag(rng, nl, nper, nr)
        p0, r0 = z.per[l], z.raum[l]
        if p == p0 and r == r0:
            continue
        d = z.zug(l, p, r)
        bew += 1
        if annehmen(d, T, rng.random()):
            cur += d
            if cur < best:
                best = cur
                best_per, best_raum = list(z.per), list(z.raum)
                spur.append((uhr() - t0 if budget_s is not None else float(bew), best))
        else:
            z.zug(l, p0, r0)
    ende = uhr() - t0 if budget_s is not None else float(bew)
    spur.append((ende, best))
    return {"wert": best, "per": best_per, "raum": best_raum, "bewertungen": bew, "drift": z.voll() - cur,
            "spur": duenne(spur)}
