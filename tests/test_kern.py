"""Jede Einheit am Handbeispiel (conftest.py), Erwartungswerte von Hand gerechnet (Vorlage: stundenplan-planung/handbeispiele_04.py)."""

import math

import pytest

import ctt_cpsat as CP
import ctt_fo as FO
import ctt_instanz as I
import ctt_regel as R
import ctt_sa as SA
from ctt_evaluation import luecke
from ctt_pruefer import bewerte, kosten
from ctt_rng import SplitMix64
from ctt_zustand import Zustand

# ------------------------------------------------------------------ Prüfer


def test_startplan_p0_bestandteile_von_hand(hand):
    e = bewerte(hand, I.P0_PER, I.P0_RAUM)
    assert e["hart_summe"] == 0
    # B (70) in R0 (60): 10 Plätze; Einzelstunden A3 und B5 in {A, B}, B5 in {B, C}; Springstunde L1 an Tag 1 (Perioden 0, 2)
    assert e["weich"] == {"rc": 10, "mwd": 0, "iso": 3, "gap": 1}
    assert e["kosten"] == 10 * 1 + 3 * 2 + 1 * 1 == 17


def test_plan_o_kostet_3(hand):
    e = bewerte(hand, I.O_PER, I.O_RAUM)
    assert e["weich"] == {"rc": 0, "mwd": 0, "iso": 1, "gap": 1}      # Einzelstunde B4 in {B, C}, Springstunde L1 Tag 1
    assert e["kosten"] == 1 * 2 + 1 * 1 == 3


def test_harte_regeln_je_paar_gezaehlt(hand):
    # A und C (dieselbe Lehrkraft) in Periode 0, gleicher Raum: 1 Raum doppelt + 1 Konflikt; B in Periode 0: Sperre
    e = bewerte(hand, [0, 3, 0, 4, 0], [0, 0, 1, 1, 0])
    assert e["hart"]["raum"] == 1
    # Paare in Periode 0: A–B (Curriculum {A,B}: 1), A–C (Lehrkraft: 1), B–C (Curriculum {B,C}: 1)
    assert e["hart"]["konflikt"] == 3
    assert e["hart"]["sperre"] == 1
    assert e["kosten"] == 1000 * 5 + e["weich_summe"]


def test_fehlende_vorlesung_ist_hart(hand):
    e = bewerte(hand, [0, -1, 1, 4, 2], [0, -1, 1, 1, 0])
    assert e["hart"]["fehlt"] == 1 and e["hart_summe"] == 1


def test_luecke_nur_bei_optimum_ueber_null():
    assert luecke(17, 3) == pytest.approx(14 / 3)          # (17 − 3) ÷ 3 = 467 %
    assert luecke(5, 0) is None and luecke(5, None) is None


# ------------------------------------------------------------------ Zustand und Zug


def test_ein_zug_von_hand(hand):
    z = Zustand(hand, I.P0_PER, I.P0_RAUM)
    assert z.kosten == 17 and z.voll() == 17
    d = z.zug(3, 4, 1)          # zweite Vorlesung von B: (5, R0) -> (4, R1)
    assert d == -14 and z.kosten == 3 == kosten(hand, z.per, z.raum)


def test_tausch_mit_belegtem_platz(hand):
    z = Zustand(hand, I.P0_PER, I.P0_RAUM)
    d = z.zug(0, 1, 1)          # A von (0, R0) auf (1, R1), dort sitzt B -> B nach (0, R0): Sperre und Raum zu klein
    assert z.per[2] == 0 and z.raum[2] == 0
    assert z.kosten == kosten(hand, z.per, z.raum) and d == z.kosten - 17


def test_einfuegen_und_entfernen_heben_sich_auf(hand):
    z = Zustand(hand, [0, 3, 1, -1, 2], [0, 0, 1, -1, 0])
    k0 = z.kosten
    assert k0 == kosten(hand, z.per, z.raum)
    d = z.einfuegen(3, 4, 1)
    assert z.kosten == k0 + d == kosten(hand, z.per, z.raum)
    z.entfernen(3)
    assert z.kosten == k0


def test_doppelt_belegter_raum_wird_abgelehnt(hand):
    with pytest.raises(ValueError):
        Zustand(hand, [0, 3, 0, 4, 2], [0, 0, 0, 1, 0])


# ------------------------------------------------------------------ Faustregel R2


def test_bester_raum_kleinster_der_passt_sonst_groesster(hand):
    z = Zustand(hand)
    assert R.bester_raum(z, 1, 0) == 0        # A (50): R0 (60) reicht und ist kleiner
    assert R.bester_raum(z, 1, 1) == 1        # B (70): nur R1 (80) reicht
    z.einfuegen(2, 1, 1)                      # R1 in Periode 1 belegt
    assert R.bester_raum(z, 1, 1) == 0        # dann der größte freie, auch wenn zu klein


