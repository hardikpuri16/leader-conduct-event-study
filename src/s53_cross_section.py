"""Step 4.4: cross-sectional regressions for H2, H3, H6 (PHASE4_PLAN 4.4; CODEBOOK §12, §14 decisions 1, 2, 4). Main .venv.

Sample: include = yes, FIRST_REPORT, core tier, core leader (ceo, founder_in_role, chair), day0 to 2025-12-31: 57 events,
55 with CARs (E125, E126 dropped by §8 rule 6 in s48), clean or not (decision 1). Period dummies (base 2005-14) replace year FE; the year-FE and clean-only versions sit beside.
Models with ceo_media_share start 2015-07 (decision 2); a model without it uses all years.
  H2: CAR[-1,+1] on severity, founder_ceo, ceo_media_share, ln_mktcap, period dummies.
  H3: |CAR[-1,+1]| on the H2 terms plus abnormal attention on log(1 + value) (news_z_log, wiki_z_firm_log,
      wiki_z_leader_log; raw z beside); incremental R^2 over the H2 terms on the same events. 2015+ only.
  H6 (exploratory): H2 plus severity x founder_ceo and severity x ceo_media_share.
  Robustness (§12): without conduct_unspecified, without political, without exit_same_day, FF3 CARs, and extended
      leaders (all roles) with leader_role dummies. Also without TSLA (13 of 47 events from 2015-07; it drives the
      media-share slope, s53a_validate).
Inference (decision 4, order changed 2026-12-15): the wild-cluster restricted bootstrap p (WCR, null imposed, Webb 6-point
weights, 9,999 draws, fixed seed) is the reported test, for each slope except period / year / role dummies; the
firm-clustered CR1 t(G-1) sits beside (it over-rejects here: 7-13%, 21% for media share, s53a_validate).
ceo_media_share p-values are fragile (bootstrap size 10% in the primary model) and flagged as such.
Variable files carry no CARs; CARs come only from data/sealed (hash-checked as in s50).
Output: logs/h2_h6_results.csv.
Usage (from src/): ../.venv/bin/python s53_cross_section.py [--simulated]   (--simulated: random CARs, no output file)
"""
import hashlib
import sys

import numpy as np
import pandas as pd

import s48_abnormal_returns as A
import s49_tests as T

SEED, B = 20261211, 9999
WEBB = np.array([-np.sqrt(1.5), -1, -np.sqrt(0.5), np.sqrt(0.5), 1, np.sqrt(1.5)])
CORE = ["ceo", "founder_in_role", "chair"]
FIXED = ("p_", "y_", "role_", "const")  # dummies: no bootstrap p
INTERIM = A.ROOT/"data"/"interim"


def ols(y, X, g):
    """OLS with CR1 cluster-robust SEs. Returns b, se, R^2, residuals."""
    N, K = X.shape
    assert np.linalg.matrix_rank(X) == K, "design is rank deficient"
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    u = y - X @ b
    codes, G = pd.factorize(g)[0], len(set(g))
    S = np.zeros((G, K))
    np.add.at(S, codes, X * u[:, None])
    V = XtXi @ S.T @ S @ XtXi * G / (G - 1) * (N - 1) / (N - K)
    r2 = 1 - (u @ u) / ((y - y.mean()) @ (y - y.mean()))
    return b, np.sqrt(np.diag(V)), r2, u


def wcr_p(y, X, g, j, t_obs, draws=B, seed=SEED):
    """Wild-cluster restricted bootstrap p for H0: b_j = 0 (two-sided, symmetric), CR1 t as in ols()."""
    N, K = X.shape
    codes = pd.factorize(g)[0]
    G = codes.max() + 1
    Xr = np.delete(X, j, axis=1)
    br = np.linalg.lstsq(Xr, y, rcond=None)[0]
    fit_r, u_r = Xr @ br, y - Xr @ br
    W = np.random.default_rng(seed).choice(WEBB, size=(G, draws))
    Ys = fit_r[:, None] + u_r[:, None] * W[codes]                 # N x draws, null imposed
    XtXi = np.linalg.inv(X.T @ X)
    Bs = XtXi @ X.T @ Ys
    Us = Ys - X @ Bs
    h = X @ XtXi[j]                                                # b_j = sum_i h_i y_i
    Sg = np.zeros((G, draws))
    np.add.at(Sg, codes, h[:, None] * Us)
    se = np.sqrt((Sg ** 2).sum(0) * G / (G - 1) * (N - 1) / (N - K))
    return np.mean(np.abs(Bs[j] / se) >= abs(t_obs))


