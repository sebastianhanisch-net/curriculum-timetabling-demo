"""Messung der Demo: SA gegen CP-SAT gegen Fix-and-Optimize (FO) auf dem Erzeuger des Plans, mit den Modulen der Demo.

Aufruf (aus dem Demo-Ordner, OMP_NUM_THREADS=1, ein Prozess, mit < /dev/null):
  python -X utf8 -B tools/ctt_messung.py abstimmung   Abstimmung SA und FO auf getrennten Instanzen (Seeds 9xxxx), ~8 min
  python -X utf8 -B tools/ctt_messung.py haupt        Hauptlauf S, M, L × locker/dicht × 5 Instanzen, ~20 min
  python -X utf8 -B tools/ctt_messung.py bezug        CP-SAT 10 s (S) und 30 s (M) mit Startlösung, ~5 min
  python -X utf8 -B tools/ctt_messung.py nachtrag     Budget 20 s statt 4 s auf drei L-dicht-Instanzen, ~2 min
  python -X utf8 -B tools/ctt_messung.py alles        alle vier nacheinander
Ausgaben: tools/messung/<teil>.jsonl (eine Zeile je Lauf), Kurzprotokoll auf stdout. Daraus baut tools/ctt_make_tables.py
die eingefrorene Datei ctt_eingefroren.json. Die Läufe hängen an der Wanduhr: nicht reproduzierbar, nur ihre Prüferkosten
lassen sich nachrechnen (make_tables --check bewertet jeden gespeicherten Plan neu).

VORAB FESTGELEGT (vor dem ersten Lauf, 2026-12-12; übernommen aus vormessung/ep/v04_messung.py, ergänzt um Z4 und ein breiteres Raster):
* Zähleinheit des Vergleichs: Prüferkosten (Strafpunkte, hart × 1000 + weich mit Gewichten 1/5/2/1) nach 4 s Wanduhr je Lauf,
  ein Worker, alle Verfahren ab derselben Startlösung (Faustregel R2, Gleichstands-Seed 0, deren Zeit zählt nicht); Modellbau
  zählt bei CP-SAT und FO zum Budget. Rechner belastet (vier andere Bauagenten parallel): Sekunden sind Bänder.
* Je Instanz: SA 3 Lauf-Seeds, FO 3, CP-SAT (beidseitig gebunden, das Modell der Demo) 2, CP-SAT-roh (Modell der Vormessung,
  Hilfsgrößen nur nach unten gebunden) 2; je Verfahren zählt das Mittel über die Seeds. Lauf-Seeds ab 100001, Abstimmung 9001.
* „A schlägt B“ in einer Größe: gepaarte Differenz A − B über die 10 Instanzen (5 locker, 5 dicht), Mittel < −2 Standardfehler
  UND A besser in mindestens 2/3 der Instanzen mit verschiedenem Wert; „gleichauf“: |Mittel| ≤ 1 Standardfehler oder alle gleich;
  sonst „nicht entschieden“. Dieselbe Regel je Zelle (5 Instanzen) für die Verdikte der App (Rauschregel).
* FO „gewinnt eine Größe“, wenn FO dort SA und CP-SAT schlägt.
* Z4 (beidseitig binden ändert B1?): gepaarte Differenz CP-SAT − CP-SAT-roh je Größe mit derselben Regel; jedes Urteil außer
  „gleichauf“ wird als Änderung berichtet.
* Zielwert-Falle: gemeldeter Zielwert gegen Prüferkosten in den Läufen von CP-SAT-roh; bei CP-SAT (beidseitig) muss jeder
  gemeldete Zielwert gleich den Prüferkosten sein (Prüfung, kein Befund).
* Abstimmung: SA T0 ∈ {0,5; 1; 3; 10} × Tend ∈ {0,02; 0,1}; FO mindestens {4, 8, 12, 16} Kurse frei × Teilzeit {0,15; 0,3; 1,0} s.
  Wahl = kleinster mittlerer Rang über die sechs Abstimmungsinstanzen (Gleichstand: erste Zelle). Landet die Wahl am Rand des
  Rasters, wird das im Bericht genannt (keine Nachabstimmung).
* Nachtrag (Budget): auf den drei ersten L-dicht-Instanzen SA und FO mit 20 s statt 4 s, je ein Seed; berichtet wird, auf wie
  vielen FO vorn liegt. Ändert nichts an B1.
* Streuung: Spanne der Seeds je Instanz (größter − kleinster Wert), gemittelt. Jede Zahl ist eine Prüferzahl.
"""

import json
import os
import sys
import time
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))

import ctt_cpsat as CP  # noqa: E402
import ctt_fo as FO  # noqa: E402
import ctt_instanz as I  # noqa: E402
import ctt_regel as R  # noqa: E402
import ctt_sa as SA  # noqa: E402
from ctt_pruefer import bewerte  # noqa: E402

BUDGET = 4.0
NINST = 5
AUS = HIER / "messung"