def test_zulaessig_sieht_sperre_und_konflikt(hand):
    z = Zustand(hand)
    assert not R.zulaessig(z, 1, 0)           # B gesperrt in Periode 0
    z.einfuegen(0, 2, 0)                      # A in Periode 2
    assert not R.zulaessig(z, 2, 2)           # C: dieselbe Lehrkraft
    assert not R.zulaessig(z, 1, 2)           # B: Curriculum {A, B}
    assert R.zulaessig(z, 1, 3)


def test_r2_setzt_jede_vorlesung_genau_einmal_und_zulaessig(hand):
    per, raum = R.startplan(hand)
    assert all(p >= 0 for p in per) and len(per) == hand.nl
    assert bewerte(hand, per, raum)["hart_summe"] == 0
    assert (per, raum) == R.startplan(hand)   # Gleichstände über den festen Zufalls-Seed 0: wiederholbar


# ------------------------------------------------------------------ SA-Einheiten


def test_annahmeregel():
    assert SA.annehmen(0, 1.0, 0.999) and SA.annehmen(-3, 0.01, 0.999)
    assert SA.annehmen(1, 1.0, 0.36) and not SA.annehmen(1, 1.0, 0.37)     # exp(−1) = 0,3679
    assert not SA.annehmen(5, 1.0, 0.01)                                   # exp(−5) = 0,0067


def test_abkuehlung_von_t0_nach_tend():
    assert SA.temperatur(3.0, 0.02, 0.0) == pytest.approx(3.0)
    assert SA.temperatur(3.0, 0.02, 1.0) == pytest.approx(0.02)
    assert SA.temperatur(3.0, 0.02, 0.5) == pytest.approx(math.sqrt(3.0 * 0.02))


def test_vorschlag_zieht_drei_zahlen_aus_dem_generator():
    assert SA.vorschlag(SplitMix64(40001), 30, 30, 30) == (16, 9, 6)      # eingefrorene Folge von SplitMix64(40001)


def test_duenne_behaelt_anfang_und_ende():
    spur = [(i, 100 - i) for i in range(500)]
    d = SA.duenne(spur, 60)
    assert len(d) <= 60 and d[0] == spur[0] and d[-1] == spur[-1]
    assert SA.duenne(spur[:5], 60) == spur[:5]


def test_sa_lauf_invarianten_am_handbeispiel(hand):
    r = SA.lauf(hand, I.P0_PER, I.P0_RAUM, seed=3, max_bew=3000)
    assert r["drift"] == 0 and r["wert"] == kosten(hand, r["per"], r["raum"]) <= 17
    assert r["wert"] == 3                     # das Optimum (Aufzählung) wird hier gefunden
    assert r["bewertungen"] == 3000
    with pytest.raises(ValueError):
        SA.lauf(hand, I.P0_PER, I.P0_RAUM)


# ------------------------------------------------------------------ CP-SAT-Familien


def _machbar(inst, per, raum):
    """Ist genau dieser Plan im Modell zulässig? (Plan fest über z, dann lösen.)"""
    from ortools.sat.python import cp_model

    m, y, z, ziel = CP.baue_modell(inst)
    plan = {(c, per[l], raum[l]) for l, c in enumerate(inst.vorl_kurs) if per[l] >= 0}
    if not plan <= set(z):
        return False                          # Platz ohne Variable (Sperrzeit)
    for k, v in z.items():
        m.add(v == (1 if k in plan else 0))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    return s.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)


def test_modell_laesst_zulaessigen_plan_zu(hand):
    assert _machbar(hand, I.P0_PER, I.P0_RAUM) and _machbar(hand, I.O_PER, I.O_RAUM)


@pytest.mark.parametrize("per,raum,regel", [
    ([0, 3, 1, 4, 3], [0, 0, 1, 1, 1], "Konflikt: C (L1) mit A (L1) in Periode 3"),
    ([0, 3, 1, 3, 2], [0, 0, 1, 1, 0], "Konflikt: B mit A im Curriculum {A, B}"),
    ([0, 3, 0, 4, 2], [0, 0, 1, 1, 0], "Sperre: B in Periode 0"),
    ([0, 3, 1, 4, -1], [0, 0, 1, 1, -1], "Anzahl: C fehlt"),
])
def test_modell_lehnt_verletzenden_plan_ab(hand, per, raum, regel):
    assert not _machbar(hand, per, raum), regel


def test_raumregel_im_modell():
    # eigene Mini-Instanz ohne Konflikte: zwei Kurse verschiedener Lehrkräfte, kein Curriculum, ein Raum
    inst = I.Instanz("raum", 1, 2, [{"t": 0, "L": 1, "mwd": 1, "stud": 10}, {"t": 1, "L": 1, "mwd": 1, "stud": 10}], [20], [])
    assert _machbar(inst, [0, 1], [0, 0])
    assert not _machbar(inst, [0, 0], [0, 0])


