"""Step 3.4: event-study tests (PHASE3_PLAN 3.4, codebook §11), written from the papers' formulas. Main .venv.

For N events with CAR_i over a window of L days and var(CAR_i) from the model (s48.car, estimation error included):
  SCAR_i = CAR_i / sqrt(var CAR_i); d_i = estimation returns - model parameters.
  - Patell (1976):           Z = sum SCAR_i / sqrt(sum d_i / (d_i - 2))                      ~ N(0, 1)
  - BMP (Boehmer et al. 1991): t = mean SCAR / (sd SCAR / sqrt N)                             ~ t(N - 1)
  - Kolari-Pynnonen (2010):  t_adj = t_BMP * sqrt((1 - rbar) / (1 + (N - 1) rbar))          ~ t(N - 1)
      kp:     rbar = mean pairwise correlation of estimation residuals (pairs with < 30 common days count 0); the
              paper's form, which assumes all events share one calendar date.
      kp_win: each pair's correlation is weighted by the share of the CAR window the two events share on the
              calendar, so only events with overlapping windows (e.g. Tesla and Twitter on the same day) count.
  - Rank (Corrado 1989, multi-day form of Campbell & Wasley 1993): per event, ranks of its estimation residuals and
    event ARs, U = rank / (T_i + 1) - 0.5; Ubar_t = mean over the n_t events with a value on relative day t;
    Z = sum_{t in W} Ubar_t / sqrt(L * S^2), S^2 = mean of Ubar_t^2 * n_t / N over all relative days    ~ N(0, 1)
  - Generalized sign (Cowan 1992): p = mean share of positive estimation residuals; w = number of CAR_i > 0;
    Z = (w - N p) / sqrt(N p (1 - p))                                                         ~ N(0, 1)
All p-values two-sided.
Reported (user, 2026-12-11): kp is the pre-registered KP test (paper's form; conservative when event dates are spread
out); kp_win is reported beside it. The cumulative rank test is kept (conservative for long windows); the
Kolari-Pynnonen (2011) GRANK was tried and dropped (over-rejected at 6.5-8.5% in the placebo runs).

Validation (--validate): 1,000 placebo samples of random non-event dates on the same firms, at the headline H1 size
(33 events) and the all-events size (130): rejection rates at 5% with no effect (size) and with -2% added to the
day-0 return (power). Writes logs/s49_placebo_validation.csv (rates) and data/interim/s49_placebo_stats.parquet.
--shock: the same at the headline shock size (step 6.3), to s49_placebo_validation_shock.csv.
Usage: python s49_tests.py --validate [n_samples] [--shock]
"""
import math
import sys
from statistics import NormalDist

import numpy as np
import pandas as pd

import s48_abnormal_returns as A

TESTS = ["patell", "bmp", "kp", "kp_win", "rank", "gsign"]
MIN_OVERLAP = 30


def t_p(x, df):
    """Two-sided p-value of Student t (numerical integration; scipy is not installed)."""
    g = np.linspace(0, abs(x), 20001)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    return max(0.0, 1 - 2 * np.trapezoid(c * (1 + g * g / df) ** (-(df + 1) / 2), g))


def n_p(x):
    return 2 * (1 - NormalDist().cdf(abs(x)))


assert abs(t_p(2.0369, 32) - 0.05) < 1e-3 and abs(t_p(1.9785, 129) - 0.05) < 1e-3 and abs(n_p(1.96) - 0.05) < 1e-3


def corr(fits):
    """Pairwise correlation of estimation residuals over common calendar days (< MIN_OVERLAP days: 0), diagonal 0."""
    n = len(fits)
    m = np.full((len(A.sessions), n), np.nan)
    for j, f in enumerate(fits):
        m[f["est"], j] = f["res"]
    m = m[~np.isnan(m).all(1)]
    c = np.nan_to_num(pd.DataFrame(m).corr(min_periods=MIN_OVERLAP).to_numpy())
    np.fill_diagonal(c, 0)
    return c


def rbars(fits, window, R):
    """KP rbar: (1) textbook, mean pairwise residual correlation; (2) window overlap, each pair's correlation times the
    share of the CAR window the two events have in common on the calendar (0 when their windows do not overlap)."""
    n = len(fits)
    if n < 2:
        return 0.0, 0.0
    a, z = window
    p0 = np.array([f["win"][-A.EVT[0]] for f in fits])
    lo, hi = p0 + a, p0 + z
    o = np.clip(np.minimum.outer(hi, hi) - np.maximum.outer(lo, lo) + 1, 0, None) / (z - a + 1)
    k = n * (n - 1)
    return R.sum() / k, (R * o).sum() / k


