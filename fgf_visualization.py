"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Netze als Plotly-Graph: Gitter als Raster, Hub-Netz mit Position; gesperrte Straßen rot gestrichelt, der Weg der Spedition grün, der High-Point-Weg blau gepunktet."""

import plotly.graph_objects as go

import fgf_constants as C
from fgf_net import Net


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _segments(net: Net, edge_ids):
    xs, ys = [], []
    for e in edge_ids:
        u, v, _c, _w = net.edges[e]
        xs += [net.pos[u][0], net.pos[v][0], None]
        ys += [net.pos[u][1], net.pos[v][1], None]
    return xs, ys


def build_net(net: Net, blocked=(), path=(), hp_path=(), labels: bool = True):
    """Das Straßennetz: graue Straßen, rot gestrichelt gesperrte, grün der Weg der Spedition, blau gepunktet der High-Point-Weg; Hover zeigt Nummer, Fahrzeit c und Exposition w."""
    blocked, path, hp_path = set(blocked), set(path), set(hp_path)
    fig = go.Figure()
    rest = [e for e in range(net.E) if e not in blocked and e not in path and e not in hp_path]
    # Zuführungen (nicht sperrbar)
    if net.sup:
        sx, sy = [], []
        for (a, b) in net.sup:
            sx += [net.pos[a][0], net.pos[b][0], None]
            sy += [net.pos[a][1], net.pos[b][1], None]
        fig.add_trace(go.Scatter(x=sx, y=sy, mode="lines", line=dict(color="rgba(130,130,130,0.35)", width=1, dash="dot"), hoverinfo="skip", name="Zuführung (nicht sperrbar)"))
    x, y = _segments(net, rest)
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_EDGE, width=2), hoverinfo="skip", name="Straße"))
    only_hp = [e for e in hp_path if e not in path and e not in blocked]
    if only_hp:
        x, y = _segments(net, only_hp)
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_HP, width=4, dash="dot"), hoverinfo="skip", name="High-Point-Weg"))
    if path:
        x, y = _segments(net, [e for e in path if e not in blocked])
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_PATH, width=5), hoverinfo="skip", name="Weg der Spedition"))
    if blocked:
        x, y = _segments(net, blocked)
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_BLOCKED, width=4, dash="dash"), hoverinfo="skip", name="gesperrt"))
    mids_x = [(net.pos[u][0] + net.pos[v][0]) / 2 for (u, v, _c, _w) in net.edges]
    mids_y = [(net.pos[u][1] + net.pos[v][1]) / 2 for (u, v, _c, _w) in net.edges]
    hover = [f"e{e}: Fahrzeit c = {c}, Exposition w = {w}" for e, (_u, _v, c, w) in enumerate(net.edges)]
    fig.add_trace(go.Scatter(x=mids_x, y=mids_y, mode="markers", marker=dict(size=14, color="rgba(0,0,0,0)"), text=hover, hovertemplate="%{text}<extra></extra>", showlegend=False))
    node_ids = list(range(net.n))
    names = ["s" if i == net.s else "t" if i == net.t else "" for i in node_ids]
    fig.add_trace(go.Scatter(x=[p[0] for p in net.pos], y=[p[1] for p in net.pos], mode="markers+text", text=names, textposition="middle left",
                             marker=dict(size=[16 if i in (net.s, net.t) else 9 for i in node_ids], color=C.COLOR_NODE), hoverinfo="skip", showlegend=False))
    if labels:
        for e, (_u, _v, c, w) in enumerate(net.edges):
            fig.add_annotation(x=mids_x[e], y=mids_y[e], text=f"e{e}<br>{c}/{w}", showarrow=False, font=dict(size=9),
                               bgcolor="rgba(255,255,255,0.80)", bordercolor="rgba(0,0,0,0)")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base(fig, height=420 if net.E <= 45 else 460)


def build_gap_bars(cells: list):
    """Anteil der Instanzen, in denen der High-Point-Wert unter dem Optimum liegt, je Familie und k (Balken je k). cells: Liste von (Familienname, k, Anteil in %, n)."""
    fig = go.Figure()
    ks = sorted({k for (_f, k, _p, _n) in cells})
    fams = []
    for (f, _k, _p, _n) in cells:
        if f not in fams:
            fams.append(f)
    for k in ks:
        sel = {f: (p, n) for (f, kk, p, n) in cells if kk == k}
        xs = [f for f in fams if f in sel]
        fig.add_trace(go.Bar(x=xs, y=[sel[f][0] for f in xs], name=f"k = {k}", customdata=[sel[f][1] for f in xs],
                             hovertemplate="%{x}, k = " + str(k) + ": %{y:.1f} % der Instanzen (n = %{customdata})<extra></extra>"))
    fig.update_yaxes(title_text="Anteil der Instanzen mit Wert unter dem Optimum (%)", range=[0, 100])
    fig.update_layout(barmode="group")
    return _base(fig)


def build_plan_bars(rows: list):
    """Zu einer Familie je k drei Balken: Plan-Sperrungen, alle Sperrungen mit genau k Straßen, Sperrungen, die den High-Point-Weg treffen (Anteil bilevel-optimal, Mittel je Instanz).
    rows: Liste von (k, plan %, alle %, nicht-plan %)."""
    fig = go.Figure()
    xs = [f"k = {r[0]}" for r in rows]
    fig.add_trace(go.Bar(x=xs, y=[r[1] for r in rows], name="Plan-Sperrungen (High-Point-Weg frei)", marker_color=C.COLOR_PATH))
    fig.add_trace(go.Bar(x=xs, y=[r[2] for r in rows], name="alle Sperrungen mit genau k Straßen", marker_color=C.COLOR_HP))
    fig.add_trace(go.Bar(x=xs, y=[r[3] for r in rows], name="Sperrungen, die den High-Point-Weg treffen", marker_color="rgba(150,150,150,0.8)"))
    fig.update_yaxes(title_text="Anteil bilevel-optimal (%)", range=[0, 100])
    fig.update_layout(barmode="group")
    return _base(fig)


def build_span_chart(span: dict):
    """Anteil der Instanzen mit verschiedenen Optima gegen die Kostenspannweite (Gitter 5×5, k = 2): Gefahrgut, Störung und die Nullkurve der Nullsumme."""
    xs = [f"1..{c}" for c in C.CMAX_VALUES]
    cells = [span[f"c{c}"] for c in C.CMAX_VALUES]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[c["Z1"]["verschieden_pct"] for c in cells], mode="lines+markers", name="Gefahrgut", line=dict(color=C.COLOR_OPT, width=3)))
    fig.add_trace(go.Scatter(x=xs, y=[c["Z2"]["verschieden_pct"] for c in cells], mode="lines+markers", name="Störung", line=dict(color=C.COLOR_BLOCKED, width=3)))
    fig.add_trace(go.Scatter(x=xs, y=[c["Z0"]["verschieden_pct"] for c in cells], mode="lines+markers", name="Nullsumme", line=dict(color="rgba(130,130,130,0.8)", width=2, dash="dash")))
    fig.update_xaxes(title_text="Spannweite der Fahrzeiten", type="category")
    fig.update_yaxes(title_text="Anteil der Instanzen mit verschiedenen Optima (%)", range=[0, 102])
    return _base(fig)
