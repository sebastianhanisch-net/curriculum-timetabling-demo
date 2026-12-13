"""CP-SAT-Modell des Vorlesungsplans, je Regel eine Funktion (DEMO-PLAYBOOK 1b).

Variablen: y[c, p] = 1, wenn Kurs c in Periode p eine Vorlesung hat; z[c, p, r] = 1, wenn sie in Raum r stattfindet.
Hart: `add_anzahl`, `add_raum`, `add_konflikt`, `add_sperre`. Weich: `add_weich_*` geben Zielterme zurück.
`exakt=True` bindet die Hilfsgrößen der weichen Regeln beidseitig: dann ist der gemeldete Zielwert jedes Plans gleich den
Prüferkosten. `exakt=False` ist das Modell der Vormessung V2 (Hilfsgrößen nur nach unten gebunden): Beim Optimum stimmt der
Zielwert noch, bei einem Plan unter der Zeitgrenze darf der Löser mehr melden, als der Prüfer zählt (die Zielwert-Falle).
OR-Tools wird erst in den Funktionen importiert (kürzerer Kaltstart der App)."""

import time


def _cp():
    from ortools.sat.python import cp_model

    return cp_model


def add_sperre(inst):
    """Sperrzeiten: nur nicht gesperrte (Kurs, Periode) bekommen eine Variable, eine Vorlesung in einer Sperrzeit ist damit
    unmöglich. Gibt die erlaubten Paare zurück."""
    return [(c, p) for c in range(inst.nc) for p in range(inst.nper) if (c, p) not in inst.sperren]


def neue_variablen(m, inst):
    """y und z für jedes erlaubte (Kurs, Periode[, Raum]); z summiert sich je (c, p) zu y."""
    y, z = {}, {}
    for c, p in add_sperre(inst):
        y[c, p] = m.new_bool_var(f"y_{c}_{p}")
        for r in range(inst.nr):
            z[c, p, r] = m.new_bool_var(f"z_{c}_{p}_{r}")
        m.add(sum(z[c, p, r] for r in range(inst.nr)) == y[c, p])
    return y, z


def add_anzahl(m, inst, y):
    """Jede Vorlesung genau einmal: Kurs c hat genau L_c Perioden (je Periode höchstens eine Vorlesung eines Kurses).
    Hat ein Kurs weniger erlaubte Perioden als Vorlesungen, wird das Modell unlösbar (und der Löser meldet INFEASIBLE)."""
    for c in range(inst.nc):
        vs = [y[c, p] for p in range(inst.nper) if (c, p) in y]
        if len(vs) < inst.kurse[c]["L"]:
            b = m.new_bool_var("")
            m.add(b == 1)
            m.add(b == 0)
            continue
        m.add(sum(vs) == inst.kurse[c]["L"])


def add_raum(m, inst, z):
    """Ein Raum hält je Periode höchstens eine Vorlesung."""
    for p in range(inst.nper):
        for r in range(inst.nr):
            vs = [z[c, p, r] for c in range(inst.nc) if (c, p, r) in z]
            if len(vs) > 1:
                m.add(sum(vs) <= 1)


def add_konflikt(m, inst, y):
    """Je Periode höchstens eine Vorlesung je Curriculum und je Lehrkraft."""
    gruppen = [list(q) for q in inst.curricula]
    gruppen += [[c for c in range(inst.nc) if inst.lehrkraft[c] == t] for t in range(inst.nt)]
    for g in gruppen:
        for p in range(inst.nper):
            vs = [y[c, p] for c in g if (c, p) in y]
            if len(vs) > 1:
                m.add(sum(vs) <= 1)


def add_weich_raum(inst, z, w):
    """Plätze zu wenig: je fehlendem Platz w_rc."""
    return [w["rc"] * (inst.kurse[c]["stud"] - inst.raeume[r]) * v
            for (c, p, r), v in z.items() if inst.kurse[c]["stud"] > inst.raeume[r]]


