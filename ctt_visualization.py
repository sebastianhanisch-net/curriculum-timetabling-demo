"""Plotly-Abbildungen (alle Achsen gesperrt: fixedrange) und kleine Tabellen."""

import plotly.graph_objects as go

import ctt_constants as C
from ctt_evaluation import NAME

TAGE = ("Mo", "Di", "Mi", "Do", "Fr")


def _achsen(fig, titel_x, titel_y, y_range=None, x_range=None):
    fig.update_xaxes(title=titel_x, fixedrange=True, range=x_range)
    fig.update_yaxes(title=titel_y, fixedrange=True, range=y_range)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=380, legend=dict(orientation="h", y=-0.25))
    return fig


def verlauf(I, budget_s=4.0):
    """Bester Prüferwert über die Zeit je Lauf (Stufenlinie), Start = Faustregel R2 bei 0 s."""
    fig = go.Figure()
    for v in ("SA", "FO", "CP"):
        for i, z in enumerate(I["laeufe"][v]):
            pts = [(0.0, I["r2"])] + [(min(t, budget_s), w) for t, w in z["spur"]] + [(budget_s, z["kosten"])]
            pts.sort(key=lambda p: p[0])
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=C.FARBE[v], shape="hv", width=2),
                                     name=NAME[v], legendgroup=v, showlegend=(i == 0), opacity=0.85,
                                     hovertemplate=f"{NAME[v]}, Lauf {i + 1}<br>%{{x:.2f}} s: %{{y}} Strafpunkte<extra></extra>"))
    top = max(I["r2"], 1) * 1.08
    return _achsen(fig, "Wanduhr (s)", "bester Plan bisher (Strafpunkte, Prüfer)", [0, top], [0, budget_s * 1.02])


def stundenplan(inst, per, raum, kursname=None):
    """Wochenraster Tage × Stunden: Zahl der Vorlesungen je Periode, im Hover Kurs, Lehrkraft und Raum."""
    D, PD = inst.D, inst.PD
    z = [[0] * D for _ in range(PD)]
    text = [[[] for _ in range(D)] for _ in range(PD)]
    for l, c in enumerate(inst.vorl_kurs):
        p = per[l]
        if p < 0:
            continue
        d, s = divmod(p, PD)
        z[s][d] += 1
        name = kursname[c] if kursname else f"Kurs {c}"
        text[s][d].append(f"{name} (Lehrkraft {inst.lehrkraft[c]}, Raum {raum[l]})")
    hover = [["<br>".join(t) if t else "frei" for t in zeile] for zeile in text]
    tage = list(TAGE[:D]) if D <= len(TAGE) else [f"Tag {d + 1}" for d in range(D)]
    fig = go.Figure(go.Heatmap(z=z, x=tage, y=[f"{s + 1}. Stunde" for s in range(PD)], text=z, texttemplate="%{text}",
                               customdata=hover, hovertemplate="%{x}, %{y}<br>%{customdata}<extra></extra>",
                               colorscale="Blues", zmin=0, zmax=max(inst.nr, 1), colorbar=dict(title=dict(text="Vorl.", side="top"), nticks=4)))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(fixedrange=True, side="top")
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10), height=300)
    return fig


def paare_balken(zeilen):
    """Mittlere gepaarte Differenz ± Standardfehler je Zelle und Paar (negativ = erstes Verfahren besser)."""
    fig = go.Figure()
    for (a, b), farbe in ((("SA", "CP"), C.FARBE["SA"]), (("FO", "SA"), C.FARBE["FO"]), (("FO", "CP"), C.FARBE["CP"])):
        xs = [z["label"] for z in zeilen]
        ys = [z[a, b][0][0] for z in zeilen]
        es = [z[a, b][0][1] for z in zeilen]
        fig.add_trace(go.Bar(x=xs, y=ys, error_y=dict(type="data", array=es), name=f"{NAME[a]} − {NAME[b]}", marker_color=farbe,
                             hovertemplate="%{x}: %{y:.1f} Strafpunkte<extra></extra>"))
    fig.update_layout(barmode="group")
    return _achsen(fig, None, "Differenz der Mittel (Strafpunkte; < 0: erstes besser)")
