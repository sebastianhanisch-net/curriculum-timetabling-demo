"""Fix-and-Optimize (FO), eine einfache Fassung: je Schritt einen Teil des Plans freigeben, den Rest samt Räumen festhalten
und das Teilmodell mit CP-SAT lösen (ein Worker, kurze Zeitgrenze, Hinweis = aktueller Plan). Der neue Plan wird
angenommen, wenn die Prüferkosten nicht steigen.

Einheiten: `waehle_nachbarschaft` (welche Kurse frei werden), `fixiere` (Rest festhalten), `schritt` (ein Teilmodell),
`lauf` (Schleife bis zur Zeitgrenze). Eine Nachbarschaft ist {"kurse": Menge freier Kurse} (frei verschiebbar) oder
{"tage": Menge freier Tage} (Vorlesungen an diesen Tagen frei, nur innerhalb dieser Tage)."""

import time

from ctt_pruefer import bewerte
from ctt_rng import SplitMix64


def waehle_nachbarschaft(inst, rng: SplitMix64, mind_kurse: int) -> dict:
    """Ganze Curricula in zufälliger Reihenfolge freigeben, bis mindestens `mind_kurse` Kurse frei sind."""
    reihenfolge = list(range(inst.nq))
    rng.shuffle(reihenfolge)
    frei = set()
    for q in reihenfolge:
        frei.update(inst.curricula[q])
        if len(frei) >= mind_kurse:
            break
    return {"kurse": frei}


def fixiere(proto, inst, y, z, per, raum, nachbarschaft) -> int:
    """Alle nicht freien Vorlesungen auf (Periode, Raum) festhalten (über die Variablendomänen); gibt ihre Zahl zurück.
    Bei {"tage": …} dürfen die freien Vorlesungen eines Kurses nur auf Perioden der freien Tage wandern."""
    PD = inst.PD
    nfest = 0
    plaetze = [[] for _ in range(inst.nc)]
    for l, c in enumerate(inst.vorl_kurs):
        plaetze[c].append((per[l], raum[l]))
    for c in range(inst.nc):
        if "kurse" in nachbarschaft:
            if c in nachbarschaft["kurse"]:
                continue
            fest = plaetze[c]
            erlaubt = set()
        else:
            tage = nachbarschaft["tage"]
            fest = [(p, r) for (p, r) in plaetze[c] if p // PD not in tage]
            erlaubt = {p for p in range(inst.nper) if p // PD in tage}
        fest_p = set()
        for p, r in fest:
            if (c, p) not in y:
                continue          # Vorlesung in einer Sperrzeit (nur bei unzulässigem Start): bleibt frei
            fest_p.add(p)
            proto.variables[y[c, p].index].domain[0] = 1      # Domäne [0, 1] → [1, 1]
            proto.variables[z[c, p, r].index].domain[0] = 1
            nfest += 1
        for p in range(inst.nper):
            if (c, p) in y and p not in fest_p and p not in erlaubt:
                proto.variables[y[c, p].index].domain[1] = 0  # Domäne [0, 1] → [0, 0]
    return nfest


def schritt(basis, inst, y, z, per, raum, nachbarschaft, zeit_s=None, seed=0):
    """Ein Teilmodell: Basis klonen, Rest festhalten, mit Hinweis lösen. Gibt (Status, per, raum, Prüferkosten) zurück;
    ohne Lösung (per, raum, Kosten) = None."""
    from ortools.sat.python import cp_model

    from ctt_cpsat import add_hinweis, plan_aus

    m = basis.clone()
    fixiere(m.proto, inst, y, z, per, raum, nachbarschaft)
    add_hinweis(m.proto, inst, y, z, per, raum)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.random_seed = seed
    if zeit_s is not None:
        s.parameters.max_time_in_seconds = zeit_s
    st = s.solve(m)
    name = s.status_name(st)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return name, None, None, None
    np_, nr_ = plan_aus(inst, s.boolean_value, y, z)
    return name, np_, nr_, bewerte(inst, np_, nr_)["kosten"]


def lauf(inst, per, raum, mind_kurse=8, teilzeit_s=0.3, budget_s=4.0, seed=0):
    """FO ab dem Plan (per, raum) bis zur Wanduhr-Grenze; Modellbau zählt zum Budget. Angenommen wird ein zulässiger
    Teilplan, dessen Prüferkosten nicht steigen."""
    from ctt_cpsat import baue_modell

    t0 = time.perf_counter()
    rng = SplitMix64(seed)
    basis, y, z, ziel = baue_modell(inst, exakt=True)
    basis.minimize(ziel)
    cur_per, cur_raum = list(per), list(raum)
    e = bewerte(inst, cur_per, cur_raum)
    cur = e["kosten"]
    n_teil = n_besser = n_opt = 0
    spur = [(0.0, cur)]
    while True:
        rest = budget_s - (time.perf_counter() - t0)
        if rest < 0.02:
            break
        nb = waehle_nachbarschaft(inst, rng, mind_kurse)
        st, np_, nr_, k = schritt(basis, inst, y, z, cur_per, cur_raum, nb, min(teilzeit_s, rest), rng.below(1 << 20))
        n_teil += 1
        if st == "OPTIMAL":
            n_opt += 1
        if np_ is not None and bewerte(inst, np_, nr_)["hart_summe"] == 0 and k <= cur:
            if k < cur:
                n_besser += 1
                spur.append((time.perf_counter() - t0, k))
            cur, cur_per, cur_raum = k, np_, nr_
    spur.append((time.perf_counter() - t0, cur))
    return {"wert": cur, "per": cur_per, "raum": cur_raum, "teilmodelle": n_teil, "verbessernd": n_besser,
            "optimal_geloest": n_opt, "wand": time.perf_counter() - t0, "spur": spur}
