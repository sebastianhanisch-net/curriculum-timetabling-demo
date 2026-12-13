"""Orakel gegen die Definition (DEMO-PLAYBOOK §12): andere Rechenwege als die Demo.

1. Zweiter Prüfer über Belegungszahlen (Paare als n(n−1)/2, Einzelstunden aus dem Belegungsprofil) gegen den Paar-Prüfer.
2. Vollständige Aufzählung kleiner Zufallsinstanzen gegen CP-SAT (beide Modellfassungen) und gegen den Prüfer.
3. Delta jedes Zugs gegen volle Neubewertung durch den Paar-Prüfer.
4. CP-SAT beidseitig: der höchste meldbare Zielwert eines Plans ist gleich den Prüferkosten.
5. FO-Schritt gegen die Aufzählung der Pläne, die die Nachbarschaft erlaubt.
Im Repo laufen wenige Instanzen; der Scratch-Lauf beim Bau hatte ORAKEL_N=200 (siehe README, Abschnitt Verifikation)."""

import os
from pathlib import Path

import pytest

import ctt_cpsat as CP
import ctt_fo as FO
import ctt_instanz as I
from ctt_pruefer import GEWICHTE, HART, bewerte
from ctt_rng import SplitMix64
from ctt_umplanen import alle_plaene
from ctt_zustand import Zustand

N = int(os.environ.get("ORAKEL_N", "12"))


