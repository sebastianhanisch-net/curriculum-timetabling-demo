"""AppTest je Ansicht: jede Zelle (Größe × Dichte) an den Reglerrändern, Live-Knopf, Schalter und Auswahlen der Experimente,
Permalink (Begrenzen). Ergänzt den Rauchtest in test_app.py."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ctt_constants as C
import ctt_texte as T

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**qp) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in qp.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at):
    return " ".join([e.value for e in at.success] + [e.value for e in at.info] + [e.value for e in at.warning] + [e.value for e in at.error])


@pytest.mark.parametrize("groesse", C.GROESSEN)
@pytest.mark.parametrize("dichte", C.DICHTEN)
@pytest.mark.parametrize("instanz", (C.INSTANZ_MIN, C.INSTANZ_MAX))
def test_jede_zelle_an_den_raendern(groesse, dichte, instanz):
    at = _app()
    at.sidebar.radio(key="groesse_sel").set_value(groesse)
    at.sidebar.radio(key="dichte_sel").set_value(dichte)
    at.sidebar.slider(key="instanz_slider").set_value(instanz)
    at.run()
    assert not at.exception
    seed = 40000 + 1000 * C.GROESSEN.index(groesse) + (100 if dichte == "dicht" else 0) + instanz
    assert any(f"_s{seed}“ (" in m.value for m in at.markdown)          # Überschrift des Ergebnisses nennt die Instanz


def test_live_knopf_rechnet_und_zeigt_ein_verdikt():
    at = _app()
    at.button(key="live_btn").click().run()
    assert not at.exception
    assert "Plan n10_locker_s40001" in _texte(at)
    assert any(m.label == "Untere Schranke" for m in at.metric)


def test_live_knopf_an_den_seed_raendern():
    for seed in (0, C.SEED_MAX):
        at = _app()
        at.sidebar.number_input(key="seed_input").set_value(seed)
        at.run()
        at.button(key="live_btn").click().run()
        assert not at.exception and f"Plan n10_locker_s{seed}" in _texte(at)


def test_falle_schalter_wechselt_das_verdikt():
    at = _app()
    assert "Der Löser meldet 52, der Prüfer zählt 3" in _texte(at)
    at.toggle(key="falle_toggle").set_value(True).run()
    assert "Der Löser meldet 3, der Prüfer zählt 3: beide stimmen überein" in _texte(at)


@pytest.mark.parametrize("name,wert", [(n, w) for n, w in zip(T.FO_NACHBARSCHAFTEN, (17, 3, 3, 3))])
def test_fo_auswahl(name, wert):
    at = _app()
    at.radio(key="fo_radio").set_value(name).run()
    assert not at.exception and f"Bestes Teilproblem {wert}" in _texte(at)


@pytest.mark.parametrize("regel,teil", [("λ = 0", "2 bis 4 Änderungen, im Mittel 3,25"), ("λ = 1", "Kosten 3, 2 Änderungen"),
                                        ("λ = 10", "Kosten 10, 1 Änderung."), ("lexikografisch", "Kosten 3, 2 Änderungen")])
def test_umplanen_auswahl(regel, teil):
    at = _app()
    at.radio(key="umplan_radio").set_value(regel).run()
    assert not at.exception and teil in _texte(at)


def test_permalink_wird_begrenzt_und_unbekannte_werte_ignoriert():
    at = _app(groesse="L", dichte="dicht", instanz="99", seed="-5")
    assert at.sidebar.radio(key="groesse_sel").value == "L" and at.sidebar.radio(key="dichte_sel").value == "dicht"
    assert at.sidebar.slider(key="instanz_slider").value == C.INSTANZ_MAX and at.sidebar.number_input(key="seed_input").value == 0
    at = _app(groesse="XL", dichte="mittel", instanz="abc")
    assert at.sidebar.radio(key="groesse_sel").value == C.DEFAULT_GROESSE
    assert at.sidebar.radio(key="dichte_sel").value == C.DEFAULT_DICHTE
