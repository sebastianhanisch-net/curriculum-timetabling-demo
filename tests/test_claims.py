"""Jede Zahl aus README und App: aus der eingefrorenen Messung mit einer zweiten Rechnung (claims_rechnung.py) bzw. am Handbeispiel neu.

Die Messung selbst hängt an der Wanduhr; geprüft wird, dass Texte und Tabellen zu den gespeicherten Läufen passen."""

import re
from pathlib import Path

import pytest

import claims_rechnung as R
import ctt_constants as C
import ctt_daten as DA
import ctt_evaluation as EV
import ctt_instanz as I
import ctt_texte as T
from ctt_pruefer import bewerte

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _flach(s):
    return re.sub(r"\s+", " ", s.replace("**", "")).strip()


# ------------------------------------------------------------------ Handbeispiel (Zahlen in App und README)

def test_handbeispiel_startplan_und_optimum():
    h = I.handbeispiel()
    assert bewerte(h, I.P0_PER, I.P0_RAUM)["kosten"] == 17
    assert bewerte(h, I.O_PER, I.O_RAUM)["kosten"] == 3
    assert "Startplan 17, ein Zug −14, Optimum 3, Zielwert-Falle 52 gegen 3, Fix-and-Optimize 17 gegen 3, Umplanen 3,25 / 2 / 1 / 10" in README


def test_exp4_text_nennt_die_zusammensetzung():
    t = T.exp4_text()
    assert "(17 Strafpunkte: Plätze zu wenig 10 × 1, Einzelstunden 3 × 2, Springstunden 1 × 1)" in t


def test_vorlesungszahlen_je_groesse_wie_im_hilfetext():
    assert T.vorlesungen("S") == (22, 28) and T.vorlesungen("M") == (42, 60) and T.vorlesungen("L") == (92, 108)


def test_live_konstanten():
    assert C.LIVE_CP_ZEIT_S == 3.0 and C.LIVE_SA_BEWERTUNGEN == 60000


# ------------------------------------------------------------------ Messung: zweite Rechnung aus den Rohdaten

def _fmt(m, se, b, g, s):
    return f"{EV.vz(m)} ± {EV.zahl(se)} ({b}/{g}/{s})"


PAAR_SPALTEN = (("SA", "CP"), ("FO", "SA"), ("FO", "CP"))
ZELLEN = (("klein", "S"), ("mittel", "M"), ("groß", "L"))


def test_befundtabelle_zweite_rechnung():
    for wort, g in ZELLEN:
        for dn, d in (("locker", False), ("dicht", True)):
            sel = R.auswahl(g, d)
            assert len(sel) == 5
            zellen = [_fmt(*R.paar(sel, a, b)) for a, b in PAAR_SPALTEN]
            assert f"| {wort} {dn} | " + " | ".join(zellen) + " |" in README, (wort, dn)
            # dieselbe Statistik wie in der App (ctt_daten / ctt_evaluation)
            for (a, b) in PAAR_SPALTEN:
                s, _ = DA.zelle(g, d)[a, b]
                assert s == pytest.approx(R.paar(sel, a, b))
    sel = R.auswahl("L")
    zellen = [_fmt(*R.paar(sel, a, b)) + ", " + R.regel(*R.paar(sel, a, b)) for a, b in PAAR_SPALTEN]
    assert "| **groß gesamt** | " + " | ".join(zellen) + " |" in README


def test_urteile_je_groesse():
    u = {g: {p: R.regel(*R.paar(R.auswahl(g), *p)) for p in PAAR_SPALTEN} for g in "SML"}
    assert u["L"] == {("SA", "CP"): "vorn", ("FO", "SA"): "zurück", ("FO", "CP"): "vorn"}
    zelle = {(g, d): {p: R.regel(*R.paar(R.auswahl(g, d), *p)) for p in PAAR_SPALTEN} for g in "SML" for d in (False, True)}
    assert zelle["M", False] == {("SA", "CP"): "zurück", ("FO", "SA"): "nicht entschieden", ("FO", "CP"): "zurück"}
    assert zelle["M", True] == {("SA", "CP"): "vorn", ("FO", "SA"): "nicht entschieden", ("FO", "CP"): "gleichauf"}
    assert zelle["L", True] == {("SA", "CP"): "vorn", ("FO", "SA"): "zurück", ("FO", "CP"): "vorn"}
    # Fix-and-Optimize gewinnt in keiner Größe und keiner Zelle (schlägt nie beide)
    for g in "SML":
        assert not (u[g][("FO", "SA")] == "vorn" and u[g][("FO", "CP")] == "vorn")
    for z in zelle.values():
        assert not (z[("FO", "SA")] == "vorn" and z[("FO", "CP")] == "vorn")


