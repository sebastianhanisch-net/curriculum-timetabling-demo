"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle der Rauschregel und jede Zahl im Text."""

import math

import pytest

import ctt_evaluation as ev


def test_gepaart_von_hand():
    m, se, b, g, s = ev.gepaart([1, 2, 3, 4], [2, 2, 5, 3])      # Differenzen −1, 0, −2, +1
    assert m == pytest.approx(-0.5) and (b, g, s) == (2, 1, 1)
    assert se == pytest.approx(math.sqrt((0.25 + 0.25 + 2.25 + 2.25) / 3 / 4))
    with pytest.raises(ValueError):
        ev.gepaart([], [])
    assert math.isnan(ev.gepaart([1], [2])[1])


@pytest.mark.parametrize("stats,erwartet", [
    ((-3.0, 1.0, 4, 0, 1), "vorn"),               # −3 < −2 · 1 und 4 ≥ 2/3 · 5
    ((-3.0, 1.0, 3, 0, 2), "nicht entschieden"),  # 3 < 2/3 · 5 = 3,33: zu wenige Pläne
    ((-2.0, 1.0, 5, 0, 0), "nicht entschieden"),  # genau −2 SE ist nicht „unter“
    ((-1.0, 1.0, 5, 0, 0), "gleichauf"),          # |Mittel| ≤ 1 SE
    ((3.0, 1.0, 0, 0, 5), "zurück"),
    ((0.0, 0.0, 0, 5, 0), "gleichauf"),           # lauter Gleichstände
    ((-2.0, 0.0, 5, 0, 0), "vorn"),               # alle gleich weit vorn: Standardfehler 0
    ((-0.2, 0.2, 1, 4, 0), "gleichauf"),
    ((-57.2, 37.8, 4, 0, 1), "nicht entschieden"),  # Plan: M dicht SA − CP-SAT, 4 von 5, aber unter 2 SE
])
def test_rauschregel(stats, erwartet):
    assert ev.urteil(*stats) == erwartet


def test_zahlen_deutsch():
    assert ev.zahl(3.25, 2) == "3,25" and ev.zahl(-0.04) == "0,0" and ev.zahl(-226.04) == "−226,0"
    assert ev.vz(1.4) == "+1,4" and ev.vz(-1.4) == "−1,4" and ev.vz(0.0) == "0,0"


def _paare(sa_cp, fo_sa, fo_cp):
    return {("SA", "CP"): sa_cp, ("FO", "SA"): fo_sa, ("FO", "CP"): fo_cp}


def test_zelle_sieger_lokalsuche():
    kind, text = ev.verdict_zelle("L", "dicht", _paare((-226.0, 28.6, 5, 0, 0), (174.7, 32.0, 0, 0, 5), (-51.2, 21.9, 5, 0, 0)), 5)
    assert kind == "success" and "**Lokalsuche (SA)** schlägt beide" in text
    assert "Bei großen Plänen, dicht (5 Instanzen" in text
    assert "−226,0 ± 28,6 Strafpunkte; besser/gleich/schlechter auf 5/0/0 von 5 Plänen" in text


def test_zelle_alle_gleichauf():
    gleich = (0.0, 0.0, 0, 5, 0)
    kind, text = ev.verdict_zelle("S", "locker", _paare(gleich, gleich, gleich), 5)
    assert kind == "info" and "alle drei Verfahren gleichauf" in text and "Bei kleinen Plänen" in text


def test_zelle_ohne_sieger_nennt_rauschen():
    kind, text = ev.verdict_zelle("M", "dicht", _paare((-57.2, 37.8, 4, 0, 1), (39.4, 20.2, 0, 1, 4), (-17.8, 18.9, 3, 0, 2)), 5)
    assert kind == "warning" and "kein Verfahren schlägt beide" in text and "Seed-Rauschen" in text


def test_zelle_cp_sieger_ueber_zurueck():
    kind, text = ev.verdict_zelle("M", "locker", _paare((2.5, 0.7, 0, 0, 5), (-1.4, 0.5, 5, 0, 0), (1.1, 0.3, 0, 1, 4)), 5)
    assert kind == "success" and "**CP-SAT** schlägt beide" in text
    assert "**Fix-and-Optimize** liegt vor **Lokalsuche (SA)**" in text


@pytest.mark.parametrize("status,kind,wort", [("OPTIMAL", "success", "Bewiesen"), ("FEASIBLE", "warning", "Nicht bewiesen"),
                                              ("INFEASIBLE", "error", "Unlösbar"), ("UNKNOWN", "error", "Kein Plan gefunden")])
def test_beweis_jeder_status(status, kind, wort):
    k, text = ev.verdict_beweis(status, 0 if status == "OPTIMAL" else 5, 0.0, 3.0)
    assert k == kind and wort in text
    if status == "OPTIMAL":
        assert "Schranke 0 = Wert" in text and "Zeitgrenze 3 s" in text


def test_falle():
    assert ev.verdict_falle(52, 3) == ("warning", "Der Löser meldet 52, der Prüfer zählt 3: der gemeldete Zielwert liegt "
                                                  "49 Strafpunkte über den echten Kosten desselben Plans.")
    assert ev.verdict_falle(3, 3)[0] == "success" and "stimmen überein" in ev.verdict_falle(3.0, 3)[1]
    assert ev.verdict_falle(None, 3)[0] == "error"


def test_fo_hand():
    assert ev.verdict_fo_hand(3, 17, 3)[0] == "success"
    k, t = ev.verdict_fo_hand(17, 17, 3)
    assert k == "warning" and "schneidet das Optimum 3 ab" in t
    assert ev.verdict_fo_hand(10, 17, 3)[0] == "info"
    assert ev.verdict_fo_hand(None, 17, 3)[0] == "error"


def test_umplanen():
    k, t = ev.verdict_umplanen("λ = 0", {"kosten": 3, "aend_min": 2, "aend_max": 4, "aend_mittel": 3.25, "anzahl": 32}, 1, 10)
    assert k == "success" and "2 bis 4 Änderungen, im Mittel 3,25 über 32 gleich gute Pläne" in t and "(1) kostete 10" in t
    k, t = ev.verdict_umplanen("λ = 10", {"kosten": 10, "aend_min": 1, "aend_max": 1, "aend_mittel": 1, "anzahl": 2}, 1, 10)
    assert k == "info" and "Kosten 10, 1 Änderung." in t and "kleinstmögliche Änderung; sie kostet 10" in t