def add_weich_mindesttage(m, inst, y, w, exakt):
    """Fehlende Mindesttage: u_cd = Kurs c hat am Tag d eine Vorlesung; Fehlbetrag ≥ mwd_c − Σ_d u_cd."""
    terme = []
    PD = inst.PD
    for c in range(inst.nc):
        us = []
        for d in range(inst.D):
            ys = [y[c, p] for p in range(d * PD, d * PD + PD) if (c, p) in y]
            if not ys:
                continue
            u = m.new_bool_var("")
            m.add(u <= sum(ys))
            if exakt:
                m.add_max_equality(u, ys)
            us.append(u)
        mw = inst.kurse[c]["mwd"]
        fehl = m.new_int_var(0, mw, "")
        m.add(fehl >= mw - sum(us))
        if exakt:
            m.add_max_equality(fehl, [0, mw - sum(us)])
        terme.append(w["mwd"] * fehl)
    return terme


def _belegung(y, kurse, p):
    """Summe der y einer Kursgruppe in Periode p; 0 (int), wenn keiner der Kurse dort eine Variable hat."""
    vs = [y[c, p] for c in kurse if (c, p) in y]
    return sum(vs) if vs else 0


def add_weich_einzelstunden(m, inst, y, w, exakt):
    """Einzelstunde: Vorlesung eines Curriculums ohne Vorlesung desselben Curriculums in der Stunde davor oder danach am selben Tag."""
    terme = []
    PD = inst.PD
    for q in inst.curricula:
        o = [_belegung(y, q, p) for p in range(inst.nper)]
        for p in range(inst.nper):
            if isinstance(o[p], int):
                continue
            s = p % PD
            nachbarn = [e for e in ([o[p - 1]] if s > 0 else []) + ([o[p + 1]] if s < PD - 1 else []) if not isinstance(e, int)]
            iv = m.new_bool_var("")
            m.add(iv >= o[p] - sum(nachbarn))
            if exakt:
                m.add(iv <= o[p])
                for nb in nachbarn:
                    m.add(iv <= 1 - nb)
            terme.append(w["iso"] * iv)
    return terme


def add_weich_springstunden(m, inst, y, w, exakt):
    """Springstunde: freie Stunde einer Lehrkraft zwischen zwei ihrer Vorlesungen am selben Tag (je freie Stunde w_gap)."""
    terme = []
    PD = inst.PD
    for t in range(inst.nt):
        cs = [c for c in range(inst.nc) if inst.lehrkraft[c] == t]
        u = [_belegung(y, cs, p) for p in range(inst.nper)]
        for d in range(inst.D):
            b0 = d * PD
            for s in range(1, PD - 1):
                p = b0 + s
                vor = [e for e in u[b0:p] if not isinstance(e, int)]
                nach = [e for e in u[p + 1:b0 + PD] if not isinstance(e, int)]
                if not vor or not nach:
                    continue
                bv, av, gv = m.new_bool_var(""), m.new_bool_var(""), m.new_bool_var("")
                for e in vor:
                    m.add(bv >= e)
                for e in nach:
                    m.add(av >= e)
                m.add(gv >= bv + av - 1 - u[p])
                if exakt:
                    m.add(bv <= sum(vor))
                    m.add(av <= sum(nach))
                    m.add(gv <= bv)
                    m.add(gv <= av)
                    m.add(gv <= 1 - u[p])
                terme.append(w["gap"] * gv)
    return terme


def baue_modell(inst, exakt=True, w=None):
    """Ruft die Regeln der Reihe nach auf; gibt (Modell, y, z, Zielausdruck) zurück (Ziel noch nicht gesetzt)."""
    from ctt_pruefer import GEWICHTE

    w = w or GEWICHTE
    m = _cp().CpModel()
    y, z = neue_variablen(m, inst)
    add_anzahl(m, inst, y)
    add_raum(m, inst, z)
    add_konflikt(m, inst, y)
    terme = add_weich_raum(inst, z, w)
    terme += add_weich_mindesttage(m, inst, y, w, exakt)
    terme += add_weich_einzelstunden(m, inst, y, w, exakt)
    terme += add_weich_springstunden(m, inst, y, w, exakt)
    return m, y, z, sum(terme)


