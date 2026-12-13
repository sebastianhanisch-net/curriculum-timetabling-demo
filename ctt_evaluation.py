"""Statistik und Verdikte als reine Funktionen (DEMO-PLAYBOOK §12): die App ruft `getattr(st, art)(text)`.

Entscheidungsregel (vorab festgelegt im Kopf von tools/ctt_messung.py): gepaarte Differenz A − B in Strafpunkten über die
Instanzen; „vorn“ bei Mittel < −2 Standardfehler UND A besser in mindestens 2/3 der Instanzen mit verschiedenem Wert;
„gleichauf“ bei |Mittel| ≤ 1 Standardfehler oder lauter Gleichständen; sonst „nicht entschieden“ (Seed-Rauschen)."""

import math

NAME = {"SA": "Lokalsuche (SA)", "FO": "Fix-and-Optimize", "CP": "CP-SAT", "CProh": "CP-SAT (Modell der Vormessung)"}


def gepaart(a, b):
    """Gepaarte Differenzen a_i − b_i: (Mittel, Standardfehler, besser, gleich, schlechter); besser = a_i < b_i."""
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    if n == 0:
        raise ValueError("keine Paare")
    mittel = sum(d) / n
    if n > 1:
        var = sum((x - mittel) ** 2 for x in d) / (n - 1)
        se = math.sqrt(var / n)
    else:
        se = float("nan")
    besser = sum(1 for x in d if x < -1e-9)
    schlechter = sum(1 for x in d if x > 1e-9)
    return mittel, se, besser, n - besser - schlechter, schlechter


def luecke(wert, optimum):
    """(Wert − Optimum) ÷ Optimum; nur definiert, wo das Optimum bewiesen und größer als 0 ist (sonst None)."""
    if optimum is None or optimum <= 0:
        return None
    return (wert - optimum) / optimum


def urteil(mittel, se, besser, gleich, schlechter):
    """Urteil über „A gegen B“: 'vorn', 'zurück', 'gleichauf' oder 'nicht entschieden'."""
    verschieden = besser + schlechter
    if verschieden == 0 or mittel == 0 or (se == se and abs(mittel) <= se):
        return "gleichauf"
    if mittel < -2 * se and besser >= 2 * verschieden / 3:
        return "vorn"
    if mittel > 2 * se and schlechter >= 2 * verschieden / 3:
        return "zurück"
    return "nicht entschieden"


def zahl(x, stellen=1):
    """Deutsche Schreibweise mit Komma; −0,0 wird 0,0."""
    if abs(x) < 0.5 * 10 ** -stellen:
        x = 0.0
    return f"{x:.{stellen}f}".replace(".", ",").replace("-", "−")


def vz(x, stellen=1):
    """Mit Vorzeichen (+ oder −)."""
    s = zahl(x, stellen)
    return s if s.startswith("−") or s == zahl(0.0, stellen) else "+" + s


def satz_paar(a, b, stats, n_inst):
    """Ein Satz über ein Paar: wer liegt vorn, gezählt in Instanzen, mit Mittel ± Standardfehler."""
    mittel, se, besser, gleich, schlechter = stats
    u = urteil(*stats)
    zahlen = f"{vz(mittel)} ± {zahl(se)} Strafpunkte; besser/gleich/schlechter auf {besser}/{gleich}/{schlechter} von {n_inst} Plänen"
    if u == "vorn":
        return u, f"**{NAME[a]}** liegt vor **{NAME[b]}** ({zahlen})."
    if u == "zurück":
        return u, f"**{NAME[b]}** liegt vor **{NAME[a]}** ({NAME[a]} − {NAME[b]}: {zahlen})."
    if u == "gleichauf":
        return u, f"**{NAME[a]}** und **{NAME[b]}** liegen gleichauf ({zahlen})."
    return u, f"**{NAME[a]}** gegen **{NAME[b]}**: nicht entschieden, die Unterschiede liegen im Seed-Rauschen ({zahlen})."


GROESSE_ADJ = {"S": "kleinen", "M": "mittelgroßen", "L": "großen"}


