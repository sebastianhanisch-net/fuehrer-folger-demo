"""Lineares Mini-Beispiel ohne Netz: High-Point-Relaxation im linearen Bilevel-Problem (ganzzahliger Führer, stetiger linearer Folger).

Führer:  min_x  a·x + d·y     mit x ∈ {0..U}^p ganzzahlig, y = Antwort des Folgers
Folger:  min_y  f·y           unter A y ≤ b − B x,  y ≥ 0        (x steht nur rechts)

Wahrheit: Vollaufzählung aller x; der Folger wird je x durch Aufzählung aller Ecken seines beschränkten Polyeders gelöst (numpy). Optimistisch = kleinster
Führerwert unter den optimalen Ecken, pessimistisch = größter. High-Point: der Führer wählt x UND y zugleich (kleinster Führerwert über alle zulässigen Ecken).
Alle Daten sind erfunden. Einheiten: Zielwert des Führers."""

import itertools

import numpy as np

from fgf_rng import SplitMix64

P_DIM, N_DIM, M_ROWS, U_MAX = 3, 3, 4, 4   # 125 Führerentscheidungen, 3 Folgervariablen, 4 Zeilen
TOL = 1e-7


def gen_instance(seed: int, frange: int, p: int = P_DIM, n: int = N_DIM, m: int = M_ROWS, U: int = U_MAX) -> dict:
    """Zufallsinstanz: A (0..5), B (0..4), b (10..40), Folgerkosten f in [−frange, max(3, frange // 3)], Führer a (−5..5), d (−6..6); jede Spalte und Zeile von A hat einen Eintrag > 0."""
    r = SplitMix64(seed)

    def ri(lo, hi):
        return lo + r.below(hi - lo + 1)

    A = np.array([[ri(0, 5) for _ in range(n)] for _ in range(m)], float)
    for j in range(n):
        if A[:, j].sum() == 0:
            A[ri(0, m - 1), j] = ri(1, 5)
    for i in range(m):
        if A[i].sum() == 0:
            A[i, ri(0, n - 1)] = ri(1, 5)
    B = np.array([[ri(0, 4) for _ in range(p)] for _ in range(m)], float)
    b = np.array([ri(10, 40) for _ in range(m)], float)
    f = np.array([ri(-frange, max(3, frange // 3)) for _ in range(n)], float)
    a = np.array([ri(-5, 5) for _ in range(p)], float)
    d = np.array([ri(-6, 6) for _ in range(n)], float)
    return {"A": A, "B": B, "b": b, "f": f, "a": a, "d": d, "p": p, "n": n, "m": m, "U": U}


def x_grid(inst: dict) -> np.ndarray:
    return np.array(list(itertools.product(range(inst["U"] + 1), repeat=inst["p"])), float)


def enumerate_truth(inst: dict) -> dict:
    """Je x: zulässig?, Folgeroptimum v*(x), Führerwert optimistisch / pessimistisch (Fopt, Fpes) und High-Point (Fhp, kleinster Wert über alle zulässigen Ecken)."""
    A, B, b, f, a, d = (inst[k] for k in ("A", "B", "b", "f", "a", "d"))
    m, n = A.shape
    X = x_grid(inst)
    S = len(X)
    G = np.vstack([A, -np.eye(n)])
    H = np.hstack([b[None, :] - X @ B.T, np.zeros((S, n))])
    verts = []
    for rows in itertools.combinations(range(m + n), n):   # n von m + n Nebenbedingungen scharf: eine Ecke
        Gi = G[list(rows), :]
        if abs(np.linalg.det(Gi)) < 1e-9:
            continue
        Y = H[:, list(rows)] @ np.linalg.inv(Gi).T
        ok = ((H - Y @ G.T) >= -1e-9).all(axis=1)
        verts.append((ok, Y))
    obj_f = np.full((len(verts), S), np.inf)
    obj_d = np.zeros((len(verts), S))
    for i, (ok, Y) in enumerate(verts):
        obj_f[i] = np.where(ok, Y @ f, np.inf)
        obj_d[i] = Y @ d
    vstar = obj_f.min(axis=0)
    feas = np.isfinite(vstar)
    tol = 1e-8 * (1 + np.abs(np.where(feas, vstar, 0)))
    optmask = obj_f <= (vstar + tol)[None, :]
    base = X @ a
    Fopt = np.where(feas, base + np.where(optmask, obj_d, np.inf).min(axis=0), np.inf)
    Fpes = np.where(feas, base + np.where(optmask, obj_d, -np.inf).max(axis=0), np.inf)
    Fhp = np.where(feas, base + np.where(np.isfinite(obj_f), obj_d, np.inf).min(axis=0), np.inf)
    return {"X": X, "feas": feas, "vstar": vstar, "Fopt": Fopt, "Fpes": Fpes, "Fhp": Fhp}


def analyse_linear(inst: dict) -> dict | None:
    """Kennzahlen einer linearen Instanz: Optima vo (optimistisch), vp (pessimistisch), High-Point-Wert vh, Lücke vo − vh (≥ 0), Anteil der High-Point-optimalen x,
    die bilevel-optimal (optimistisch) sind. None, wenn kein x zulässig ist."""
    tr = enumerate_truth(inst)
    feas = tr["feas"]
    if not feas.any():
        return None
    Fo, Fp, Fh = tr["Fopt"][feas], tr["Fpes"][feas], tr["Fhp"][feas]
    vo, vp, vh = Fo.min(), Fp.min(), Fh.min()
    hp = np.flatnonzero(Fh <= vh + TOL)
    return {"vo": float(vo), "vp": float(vp), "vh": float(vh), "gap": float(vo - vh), "gap_pos": int(vo - vh > TOL), "verschieden": int(vp - vo > TOL),
            "hp_share": float((Fo[hp] <= vo + TOL).mean()), "n_hp": int(len(hp)), "hp_any": int((Fo[hp] <= vo + TOL).any())}


def aggregate_linear(rows: list) -> dict:
    a = lambda key: np.array([r[key] for r in rows], float)  # noqa: E731
    return {"n": len(rows), "gap_pos_pct": 100 * float(a("gap_pos").mean()), "gap_mean": float(a("gap").mean()), "verschieden_pct": 100 * float(a("verschieden").mean()),
            "hp_share_pct": 100 * float(a("hp_share").mean()), "hp_any_pct": 100 * float(a("hp_any").mean())}


def hand_instance() -> dict:
    """Handbeispiel: ein Führer-x ∈ {0..4}, ein Folger-y. Folger: min −y unter y ≤ 6 − x, y ≥ 0 (er fährt so viel wie möglich: y* = 6 − x).
    Führer: min 2x + y. Bilevel: F(x) = 2x + (6 − x) = x + 6, Optimum 6 bei x = 0. High-Point: min 2x + y über alle zulässigen (x, y) = 0 bei x = 0, y = 0. Lücke 6."""
    return {"A": np.array([[1.0]]), "B": np.array([[1.0]]), "b": np.array([6.0]), "f": np.array([-1.0]), "a": np.array([2.0]), "d": np.array([1.0]),
            "p": 1, "n": 1, "m": 1, "U": 4}
