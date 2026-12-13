"""Gemeinsame Fixtures: das Handbeispiel (DEMO-PLAYBOOK §1b), an dem jede Einheit von Hand geprüft wird.

Erfundene Hochschule, 2 Tage × 3 Stunden (Perioden 0, 1, 2 = Tag 1; 3, 4, 5 = Tag 2), Räume R0 (60) und R1 (80).
Kurse A (Lehrkraft L1, 2 Vorlesungen, 2 Mindesttage, 50 Studierende), B (L2, 2, 2, 70), C (L1, 1, 1, 40);
Curricula {A, B} und {B, C}; B nicht in Periode 0. Alle drei Kurse sind paarweise im Konflikt (A–C dieselbe Lehrkraft,
A–B und B–C ein Curriculum): je Periode höchstens eine Vorlesung.
Startplan P0 (A0 R0, B1 R1, C2 R0 | A3 R0, B5 R0) kostet 17 = 10 (B mit 70 Studierenden in R0 mit 60 Plätzen)
+ 3 Einzelstunden × 2 (A3 und B5 in {A, B}, B5 in {B, C}) + 1 Springstunde (L1 an Tag 1: Perioden 0 und 2, frei 1)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ctt_instanz as I  # noqa: E402


@pytest.fixture
def hand():
    return I.handbeispiel()


@pytest.fixture(scope="session")
def hand_plaene():
    """Alle hart zulässigen Pläne des Handbeispiels (Aufzählung, einmal je Testlauf)."""
    from ctt_umplanen import zulaessige_plaene

    return zulaessige_plaene(I.handbeispiel())
