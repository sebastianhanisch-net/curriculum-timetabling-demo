"""Kopier-Test (Festlegung M1): ctt_rng.py ist eine Kopie von rundreise-planung/gemeinsam/rr_rng.py (SplitMix64).

Die Werte unten wurden einmal mit der Quelle erzeugt und eingefroren; die CI sieht nur diesen Ordner. Liegt die Quelle
lokal daneben, wird zusätzlich der Dateiinhalt verglichen."""

from pathlib import Path

import pytest

from ctt_rng import SplitMix64

QUELLE = Path(__file__).resolve().parents[2] / "rundreise-planung" / "gemeinsam" / "rr_rng.py"


def test_folge_ganzzahlen_wie_die_quelle():
    g = SplitMix64(0)
    assert [g.next_u64() for _ in range(4)] == [16294208416658607535, 7960286522194355700, 487617019471545679, 17909611376780542444]


def test_below_wie_die_quelle():
    g = SplitMix64(40001)
    assert [g.below(30) for _ in range(8)] == [16, 9, 6, 8, 10, 27, 24, 2]


def test_random_und_normal_bitgleich_wie_die_quelle():
    g = SplitMix64(7)
    assert [g.random() for _ in range(3)] == [0.3898297483912715, 0.01678829452815611, 0.9007606806068834]
    g = SplitMix64(7)
    assert [g.normal() for _ in range(2)] == [1.3649922974572284, -0.396523975253818]


def test_shuffle_wie_die_quelle():
    g = SplitMix64(11)
    xs = list(range(10))
    g.shuffle(xs)
    assert xs == [1, 9, 8, 6, 7, 2, 0, 5, 4, 3]


def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden():
    if not QUELLE.is_file():
        pytest.skip("Quelle nicht im Nachbarordner (CI)")
    eigen = (Path(__file__).resolve().parent.parent / "ctt_rng.py").read_text(encoding="utf-8")
    assert eigen == QUELLE.read_text(encoding="utf-8")
