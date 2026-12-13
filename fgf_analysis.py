"""Kennzahlen je Instanz und ihre Verdichtung über viele Instanzen (reine Funktionen auf den Ergebnissen von fgf_core.enumerate_responses).

Begriffe (jede Größe nennt ihre Einheit):
* Führerziel Z1 (Gefahrgut): minimiere die Exposition w des gewählten Weges; Z2 (Störung): maximiere sie; Z0 (Nullsumme): maximiere die Fahrzeit des Folgers.
* Optimistisch / pessimistisch: bei zeitgleich kürzesten Wegen wählt der Folger den für den Führer besten bzw. schlechtesten.
* High-Point-Relaxation: der Führer wählt Sperrung UND Weg zugleich; Wert = kleinste Exposition über alle Wege = untere Schranke des Bilevel-Optimums (Z1).
  High-Point-Lücke = optimistisches Optimum − High-Point-Wert (Einheit Exposition).
* Plan-Sperrung: Sperrung mit GENAU k Straßen, die einen High-Point-optimalen Weg frei lässt. Basisrate: Anteil der Plan-Sperrungen an allen Sperrungen mit genau k Straßen.
* Regret: Mittel über alle optimistisch optimalen Sperrungen von (pessimistischer Wert − pessimistisches Optimum), Einheit des Führerziels."""

import numpy as np


def leader_objectives(resp: dict, ziel: str):
    """Zielwerte, die der Führer MINIMIERT, je Sperrung: (optimistisch, pessimistisch). Z1: w; Z2: −w (optimistisch = größtes w unter den Gleichständen); Z0: −c."""
    c, wo, wp = resp["c"], resp["wo"], resp["wp"]
    if ziel == "Z1":
        return wo, wp
    if ziel == "Z2":
        return -wp, -wo
    if ziel == "Z0":
        return -c, -c
    raise ValueError(ziel)


def analyse_instance(resp: dict, k: int, ziel: str) -> dict:
    """Alle Kennzahlen einer Instanz bei Budget k (nur Sperrungen mit höchstens k Straßen zählen). Für Z1 zusätzlich High-Point-Lücke und Plan-Kennzahlen.

    Werte vo, vp sind die Optima des MINIMIERTEN Zielwerts (bei Z2 und Z0 negativ); `val_o`, `val_p` zeigen sie in der Einheit des Ziels (w bzw. c)."""
    sizes = resp["sizes"]
    m = sizes <= k
    Fo, Fp = (x[m] for x in leader_objectives(resp, ziel))
    sz = sizes[m]
    vo, vp = int(Fo.min()), int(Fp.min())
    opt = np.flatnonzero(Fo == vo)
    row = {
        "vo": vo, "vp": vp, "val_o": abs(vo), "val_p": abs(vp), "nopt": int(len(opt)), "nsets": int(m.sum()),
        "regret": float((Fp[opt] - vp).mean()), "verschieden": int(vp > vo), "diff": vp - vo,
    }
    if ziel == "Z1":
        wall = resp["wall"][m]
        w_hp = int(resp["wall"][0])  # Zeile 0 = leere Sperrung: kleinste Exposition über alle Wege
        exact = sz == k
        plan = exact & (wall == w_hp)
        n_k = int(exact.sum())
        row.update(w_hp=w_hp, gap=vo - w_hp, n_exact=n_k, plan_n=int(plan.sum()), plan_frac=float(plan.sum() / n_k))
        good = Fo == vo
        row["all_share"] = float(good[exact].mean())
        non = exact & ~plan
        row["nonplan_share"] = float(good[non].mean()) if non.any() else float("nan")
        if plan.any():
            row.update(plan_o=float(Fo[plan].mean() - vo), plan_p=float(Fp[plan].mean() - vp), plan_share=float(good[plan].mean()),
                       plan_any=int(good[plan].any()), plan_good=int(good[plan].sum()))
        else:
            row.update(plan_o=float("nan"), plan_p=float("nan"), plan_share=float("nan"), plan_any=-1, plan_good=0)
    return row


def se(x) -> float:
    """Standardfehler des Mittels (ddof = 1); NaN bei weniger als zwei Werten."""
    x = np.asarray(x, float)
    return float(x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")


def aggregate(rows: list, ziel: str = "Z1") -> dict:
    """Verdichtet die Zeilen von analyse_instance über Instanzen. Anteile heißen „Anteil der Instanzen“, außer plan_pooled („Anteil der Plan-Sperrungen, gepoolt“)."""
    n = len(rows)
    a = lambda key: np.array([r[key] for r in rows], float)  # noqa: E731
    out = {
        "n": n,
        "verschieden_pct": 100 * float(a("verschieden").mean()),
        "diff_mean": float(a("diff").mean()), "diff_se": se(a("diff")),
        "vo_mean": float(a("val_o").mean()), "vp_mean": float(a("val_p").mean()),
        "regret_mean": float(a("regret").mean()),
        "nopt_mean": float(a("nopt").mean()), "nsets_mean": float(a("nsets").mean()),
    }
    if "lam" in rows[0]:
        out["lam_min"], out["lam_max"] = int(a("lam").min()), int(a("lam").max())
    if ziel == "Z1":
        pl = [r for r in rows if r["plan_n"] > 0]
        b = lambda key: np.array([r[key] for r in pl], float)  # noqa: E731
        gap = a("gap")
        out.update(
            gap_pos_pct=100 * float((gap > 0).mean()), gap_mean=float(gap.mean()), gap_se=se(gap), w_hp_mean=float(a("w_hp").mean()),
            plan_n_mean=float(a("plan_n").mean()), n_exact_mean=float(a("n_exact").mean()),
            plan_frac_pct=100 * float(a("plan_frac").mean()),
            plan_o_mean=float(b("plan_o").mean()), plan_p_mean=float(b("plan_p").mean()),
            plan_share_pct=100 * float(b("plan_share").mean()), plan_share_se=100 * se(b("plan_share")),
            plan_pooled_pct=100 * float(sum(r["plan_good"] for r in pl) / sum(r["plan_n"] for r in pl)),
            plan_any_pct=100 * float(b("plan_any").mean()),
            all_share_pct=100 * float(a("all_share").mean()), all_share_se=100 * se(a("all_share")),
            nonplan_share_pct=100 * float(np.nanmean(a("nonplan_share"))),
        )
    return out