def test_cpsat_findet_optimum_3_in_beiden_fassungen(hand):
    for exakt in (False, True):
        r = CP.loese(hand, I.P0_PER, I.P0_RAUM, zeit_s=10, seed=0, exakt=exakt)
        assert r["status"] == "OPTIMAL" and r["ziel"] == 3 == r["kosten"]


def test_zielwert_falle_52_gegen_3(hand):
    # Hand: Einzelstunden-Hilfsgrößen 6 + 6 je Gewicht 2 = 24; Springstunden-Hilfsgrößen 2 (L1) + 1 (L2) = 3;
    # Mindesttage bis zum vollen Soll (2 + 2 + 1) × 5 = 25; Raum 0 -> 52
    assert CP.hoechster_zielwert(hand, I.O_PER, I.O_RAUM, exakt=False) == 24 + 3 + 25
    assert CP.hoechster_zielwert(hand, I.O_PER, I.O_RAUM, exakt=True) == 3


def test_gesperrte_lehrkraft_macht_das_modell_unloesbar():
    sperren = {(0, p) for p in range(6)}
    inst = I.Instanz("gesperrt", 2, 3, [{"t": 0, "L": 1, "mwd": 1, "stud": 10}, {"t": 1, "L": 1, "mwd": 1, "stud": 10}], [20], [], sperren)
    assert CP.loese(inst, zeit_s=5)["status"] == "INFEASIBLE"
    per, raum = R.startplan(inst)             # R2 setzt trotzdem, der Prüfer zählt die Sperre
    assert bewerte(inst, per, raum)["hart"]["sperre"] == 1


# ------------------------------------------------------------------ Fix-and-Optimize


def _basis(inst):
    basis, y, z, ziel = CP.baue_modell(inst)
    basis.minimize(ziel)
    return basis, y, z


def test_fo_tag_1_frei_bleibt_bei_17_tag_2_frei_findet_3(hand):
    basis, y, z = _basis(hand)
    assert FO.schritt(basis, hand, y, z, I.P0_PER, I.P0_RAUM, {"tage": {0}})[3] == 17
    assert FO.schritt(basis, hand, y, z, I.P0_PER, I.P0_RAUM, {"tage": {1}})[3] == 3


def test_fo_haelt_feste_vorlesungen_fest(hand):
    basis, y, z = _basis(hand)
    for nb in ({"tage": {0}}, {"tage": {1}}, {"kurse": {0, 1}}, {"kurse": {1, 2}}):
        st, per, raum, k = FO.schritt(basis, hand, y, z, I.P0_PER, I.P0_RAUM, nb)
        alt = {(c, I.P0_PER[l], I.P0_RAUM[l]) for l, c in enumerate(hand.vorl_kurs)}
        neu = {(c, per[l], raum[l]) for l, c in enumerate(hand.vorl_kurs)}
        for l, c in enumerate(hand.vorl_kurs):
            fest = (c not in nb["kurse"]) if "kurse" in nb else (I.P0_PER[l] // hand.PD not in nb["tage"])
            if fest:
                assert (c, I.P0_PER[l], I.P0_RAUM[l]) in neu, (nb, l)
        assert k <= 17 and alt != set() and st == "OPTIMAL"


def test_fo_ohne_freie_vorlesung_aendert_nichts(hand):
    basis, y, z = _basis(hand)
    st, per, raum, k = FO.schritt(basis, hand, y, z, I.P0_PER, I.P0_RAUM, {"kurse": set()})
    assert k == 17 and sorted(zip(per, raum)) == sorted(zip(I.P0_PER, I.P0_RAUM))


def test_nachbarschaft_gibt_ganze_curricula_frei():
    inst = I.erzeuge(20, True, 41101)
    nb = FO.waehle_nachbarschaft(inst, SplitMix64(5), 8)
    assert len(nb["kurse"]) >= 8
    frei_q = [q for q in inst.curricula if set(q) <= nb["kurse"]]
    assert set().union(*map(set, frei_q)) == nb["kurse"]


def test_fo_lauf_wird_nie_schlechter():
    inst = I.erzeuge(10, False, 40002)
    per, raum = R.startplan(inst)
    r = FO.lauf(inst, per, raum, mind_kurse=8, teilzeit_s=0.3, budget_s=1.0, seed=1)
    werte = [w for _, w in r["spur"]]
    assert werte == sorted(werte, reverse=True) and r["wert"] == kosten(inst, r["per"], r["raum"]) <= kosten(inst, per, raum)
    assert bewerte(inst, r["per"], r["raum"])["hart_summe"] == 0
