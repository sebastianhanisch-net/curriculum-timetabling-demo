"""Zweite Rechnung für test_claims.py: liest die Rohdaten aus ctt_eingefroren.json selbst, ohne ctt_daten und ctt_evaluation."""

import json
import statistics
from pathlib import Path

DATEI = Path(__file__).resolve().parent.parent / "ctt_eingefroren.json"


def roh():
    return json.loads(DATEI.read_text(encoding="utf-8"))


def mittel_je_instanz():
    """{inst: {"groesse", "dicht", verfahren: Mittel}} aus den Hauptläufen."""
    aus = {}
    for z in roh()["haupt"]:
        e = aus.setdefault(z["inst"], {"groesse": z["groesse"], "dicht": z["dicht"], "r2": z["r2"], "_l": {}})
        e["_l"].setdefault(z["verfahren"], []).append(z["kosten"])
    for e in aus.values():
        for v, ks in e["_l"].items():
            e[v] = statistics.fmean(ks)
    return aus


def auswahl(groesse, dicht=None):
    return [e for e in mittel_je_instanz().values() if e["groesse"] == groesse and (dicht is None or e["dicht"] == dicht)]


def paar(sel, a, b):
    """Mittel, Standardfehler (statistics.stdev / √n), besser, gleich, schlechter."""
    d = [e[a] - e[b] for e in sel]
    se = statistics.stdev(d) / len(d) ** 0.5
    return statistics.fmean(d), se, sum(x < 0 for x in d), sum(x == 0 for x in d), sum(x > 0 for x in d)


def regel(m, se, b, g, s):
    if b + s == 0 or abs(m) <= se:
        return "gleichauf"
    if m < -2 * se and b >= 2 * (b + s) / 3:
        return "vorn"
    if m > 2 * se and s >= 2 * (b + s) / 3:
        return "zurück"
    return "nicht entschieden"
