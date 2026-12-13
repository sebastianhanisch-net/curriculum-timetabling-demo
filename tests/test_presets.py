"""Presets: Vollständigkeit, gültige Werte, erstes Preset = Standardeinstellungen, Anwenden setzt jeden Regler."""

import ctt_constants as C
import ctt_presets as P


def test_every_preset_has_help_and_all_keys():
    assert len(C.PRESETS) == 4
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for preset in C.PRESETS.values():
        assert preset["groesse"] in C.GROESSEN and preset["dichte"] in C.DICHTEN
        assert C.INSTANZ_MIN <= preset["instanz"] <= C.INSTANZ_MAX and 0 <= preset["seed"] <= C.SEED_MAX


def test_first_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS.values()))
    assert erstes == {"groesse": C.DEFAULT_GROESSE, "dichte": C.DEFAULT_DICHTE, "instanz": C.DEFAULT_INSTANZ, "seed": C.DEFAULT_SEED}


def test_presets_are_distinct_cells():
    zellen = [(p["groesse"], p["dichte"]) for p in C.PRESETS.values()]
    assert len(set(zellen)) == len(zellen)


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_begrenze_clamps_and_rejects():
    spec = P.SETTING_SPECS["instanz_slider"]
    assert P.begrenze(spec, 99) == C.INSTANZ_MAX and P.begrenze(spec, -3) == C.INSTANZ_MIN
    spec = P.SETTING_SPECS["groesse_sel"]
    assert P.begrenze(spec, "M") == "M" and P.begrenze(spec, "XL") is None
