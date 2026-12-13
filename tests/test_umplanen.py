"""Umplanen am Handbeispiel: L1 fällt in Periode 0 aus (A und C dort gesperrt); alter Plan = Plan O. Werte von Hand
(Vorlage handbeispiele_04.py, Abschnitt 5)."""

import pytest

import ctt_instanz as I
from ctt_umplanen import REGELN, aenderungen, waehle, zulaessige_plaene

AUSFALL = ((0, 0), (2, 0))


@pytest.fixture(scope="module")
def neu():
    inst = I.handbeispiel(AUSFALL)
    return inst, zulaessige_plaene(inst)


def test_aenderungen_von_hand(hand):
    assert aenderungen(hand, I.O_PER, I.O_RAUM, I.O_PER, I.O_RAUM) == 0
    assert aenderungen(hand, I.O_PER, I.O_RAUM, I.P0_PER, I.P0_RAUM) == 1          # nur B: (4, R1) -> (5, R0)
    # Tausch zweier Vorlesungen desselben Kurses ist keine Änderung (Plätze gleich)
    assert aenderungen(hand, I.O_PER, I.O_RAUM, [3, 0, 4, 1, 2], [0, 0, 1, 1, 0]) == 0


def test_neues_optimum_und_gleich_gute_plaene(neu):
    inst, plaene = neu
    best = min(k for k, _, _ in plaene)
    opt = [(k, aenderungen(inst, I.O_PER, I.O_RAUM, p, r)) for k, p, r in plaene if k == best]
    assert best == 3 and len(opt) == 2 * 2 * 8 == 32
    assert min(a for _, a in opt) == 2 and max(a for _, a in opt) == 4
    assert sum(a for _, a in opt) / len(opt) == pytest.approx(3.25)     # 1 + 0,5 + 1 + 0,75 (Hand)


def test_kleinste_aenderung_kostet_10(neu):
    inst, plaene = neu
    eins = [k for k, p, r in plaene if aenderungen(inst, I.O_PER, I.O_RAUM, p, r) == 1]
    # A von Periode 0 nach 5 (R0 oder R1): Mindesttage 5, Einzelstunden B1 und B4 je 2, Springstunde 1
    assert len(eins) == 2 and min(eins) == 10 == 5 + 2 * 2 + 1
    assert min(aenderungen(inst, I.O_PER, I.O_RAUM, p, r) for _, p, r in plaene) == 1


@pytest.mark.parametrize("regel,kosten,aend_min,aend_max", [
    ("λ = 0", 3, 2, 4), ("λ = 1", 3, 2, 2), ("λ = 10", 10, 1, 1), ("lexikografisch", 3, 2, 2)])
def test_regeln(neu, regel, kosten, aend_min, aend_max):
    inst, plaene = neu
    e = waehle(inst, plaene, I.O_PER, I.O_RAUM, regel)
    assert (e["kosten"], e["kosten_max"], e["aend_min"], e["aend_max"]) == (kosten, kosten, aend_min, aend_max)
    if regel == "λ = 0":
        assert e["aend_mittel"] == pytest.approx(3.25) and e["anzahl"] == 32


def test_regelnamen():
    assert REGELN == ("λ = 0", "λ = 1", "λ = 10", "lexikografisch")