def verdict_zelle(groesse, dichte_name, paare, n_inst):
    """Verdikt einer Zelle (Größe × Dichte): `paare` = {("SA", "CP"): stats, ...} in fester Reihenfolge.
    success, wenn ein Verfahren beide anderen schlägt; info bei lauter Gleichständen; sonst warning."""
    saetze, urteile = [], {}
    for (a, b), stats in paare.items():
        u, s = satz_paar(a, b, stats, n_inst)
        urteile[a, b] = u
        saetze.append(s)
    sieger = []
    for v in ("SA", "FO", "CP"):
        siege = 0
        for (a, b), u in urteile.items():
            if (a == v and u == "vorn") or (b == v and u == "zurück"):
                siege += 1
        if siege == 2:
            sieger.append(v)
    kopf = f"Bei {GROESSE_ADJ[groesse]} Plänen, {dichte_name} ({n_inst} Instanzen, 4 s je Verfahren, ein Worker): "
    if sieger:
        return "success", kopf + f"**{NAME[sieger[0]]}** schlägt beide anderen Verfahren. " + " ".join(saetze)
    if all(u == "gleichauf" for u in urteile.values()):
        return "info", kopf + "alle drei Verfahren gleichauf. " + " ".join(saetze)
    return "warning", kopf + "kein Verfahren schlägt beide anderen. " + " ".join(saetze)


def verdict_beweis(status, kosten, schranke, zeit_s):
    """Live-Lauf von CP-SAT: bewiesen nur bei Status OPTIMAL (Schranke = Wert)."""
    if status == "OPTIMAL":
        return "success", (f"**Bewiesen:** CP-SAT findet einen Plan mit {kosten} Strafpunkten und zeigt, dass es keinen besseren gibt "
                           f"(Schranke {zahl(schranke, 0)} = Wert, Zeitgrenze {zahl(zeit_s, 0)} s).")
    if status == "FEASIBLE":
        return "warning", (f"**Nicht bewiesen:** bester Plan dieser Rechnung {kosten} Strafpunkte, untere Schranke {zahl(schranke, 0)}. "
                           f"Die Zeitgrenze von {zahl(zeit_s, 0)} s reichte nicht für den Beweis; ein besserer Plan ist möglich.")
    if status == "INFEASIBLE":
        return "error", "**Unlösbar:** CP-SAT beweist, dass es keinen Plan ohne harte Verletzung gibt (etwa weil ein Kurs zu wenige freie Stunden hat)."
    return "error", (f"**Kein Plan gefunden** innerhalb von {zahl(zeit_s, 0)} s (Status {status}); ob ein zulässiger Plan existiert, "
                     "bleibt offen.")


def verdict_falle(gemeldet, geprueft):
    """Zielwert-Falle: was der Löser meldet gegen was der Prüfer zählt."""
    if gemeldet is None or geprueft is None:
        return "error", "Kein Plan, also kein Vergleich von Zielwert und Prüferkosten."
    if abs(gemeldet - geprueft) < 1e-9:
        return "success", f"Der Löser meldet {zahl(gemeldet, 0)}, der Prüfer zählt {zahl(geprueft, 0)}: beide stimmen überein."
    return "warning", (f"Der Löser meldet {zahl(gemeldet, 0)}, der Prüfer zählt {zahl(geprueft, 0)}: der gemeldete Zielwert liegt "
                       f"{zahl(gemeldet - geprueft, 0)} Strafpunkte über den echten Kosten desselben Plans.")


def verdict_fo_hand(wert, start, optimum):
    """Ein FO-Schritt am Handbeispiel: Fortschritt oder abgeschnittenes Optimum."""
    if wert is None:
        return "error", "Das Teilproblem hat keinen Plan ohne harte Verletzung."
    if wert == optimum:
        return "success", (f"Bestes Teilproblem {wert} = Optimum {optimum}: diese Nachbarschaft enthält einen optimalen Plan "
                           f"(Start {start}).")
    if wert == start:
        return "warning", (f"Bestes Teilproblem {wert} = Start {start}: kein Fortschritt. Was festgehalten ist, schneidet das Optimum "
                           f"{optimum} ab.")
    return "info", f"Bestes Teilproblem {wert}: besser als der Start {start}, aber über dem Optimum {optimum}."


def verdict_umplanen(regel, erg, minimal_aend, minimal_kosten):
    """Umplanen: Kosten und Änderungen der gewählten Pläne gegen die kleinstmögliche Änderung."""
    if erg["aend_min"] == erg["aend_max"]:
        aend = f"{erg['aend_min']} Änderung" + ("" if erg["aend_min"] == 1 else "en")
    else:
        aend = (f"{erg['aend_min']} bis {erg['aend_max']} Änderungen, im Mittel {zahl(erg['aend_mittel'], 2)} "
                f"über {erg['anzahl']} gleich gute Pläne")
    text = f"Regel {regel}: Kosten {erg['kosten']}, {aend}."
    if erg["aend_min"] == minimal_aend and erg["aend_max"] == minimal_aend:
        return "info", text + f" Das ist die kleinstmögliche Änderung; sie kostet {minimal_kosten} statt des besten Werts."
    return "success", text + f" Die kleinstmögliche Änderung ({minimal_aend}) kostete {minimal_kosten}."
