"""Step 3.3: abnormal returns (PHASE3_PLAN 3.3; codebook §8 rule 6, §9, §11). Main .venv.

Per event: estimation window [-250, -30] trading days (CRSP index calendar), with every other sample event of the same
firm's own [-1, +20] removed (§9); >= 120 valid returns and complete returns in [-1, +20], else dropped (§8 rule 6).
Models by OLS: market model on the CRSP value-weighted index (primary) and Fama-French 3 on excess returns (robustness).
ARs over [-1, +20]; CARs over [-1, +1], [0, +5], [0, +20], [+2, +20], each with its own variance
  var(CAR) = s^2 * (L + i'X_w (X'X)^-1 X_w' i)   (estimation error included).
Events with truncated_20 = 1 keep only [-1, +1] and [0, +5] (§9).

Modes (seal rule, PHASE3_PLAN: real-event CARs are written, never printed, until step 3.5):
  --placebo : same firms, random non-event dates (seeded); prints means, standardized CAR spread and a -2% injection
              check. Placebo windows avoid every sample event's [-1, +20] window.
  --real    : writes data/sealed/car_events.parquet and ar_events.parquet, data/exclusions.csv; prints counts and the
              sealed files' sha256 only.
--comparison (step 4.6, PHASE4_PLAN): the same for the locked comparison list (s56a, s56b, s47 --comparison). Estimation
windows also skip the firm's conduct-event windows. --real writes data/sealed/car_comparison.parquet,
ar_comparison.parquet and data/exclusions_comparison.csv, and refuses a link made from the draft list; --placebo may use
the draft (testing).
--shock (step 6.3, PHASE6_PLAN): the locked personal-shock list (all stages; truncated_20 from s68); estimation windows
skip the firm's shock and conduct windows; placebo on first disclosures; --real writes car_shock / ar_shock and
data/exclusions_shock.csv.
Usage: python s48_abnormal_returns.py --placebo | --real [--comparison | --shock]
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/"data"/"raw"/"wrds"
SEALED = ROOT/"data"/"sealed"
CRSP_END = pd.Timestamp("2025-12-31")
EST = (-250, -30)
EVT = (-1, 20)
WINDOWS = {"car_m1p1": (-1, 1), "car_0p5": (0, 5), "car_0p20": (0, 20), "car_p2p20": (2, 20)}
LONG = ["car_0p20", "car_p2p20"]  # not used for truncated_20 events
MIN_EST = 120

idx = pd.read_parquet(RAW/"index_daily.parquet").set_index("dlycaldt").sort_index()
ff = pd.read_parquet(RAW/"ff_daily.parquet").set_index("date").astype(float)  # nullable Float64 -> numpy
sessions = idx.index
mkt = idx[["vwretd"]].join(ff[["mktrf", "smb", "hml", "rf"]], how="left")
assert mkt.loc["2004":].notna().all().all(), "factor gaps on CRSP trading days"
assert np.corrcoef(mkt.loc["2004":, "vwretd"], mkt.loc["2004":, "mktrf"] + mkt.loc["2004":, "rf"])[0, 1] > 0.99  # FF in decimals
COMP = "--comparison" in sys.argv
SHOCK = "--shock" in sys.argv
TAG = "shock" if SHOCK else "comparison" if COMP else "events"
dsf = pd.read_parquet(RAW/f"dsf_{TAG}.parquet", columns=["permno", "dlycaldt", "dlyret"])
ret = dsf.astype({"permno": int, "dlyret": float}).pivot(index="dlycaldt", columns="permno", values="dlyret").reindex(sessions)

ev = pd.read_csv(ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
ev = ev[ev.include == "yes"].merge(pd.read_csv(RAW/"event_permno_link.csv")[["event_id", "permno"]], on="event_id",
                                   validate="one_to_one")
pending = ev[ev.day0 > CRSP_END]
ev = ev[ev.day0 <= CRSP_END].copy()
ev["p0"] = sessions.get_indexer(ev.day0)
assert (ev.p0 >= 0).all(), "day 0 not a CRSP trading day"
if COMP:
    lst = "comparison_list_locked.csv"
    lk = pd.read_csv(RAW/"comparison_permno_link.csv")
    if "--placebo" in sys.argv and lk.list_file.iloc[0] != lst:
        lst = "interim/comparison_list_draft.csv"  # testing only; --real never reads the draft
    assert lk.list_file.eq(Path(lst).name).all(), "comparison link was made from another list: rerun s56b"
    cev = pd.read_csv(ROOT/"data"/lst, parse_dates=["day0"])
    cev = cev[cev.include == "yes"].merge(lk[["event_id", "permno"]].dropna(), on="event_id", validate="one_to_one")
    cev = cev.astype({"permno": int})
    cev["p0"] = sessions.get_indexer(cev.day0)
    assert (cev.p0 >= 0).all(), "comparison day 0 not a CRSP trading day"
    both, pending, ev = pd.concat([ev[["permno", "p0"]], cev[["permno", "p0"]]]), cev.iloc[:0], cev
elif SHOCK:  # step 6.3: every locked shock row (all stages); estimation skips shock and conduct windows of the firm
    sev = pd.read_csv(ROOT/"data"/"shock_list_locked.csv", parse_dates=["day0"]).rename(columns={"cand_id": "event_id"})
    sev = sev.drop(columns="truncated_20", errors="ignore").merge(
        pd.read_csv(ROOT/"data"/"interim"/"p_flags.csv")[["cand_id", "truncated_20"]].rename(columns={"cand_id": "event_id"}),
        on="event_id", validate="one_to_one")
    sev["p0"] = sessions.get_indexer(sev.day0)
    assert (sev.p0 >= 0).all(), "shock day 0 not a CRSP trading day"
    both, pending, ev = pd.concat([ev[["permno", "p0"]], sev[["permno", "p0"]]]), sev.iloc[:0], sev
else:
    both = ev
# §9: positions covered by each firm's sample-event windows [-1, +20]
blocked = {p: {q for p0 in g.p0 for q in range(p0 + EVT[0], p0 + EVT[1] + 1)} for p, g in both.groupby("permno")}


def fit(e, shock=0.0):
    """Both models for one event (row with event_id, permno, p0). Returns (drop reason, []) or (None, fits); each fit
    has the estimation residuals (res, at calendar positions est), event-window ARs over [-1, +20], s2, (X'X)^-1, Xw."""
    est = [q for q in range(e.p0 + EST[0], e.p0 + EST[1] + 1) if q not in blocked.get(e.permno, set())]
    win = list(range(e.p0 + EVT[0], e.p0 + EVT[1] + 1))
    if est[0] < 0 or win[-1] >= len(sessions):
        return "rule 6: window outside CRSP data", []
    r = ret[e.permno]
    y_est = r.iloc[est]
    y_win = r.iloc[win].copy()
    y_win.iloc[-EVT[0]] += shock
    ok = y_est.notna().to_numpy()
    if ok.sum() < MIN_EST or y_win.isna().any():
        return f"rule 6: {ok.sum()} valid estimation returns, {y_win.isna().sum()} missing in [-1, +20]", []
    m_est, m_win = mkt.iloc[est][ok], mkt.iloc[win]
    fits = []
    for model, cols, excess in (("mm", ["vwretd"], False), ("ff3", ["mktrf", "smb", "hml"], True)):
        X = np.column_stack([np.ones(ok.sum()), m_est[cols].to_numpy()])
        Xw = np.column_stack([np.ones(len(win)), m_win[cols].to_numpy()])
        y = y_est[ok].to_numpy() - (m_est.rf.to_numpy() if excess else 0)
        yw = y_win.to_numpy() - (m_win.rf.to_numpy() if excess else 0)
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ b
        assert np.abs(X.T @ res).max() < 1e-8, "OLS residuals not orthogonal"
        XtXi = np.linalg.inv(X.T @ X)
        fits.append(dict(model=model, est=np.array(est)[ok], win=np.array(win), res=res, ar=yw - Xw @ b,
                         s2=res @ res / (len(y) - X.shape[1]), XtXi=XtXi, Xw=Xw, k=X.shape[1]))
    return None, fits


def car(f, a, z):
    """CAR over [a, z] and its variance s^2 (L + i'Xw (X'X)^-1 Xw' i)."""
    k = slice(a - EVT[0], z - EVT[0] + 1)
    s = f["Xw"][k].sum(0)
    return f["ar"][k].sum(), f["s2"] * ((z - a + 1) + s @ f["XtXi"] @ s)


def run(events, shock=0.0):
    """events: event_id, permno, p0, truncated_20. shock is added to the day-0 return (injection check only)."""
    cars, ars, drops = [], [], []
    for e in events.itertuples():
        why, fits = fit(e, shock)
        if why:
            drops.append((e.event_id, why))
        for f in fits:
            row = dict(event_id=e.event_id, permno=e.permno, day0=sessions[e.p0].date(), model=f["model"],
                       n_est=len(f["res"]), sigma=np.sqrt(f["s2"]), truncated_20=e.truncated_20)
            for name, (a, z) in WINDOWS.items():
                row[name], row["var_" + name] = car(f, a, z)
                if e.truncated_20 == 1 and name in LONG:
                    row[name] = row["var_" + name] = np.nan
            cars.append(row)
            vfac = 1 + np.einsum("ij,jk,ik->i", f["Xw"], f["XtXi"], f["Xw"])
            n = len(f["res"])
            ars.append(pd.DataFrame(dict(event_id=e.event_id, model=f["model"], date=sessions[np.r_[f["est"], f["win"]]],
                                         rel=np.r_[f["est"], f["win"]] - e.p0, phase=["est"] * n + ["event"] * len(f["win"]),
                                         ar=np.r_[f["res"], f["ar"]], vfac=np.r_[np.full(n, np.nan), vfac])))
    return pd.DataFrame(cars), pd.concat(ars, ignore_index=True), pd.DataFrame(drops, columns=["event_id", "reason"])


def placebo(n_rep=20, seed=20261211, base=None):
    """n_rep placebo samples: each event in base (default: all with CRSP data) gets, for its firm, a random date whose [-1, +20] misses all its sample windows."""
    rng = np.random.default_rng(seed)
    lo, hi = sessions.get_indexer([pd.Timestamp("2005-01-03")])[0], len(sessions) - 1 - EVT[1]
    rows = []
    for rep in range(n_rep):
        for e in (ev if base is None else base).itertuples():
            bad, r = blocked[e.permno], ret[e.permno].to_numpy()
            for _ in range(10000):  # redraw until the date misses sample windows and passes rule 6 (same sample size)
                q = int(rng.integers(lo, hi + 1))
                est = [x for x in range(q + EST[0], q + EST[1] + 1) if x not in bad]
                if (not any(x in bad for x in range(q + EVT[0], q + EVT[1] + 1))
                        and np.isfinite(r[est]).sum() >= MIN_EST and np.isfinite(r[q + EVT[0]:q + EVT[1] + 1]).all()):
                    break
            else:
                raise RuntimeError(f"no placebo date for {e.event_id}")
            rows.append(dict(event_id=f"P{rep:04d}_{e.event_id}", permno=e.permno, p0=q, truncated_20=0))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--placebo":
        pl = placebo(base=ev[ev.stage == "FIRST_DISCLOSURE"] if SHOCK else None)
        cars, _, drops = run(pl)
        shocked, _, _ = run(pl, shock=-0.02)
        print(f"placebo events {len(pl):,} (20 samples x {len(pl) // 20} firms-events) | dropped by rule 6: {len(drops)}")
        assert drops.empty, "placebo draw should already satisfy rule 6"
        for model, g in cars.groupby("model"):
            h = shocked[shocked.model == model].set_index("event_id")
            gi = g.set_index("event_id")
            d = (h.car_m1p1 - gi.car_m1p1)
            assert np.allclose(d, -0.02) and np.allclose(h.car_0p20 - gi.car_0p20, -0.02), "injection not recovered"
            assert np.allclose(h.car_p2p20, gi.car_p2p20), "injection leaked outside day 0"
            print(f"\n[{model}] -2% day-0 injection recovered exactly in every event (CAR[-1,+1] and [0,+20]; [+2,+20] unchanged)")
            for name in WINDOWS:
                c, v = g[name], g["var_" + name]
                z = c / np.sqrt(v)
                per = g.assign(rep=g.event_id.str.split("_").str[0]).groupby("rep")[name].mean()
                print(f"  {name:10s} mean {c.mean():+.4%} | sd of sample means {per.std():.4%} | SCAR sd {z.std():.3f} "
                      f"| |SCAR|>1.96: {(z.abs() > 1.96).mean():.3f}")
    elif mode == "--real":
        cars, ars, drops = run(ev)
        SEALED.mkdir(parents=True, exist_ok=True)
        tag = TAG
        cars.to_parquet(SEALED/f"car_{tag}.parquet", index=False)
        ars.to_parquet(SEALED/f"ar_{tag}.parquet", index=False)
        ex = pd.concat([drops.assign(rule="8.6"),
                        pending[["event_id"]].assign(rule="8.6", reason="price_data_pending: day 0 after CRSP end 2025-12-31")])
        ex.to_csv(ROOT/"data"/("exclusions.csv" if TAG == "events" else f"exclusions_{TAG}.csv"), index=False)
        print(f"events {len(ev)} | with CARs {cars.event_id.nunique()} | dropped (rule 6) {len(drops)} | "
              f"price_data_pending {len(pending)} | truncated_20 {int(cars.drop_duplicates('event_id').truncated_20.sum())}")
        print("estimation returns per event: min", cars.n_est.min(), "| AR rows", len(ars))
        for f in (f"car_{tag}.parquet", f"ar_{tag}.parquet"):
            print("sealed", f, hashlib.sha256((SEALED/f).read_bytes()).hexdigest())
    else:
        sys.exit(__doc__)