def pruefer_belegung(inst, per, raum):
    """Zweiter Prüfer: Belegungszahlen je (Gruppe, Periode) statt Paare; eigener Code, nicht aus der Demo."""
    hart = sum(1 for p in per if p < 0)
    belegt = {}
    for p, r in zip(per, raum):
        if p >= 0:
            belegt[p, r] = belegt.get((p, r), 0) + 1
    hart += sum(n * (n - 1) // 2 for n in belegt.values())
    lehrer = [[c for c in range(inst.nc) if inst.kurse[c]["t"] == t] for t in range(inst.nt)]
    profile = []
    for g in lehrer + [list(q) for q in inst.curricula]:
        zeile = [0] * inst.nper
        for l, c in enumerate(inst.vorl_kurs):
            if c in g and per[l] >= 0:
                zeile[per[l]] += 1
        profile.append(zeile)
        hart += sum(n * (n - 1) // 2 for n in zeile)
    hart += sum(1 for l, c in enumerate(inst.vorl_kurs) if per[l] >= 0 and (c, per[l]) in inst.sperren)
    rc = sum(max(0, inst.kurse[c]["stud"] - inst.raeume[raum[l]]) for l, c in enumerate(inst.vorl_kurs) if per[l] >= 0)
    mwd = sum(max(0, inst.kurse[c]["mwd"] - len({per[l] // inst.PD for l, cc in enumerate(inst.vorl_kurs) if cc == c and per[l] >= 0}))
              for c in range(inst.nc))
    iso = gap = 0
    for zeile in profile[len(lehrer):]:
        for p in range(inst.nper):
            s = p % inst.PD
            links = zeile[p - 1] if s > 0 else 0
            rechts = zeile[p + 1] if s < inst.PD - 1 else 0
            if zeile[p] and not links and not rechts:
                iso += zeile[p]
    for zeile in profile[:len(lehrer)]:
        for d in range(inst.D):
            belegte = [i for i, n in enumerate(zeile[d * inst.PD:(d + 1) * inst.PD]) if n]
            if belegte:
                gap += belegte[-1] - belegte[0] + 1 - len(belegte)
    return HART * hart + GEWICHTE["rc"] * rc + GEWICHTE["mwd"] * mwd + GEWICHTE["iso"] * iso + GEWICHTE["gap"] * gap


def mini_instanz(seed):
    """Kleine Zufallsinstanz: 2 Tage × 3 Stunden, 3 Kurse mit 1 bis 2 Vorlesungen, 1 oder 2 Räume, Curricula und Sperren zufällig."""
    g = SplitMix64(seed)
    nr = 1 + g.below(2)
    kurse = [{"t": g.below(2), "L": 1 + g.below(2), "mwd": 0, "stud": 10 + 10 * g.below(8)} for _ in range(3)]
    if nr == 2:                      # höchstens ein Kurs mit 2 Vorlesungen: höchstens 66 · 12 · 12 = 9.504 Pläne
        for k in kurse[1:]:
            k["L"] = 1
    for k in kurse:
        k["mwd"] = 1 + g.below(k["L"])
    if all(k["t"] == 1 for k in kurse):
        kurse[0]["t"] = 0
    curricula = [sorted({g.below(3), g.below(3)}) for _ in range(1 + g.below(2))]
    sperren = {(g.below(3), g.below(6)) for _ in range(g.below(3))}
    raeume = [[40, 60, 80][g.below(3)] for _ in range(nr)]
    return I.Instanz(f"mini{seed}", 2, 3, kurse, raeume, curricula, sperren)


def test_zweiter_pruefer_gleich_paar_pruefer_auf_allen_plaenen_des_handbeispiels(hand):
    n = 0
    for per, raum in alle_plaene(hand):
        assert pruefer_belegung(hand, per, raum) == bewerte(hand, per, raum)["kosten"]
        n += 1
    assert n == 66 * 66 * 12 == 52272     # A und B je C(12, 2) = 66 Platzpaare, C 12 Plätze
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    assert "allen 52.272 Plänen des Handbeispiels (jeder Kurs bekommt so viele verschiedene Plätze" in readme


def test_aufzaehlung_des_handbeispiels(hand_plaene):
    assert len(hand_plaene) == 120 * 32 == 3840      # 120 Periodenmuster (je Periode höchstens eine Vorlesung) × 2^5 Räume
    best = min(k for k, _, _ in hand_plaene)
    assert best == 3
    assert sum(1 for k, _, _ in hand_plaene if k == best) == 14 * 8 == 112


@pytest.mark.parametrize("seed", range(1000, 1000 + N))
def test_aufzaehlung_gegen_cpsat_und_zweiten_pruefer(seed):
    inst = mini_instanz(seed)
    werte = []
    for per, raum in alle_plaene(inst):
        e = bewerte(inst, per, raum)
        assert e["kosten"] == pruefer_belegung(inst, per, raum)
        if e["hart_summe"] == 0:
            werte.append(e["kosten"])
    for exakt in (True, False):
        r = CP.loese(inst, zeit_s=20, seed=0, exakt=exakt)
        if not werte:
            assert r["status"] == "INFEASIBLE"
            continue
        assert r["status"] == "OPTIMAL" and r["kosten"] == min(werte) == round(r["ziel"])


@pytest.mark.parametrize("seed", range(2000, 2000 + N))
def test_delta_jedes_zugs_gleich_voller_neubewertung(seed):
    inst = I.erzeuge(10, seed % 2 == 0, seed)
    import ctt_regel as R

    per, raum = R.startplan(inst)
    z = Zustand(inst, per, raum)
    g = SplitMix64(seed)
    for _ in range(60):
        l, p, r = g.below(inst.nl), g.below(inst.nper), g.below(inst.nr)
        if (p, r) == (z.per[l], z.raum[l]):
            continue
        vorher = bewerte(inst, z.per, z.raum)["kosten"]
        d = z.zug(l, p, r)
        assert d == bewerte(inst, z.per, z.raum)["kosten"] - vorher
    assert z.kosten == z.voll() == pruefer_belegung(inst, z.per, z.raum)


@pytest.mark.parametrize("seed", range(3000, 3000 + max(3, N // 3)))
def test_beidseitig_gebunden_hoechster_zielwert_gleich_pruefer(seed):
    inst = mini_instanz(seed)
    g = SplitMix64(seed)
    plaene = [(per, raum) for per, raum in alle_plaene(inst) if bewerte(inst, per, raum)["hart_summe"] == 0]
    if not plaene:
        pytest.skip("Instanz ohne zulässigen Plan")
    for _ in range(3):
        per, raum = plaene[g.below(len(plaene))]
        k = bewerte(inst, per, raum)["kosten"]
        assert CP.hoechster_zielwert(inst, per, raum, exakt=True) == k
        assert CP.hoechster_zielwert(inst, per, raum, exakt=False) >= k


def _nachbarschaft_erlaubt(inst, alt_per, alt_raum, per, raum, nb):
    fest = []
    for l, c in enumerate(inst.vorl_kurs):
        if ("kurse" in nb and c not in nb["kurse"]) or ("tage" in nb and alt_per[l] // inst.PD not in nb["tage"]):
            fest.append((c, alt_per[l], alt_raum[l]))
    neu = [(c, per[l], raum[l]) for l, c in enumerate(inst.vorl_kurs)]
    rest = list(neu)
    for x in fest:
        if x not in rest:
            return False
        rest.remove(x)
    if "tage" in nb:
        return all(p // inst.PD in nb["tage"] for _, p, _ in rest)
    return True


@pytest.mark.parametrize("nb", [{"tage": {0}}, {"tage": {1}}, {"kurse": {0, 1}}, {"kurse": {1, 2}}, {"kurse": {0}}],
                         ids=["tag1", "tag2", "AB", "BC", "A"])
def test_fo_schritt_gleich_aufzaehlung_der_nachbarschaft(hand, nb):
    best = None
    for per, raum in alle_plaene(hand):
        e = bewerte(hand, per, raum)
        if e["hart_summe"] == 0 and _nachbarschaft_erlaubt(hand, I.P0_PER, I.P0_RAUM, per, raum, nb):
            best = e["kosten"] if best is None else min(best, e["kosten"])
    basis, y, z, ziel = CP.baue_modell(hand)
    basis.minimize(ziel)
    st, per, raum, k = FO.schritt(basis, hand, y, z, I.P0_PER, I.P0_RAUM, nb)
    assert st == "OPTIMAL" and k == best


def test_zufallsinstanzen_kommen_in_beiden_raumzahlen_und_mit_sperren_vor():
    insts = [mini_instanz(s) for s in range(1000, 1000 + max(N, 12))]
    assert {i.nr for i in insts} == {1, 2} and any(i.sperren for i in insts)
    assert any(len(q) == 2 for i in insts for q in i.curricula) and any(i.nt == 2 for i in insts)
