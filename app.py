# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
"""Vorlesungsplan – hart und weich: Lokalsuche, CP-SAT und Fix-and-Optimize auf erfundenen Vorlesungsplänen.
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

import modul_frisch

modul_frisch.aktualisieren(__file__)  # vor den Hilfsimporten: nach einem Update neu laden

import streamlit as st

import ctt_constants as C
import ctt_daten as DA
import ctt_evaluation as EV
import ctt_instanz as I
import ctt_texte as T
import ctt_visualization as V
from ctt_layout import dunkles_design, kopf_css
from ctt_presets import init_session_state_defaults, load_permalink_settings, randomize_seed, sidebar_presets, sync_query_params
from ctt_pruefer import WEICH_NAME, bewerte
from ctt_umplanen import REGELN, aenderungen, waehle

modul_frisch.aktualisieren(__file__)  # zweiter Aufruf: Stand der eben geladenen Hilfsmodule merken

st.set_page_config(page_title="Vorlesungsplan – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _hand_plaene(sperren_extra=()):
    from ctt_umplanen import zulaessige_plaene

    return zulaessige_plaene(I.handbeispiel(sperren_extra))


@st.cache_data(show_spinner=False)
def _falle_hand(exakt):
    from ctt_cpsat import hoechster_zielwert

    return hoechster_zielwert(I.handbeispiel(), I.O_PER, I.O_RAUM, exakt)


@st.cache_data(show_spinner=False)
def _fo_hand(name):
    from ctt_cpsat import baue_modell
    from ctt_fo import schritt

    h = I.handbeispiel()
    basis, y, z, ziel = baue_modell(h, exakt=True)
    basis.minimize(ziel)
    status, per, raum, wert = schritt(basis, h, y, z, I.P0_PER, I.P0_RAUM, T.FO_NACHBARSCHAFTEN[name])
    return status, per, raum, wert


@st.cache_data(show_spinner=False)
def _live_klein(dicht, seed):
    """Live auf einem kleinen Plan (10 Kurse): Startlösung R2, CP-SAT (Zeitgrenze) und SA (feste Bewertungszahl)."""
    import ctt_cpsat as CP
    import ctt_regel as R
    import ctt_sa as SA

    inst = I.erzeuge(10, dicht, seed)
    per, raum = R.startplan(inst)
    cp = CP.loese(inst, per, raum, C.LIVE_CP_ZEIT_S, 0, exakt=True)
    sa = SA.lauf(inst, per, raum, seed=1, max_bew=C.LIVE_SA_BEWERTUNGEN)
    return {"name": inst.name, "nl": inst.nl, "nr": inst.nr, "r2": bewerte(inst, per, raum)["kosten"],
            "cp": {k: cp[k] for k in ("status", "kosten", "ziel", "schranke", "wand")},
            "sa": bewerte(inst, sa["per"], sa["raum"])["kosten"]}


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ctt_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎓 Vorlesungsplan – hart und weich")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorlesungsplan-bauen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Vorlesungsplan hat Regeln, die ohne Ausnahme gelten, etwa dass niemand zwei Vorlesungen zugleich hat, und Wünsche, deren Verletzung Strafpunkte kostet. Diese Demo baut erfundene Pläne und lässt drei Verfahren denselben Startplan verbessern.

Ein Löser kann beweisen, dass es keinen besseren Plan gibt; in diesen Plänen gelang ihm das in der kurzen Rechenzeit nur bei den kleineren. Eine Lokalsuche, die immer wieder eine Vorlesung verschiebt, liefert dagegen auch bei großen Plänen Verbesserungen, ohne zu wissen, wie weit sie vom besten entfernt ist. Ein guter Plan ist also noch nicht bewiesen der beste.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/vorlesungsplan-bauen-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert der Vergleich", expanded=True):
    st.markdown(T.so_funktioniert())

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    st.markdown("**Eingefrorene Messung**")
    groesse = st.radio("Größe", C.GROESSEN, key="groesse_sel", format_func=C.GROESSE_LABEL.get,
                       help="Zahl der Kurse; je Kurs 1 bis 4 Vorlesungen. Klein: 22 bis 28 Vorlesungen, mittel: 42 bis 60, groß: 92 bis 108.")
    dichte = st.radio("Dichte", C.DICHTEN, key="dichte_sel", horizontal=True,
                      help="locker: Räume zur Hälfte belegt, 10 % Sperrzeiten, Curricula mit 3 bis 4 Kursen; "
                           "dicht: 80 % belegt, 20 % Sperrzeiten, Curricula mit 4 bis 6 Kursen.")
    k = st.slider("Instanz", C.INSTANZ_MIN, C.INSTANZ_MAX, key="instanz_slider",
                  help="Je Größe und Dichte fünf erfundene Pläne mit festen Zufalls-Seeds.")
    st.markdown("**Live-Rechnung (klein)**")
    seed = st.number_input("Zufalls-Seed des kleinen Live-Plans", 0, C.SEED_MAX, key="seed_input", step=1,
                           help="Erzeugt einen kleinen Plan (10 Kurse) in der gewählten Dichte für das Experiment „Beweis oder nur ein guter Plan?“.")
    st.button("🎲 Neuen kleinen Plan erzeugen", width="stretch", on_click=randomize_seed)

sync_query_params({"groesse_sel": groesse, "dichte_sel": dichte, "instanz_slider": int(k), "seed_input": int(seed)})
dicht = dichte == "dicht"
inst_daten = DA.instanz(groesse, dicht, int(k))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Ergebnis: Plan „{inst_daten['inst']}“ ({inst_daten['nl']} Vorlesungen, {inst_daten['nr']} Räume)")
st.caption("Eingefrorene Messung: 4 s Wanduhr je Lauf, ein Worker, alle ab derselben Startlösung (Faustregel R2). "
           "Lokalsuche und Fix-and-Optimize je 3 Läufe, CP-SAT 2; gezeigt ist das Mittel, gezählt vom eigenen Prüfer.")
m = st.columns(4)
m[0].metric("Startlösung (R2)", f"{inst_daten['r2']}")
for spalte, v in zip(m[1:], ("SA", "FO", "CP")):
    spalte.metric(EV.NAME[v], EV.zahl(inst_daten[v]), delta=f"{EV.vz(inst_daten[v] - inst_daten['r2'])} gegen Start", delta_color="inverse")
st.plotly_chart(V.verlauf(inst_daten, DA.lade()["budget_s"]), width="stretch", key="verlauf_chart")
st.caption("Jede Linie ist ein Lauf: der beste Plan, den das Verfahren bis zu diesem Zeitpunkt kennt. "
           "Bei CP-SAT ist der gemeldete Zielwert hier gleich den Prüferkosten (Hilfsgrößen beidseitig gebunden).")

inst = I.erzeuge(I.GROESSEN[groesse], dicht, inst_daten["seed"])
bester_sa = min(inst_daten["laeufe"]["SA"], key=lambda z: z["kosten"])
per = [x // inst.nr for x in bester_sa["plan"]]
raum = [x % inst.nr for x in bester_sa["plan"]]
links, rechts = st.columns([3, 2])
with links:
    st.markdown(f"**Wochenplan des besten Laufs der Lokalsuche ({bester_sa['kosten']} Strafpunkte):** Zahl der Vorlesungen je Stunde, "
                "Kurse im Tooltip.")
    st.plotly_chart(V.stundenplan(inst, per, raum), width="stretch", key="plan_chart")
with rechts:
    st.markdown("**Woraus die Strafpunkte bestehen** (bester Lauf je Verfahren; Anzahl je Art, rechts gewichtet summiert)")
    zeilen = []
    for v in ("SA", "FO", "CP"):
        z = min(inst_daten["laeufe"][v], key=lambda r: r["kosten"])
        zeilen.append({"Verfahren": EV.NAME[v], **{WEICH_NAME[a]: z["weich"][a] for a in WEICH_NAME}, "Strafpunkte": z["kosten"]})
    st.dataframe(zeilen, hide_index=True, width="stretch")
    st.caption("Gewichte: Platz zu wenig 1, fehlender Mindesttag 5, Einzelstunde 2, Springstunde 1. Harte Verletzungen: in keinem Lauf.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wer liegt bei dieser Größe und Dichte vorn?")
paare = {p: st_u[0] for p, st_u in DA.zelle(groesse, dicht).items() if p in DA.PAARE}
kind, text = EV.verdict_zelle(groesse, dichte, paare, len(DA.auswahl(groesse, dicht)))
getattr(st, kind)(text)
st.caption("Regel (vor der Messung festgelegt): „vorn“ nur bei einem Mittel der gepaarten Differenzen unter −2 Standardfehlern und "
           "mindestens 2/3 der Pläne mit verschiedenem Wert; „gleichauf“ bei |Mittel| ≤ 1 Standardfehler; sonst „nicht entschieden“.")

st.markdown("---")

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Wer gewinnt bei welcher Größe?")
st.markdown(T.EXP1_TEXT)
tab_zeilen = []
balken = []
for g in C.GROESSEN:
    for d_name, d in (("locker", False), ("dicht", True), ("gesamt", None)):
        stats = DA.zelle(g, d)
        n = len(DA.auswahl(g, d))
        zeile = {"Zelle": f"{C.GROESSE_LABEL[g].split(' ')[0]} {d_name}"}
        for a, b in DA.PAARE:
            s, u = stats[a, b]
            zeile[f"{EV.NAME[a]} − {EV.NAME[b]}"] = f"{EV.vz(s[0])} ± {EV.zahl(s[1])} ({s[2]}/{s[3]}/{s[4]})" + (f", {u}" if d is None else "")
        tab_zeilen.append(zeile)
        if d is not None:
            balken.append({"label": zeile["Zelle"], **{p: stats[p] for p in DA.PAARE}})
st.dataframe(tab_zeilen, hide_index=True, width="stretch")
st.caption("Gepaarte Differenz der Mittel je Plan in Strafpunkten, Mittel ± Standardfehler; in Klammern besser/gleich/schlechter "
           "(gezählt in Plänen). Das Urteil steht nur bei den ganzen Größen (10 Pläne), je Zelle im Verdikt oben.")
st.plotly_chart(V.paare_balken(balken), width="stretch", key="paare_chart")
st.info(T.EXP1_FAZIT)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Beweis oder nur ein guter Plan?")
st.markdown(T.EXP2_TEXT)
st.dataframe(T.beweis_tabelle(), hide_index=True, width="stretch")
st.warning(T.EXP2_GEGENFALL)
st.markdown(f"**Live:** ein kleiner Plan (10 Kurse, {dichte}, Zufalls-Seed {int(seed)} aus der Seitenleiste). CP-SAT mit Zeitgrenze "
            f"{EV.zahl(C.LIVE_CP_ZEIT_S, 0)} s, dazu die Lokalsuche mit {C.LIVE_SA_BEWERTUNGEN:,} Bewertungen.".replace(",", "."))
schluessel = (dicht, int(seed))
if st.button("🧮 Kleinen Plan live lösen (bis 5 s)", key="live_btn"):
    with st.spinner(f"CP-SAT rechnet (Zeitgrenze {EV.zahl(C.LIVE_CP_ZEIT_S, 0)} s), danach die Lokalsuche (lokal rund 1 s) …"):
        st.session_state["live"] = (schluessel, _live_klein(dicht, int(seed)))
live = st.session_state.get("live")
if live and live[0] == schluessel:
    r = live[1]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Startlösung (R2)", r["r2"])
    c2.metric("CP-SAT (Prüfer)", "–" if r["cp"]["kosten"] is None else r["cp"]["kosten"])
    c3.metric("Untere Schranke", EV.zahl(r["cp"]["schranke"], 0))
    c4.metric("Lokalsuche (Prüfer)", r["sa"])
    kind, text = EV.verdict_beweis(r["cp"]["status"], r["cp"]["kosten"], r["cp"]["schranke"], C.LIVE_CP_ZEIT_S)
    getattr(st, kind)(text + f" Plan {r['name']}: {r['nl']} Vorlesungen, {r['nr']} Räume; Rechenzeit CP-SAT {EV.zahl(r['cp']['wand'], 2)} s.")
else:
    st.caption("Noch nicht gerechnet: Knopf drücken (die Rechnung gilt für Dichte und Zufalls-Seed der Seitenleiste).")

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Die Zielwert-Falle")
st.markdown(T.EXP3_TEXT)
exakt = st.toggle("Hilfsgrößen beidseitig binden", value=False, key="falle_toggle")
gemeldet = _falle_hand(exakt)
geprueft = bewerte(I.handbeispiel(), I.O_PER, I.O_RAUM)["kosten"]
kind, text = EV.verdict_falle(gemeldet, geprueft)
getattr(st, kind)("**Handbeispiel, Plan O (ein Optimum):** " + text + (
    " Beidseitig gebunden kann das Modell für diesen Plan nichts anderes melden." if exakt else
    " Höchster Zielwert, den das Modell der Vormessung für genau diesen Plan zulässt."))
st.dataframe(T.falle_tabelle(), hide_index=True, width="stretch")
st.caption(T.FALLE_UNTERSCHRIFT)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Fix-and-Optimize: festhalten, Rest neu lösen")
st.markdown(T.exp4_text())
st.dataframe(T.hand_tabelle(I.P0_PER, I.P0_RAUM), hide_index=True)
nb_name = st.radio("Was wird frei?", list(T.FO_NACHBARSCHAFTEN), key="fo_radio")
status, fo_per, fo_raum, fo_wert = _fo_hand(nb_name)
optimum = min(k for k, _, _ in _hand_plaene())
kind, text = EV.verdict_fo_hand(fo_wert, bewerte(I.handbeispiel(), I.P0_PER, I.P0_RAUM)["kosten"], optimum)
getattr(st, kind)(text)
if fo_per is not None:
    st.dataframe(T.hand_tabelle(fo_per, fo_raum), hide_index=True)
st.markdown(T.EXP4_MESSUNG)
st.warning(T.EXP4_FAZIT)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Umplanen nach einem Ausfall")
st.markdown(T.EXP5_TEXT)
regel = st.radio("Gewicht der Änderungen", T.UMPLAN_REGELN, key="umplan_radio", horizontal=True)
h2 = I.handbeispiel(T.AUSFALL_SPERREN)
plaene2 = _hand_plaene(T.AUSFALL_SPERREN)
erg = waehle(h2, plaene2, I.O_PER, I.O_RAUM, REGELN[T.UMPLAN_REGELN.index(regel)])
a_min = min(aenderungen(h2, I.O_PER, I.O_RAUM, p, r) for _, p, r in plaene2)
k_min = min(k for k, p, r in plaene2 if aenderungen(h2, I.O_PER, I.O_RAUM, p, r) == a_min)
kind, text = EV.verdict_umplanen(regel, erg, a_min, k_min)
getattr(st, kind)(text)
st.caption(T.UMPLAN_UNTERSCHRIFT)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.GRENZEN)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(T.ANNAHMEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorlesungsplan-bauen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Kurse mit ihren Vorlesungen, Lehrkräfte, Räume, Studierendengruppen (Curricula) und gesperrte Stunden. Gesucht ist für jede Vorlesung eine Stunde und ein Raum, sodass keine harte Regel verletzt ist und die Strafpunkte der weichen Wünsche möglichst klein sind.

| Symbol | Bedeutung |
|---|---|
| $c, p, r$ | Kurs, Periode (Tag und Stunde), Raum |
| $y_{cp}$ | Kurs $c$ hat in Periode $p$ eine Vorlesung (ja oder nein) |
| $z_{cpr}$ | diese Vorlesung liegt in Raum $r$ |
| $L_c, w_c, s_c$ | Vorlesungen, Mindesttage, Studierende des Kurses $c$ |
| $k_r$ | Plätze des Raums $r$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/vorlesungsplan-bauen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    for block in T.FORMULIERUNG:
        st.markdown(block)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