def _bezug(g, d=None):
    return [z for z in R.roh()["bezug"] if z["groesse"] == g and (d is None or z["dicht"] == d)]


def _laeufe(v, g, d=None):
    return [z for z in R.roh()["haupt"] if z["verfahren"] == v and z["groesse"] == g and (d is None or z["dicht"] == d)]


def test_beweise_und_zeiten():
    cp_s = _laeufe("CP", "S")
    assert len(cp_s) == 20 and all(z["status"] == "OPTIMAL" for z in cp_s)
    assert round(max(z["wand"] for z in cp_s), 2) == 1.08 and max(z["wand"] for z in cp_s) <= 1.1
    b = _bezug("S")
    assert len(b) == 10 and all(z["status"] == "OPTIMAL" for z in b) and round(max(z["wand"] for z in b), 2) == 1.03
    assert b[0]["budget"] == 10.0
    b = _bezug("M", False)
    assert all(z["status"] == "OPTIMAL" for z in b) and round(max(z["wand"] for z in b), 2) == 2.87
    b = _bezug("M", True)
    assert [z["status"] for z in b].count("OPTIMAL") == 2 and all(z["kosten"] == 0 for z in b if z["status"] == "OPTIMAL")
    assert all(z["budget"] == 30.0 for z in _bezug("M"))
    assert sum(z["status"] == "OPTIMAL" for z in _bezug("M")) == 7
    assert all(z["schranke"] == 0 for z in _laeufe("CP", "L")) and all(z["status"] != "OPTIMAL" for z in _laeufe("CP", "L"))
    nl = {g: sorted({z["nl"] for z in R.roh()["haupt"] if z["groesse"] == g}) for g in "SML"}
    assert (nl["S"][0], nl["S"][-1], nl["M"][0], nl["M"][-1], nl["L"][0], nl["L"][-1]) == (22, 28, 42, 60, 92, 108)
    optima_s = [z["kosten"] for z in _bezug("S")]
    assert optima_s.count(0) == 9


def test_bestes_erreicht():
    for g, erwartet in (("S", {"SA": (27, 30), "FO": (26, 30), "CP": (20, 20)}), ("L", {"SA": (11, 30), "FO": (0, 30), "CP": (0, 20)})):
        for v, (n, m) in erwartet.items():
            assert DA.bestes_erreicht(g, v) == (n, m)
    # zweite Rechnung für S: das bewiesene Optimum aus dem Bezugslauf
    opt = {z["inst"]: z["kosten"] for z in _bezug("S")}
    assert sum(z["kosten"] == opt[z["inst"]] for z in _laeufe("SA", "S")) == 27
    assert sum(z["kosten"] == opt[z["inst"]] for z in _laeufe("FO", "S")) == 26


def test_gegenfall_mittel_dicht():
    m = R.mittel_je_instanz()
    b = {z["inst"]: z for z in _bezug("M", True)}
    sa_vorn = sorted((round(m[i]["SA"], 1), b[i]["kosten"]) for i in b if m[i]["SA"] < b[i]["kosten"])
    assert sa_vorn == [(9.0, 13), (71.3, 108)]
    cp_vorn_ohne_beweis = [(b[i]["kosten"], round(m[i]["SA"], 1)) for i in b if m[i]["SA"] > b[i]["kosten"] and b[i]["status"] != "OPTIMAL"]
    assert cp_vorn_ohne_beweis == [(27, 34.3)]
    assert "(9,0 gegen 13 und 71,3 gegen 108 Strafpunkte im Mittel)" in T.EXP2_GEGENFALL and "(27 gegen 34,3)" in T.EXP2_GEGENFALL
    assert "9,0 gegen 13; 71,3 gegen 108" in README


