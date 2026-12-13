"""Eingefrorene Messung: Datei = Neubau aus den Rohläufen, jeder gespeicherte Plan vom Prüfer neu bewertet, vollständige Raster.

Die Läufe selbst hängen an der Wanduhr (nicht wiederholbar); nachgerechnet wird alles, was ohne Wanduhr geht."""

import json
import subprocess
import sys
from pathlib import Path

import ctt_daten as DA
import ctt_instanz as I

ROOT = Path(__file__).resolve().parent.parent


def test_make_tables_check_ist_gruen():
    r = subprocess.run([sys.executable, "-X", "utf8", "-B", str(ROOT / "tools" / "ctt_make_tables.py"), "--check"],
                       capture_output=True, text=True, cwd=ROOT, stdin=subprocess.DEVNULL, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    assert "0 Fehler" in r.stdout


def test_raster_vollstaendig_keine_instanz_fehlt():
    d = DA.lade()
    insts = DA.instanzen()
    assert len(insts) == 30
    for g in ("S", "M", "L"):
        for dicht in (False, True):
            seeds = [x["seed"] for x in DA.auswahl(g, dicht)]
            assert seeds == [I.instanz_seed(g, dicht, k) for k in range(1, 6)]
    for x in insts:
        assert {v: len(x["laeufe"][v]) for v in DA.VERFAHREN} == {"SA": 3, "FO": 3, "CP": 2, "CProh": 2}
        assert x["r2_hart"] == 0
    assert len(d["haupt"]) == 30 * 10
    assert sorted(z["inst"] for z in d["bezug"]) == sorted(x["inst"] for x in insts if x["groesse"] in "SM")
    assert len(d["nachtrag"]) == 6


def test_jeder_plan_hart_zulaessig():
    d = DA.lade()
    for z in d["haupt"] + d["bezug"] + d["nachtrag"]:
        assert z["hart"] == 0, z["inst"]


def test_rohdateien_sind_zeilenweise_json():
    for teil in ("abstimmung", "haupt", "bezug", "nachtrag"):
        zeilen = (ROOT / "tools" / "messung" / f"{teil}.jsonl").read_text(encoding="utf-8").splitlines()
        assert zeilen and all(json.loads(z) for z in zeilen)
