"""Step 4.6: H5, conduct-driven departures vs ordinary CEO exits (PHASE4_PLAN 4.6; CODEBOOK §12 H5, §14). Main .venv.

Conduct side (decision 3): every OUTCOME_DEPART event plus FIRST_REPORT events with exit_same_day = 1 by a CEO,
include = yes, CARs from data/sealed/car_events.parquet. Beside: CEO-only (ceo, founder_in_role, both stages) and
all roles (both stages).
Comparison side (CODEBOOK §14, 2026-12-15): the locked comparison list (unplanned, non-conduct CEO departures,
2005-2023), CARs from data/sealed/car_comparison.parquet. Beside: forced departures only (Parrino forced = 1).
Models on CAR[-1, +1] (mm primary, ff3 beside), via s53 (OLS, wild-cluster bootstrap p first, firm-clustered t beside):
  difference in means: CAR on a conduct dummy;
  pooled regression: conduct, founder_ceo, ln_mktcap, forced and year dummies (conduct events count as forced).
founder_ceo: conduct side from s51; comparison side = ExecuComp title containing "founder" in any year (first pass).
Output: logs/h5_results.csv. --simulated: random CARs (checks the code without showing real results).
Usage (from src/): ../.venv/bin/python s57_h5.py [--simulated]
"""
import hashlib
import sys

import numpy as np
import pandas as pd

import s53_cross_section as M

A = M.A
SIM = "--simulated" in sys.argv or __name__ != "__main__"  # imported = simulated (size checks)
RAW = A.ROOT/"data"/"raw"/"wrds"


def cars(f):
    c = pd.read_parquet(A.SEALED/f).pivot(index="event_id", columns="model", values="car_m1p1")
    return c.rename(columns=lambda m: f"car_{m}")


def load():
    M.load()  # hash check of the conduct CARs
    ev = pd.read_csv(A.ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
    ev = ev[(ev.include == "yes") & ((ev.stage == "OUTCOME_DEPART") | ((ev.stage == "FIRST_REPORT") & (ev.exit_same_day == 1)))]
    ev = ev.assign(headline=(ev.stage == "OUTCOME_DEPART") | (ev.leader_role == "ceo"),
                   ceo_only=ev.leader_role.isin(["ceo", "founder_in_role"]))
    cd = (ev.merge(pd.read_csv(RAW/"event_permno_link.csv")[["event_id", "permno"]], on="event_id")
            .merge(pd.read_csv(M.INTERIM/"leader_vars.csv")[["event_id", "founder_ceo"]], on="event_id", how="left")
            .merge(pd.read_csv(RAW/"event_mktcap.csv")[["event_id", "ln_mktcap"]], on="event_id", how="left")
            .merge(cars("car_events.parquet"), left_on="event_id", right_index=True))  # inner: rule-6 drops leave
    cd = cd.assign(conduct=1, forced=1.0, comp_forced_only=True)
    co = pd.read_csv(A.ROOT/"data"/("interim/comparison_list_draft.csv" if SIM else "comparison_list_locked.csv"),
                     parse_dates=["day0"])  # simulated runs may use the draft list; real runs never do
    co = co[co.include == "yes"]
    if not SIM:  # CODEBOOK §14 hashes (list 2026-12-16, CARs re-sealed 2026-12-17)
        for f, h in [(A.ROOT/"data"/"comparison_list_locked.csv", "1c237e6e399ac51ffc175573b1c8c252a9f3d00638bbc58ab51cae714c952e3d"),
                     (A.SEALED/"car_comparison.parquet", "eaff37033fd3defd86724b691cdbc3f7e975cdbbff3b8e069e7aae51e7e6e464")]:
            assert hashlib.sha256(f.read_bytes()).hexdigest() == h, f"{f.name} changed since it was locked/sealed"
    ec =pd.read_parquet(RAW/"execucomp_comparison.parquet")
    fnd = set(ec[ec.title.fillna("").str.contains("founder", case=False)].co_per_rol)
    cc = (co.merge(pd.read_csv(RAW/"comparison_permno_link.csv")[["event_id", "permno"]].dropna(), on="event_id")
            .merge(pd.read_csv(RAW/"comparison_mktcap.csv")[["event_id", "ln_mktcap"]], on="event_id", how="left")
            .merge(pd.DataFrame(index=co.event_id, columns=["car_mm", "car_ff3"], dtype=float) if SIM
                   else cars("car_comparison.parquet"), left_on="event_id", right_index=True))
    cc = cc.assign(conduct=0, founder_ceo=cc.co_per_rol.isin(fnd).astype(int), headline=True, ceo_only=True,
                   comp_forced_only=cc.forced == 1)
    keep = ["event_id", "permno", "day0", "conduct", "founder_ceo", "ln_mktcap", "forced", "car_mm", "car_ff3",
            "headline", "ceo_only", "comp_forced_only"]
    d = pd.concat([cd[keep], cc[keep]], ignore_index=True).astype({"permno": int})
    assert d.event_id.is_unique and d.forced.isin([0, 1]).all()
    if SIM:
        d[["car_mm", "car_ff3"]] = np.random.default_rng(2).normal(0, 0.05, size=(len(d), 2))
    for y in sorted(d.day0.dt.year.unique())[1:]:
        d[f"y_{y}"] = (d.day0.dt.year == y).astype(int)
    return d


if __name__ == "__main__":
    d = load()
    yfe = [c for c in d if c.startswith("y_")]
    rows = []
    for side, cmask in [("headline (decision 3)", d.headline), ("CEO only", d.ceo_only), ("all roles", d.conduct >= 0)]:
        for comp, kmask in [("all unplanned", d.conduct >= 0), ("forced only", d.comp_forced_only)]:
            s = d[(cmask | (d.conduct == 0)) & (kmask | (d.conduct == 1))]
            for y in ("car_mm", "car_ff3"):
                lab = f"{side} vs {comp}"
                ctrl = ["founder_ceo", "ln_mktcap"] + (["forced"] if comp == "all unplanned" else [])
                sy = [c for c in yfe if s[c].sum() > 0]
                for name, terms in [("difference in means", ["conduct"]), ("pooled regression", ["conduct"] + ctrl + sy)]:
                    r, _ = M.run(f"H5 {name}: {lab}", s, y, terms)
                    rows += [dict(x, n_conduct=int(s.conduct.sum())) for x in r]
    out = pd.DataFrame(rows)
    show = out[out.term == "conduct"][["model", "y", "n", "n_conduct", "firms", "coef", "se", "p_wcb", "t", "p_cluster"]]
    if SIM:
        print("SIMULATED CARs (code check only)")
    else:
        out.to_csv(A.ROOT/"logs"/"h5_results.csv", index=False)
    pd.set_option("display.width", 250, "display.max_rows", 200, "display.max_colwidth", 80)
    print(show.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
