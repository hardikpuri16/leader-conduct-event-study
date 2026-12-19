"""Step 4.5: H4 reversal, descriptive (PHASE4_PLAN 4.5; CODEBOOK §12 H4). Main .venv.

FIRST_REPORT events by leader_outcome (s51, story level): n, firms, mean and median CAR[-1, +1] and CAR[+2, +20], share
of events whose [+2, +20] sign is opposite to [-1, +1], firm-clustered t of the mean CAR[+2, +20] (t(G-1)), and how
many departures fall inside [+2, +20] (their exit news is in the reversal window). The H4 contrast: stayed minus
departed CAR[+2, +20], OLS on a stayed dummy with the wild-cluster bootstrap p (s53) and clustered t beside.
truncated_20 events are left out (§9). Samples: primary (core tier, core leaders), all first reports; each also without
exit_same_day (§12). Models: mm (primary) and ff3.
Output: logs/h4_results.csv.
Usage (from src/): ../.venv/bin/python s54_h4_reversal.py [--simulated]   (--simulated: random CARs, checks the code
without showing real results)
"""
import sys

import numpy as np
import pandas as pd

import s53_cross_section as M

A, T = M.A, M.T
SIM = "--simulated" in sys.argv


def load():
    car = pd.read_parquet(A.SEALED/"car_events.parquet")  # hash checked by M.load() below
    M.load()
    v = pd.read_csv(M.INTERIM/"leader_vars.csv")[["event_id", "leader_outcome", "days_to_outcome"]]
    d = A.ev[(A.ev.stage == "FIRST_REPORT") & (A.ev.day0 <= "2025-12-31")].merge(v, on="event_id", how="left",
                                                                               validate="one_to_one")
    d = d.merge(car[["event_id", "model", "car_m1p1", "car_p2p20", "truncated_20"]], on="event_id",
                suffixes=("_list", ""))
    assert d.leader_outcome.notna().all() and d.model.isin(["mm", "ff3"]).all()
    if SIM:
        rng = np.random.default_rng(1)
        d[["car_m1p1", "car_p2p20"]] = rng.normal(0, 0.05, size=(len(d), 2))
    return d[d.truncated_20 != 1]


def by_outcome(s):
    rows = []
    for o, g in s.groupby("leader_outcome"):
        y, cl = g.car_p2p20.to_numpy(), g.permno.to_numpy()
        G = len(set(cl))
        if G >= 2:
            b, se, _, _ = M.ols(y, np.ones((len(g), 1)), cl)
            t = b[0] / se[0]
        else:
            t = np.nan
        rows.append(dict(outcome=o, n=len(g), firms=G, mean_m1p1=g.car_m1p1.mean(), mean_p2p20=y.mean(),
                         median_p2p20=np.median(y), share_opposite=(np.sign(y) != np.sign(g.car_m1p1)).mean(),
                         t_cluster=t, p_cluster=T.t_p(t, G - 1) if G >= 2 else np.nan,
                         departs_in_window=int(g.days_to_outcome.between(2, 20).sum())))
    return rows


def contrast(s):
    s = s[s.leader_outcome.isin(["stayed", "departed"])]
    X = np.column_stack([np.ones(len(s)), (s.leader_outcome == "stayed").astype(float)])
    y, cl = s.car_p2p20.to_numpy(), s.permno.to_numpy()
    b, se, _, _ = M.ols(y, X, cl)
    t, G = b[1] / se[1], len(set(cl))
    return dict(outcome="stayed minus departed", n=len(s), firms=G, mean_p2p20=b[1], t_cluster=t,
                p_cluster=T.t_p(t, G - 1), p_wcb=M.wcr_p(y, X, cl, 1, t))


if __name__ == "__main__":
    d = load()
    rows = []
    for model in ("mm", "ff3"):
        dm = d[d.model == model]
        prim = dm[(dm.tier == "core") & dm.leader_role.isin(M.CORE)]
        for lab, s in [("primary", prim), ("all first reports", dm)]:
            for lab2, s2 in [("", s), (", without exit_same_day", s[s.exit_same_day != 1])]:
                bo = by_outcome(s2)
                assert sum(r["n"] for r in bo) == len(s2)  # outcomes partition the sample
                for r in bo + [contrast(s2)]:
                    rows.append(dict(sample=lab + lab2, model=model, **r))
    out = pd.DataFrame(rows)
    if SIM:
        print("SIMULATED CARs (code check only)")
    else:
        out.to_csv(A.ROOT/"logs"/"h4_results.csv", index=False)
    pd.set_option("display.width", 250, "display.max_rows", 200)
    print(out.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