def tests(fits, window, shock=0.0, R=None):
    """Statistics and p-values for one model's fits (one per event) over window (a, z); shock added to day-0 ARs."""
    a, z = window
    fits = [dict(f, ar=f["ar"] + np.where(np.arange(len(f["ar"])) == -A.EVT[0], shock, 0)) for f in fits]
    cv = np.array([A.car(f, a, z) for f in fits])
    scar = cv[:, 0] / np.sqrt(cv[:, 1])
    d = np.array([len(f["res"]) - f["k"] for f in fits])
    n = len(fits)
    out = {}
    out["patell"] = (scar.sum() / np.sqrt((d / (d - 2)).sum()), None)
    t_bmp = scar.mean() / (scar.std(ddof=1) / np.sqrt(n))
    out["bmp"] = (t_bmp, n - 1)
    rb = rbars(fits, window, corr(fits) if R is None else R)
    for name, r in zip(("kp", "kp_win"), rb):
        out[name] = (t_bmp * np.sqrt((1 - r) / (1 + (n - 1) * r)), n - 1)
    # rank: relative days -250..+20
    rel_lo = A.EST[0]
    S, C = np.zeros(A.EVT[1] - A.EST[0] + 1), np.zeros(A.EVT[1] - A.EST[0] + 1)
    for f in fits:
        p0 = f["win"][-A.EVT[0]]
        x = np.r_[f["res"], f["ar"]]
        u = (np.argsort(np.argsort(x)) + 1) / (len(x) + 1) - 0.5
        rel = np.r_[f["est"], f["win"]] - p0 - rel_lo
        np.add.at(S, rel, u)
        np.add.at(C, rel, 1)
    ub = np.where(C > 0, S / np.maximum(C, 1), np.nan)
    s2 = np.nanmean(ub ** 2 * C / n)  # each day's Ubar_t rescaled to n events (days with fewer events vary more)
    w = ub[a - rel_lo:z - rel_lo + 1]
    out["rank"] = (w.sum() / np.sqrt(len(w) * s2), None)
    p = np.mean([(f["res"] > 0).mean() for f in fits])
    out["gsign"] = (((cv[:, 0] > 0).sum() - n * p) / np.sqrt(n * p * (1 - p)), None)
    return {k: (s, n_p(s) if df is None else t_p(s, df)) for k, (s, df) in out.items()}, rb


def validate(n_samples=1000, seed=20261212):
    if A.SHOCK:  # step 6.3: shock firms at the headline shock size (FIRST_DISCLOSURE, core, clean; s68)
        fl = pd.read_csv(A.ROOT/"data"/"interim"/"p_flags.csv").rename(columns={"cand_id": "event_id"})
        hd = fl[(fl.stage == "FIRST_DISCLOSURE") & (fl.core == 1) & (fl.clean == 1)].event_id
        drop = set(pd.read_csv(A.ROOT/"data"/"exclusions_shock.csv").event_id)
        sizes = {"s_headline": A.ev[A.ev.event_id.isin(hd) & ~A.ev.event_id.isin(drop)]}
    else:
        drop = set(pd.read_csv(A.ROOT/"data"/"exclusions.csv").event_id)
        sizes = {"h1_headline": A.ev[A.ev.h1_headline == 1], "all": A.ev[~A.ev.event_id.isin(drop)]}
    rows = []
    for label, base in sizes.items():
        pl = A.placebo(n_rep=n_samples, seed=seed, base=base)
        pl["sample"] = pl.event_id.str.split("_").str[0]
        for smp, g in pl.groupby("sample"):
            fits = {"mm": [], "ff3": []}
            for e in g.itertuples():
                why, fs = A.fit(e)
                assert why is None
                for f in fs:
                    fits[f["model"]].append(f)
            for model, fl in fits.items():
                R = corr(fl)
                for wname, win in A.WINDOWS.items():
                    for shock in (0.0, -0.02):
                        res, rb = tests(fl, win, shock, R=R)
                        for t, (s, pv) in res.items():
                            rows.append((label, len(fl), smp, model, wname, shock, t, s, pv, rb[t == "kp_win"]))
        print(label, "done", flush=True)
    st = pd.DataFrame(rows, columns=["sample_size", "n", "sample", "model", "window", "shock", "test", "stat", "p", "rbar"])
    sfx = "_shock" if A.SHOCK else ""
    st.to_parquet(A.ROOT/"data"/"interim"/f"s49_placebo_stats{sfx}.parquet", index=False)
    rate = (st.assign(reject=st.p < 0.05, reject_neg=(st.p < 0.10) & (st.stat < 0))
              .groupby(["sample_size", "n", "model", "window", "shock", "test"], sort=False)
              .agg(reject_5pct=("reject", "mean"), reject_lower_5pct=("reject_neg", "mean"),
                   mean_stat=("stat", "mean"), sd_stat=("stat", "std"), samples=("stat", "size")).reset_index())
    rate.to_csv(A.ROOT/"logs"/f"s49_placebo_validation{sfx}.csv", index=False)
    pd.set_option("display.width", 220, "display.max_rows", 400)
    for shock, tag in ((0.0, "SIZE (no effect; target 0.05)"), (-0.02, "POWER (-2% on day 0)")):
        t = rate[rate.shock == shock].pivot_table(index=["sample_size", "model", "window"], columns="test",
                                                  values="reject_5pct", sort=False)[TESTS]
        print(f"\n{tag}: two-sided rejection rate at 5%\n", t.round(3).to_string())
    print("\nrbar (mean over samples; kp_win rows hold the window-overlap rbar):",
          st[st.test.isin(["kp", "kp_win"])].groupby(["sample_size", "model", "test"]).rbar.mean().round(4).to_dict())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--validate":
        validate(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1000)
    else:
        sys.exit(__doc__)