def test_cp_sat_auf_der_startloesung():
    cp = _laeufe("CP", "L")
    assert sum(z["kosten"] == z["r2"] for z in cp) == 17 and len(cp) == 20
    assert sum(z["kosten"] == z["r2"] for z in _laeufe("CP", "L", True)) == 9
    assert all(z["kosten"] <= z["r2"] for z in cp)


def test_zielwert_falle():
    for g, n_ueber in (("S", 0), ("M", 7), ("L", 20)):
        roh = _laeufe("CProh", g)
        assert sum(z["ziel"] > z["kosten"] + 1e-6 for z in roh) == n_ueber and len(roh) == 20
        assert all(abs(z["ziel"] - z["kosten"]) < 1e-6 for z in _laeufe("CP", g))
    groesster = max(_laeufe("CProh", "L"), key=lambda z: z["ziel"] - z["kosten"])
    assert (groesster["inst"], round(groesster["ziel"]), groesster["kosten"]) == ("n40_dicht_s42101", 671, 321)
    assert "671 gemeldet gegen 321 gezählt (`n40_dicht_s42101`)" in README


def test_bindung_beidseitig_gegen_roh():
    for g, text in (("L", "−14,4 ± 9,5 (4/6/0), nicht entschieden"), ("M", "+6,9 ± 6,9, gleichauf")):
        s = R.paar(R.auswahl(g), "CP", "CProh")
        u = R.regel(*s)
        assert (f"{EV.vz(s[0])} ± {EV.zahl(s[1])} ({s[2]}/{s[3]}/{s[4]}), {u}" if g == "L" else f"{EV.vz(s[0])} ± {EV.zahl(s[1])}, {u}") == text
        assert text in README


def test_eigene_einheiten():
    sa = [z["bewertungen"] for g in "SML" for z in _laeufe("SA", g)]
    assert (min(sa), max(sa)) == (133376, 232704)
    import statistics
    med = [statistics.median(z["teilmodelle"] for z in _laeufe("FO", g)) for g in "SML"]
    assert med == [95.5, 58, 32.5]
    anteil = [sum(z["optimal_geloest"] for z in _laeufe("FO", g)) / sum(z["teilmodelle"] for z in _laeufe("FO", g)) for g in "SML"]
    assert [round(100 * a) for a in anteil] == [99, 99, 97] and "97 bis 99 % davon bewiesen gelöst" in README
    assert "133.376 bis 232.704 Bewertungen" in README and "95,5 / 58 / 32,5 Teilmodelle" in README


def test_nachtrag():
    n = {(z["inst"], z["verfahren"]): z["kosten"] for z in R.roh()["nachtrag"]}
    sa = [n[f"n40_dicht_s4210{k}", "SA"] for k in (1, 2, 3)]
    fo = [n[f"n40_dicht_s4210{k}", "FO"] for k in (1, 2, 3)]
    assert sa == [146, 275, 138] and fo == [243, 629, 352]
    assert all(z["budget"] == 20.0 for z in R.roh()["nachtrag"])
    assert "Lokalsuche 146, 275, 138 gegen Fix-and-Optimize 243, 629, 352" in T.EXP4_MESSUNG
    assert "Lokalsuche 146 / 275 / 138, Fix-and-Optimize 243 / 629 / 352" in README


def test_abstimmung_am_rand_des_rasters():
    g = R.roh()["gewaehlt"]
    assert g["SA"]["cfg"] == {"T0": 10.0, "Tend": 0.1} and g["FO"]["cfg"] == {"mind_kurse": 4, "teilzeit_s": 0.3}
    r = R.roh()["raster"]
    assert g["SA"]["cfg"]["T0"] == max(c["T0"] for c in r["SA"]) and g["SA"]["cfg"]["Tend"] == max(c["Tend"] for c in r["SA"])
    assert g["FO"]["cfg"]["mind_kurse"] == min(c["mind_kurse"] for c in r["FO"])
    teil = sorted({c["teilzeit_s"] for c in r["FO"]})
    assert teil[0] < g["FO"]["cfg"]["teilzeit_s"] < teil[-1]
    assert "T0 = 10, Tend = 0,1; mindestens 4 Kurse, 0,3 s" in README
    assert "**T0, Tend und die Mindestzahl Kurse am Rand des Rasters** (Teilzeit 0,3 s innen)" in README