SA_RASTER = [{"T0": t0, "Tend": te} for t0 in (0.5, 1.0, 3.0, 10.0) for te in (0.02, 0.1)]
FO_RASTER = [{"mind_kurse": k, "teilzeit_s": t} for k in (4, 8, 12, 16) for t in (0.15, 0.3, 1.0)]
SEEDS = {"SA": (100001, 100002, 100003), "FO": (100101, 100102, 100103), "CP": (100201, 100202), "CProh": (100301, 100302)}


class Zaehler:
    def __init__(self):
        self.n = 0
        self.f = 0
        self.texte = []

    def pruefe(self, ok, text):
        self.n += 1
        if not ok:
            self.f += 1
            self.texte.append(text)


def kodiere(inst, per, raum):
    return [p * inst.nr + r for p, r in zip(per, raum)]


def cp_mit_spur(inst, per, raum, zeit_s, seed, exakt):
    """CP-SAT wie ctt_cpsat.loese, dazu der Verlauf der gemeldeten Zielwerte (beim beidseitigen Modell = Prüferkosten)."""
    from ortools.sat.python import cp_model

    class Spur(cp_model.CpSolverSolutionCallback):
        def __init__(self, t_bau):
            super().__init__()
            self.t_bau = t_bau
            self.punkte = []

        def on_solution_callback(self):
            self.punkte.append((round(self.t_bau + self.wall_time, 4), self.objective_value))

    t0 = time.perf_counter()
    m, y, z, ziel = CP.baue_modell(inst, exakt)
    m.minimize(ziel)
    CP.add_hinweis(m.proto, inst, y, z, per, raum)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.random_seed = seed
    t_bau = time.perf_counter() - t0
    s.parameters.max_time_in_seconds = max(0.05, zeit_s - t_bau)
    cb = Spur(t_bau)
    st = s.solve(m, cb)
    res = {"status": s.status_name(st), "schranke": s.best_objective_bound, "zweige": s.num_branches, "bau_s": round(t_bau, 4)}
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        res["per"], res["raum"] = CP.plan_aus(inst, s.boolean_value, y, z)
        res["ziel"] = s.objective_value
    else:
        res["per"] = res["raum"] = res["ziel"] = None
    res["wand"] = round(time.perf_counter() - t0, 4)
    res["spur"] = SA.duenne(cb.punkte)
    return res


def ein_lauf(inst, verfahren, cfg, seed, per, raum, z, budget=BUDGET):
    if verfahren == "SA":
        r = SA.lauf(inst, per, raum, cfg["T0"], cfg["Tend"], seed, budget_s=budget)
        e = bewerte(inst, r["per"], r["raum"])
        z.pruefe(e["kosten"] == r["wert"], f"SA Wert != Prüfer {inst.name}")
        z.pruefe(r["drift"] == 0, f"SA Drift {inst.name}")
        extra = {"bewertungen": r["bewertungen"], "spur": [(round(t, 4), v) for t, v in r["spur"]]}
    elif verfahren == "FO":
        r = FO.lauf(inst, per, raum, cfg["mind_kurse"], cfg["teilzeit_s"], budget, seed)
        e = bewerte(inst, r["per"], r["raum"])
        z.pruefe(e["kosten"] == r["wert"], f"FO Wert != Prüfer {inst.name}")
        extra = {k: r[k] for k in ("teilmodelle", "verbessernd", "optimal_geloest")}
        extra["wand"] = round(r["wand"], 4)
        extra["spur"] = [(round(t, 4), v) for t, v in SA.duenne(r["spur"])]
    else:
        r = cp_mit_spur(inst, per, raum, budget, seed, exakt=(verfahren == "CP"))
        extra = {k: r[k] for k in ("status", "schranke", "zweige", "bau_s", "wand", "ziel", "spur")}
        if r["per"] is None:
            return dict(extra, kosten=None, hart=None, weich=None, plan=None)
        e = bewerte(inst, r["per"], r["raum"])
        z.pruefe(e["hart_summe"] == 0, f"CP hart verletzt {inst.name}")
        z.pruefe(e["kosten"] <= r["ziel"] + 1e-6, f"CP Prüfer > Zielwert {inst.name}")
        if verfahren == "CP":
            z.pruefe(abs(e["kosten"] - r["ziel"]) < 1e-6, f"CP beidseitig: Zielwert != Prüfer {inst.name}")
        if r["status"] == "OPTIMAL":
            z.pruefe(abs(e["kosten"] - r["ziel"]) < 1e-6, f"CP optimal, Prüfer != Zielwert {inst.name}")
    return dict(extra, kosten=e["kosten"], hart=e["hart_summe"], weich=e["weich"], plan=kodiere(inst, r["per"], r["raum"]))


def kopf(inst, groesse, dicht, seed, per, raum):
    e = bewerte(inst, per, raum)
    return {"groesse": groesse, "dicht": dicht, "seed": seed, "inst": inst.name, "nl": inst.nl, "nr": inst.nr,
            "r2": e["kosten"], "r2_hart": e["hart_summe"]}