def design(d, terms):
    """Rows with all terms present; constant added. Returns X, names, kept frame."""
    k = d.dropna(subset=terms)
    return np.column_stack([np.ones(len(k))] + [k[t].astype(float) for t in terms]), ["const"] + terms, k


def run(label, d, y, terms, boot=True):
    X, names, k = design(d.dropna(subset=[y]), terms)
    yv, g = k[y].to_numpy(float), k.permno.to_numpy()
    b, se, r2, _ = ols(yv, X, g)
    G = len(set(g))
    rows = []
    for j, n in enumerate(names):
        t = b[j] / se[j]
        rows.append(dict(model=label, y=y, n=len(k), firms=G, r2=r2, term=n, coef=b[j], se=se[j], t=t,
                         p_cluster=T.t_p(t, G - 1),
                         p_wcb=wcr_p(yv, X, g, j, t) if boot and not n.startswith(FIXED) else np.nan))
    return rows, set(k.event_id)


def load():
    """Event frame: core tier FIRST_REPORT events (all roles) with variables and sealed CARs (mm and ff3)."""
    sha = {"car_events.parquet": "0161e70ce74ac3fe33ac726721f7e006c795cbfe791661538f83836434b74d37"}
    for f, h in sha.items():
        assert hashlib.sha256((A.SEALED/f).read_bytes()).hexdigest() == h, f"{f} changed since it was sealed"
    car = pd.read_parquet(A.SEALED/"car_events.parquet").pivot(index="event_id", columns="model", values="car_m1p1")
    car.columns = [f"car_{m}" for m in car.columns]
    key = pd.read_csv(A.ROOT/"coding"/"packet_key.csv")[["packet_id", "event_id"]]
    codes = key.merge(pd.read_csv(A.ROOT/"coding"/"coded_final.csv")[["packet_id", "severity", "conduct_unspecified"]],
                      on="packet_id").drop(columns="packet_id")
    d = A.ev[(A.ev.stage == "FIRST_REPORT") & (A.ev.tier == "core") & (A.ev.day0 <= "2025-12-31")]
    d = (d.merge(codes, on="event_id", how="left", validate="one_to_one")
          .merge(pd.read_csv(INTERIM/"leader_vars.csv")[["event_id", "founder_ceo"]], on="event_id", how="left")
          .merge(pd.read_csv(INTERIM/"media_share.csv")[["event_id", "ceo_media_share"]], on="event_id", how="left")
          .merge(pd.read_csv(A.ROOT/"data"/"raw"/"wrds"/"event_mktcap.csv")[["event_id", "ln_mktcap"]], on="event_id",
                 how="left")
          .merge(pd.read_csv(INTERIM/"attention.csv")[["event_id"] + ATT + ATT_RAW],
                 on="event_id", how="left")
          .merge(car, left_on="event_id", right_index=True, how="left", validate="one_to_one"))
    d["abs_car_mm"] = d.car_mm.abs()
    yr = d.day0.dt.year
    d["p_2015_19"], d["p_2020_25"] = yr.between(2015, 2019).astype(int), (yr >= 2020).astype(int)
    for y in sorted(yr.unique())[1:]:
        d[f"y_{y}"] = (yr == y).astype(int)
    for r in sorted(set(d.leader_role) - {"ceo"}):
        d[f"role_{r}"] = (d.leader_role == r).astype(int)
    d["sev_x_founder"] = d.severity * d.founder_ceo
    d["sev_x_media"] = d.severity * d.ceo_media_share
    d["from_2015_07"] = d.day0 >= "2015-07-01"
    d["core"] = d.leader_role.isin(CORE)
    core = d[d.core]
    assert len(core) == 57 and core[["severity", "founder_ceo", "ln_mktcap"]].notna().all().all()
    assert set(core[core.car_mm.isna()].event_id) == {"E125", "E126"}  # no CARs: §8 rule 6 in s48, so n = 55
    assert core[core.from_2015_07].ceo_media_share.notna().all()
    return d