def test_korrekturtabelle():
    m = R.mittel_je_instanz()
    assert "| höchstens 1,08 s (4-s-Läufe), 1,03 s (Bezug) |" in README
    assert "| −60,4 ± 24,2 (4/0/1), **vorn** |" in README
    assert "| 3 von 5, −1,3 ± 0,9 (3/1/1), nicht entschieden |" in README
    assert "| 4 von 5 (+2,1 ± 0,5) |" in README
    sel = R.auswahl("L")
    t = "; ".join(f"{EV.vz(R.paar(sel, a, b)[0])} ± {EV.zahl(R.paar(sel, a, b)[1])}" for a, b in PAAR_SPALTEN)
    assert f"| {t}; Richtungen und 10 von 10 gleich |" in README
    assert sum(e["FO"] < e["SA"] for e in m.values() if e["groesse"] == "M" and not e["dicht"]) == 3


# ------------------------------------------------------------------ Kernbotschaft

def test_kernbotschaft_readme_gleich_app():
    assert T.KERNBOTSCHAFT in README
    assert T.KERNBOTSCHAFT in T.EINLEITUNG


def test_kernbotschaft_zahlen():
    k = _flach(T.KERNBOTSCHAFT)
    # klein: alle bewiesen, höchstens 1,1 s
    assert "bei 22 bis 28 Vorlesungen jedes Optimum (in den Messungen höchstens 1,1 s)" in k
    assert all(z["status"] == "OPTIMAL" for z in _laeufe("CP", "S"))
    assert max(z["wand"] for g in ("S",) for z in _laeufe("CP", g) + _bezug(g)) <= 1.1
    # mittel locker: alle bewiesen, SA hinter CP auf 4 von 5, einmal gleich
    s = R.paar(R.auswahl("M", False), "SA", "CP")
    assert (s[2], s[3], s[4]) == (0, 1, 4) and R.regel(*s) == "zurück"
    assert all(z["status"] == "OPTIMAL" for z in _bezug("M", False))
    assert "liegt vor der Lokalsuche (Simulated Annealing) auf 4 von 5, einmal gleich" in k
    # mittel dicht: SA vorn auf 4 von 5, 30 s nur 2 Optima
    s = R.paar(R.auswahl("M", True), "SA", "CP")
    assert (s[2], s[4]) == (4, 1) and R.regel(*s) == "vorn"
    assert sum(z["status"] == "OPTIMAL" for z in _bezug("M", True)) == 2
    assert "vor CP-SAT auf 4 von 5, und selbst mit 30 s beweist CP-SAT dort nur 2 Optima" in k
    # groß
    s = R.paar(R.auswahl("L"), "SA", "CP")
    assert s[2] == 10 and R.regel(*s) == "vorn"
    assert "Lokalsuche auf 10 von 10 Plänen vorn; CP-SAT kommt in 17 von 20 Läufen nicht über die Startlösung hinaus" in k
    s = R.paar(R.auswahl("L"), "FO", "CP")
    assert s[2] == 10
    s = R.paar(R.auswahl("L"), "FO", "SA")
    assert (s[2], s[3], s[4]) == (0, 1, 9)
    assert "schlägt es CP-SAT auf 10 von 10 Plänen und liegt hinter der Lokalsuche auf 9 von 10 (einmal gleich)" in k
    s = R.paar(R.auswahl("M", False), "FO", "CP")
    assert s[4] == 4 and "bei den lockeren mit 42 bis 60 liegt es hinter CP-SAT auf 4 von 5" in k


# ------------------------------------------------------------------ App-Texte und Presets