def add_hinweis(proto, inst, y, z, per, raum):
    """Startlösung als Hinweis (solution hint) ins Modell schreiben; der Löser muss ihr nicht folgen. Erwartet ein Modell
    ohne Hinweis (frisch gebaut oder geklont von einer Basis ohne Hinweis)."""
    hy = {(c, per[l]) for l, c in enumerate(inst.vorl_kurs) if per[l] >= 0}
    hz = {(c, per[l], raum[l]) for l, c in enumerate(inst.vorl_kurs) if per[l] >= 0}
    for k, v in y.items():
        proto.solution_hint.vars.append(v.index)
        proto.solution_hint.values.append(1 if k in hy else 0)
    for k, v in z.items():
        proto.solution_hint.vars.append(v.index)
        proto.solution_hint.values.append(1 if k in hz else 0)


def plan_aus(inst, wert, y, z):
    """Plan (per, raum) aus einer Lösung lesen; Vorlesungen eines Kurses in Periodenreihenfolge."""
    plaetze = {}
    for c in range(inst.nc):
        plaetze[c] = [(p, r) for p in range(inst.nper) if (c, p) in y and wert(y[c, p])
                      for r in range(inst.nr) if wert(z[c, p, r])]
    per, raum = [], []
    for c in inst.vorl_kurs:
        p, r = plaetze[c].pop(0) if plaetze[c] else (-1, -1)
        per.append(p)
        raum.append(r)
    return per, raum


def loese(inst, per=None, raum=None, zeit_s=4.0, seed=0, exakt=True):
    """CP-SAT, ein Worker, Startlösung als Hinweis; Modellbau zählt zur Zeitgrenze. Zielwert = was der Löser meldet,
    `kosten` = was der Prüfer am gelieferten Plan zählt (die einzige Zahl, die die Demo als Kosten zeigt)."""
    from ctt_pruefer import kosten

    cp_model = _cp()
    t0 = time.perf_counter()
    m, y, z, ziel = baue_modell(inst, exakt)
    m.minimize(ziel)
    if per is not None:
        add_hinweis(m.proto, inst, y, z, per, raum)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.random_seed = seed
    s.parameters.max_time_in_seconds = max(0.05, zeit_s - (time.perf_counter() - t0))
    st = s.solve(m)
    res = {"status": s.status_name(st), "schranke": s.best_objective_bound, "zweige": s.num_branches}
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        res["per"], res["raum"] = plan_aus(inst, s.boolean_value, y, z)
        res["ziel"] = s.objective_value
        res["kosten"] = kosten(inst, res["per"], res["raum"])
    else:
        res["per"] = res["raum"] = res["ziel"] = res["kosten"] = None
    res["wand"] = time.perf_counter() - t0
    return res


def hoechster_zielwert(inst, per, raum, exakt):
    """Größter Zielwert, den das Modell für genau diesen Plan zulässt (Plan fest, Hilfsgrößen frei, Ziel maximiert).
    Beidseitig gebunden ist er gleich den Prüferkosten; nur nach unten gebunden kann er darüber liegen."""
    cp_model = _cp()
    m, y, z, ziel = baue_modell(inst, exakt)
    plan = {(c, per[l], raum[l]) for l, c in enumerate(inst.vorl_kurs)}
    for k, v in z.items():
        m.add(v == (1 if k in plan else 0))
    m.maximize(ziel)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    st = s.solve(m)
    if st != cp_model.OPTIMAL:
        return None
    return int(round(s.objective_value))
