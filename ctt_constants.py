"""Konstanten: Regler, Grenzen, Farben, Presets und Texte, die README und App teilen."""

GROESSEN = ("S", "M", "L")
GROESSE_LABEL = {"S": "klein (10 Kurse)", "M": "mittel (20 Kurse)", "L": "groß (40 Kurse)"}
DICHTEN = ("locker", "dicht")
INSTANZ_MIN, INSTANZ_MAX = 1, 5
DEFAULT_GROESSE, DEFAULT_DICHTE, DEFAULT_INSTANZ = "S", "locker", 1

# Live-Rechnung (nur kleine Pläne, 10 Kurse): Zufalls-Seed der Instanz, Zeitgrenze von CP-SAT, Bewertungen der Lokalsuche.
SEED_MAX, DEFAULT_SEED = 999999, 40001
LIVE_CP_ZEIT_S = 3.0          # Zeitgrenze von CP-SAT live (in der Messung bewies CP-SAT jedes kleine Optimum in höchstens 1,1 s)
LIVE_SA_BEWERTUNGEN = 60000   # feste Zahl von Bewertungen statt Wanduhr: gleiches Ergebnis bei jedem Klick (lokal rund 1 s)

FARBE = {"SA": "#2F6B65", "FO": "#C17C2E", "CP": "#4C78A8", "CProh": "#9E9E9E", "R2": "#888888"}

# Nach der Messung gewählt (tools/ctt_auswertung.txt); Verdikt je Preset in tests/test_claims.py nachgerechnet.
PRESETS = {
    "Klein (Voreinstellung)": {"groesse": "S", "dichte": "locker", "instanz": 1, "seed": DEFAULT_SEED},
    "Mittel, locker": {"groesse": "M", "dichte": "locker", "instanz": 1, "seed": DEFAULT_SEED},
    "Mittel, dicht": {"groesse": "M", "dichte": "dicht", "instanz": 2, "seed": DEFAULT_SEED},
    "Groß, dicht": {"groesse": "L", "dichte": "dicht", "instanz": 1, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Klein (Voreinstellung)": "10 Kurse: CP-SAT beweist jedes Optimum; die Lokalsuche erreicht es in 27 von 30 Läufen (alle kleinen Pläne).",
    "Mittel, locker": "20 Kurse, locker: CP-SAT liegt vor Lokalsuche und Fix-and-Optimize.",
    "Mittel, dicht": "20 Kurse, dicht: die Lokalsuche liegt vor CP-SAT; gegen Fix-and-Optimize nicht entschieden.",
    "Groß, dicht": "40 Kurse, dicht: die Lokalsuche schlägt beide; CP-SAT kommt in 9 von 10 Läufen nicht über die Startlösung hinaus.",
}