H2_ALL = ["severity", "founder_ceo", "ln_mktcap", "p_2015_19", "p_2020_25"]
H2_15 = ["severity", "founder_ceo", "ceo_media_share", "ln_mktcap", "p_2020_25"]  # 2015-07+: one period dummy
ATT = ["news_z_log", "wiki_z_firm_log", "wiki_z_leader_log"]
ATT_RAW = ["news_z", "wiki_z_firm", "wiki_z_leader"]


def models(d):
    """(label, frame, y, terms, bootstrap?) for every reported model."""
    c, c15 = d[d.core], d[d.core & d.from_2015_07]
    yfe = [f"y_{y}" for y in sorted(c15.day0.dt.year.unique())[1:]]
    roles = [f"role_{r}" for r in sorted(set(d.leader_role) - {"ceo"})]
    m = [("H2 primary (2015-07+)", c15, "car_mm", H2_15, True),
         ("H2 all years, no media share", c, "car_mm", H2_ALL, True),
         ("H2 primary, year FE", c15, "car_mm", H2_15[:-1] + yfe, True),
         ("H2 primary, clean only", c15[c15.clean == 1], "car_mm", H2_15, True),
         ("H2 all years, clean only", c[c.clean == 1], "car_mm", H2_ALL, True)]
    for lab, f, terms in [("primary (2015-07+)", c15, H2_15), ("all years", c, H2_ALL)]:
        m += [(f"R {lab}: without conduct_unspecified", f[f.conduct_unspecified != 1], "car_mm", terms, True),
              (f"R {lab}: without political", f[f.political != 1], "car_mm", terms, True),
              (f"R {lab}: without exit_same_day", f[f.exit_same_day != 1], "car_mm", terms, True),
              (f"R {lab}: FF3 CAR", f, "car_ff3", terms, True),
              (f"R {lab}: without TSLA", f[f.ticker != "TSLA"], "car_mm", terms, True)]
    m += [("R primary (2015-07+): extended leaders, role dummies", d[d.from_2015_07], "car_mm", H2_15 + roles, True),
          ("R all years: extended leaders, role dummies", d, "car_mm", H2_ALL + roles, True)]
    # H3: base and attention models on the same events (those with every attention term)
    for lab, att in [("all attention", ATT), ("without leader pageviews", ATT[:2]), ("raw z", ATT_RAW)]:
        s = c15.dropna(subset=att)
        m += [(f"H3 base ({lab})", s, "abs_car_mm", H2_15, False), (f"H3 {lab}", s, "abs_car_mm", H2_15 + att, True)]
    m += [("H6 exploratory (2015-07+)", c15, "car_mm", H2_15 + ["sev_x_founder", "sev_x_media"], True)]
    return m


if __name__ == "__main__":
    d = load()
    SIM = "--simulated" in sys.argv
    if SIM:
        has = d.car_mm.notna()
        d.loc[has, ["car_mm", "car_ff3"]] = np.random.default_rng(3).normal(0, 0.05, size=(has.sum(), 2))
        d["abs_car_mm"] = d.car_mm.abs()
    rows, used = [], {}
    for lab, f, y, terms, boot in models(d):
        r, used[lab] = run(lab, f, y, terms, boot)
        rows += r
    out = pd.DataFrame(rows)
    r2 = out.groupby("model").r2.first()
    for lab in ("all attention", "without leader pageviews", "raw z"):
        assert used[f"H3 base ({lab})"] == used[f"H3 {lab}"]
        out.loc[out.model == f"H3 {lab}", "incr_r2"] = r2[f"H3 {lab}"] - r2[f"H3 base ({lab})"]
    if SIM:
        print("SIMULATED CARs (code check only)")
    else:
        out.to_csv(A.ROOT/"logs"/"h2_h6_results.csv", index=False)
    pd.set_option("display.width", 250, "display.max_rows", 400)
    show = out[~out.term.str.startswith(FIXED)]
    print(show[["model", "n", "firms", "r2", "incr_r2", "term", "coef", "se", "p_wcb", "t", "p_cluster"]]
          .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
