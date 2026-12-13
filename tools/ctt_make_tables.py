"""Baut ctt_eingefroren.json aus den Rohläufen tools/messung/*.jsonl (Messung: tools/ctt_messung.py) oder prüft sie (--check).

Die Läufe selbst hängen an der Wanduhr und lassen sich nicht bitgleich wiederholen. Nachrechenbar ist alles andere:
--check baut jede Instanz mit dem Erzeuger neu (Zahl der Vorlesungen, Räume, Kosten der Startlösung R2), bewertet jeden
gespeicherten Plan mit dem Prüfer neu (Kosten, harte Verletzungen) und vergleicht die Datei mit dem Neubau aus den Rohläufen.
Aufruf (aus dem Demo-Ordner): python -X utf8 -B tools/ctt_make_tables.py [--check]"""

import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

import ctt_instanz as I  # noqa: E402
import ctt_regel as R  # noqa: E402
from ctt_pruefer import bewerte  # noqa: E402

DATEI = HIER.parent / "ctt_eingefroren.json"
TEILE = ("abstimmung", "haupt", "bezug", "nachtrag")


def neu_bauen() -> dict:
    sys.path.insert(0, str(HIER))
    import ctt_messung as M

    daten = {t: [json.loads(x) for x in open(HIER / "messung" / f"{t}.jsonl", encoding="utf-8")] for t in TEILE}
    g = M.gewaehlt()
    daten["gewaehlt"] = {k: {"cfg": v["cfg"], "zelle": v["zelle"], "rang": [round(x, 4) for x in v["rang"]]} for k, v in g.items()}
    daten["raster"] = {"SA": M.SA_RASTER, "FO": M.FO_RASTER}
    daten["budget_s"] = M.BUDGET
    return daten


def dekodiere(nr, plan):
    return [x // nr for x in plan], [x % nr for x in plan]


def pruefe(daten) -> int:
    n = 0
    cache = {}
    for teil in ("haupt", "bezug", "nachtrag"):
        for z in daten[teil]:
            key = (z["groesse"], z["dicht"], z["seed"])
            if key not in cache:
                inst = I.erzeuge(I.GROESSEN[z["groesse"]], z["dicht"], z["seed"])
                per, raum = R.startplan(inst)
                cache[key] = (inst, bewerte(inst, per, raum))
            inst, e0 = cache[key]
            assert (inst.name, inst.nl, inst.nr, e0["kosten"], e0["hart_summe"]) == (z["inst"], z["nl"], z["nr"], z["r2"], z["r2_hart"]), z["inst"]
            n += 1
            if z.get("plan") is None:
                continue
            per, raum = dekodiere(inst.nr, z["plan"])
            e = bewerte(inst, per, raum)
            assert e["kosten"] == z["kosten"] and e["hart_summe"] == z["hart"] == 0 and e["weich"] == z["weich"], (teil, z["inst"])
            n += 1
            if z.get("verfahren", "CP") == "CP" and z.get("ziel") is not None:
                assert abs(z["ziel"] - z["kosten"]) < 1e-6, ("CP beidseitig: Zielwert != Prüfer", z["inst"])
                n += 1
    return n


if __name__ == "__main__":
    daten = neu_bauen()
    n = pruefe(daten)
    if "--check" in sys.argv:
        assert json.loads(DATEI.read_text(encoding="utf-8")) == json.loads(json.dumps(daten)), "ctt_eingefroren.json weicht vom Neubau ab"
        n += 1
    else:
        DATEI.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"GESAMT: {n} Prüfungen, 0 Fehler")
