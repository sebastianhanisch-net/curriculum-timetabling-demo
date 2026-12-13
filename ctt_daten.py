"""Eingefrorene Messung (ctt_eingefroren.json, Erzeugerskript tools/ctt_make_tables.py) und ihre Auswertung.

Je Instanz zählt je Verfahren das Mittel über die Lauf-Seeds (SA 3, FO 3, CP-SAT 2). Alle Kosten sind Prüferkosten."""

import json
from functools import lru_cache
from pathlib import Path

from ctt_evaluation import gepaart, urteil

DATEI = Path(__file__).resolve().parent / "ctt_eingefroren.json"
VERFAHREN = ("SA", "FO", "CP", "CProh")
PAARE = (("SA", "CP"), ("FO", "SA"), ("FO", "CP"))


@lru_cache(maxsize=1)
def lade() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def instanzen() -> tuple:
    """Je Instanz ein dict: Kopf (groesse, dicht, seed, inst, nl, nr, r2), Läufe je Verfahren, Mittel, Bezug, Bestes, Beweis."""
    d = lade()
    aus, nach_name = [], {}
    for z in d["haupt"]:
        if z["inst"] not in nach_name:
            kopf = {k: z[k] for k in ("groesse", "dicht", "seed", "inst", "nl", "nr", "r2", "r2_hart")}
            kopf["laeufe"] = {v: [] for v in VERFAHREN}
            nach_name[z["inst"]] = kopf
            aus.append(kopf)
        nach_name[z["inst"]]["laeufe"][z["verfahren"]].append(z)
    bezug = {z["inst"]: z for z in d["bezug"]}
    for I in aus:
        for v in VERFAHREN:
            ks = [z["kosten"] for z in I["laeufe"][v]]
            I[v] = sum(ks) / len(ks)
        I["bezug"] = bezug.get(I["inst"])
        alle = [z["kosten"] for v in VERFAHREN for z in I["laeufe"][v]]
        schranken = [z["schranke"] for v in ("CP", "CProh") for z in I["laeufe"][v]]
        bewiesen = any(z["status"] == "OPTIMAL" for v in ("CP", "CProh") for z in I["laeufe"][v])
        if I["bezug"] is not None:
            alle.append(I["bezug"]["kosten"])
            schranken.append(I["bezug"]["schranke"])
            bewiesen = bewiesen or I["bezug"]["status"] == "OPTIMAL"
        I["bestes"] = min(alle)
        I["schranke"] = max(schranken)
        # bewiesen: ein Löser meldet OPTIMAL, oder das Beste ist 0 (Kosten sind nie negativ), oder Schranke = Bestes
        I["bewiesen"] = bewiesen or I["bestes"] == 0 or I["schranke"] >= I["bestes"] - 1e-9
    return tuple(aus)


def auswahl(groesse=None, dicht=None) -> list:
    return [I for I in instanzen() if (groesse is None or I["groesse"] == groesse) and (dicht is None or I["dicht"] == dicht)]


def instanz(groesse, dicht, k):
    """k-te Instanz (1..5) einer Zelle."""
    return auswahl(groesse, dicht)[k - 1]


def paar_stats(sel, a, b):
    return gepaart([I[a] for I in sel], [I[b] for I in sel])


def zelle(groesse, dicht):
    """Paarvergleiche einer Zelle (dicht None = ganze Größe): {(a, b): (stats, urteil)}."""
    sel = auswahl(groesse, dicht)
    aus = {}
    for a, b in PAARE + (("CP", "CProh"),):
        st = paar_stats(sel, a, b)
        aus[a, b] = (st, urteil(*st))
    return aus


def spanne(sel, v):
    """Mittlere Spanne über die Lauf-Seeds je Instanz und die größte."""
    sp = [max(z["kosten"] for z in I["laeufe"][v]) - min(z["kosten"] for z in I["laeufe"][v]) for I in sel]
    return sum(sp) / len(sp), max(sp)


def rangwechsel_fo_sa(sel):
    """Instanzen, auf denen FO und SA je Seed-Paar (i, i) die Reihenfolge wechseln."""
    n = 0
    for I in sel:
        zeichen = {(f["kosten"] > s["kosten"]) - (f["kosten"] < s["kosten"]) for f, s in zip(I["laeufe"]["FO"], I["laeufe"]["SA"])}
        n += 1 in zeichen and -1 in zeichen
    return n


def falle(groesse, v="CProh"):
    """Zielwert gegen Prüfer in den Läufen von v: (Läufe mit Zielwert über Prüfer, Läufe, größter Überhang, Lauf dazu)."""
    laeufe = [z for I in auswahl(groesse) for z in I["laeufe"][v] if z["ziel"] is not None]
    ueber = [z for z in laeufe if z["ziel"] - z["kosten"] > 1e-6]
    groesster = max(laeufe, key=lambda z: (z["ziel"] - z["kosten"], -z["kosten"])) if laeufe else None
    return len(ueber), len(laeufe), (groesster["ziel"] - groesster["kosten"]) if groesster else 0, groesster


def status_zahl(groesse, v="CP"):
    out = {}
    for I in auswahl(groesse):
        for z in I["laeufe"][v]:
            out[z["status"]] = out.get(z["status"], 0) + 1
    return out


def bestes_erreicht(groesse, v):
    """Läufe von v, die das Beste dieser Messung erreichen, und alle Läufe."""
    sel = auswahl(groesse)
    return sum(1 for I in sel for z in I["laeufe"][v] if z["kosten"] == I["bestes"]), sum(len(I["laeufe"][v]) for I in sel)


def je_instanz(sel, a, b):
    """(a besser, a schlechter) gezählt in Instanzen, Vergleich der Mittel über die Seeds."""
    return sum(1 for I in sel if I[a] < I[b]), sum(1 for I in sel if I[a] > I[b])
