"""Prüfer: Kosten eines Plans aus der Definition, über alle Paare von Vorlesungen. Jede Zahl der Demo kommt von hier.

Plan = zwei Listen je Vorlesung: Periode `per[i]` (−1 = nicht eingeplant) und Raum `raum[i]`.
Hart (je 1000 Strafpunkte): nicht eingeplante Vorlesung, Raum doppelt (je Paar), Konflikt (dieselbe Lehrkraft oder je
gemeinsames Curriculum in derselben Periode, je Paar), Sperrzeit. Weich mit Gewichten 1/5/2/1: Plätze zu wenig (je Platz),
fehlender Mindesttag (je Tag), Einzelstunde eines Curriculums (Vorlesung ohne Nachbarstunde desselben Curriculums am selben
Tag), Springstunde einer Lehrkraft (freie Stunde zwischen zwei Vorlesungen am selben Tag; nicht Teil von ITC 2007)."""

HART = 1000
GEWICHTE = {"rc": 1, "mwd": 5, "iso": 2, "gap": 1}
WEICH_NAME = {"rc": "Plätze zu wenig", "mwd": "fehlende Mindesttage", "iso": "Einzelstunden", "gap": "Springstunden"}


def bewerte(inst, per, raum, w=GEWICHTE) -> dict:
    """Harte Verletzungen und weiche Strafpunkte je Art; `kosten` = 1000 · hart + Σ Gewicht · weich."""
    lc = inst.vorl_kurs
    hart = {"fehlt": 0, "raum": 0, "konflikt": 0, "sperre": 0}
    weich = {"rc": 0, "mwd": 0, "iso": 0, "gap": 0}
    gesetzt = [(i, per[i], raum[i]) for i in range(inst.nl) if per[i] is not None and per[i] >= 0]
    hart["fehlt"] = inst.nl - len(gesetzt)
    currset = [set(inst.kurs_curr[c]) for c in range(inst.nc)]
    for a in range(len(gesetzt)):
        i, p, r = gesetzt[a]
        ci = lc[i]
        for b in range(a + 1, len(gesetzt)):
            j, p2, r2 = gesetzt[b]
            if p2 != p:
                continue
            cj = lc[j]
            if r2 == r:
                hart["raum"] += 1
            hart["konflikt"] += (1 if inst.lehrkraft[ci] == inst.lehrkraft[cj] else 0) + len(currset[ci] & currset[cj])
    for i, p, r in gesetzt:
        c = lc[i]
        if (c, p) in inst.sperren:
            hart["sperre"] += 1
        weich["rc"] += max(0, inst.kurse[c]["stud"] - inst.raeume[r])
    for c in range(inst.nc):
        tage = {p // inst.PD for i, p, r in gesetzt if lc[i] == c}
        weich["mwd"] += max(0, inst.kurse[c]["mwd"] - len(tage))
    for q in range(inst.nq):
        mitglieder = set(inst.curricula[q])
        ps = [p for i, p, r in gesetzt if lc[i] in mitglieder]
        pset = set(ps)
        for p in ps:
            s = p % inst.PD
            links = s > 0 and (p - 1) in pset
            rechts = s < inst.PD - 1 and (p + 1) in pset
            if not links and not rechts:
                weich["iso"] += 1
    for t in range(inst.nt):
        for d in range(inst.D):
            stunden = sorted({p % inst.PD for i, p, r in gesetzt if inst.lehrkraft[lc[i]] == t and p // inst.PD == d})
            if stunden:
                weich["gap"] += (stunden[-1] - stunden[0] + 1) - len(stunden)
    h = sum(hart.values())
    s = sum(w[k] * weich[k] for k in weich)
    return {"hart": hart, "weich": weich, "hart_summe": h, "weich_summe": s, "kosten": HART * h + s}


def kosten(inst, per, raum, w=GEWICHTE) -> int:
    """Nur die Prüferkosten."""
    return bewerte(inst, per, raum, w)["kosten"]
