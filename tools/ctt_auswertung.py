"""Auswertung der eingefrorenen Messung (ctt_eingefroren.json) als Text; Quelle der Zahlen in README und Bericht.
Aufruf (aus dem Demo-Ordner): python -X utf8 -B tools/ctt_auswertung.py > tools/ctt_auswertung.txt"""

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctt_daten as DA  # noqa: E402
from ctt_evaluation import NAME, zahl  # noqa: E402


def main():
    d = DA.lade()
    print("== Abstimmung ==")
    for v in ("SA", "FO"):
        g = d["gewaehlt"][v]
        print(v, "gewählt", g["cfg"], "Zelle", g["zelle"], "von", len(d["raster"][v]), "Ränge", g["rang"])
    print("\n== Instanzen: R2 | SA | FO | CP | CProh | Bestes | Schranke | bewiesen | Bezug ==")
    for I in DA.instanzen():
        k = lambda v: [z["kosten"] for z in I["laeufe"][v]]  # noqa: E731
        b = I["bezug"]
        bz = "" if b is None else f"{b['status']} {b['kosten']} Schranke {b['schranke']} {b['wand']:.1f}s"
        print(I["inst"], I["nl"], I["nr"], I["r2"], k("SA"), k("FO"), k("CP"), k("CProh"), I["bestes"], I["schranke"], I["bewiesen"], bz)
    print("\n== Paare je Zelle (Mittel ± SE, besser/gleich/schlechter, Urteil) ==")
    for g in ("S", "M", "L"):
        for dd in (False, True, None):
            lab = g + {False: " locker", True: " dicht", None: " gesamt"}[dd]
            teile = []
            for (a, b), (s, u) in DA.zelle(g, dd).items():
                teile.append(f"{a}-{b}: {s[0]:+.1f} ± {s[1]:.1f} ({s[2]}/{s[3]}/{s[4]}) {u}")
            print(lab + ": " + "; ".join(teile))
    print("\n== Je Instanz (Mittel über Seeds): FO besser als SA, FO schlechter als CP ==")
    alle = DA.auswahl()
    print("FO<SA", DA.je_instanz(alle, "FO", "SA"), "FO>CP", DA.je_instanz(alle, "FO", "CP"))
    for g in ("S", "M", "L"):
        for dd in (False, True):
            sel = DA.auswahl(g, dd)
            print(g, dd, "FO<SA", DA.je_instanz(sel, "FO", "SA")[0], "FO>CP", DA.je_instanz(sel, "FO", "CP")[1],
                  "SA<CP", DA.je_instanz(sel, "SA", "CP")[0], "SA>CP", DA.je_instanz(sel, "SA", "CP")[1])
    print("\n== Beweis und Bestes ==")
    for g in ("S", "M", "L"):
        sel = DA.auswahl(g)
        teile = [f"{v} {DA.bestes_erreicht(g, v)[0]}/{DA.bestes_erreicht(g, v)[1]}" for v in ("SA", "FO", "CP")]
        print(g, "bewiesen", sum(I["bewiesen"] for I in sel), "von", len(sel), "| Bestes erreicht", "; ".join(teile),
              "| Status CP", DA.status_zahl(g, "CP"), "| Status CProh", DA.status_zahl(g, "CProh"))
        for dd in (False, True):
            s2 = DA.auswahl(g, dd)
            print("   ", dd, "bewiesen", sum(I["bewiesen"] for I in s2), "Optima/Bestes", [I["bestes"] for I in s2])
    for g in ("S", "M"):
        w = [z["wand"] for I in DA.auswahl(g) for z in I["laeufe"]["CP"] if z["status"] == "OPTIMAL"]
        print(g, "CP-SAT 4 s: bewiesene Läufe", len(w), "längste Wanduhr %.2f s" % max(w))
    bz = [I["bezug"] for I in DA.auswahl("S")]
    print("S Bezug: alle OPTIMAL", all(b["status"] == "OPTIMAL" for b in bz), "größte Zeit %.2f s" % max(b["wand"] for b in bz))
    bz = [I["bezug"] for I in DA.auswahl("M", False)]
    print("M locker Bezug: OPTIMAL", sum(b["status"] == "OPTIMAL" for b in bz), "größte Zeit %.2f s" % max(b["wand"] for b in bz))
    print("M dicht: SA (4 s, Seeds) gegen CP-SAT Bezug 30 s, CP-SAT 4 s Mittel")
    for I in DA.auswahl("M", True):
        b = I["bezug"]
        print("   ", I["inst"], "SA", [z["kosten"] for z in I["laeufe"]["SA"]], "SA-Mittel", round(I["SA"], 2), "CP4", I["CP"],
              "CP30", b["kosten"], b["status"], "SA vorn gegen CP30:", I["SA"] < b["kosten"], "gegen CP4:", I["SA"] < I["CP"])
    print("\n== L: CP-SAT gegen Startlösung ==")
    cp = [(I["inst"], z["kosten"], I["r2"]) for I in DA.auswahl("L") for z in I["laeufe"]["CP"]]
    print("gleich R2", sum(c == r for _, c, r in cp), "besser", sum(c < r for _, c, r in cp), "schlechter", sum(c > r for _, c, r in cp),
          "von", len(cp), [x for x in cp if x[1] != x[2]])
    print("\n== Zielwert-Falle (CProh) ==")
    for g in ("S", "M", "L"):
        n_u, n, ueber, z = DA.falle(g)
        print(g, f"Zielwert über Prüfer in {n_u} von {n}, größter Überhang {ueber}", "" if z is None else f"({z['inst']} Zielwert {z['ziel']} Prüfer {z['kosten']})")
        n_u2, n2, ueber2, _ = DA.falle(g, "CP")
        print("   CP beidseitig: über Prüfer in", n_u2, "von", n2)
    print("\n== Z4: CP-SAT beidseitig gegen CP-SAT roh (gepaart je Größe) ==")
    for g in ("S", "M", "L"):
        s, u = DA.zelle(g, None)["CP", "CProh"]
        print(g, f"{s[0]:+.1f} ± {s[1]:.1f} ({s[2]}/{s[3]}/{s[4]}) {u}")
    print("\n== Streuung (mittlere Spanne, größte) und Rangwechsel FO/SA ==")
    for g in ("S", "M", "L"):
        sel = DA.auswahl(g)
        print(g, "; ".join(f"{v} {zahl(DA.spanne(sel, v)[0])} (max {DA.spanne(sel, v)[1]})" for v in ("SA", "FO", "CP")),
              "| Rangwechsel", DA.rangwechsel_fo_sa(sel), "von", len(sel))
    print("\n== Eigene Einheiten ==")
    for g in ("S", "M", "L"):
        sel = DA.auswahl(g)
        fo = [z for I in sel for z in I["laeufe"]["FO"]]
        sa = [z for I in sel for z in I["laeufe"]["SA"]]
        print(g, "SA Bewertungen Median", statistics.median(z["bewertungen"] for z in sa), "Spanne", min(z["bewertungen"] for z in sa), max(z["bewertungen"] for z in sa),
              "| FO Teilmodelle Median", statistics.median(z["teilmodelle"] for z in fo), "optimal gelöst %.2f" % (sum(z["optimal_geloest"] for z in fo) / sum(z["teilmodelle"] for z in fo)),
              "| FO ohne Verbesserung", sum(z["verbessernd"] == 0 for z in fo), "von", len(fo))
    print("\n== Nachtrag 20 s ==")
    for z in d["nachtrag"]:
        print(z["inst"], z["verfahren"], z["kosten"], z.get("teilmodelle", ""))
    print("\nNamen:", NAME)


if __name__ == "__main__":
    main()