def test_app_texte():
    f = _flach(T.EXP1_FAZIT)
    assert "(Lokalsuche in 27 von 30 Läufen, Fix-and-Optimize in 26 von 30, CP-SAT in 20 von 20)" in f
    assert "auf allen 10 Plänen vor CP-SAT und auf 9 vor Fix-and-Optimize (einmal gleich)" in f
    assert "Auch mit 30 s beweist CP-SAT nur auf 2 der 5 Pläne das Optimum (0," in T.EXP2_GEGENFALL
    assert "(10 s bei kleinen, 30 s bei mittleren Plänen); bei großen Plänen blieb die Schranke nach 4 s überall 0" in _flach(T.EXP2_TEXT)
    zeilen = {g: [_fmt(*R.paar(R.auswahl(g), "FO", b)) + ", " + R.regel(*R.paar(R.auswahl(g), "FO", b)) for b in ("CP", "SA")]
              for g in "SML"}
    for wort, g in ZELLEN:
        assert f"| {wort} | {zeilen[g][0]} | {zeilen[g][1]} |" in T.EXP4_MESSUNG
    assert "mindestens 4 freien Kursen und höchstens 0,3 s je Teilmodell" in T.EXP4_MESSUNG
    t = T.beweis_tabelle()
    assert [z["Optimum bewiesen"] for z in t] == ["10 von 10", "7 von 10", "0 von 10"]
    assert t[1]["CP-SAT Bezugslauf"] == "7 von 10 OPTIMAL (Zeitgrenze 30 s)"
    f = T.falle_tabelle()
    assert [z["Modell der Vormessung: Zielwert über Prüfer"] for z in f] == ["0 von 20 Läufen", "7 von 20 Läufen", "20 von 20 Läufen"]
    assert f[2]["größter Fall"] == "n40_dicht_s42101: gemeldet 671, Prüfer 321"


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_verdikte(name):
    p = C.PRESETS[name]
    d = p["dichte"] == "dicht"
    paare = {q: s for q, (s, u) in DA.zelle(p["groesse"], d).items() if q in DA.PAARE}
    kind, text = EV.verdict_zelle(p["groesse"], p["dichte"], paare, 5)
    hilfe = C.PRESET_HELP[name]
    if name.startswith("Klein"):
        assert "kein Verfahren schlägt beide" in text and DA.bestes_erreicht("S", "SA") == (27, 30) and "27 von 30" in hilfe
        assert all(z["status"] == "OPTIMAL" for z in _laeufe("CP", "S"))
    elif name == "Mittel, locker":
        assert kind == "success" and "**CP-SAT** schlägt beide" in text
    elif name == "Mittel, dicht":
        assert kind == "warning" and "**Lokalsuche (SA)** liegt vor **CP-SAT**" in text
        assert "**Fix-and-Optimize** gegen **Lokalsuche (SA)**: nicht entschieden" in text
    else:
        assert kind == "success" and "**Lokalsuche (SA)** schlägt beide" in text
        assert sum(z["kosten"] == z["r2"] for z in _laeufe("CP", "L", True)) == 9 and "9 von 10" in hilfe


def test_kurse_ohne_curriculum():
    # README und App: Kurse, die in keinem Curriculum liegen, gibt Fix-and-Optimize nie frei.
    from ctt_instanz import GROESSEN, erzeuge
    from ctt_rng import SplitMix64
    from ctt_fo import waehle_nachbarschaft

    spannen = {}
    seeds = {(r["groesse"], r["dicht"], r["seed"]) for r in DA.lade()["haupt"]}
    for groesse, dicht, seed in seeds:
        inst = erzeuge(GROESSEN[groesse], dicht, seed)
        in_curricula = set().union(*inst.curricula)
        ohne = inst.nc - len(in_curricula)
        lo, hi = spannen.get(groesse, (ohne, ohne))
        spannen[groesse] = (min(lo, ohne), max(hi, ohne))
        assert waehle_nachbarschaft(inst, SplitMix64(1), inst.nc)["kurse"] == in_curricula
    assert spannen == {"S": (0, 2), "M": (0, 6), "L": (4, 10)}
    assert len(seeds) == 30