def abstimmung(z):
    AUS.mkdir(exist_ok=True)
    with open(AUS / "abstimmung.jsonl", "w", encoding="utf-8") as f:
        for groesse, ks in (("M", (1,)), ("L", (1, 2))):
            for dicht in (False, True):
                for k in ks:
                    seed = I.abstimm_seed(groesse, dicht, k)
                    inst = I.erzeuge(I.GROESSEN[groesse], dicht, seed)
                    per, raum = R.startplan(inst)
                    for verfahren, raster in (("SA", SA_RASTER), ("FO", FO_RASTER)):
                        for i, cfg in enumerate(raster):
                            r = ein_lauf(inst, verfahren, cfg, 9001, per, raum, z)
                            f.write(json.dumps({"inst": inst.name, "verfahren": verfahren, "zelle": i, "kosten": r["kosten"]}) + "\n")
                    f.flush()
                    print("Abstimmung", inst.name, "fertig", flush=True)


def gewaehlt():
    """Wahl aus der Abstimmung: kleinster mittlerer Rang je Verfahren (Gleichstand: erste Zelle)."""
    zeilen = [json.loads(x) for x in open(AUS / "abstimmung.jsonl", encoding="utf-8")]
    aus = {}
    for verfahren, raster in (("SA", SA_RASTER), ("FO", FO_RASTER)):
        insts = sorted({r["inst"] for r in zeilen if r["verfahren"] == verfahren})
        rang = [0.0] * len(raster)
        for nm in insts:
            w = {r["zelle"]: r["kosten"] for r in zeilen if r["verfahren"] == verfahren and r["inst"] == nm}
            for i in range(len(raster)):
                rang[i] += sum(1 for j in w if w[j] < w[i]) + 0.5 * (sum(1 for j in w if w[j] == w[i]) - 1) + 1
        rang = [x / len(insts) for x in rang]
        best = min(range(len(raster)), key=lambda i: (rang[i], i))
        aus[verfahren] = {"cfg": raster[best], "zelle": best, "rang": rang}
    return aus


def haupt(z):
    g = gewaehlt()
    print("Gewählt:", {k: v["cfg"] for k, v in g.items()}, flush=True)
    with open(AUS / "haupt.jsonl", "w", encoding="utf-8") as f:
        for groesse in ("S", "M", "L"):
            for dicht in (False, True):
                for k in range(1, NINST + 1):
                    seed = I.instanz_seed(groesse, dicht, k)
                    inst = I.erzeuge(I.GROESSEN[groesse], dicht, seed)
                    per, raum = R.startplan(inst)
                    basis = kopf(inst, groesse, dicht, seed, per, raum)
                    kurz = {}
                    for verfahren in ("SA", "FO", "CP", "CProh"):
                        cfg = g[verfahren]["cfg"] if verfahren in g else {}
                        for rs in SEEDS[verfahren]:
                            r = ein_lauf(inst, verfahren, cfg, rs, per, raum, z)
                            zeile = dict(basis, verfahren=verfahren, lauf_seed=rs, **r)
                            f.write(json.dumps(zeile) + "\n")
                            kurz.setdefault(verfahren, []).append(r["kosten"])
                    f.flush()
                    print(inst.name, "nl", inst.nl, "R2", basis["r2"], kurz, flush=True)


def bezug(z):
    with open(AUS / "bezug.jsonl", "w", encoding="utf-8") as f:
        for groesse in ("S", "M"):
            for dicht in (False, True):
                for k in range(1, NINST + 1):
                    seed = I.instanz_seed(groesse, dicht, k)
                    inst = I.erzeuge(I.GROESSEN[groesse], dicht, seed)
                    per, raum = R.startplan(inst)
                    budget = 10.0 if groesse == "S" else 30.0
                    r = ein_lauf(inst, "CP", {}, 100501, per, raum, z, budget=budget)
                    f.write(json.dumps(dict(kopf(inst, groesse, dicht, seed, per, raum), budget=budget, **r)) + "\n")
                    f.flush()
                    print("Bezug", inst.name, r["status"], "Prüfer", r["kosten"], "Schranke", r["schranke"], "%.1f s" % r["wand"], flush=True)


def nachtrag(z):
    g = gewaehlt()
    with open(AUS / "nachtrag.jsonl", "w", encoding="utf-8") as f:
        for k in (1, 2, 3):
            seed = I.instanz_seed("L", True, k)
            inst = I.erzeuge(40, True, seed)
            per, raum = R.startplan(inst)
            for verfahren, rs in (("SA", 100601), ("FO", 100701)):
                r = ein_lauf(inst, verfahren, g[verfahren]["cfg"], rs, per, raum, z, budget=20.0)
                f.write(json.dumps(dict(kopf(inst, "L", True, seed, per, raum), verfahren=verfahren, lauf_seed=rs, budget=20.0, **r)) + "\n")
                f.flush()
                print("Nachtrag", inst.name, verfahren, r["kosten"], flush=True)


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    teil = sys.argv[1]
    z = Zaehler()
    t = time.perf_counter()
    for name, fn in (("abstimmung", abstimmung), ("haupt", haupt), ("bezug", bezug), ("nachtrag", nachtrag)):
        if teil in (name, "alles"):
            fn(z)
    print("Dauer %.0f s" % (time.perf_counter() - t))
    print("GESAMT: %d Prüfungen, %d Fehler" % (z.n, z.f), z.texte[:5])
