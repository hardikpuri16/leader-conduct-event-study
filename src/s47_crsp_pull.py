"""Step 3.2: pull prices (PHASE3_PLAN 3.2). Runs in .venv-wrds. Raw CRSP/FF data for this research only, never shared.

  - Daily stock file (crsp.dsf_v2) for each linked PERMNO over 2003-2025 (widened 2026-12-11 from day 0 -400/+40
    calendar days, so step 3.3-3.4 placebo dates on the same firms have data): total return dlyret, dlyretx, price,
    market cap, shares, volume, flags.
  - Market index (crsp.inddlyseriesdata): INDNO 1000200 = CRSP NYSE/NYSEMKT/Nasdaq/Arca value-weighted index (total
    return; equals the old crsp.dsi vwretd to 1e-5 over 2004-2024, and runs to 2025-12-31), and 1000502 = S&P 500
    composite (kept for reference).
  - Fama-French daily factors plus the risk-free rate (ff.factors_daily).
  - ln_mktcap on trading day -30 (log of market cap in dollars), per event.

Sealed rule: nothing here prints an event's returns, only counts and coverage.
Outputs in data/raw/wrds/: dsf_events.parquet, index_daily.parquet, ff_daily.parquet, event_mktcap.csv.
--comparison (step 4.6): the comparison events instead (data/raw/wrds/comparison_permno_link.csv from s56b); writes
dsf_comparison.parquet and comparison_mktcap.csv only (index and factor files are left as they are).
--shock (step 6.3, PHASE6_PLAN): the locked personal-shock list (data/shock_list_locked.csv, PERMNO from s67); writes
dsf_shock.parquet and shock_mktcap.csv only.
Usage: ../.venv-wrds/bin/python s47_crsp_pull.py [--comparison | --shock]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import wrds

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/"data"/"raw"/"wrds"
CRSP_END = pd.Timestamp("2025-12-31")

COMP = "--comparison" in sys.argv
SHOCK = "--shock" in sys.argv  # step 6.3: the locked personal-shock list (s67)
TAG = "shock" if SHOCK else "comparison" if COMP else None
link = (pd.read_csv(ROOT/"data"/"shock_list_locked.csv", parse_dates=["day0"]).rename(columns={"cand_id": "event_id"}) if SHOCK
        else pd.read_csv(RAW/("comparison_permno_link.csv" if COMP else "event_permno_link.csv"), parse_dates=["day0"]))
link = link.dropna(subset=["permno"]).astype({"permno": int})
link = link[link.day0 <= CRSP_END].copy()  # 2026 events: no CRSP data yet (price_data_pending)
link["lo"], link["hi"] = pd.Timestamp("2003-01-01"), CRSP_END
span = link.groupby("permno").agg(lo=("lo", "min"), hi=("hi", "max")).reset_index()

db = wrds.Connection(wrds_username="hardikpuri")
where = (f"permno in ({','.join(str(int(p)) for p in span.permno)}) "
         f"and dlycaldt between '{span.lo.min().date()}' and '{span.hi.max().date()}'")
dsf = db.raw_sql("select permno, dlycaldt, dlyret, dlyretx, dlyprc, dlycap, shrout, dlyvol, dlydelflg, dlyretmissflg, "
                 "tradingstatusflg from crsp.dsf_v2 where " + where, date_cols=["dlycaldt"])
idx = db.raw_sql("select indno, dlycaldt, dlytotret, dlyprcret from crsp.inddlyseriesdata where indno in (1000200, 1000502) "
                 "and dlycaldt between '2003-01-01' and '2025-12-31'", date_cols=["dlycaldt"])
ff = db.raw_sql("select date, mktrf, smb, hml, rf from ff.factors_daily where date between '2003-01-01' and '2026-12-31'",
                date_cols=["date"])
db.close()

idx = idx.pivot(index="dlycaldt", columns="indno", values=["dlytotret", "dlyprcret"])
idx.columns = [f"{a}_{b}" for a, b in idx.columns]
idx = idx.rename(columns={"dlytotret_1000200": "vwretd", "dlyprcret_1000502": "sprtrn"})[["vwretd", "sprtrn"]].reset_index()

dsf.to_parquet(RAW/(f"dsf_{TAG}.parquet" if TAG else "dsf_events.parquet"), index=False)
if not TAG:
    idx.to_parquet(RAW/"index_daily.parquet", index=False)
    ff.to_parquet(RAW/"ff_daily.parquet", index=False)

# ---- self-checks (counts only) ----
assert not dsf.duplicated(["permno", "dlycaldt"]).any(), "duplicate PERMNO-dates"
assert not idx.dlycaldt.duplicated().any() and idx.vwretd.notna().all()
sessions = pd.DatetimeIndex(idx.dlycaldt).sort_values()  # CRSP trading days
assert set(dsf.dlycaldt) <= set(sessions), "stock dates outside the index calendar"
rows = []
for e in link.itertuples():
    s = dsf[dsf.permno == e.permno].set_index("dlycaldt").sort_index()
    p0 = sessions.searchsorted(e.day0)
    on_day0 = sessions[p0] == e.day0 and e.day0 in s.index
    pos = lambda k: sessions[p0 + k] if 0 <= p0 + k < len(sessions) else None
    est = s.loc[(s.index >= pos(-250)) & (s.index <= pos(-30)), "dlyret"] if pos(-250) is not None else pd.Series(dtype=float)
    win = s.reindex([pos(k) for k in range(-1, 21) if pos(k) is not None])
    d30 = pos(-30)
    cap = s.dlycap.get(d30, np.nan) if d30 is not None else np.nan
    rows.append(dict(event_id=e.event_id, permno=e.permno, day0=e.day0.date(), day0_in_crsp=int(on_day0),
                     est_valid=int(est.notna().sum()), win_days=len(win), win_missing=int(win.dlyret.isna().sum()),
                     delist_in_window=int((win.dlydelflg == "Y").sum()),
                     day_m30=None if d30 is None else d30.date(), ln_mktcap=np.log(cap * 1000) if cap > 0 else np.nan))
chk = pd.DataFrame(rows)
chk.to_csv(RAW/(f"{TAG}_mktcap.csv" if TAG else "event_mktcap.csv"), index=False)

print(f"stock rows {len(dsf):,} | PERMNOs {dsf.permno.nunique()} | index days {len(idx):,} ({idx.dlycaldt.min().date()} "
      f"to {idx.dlycaldt.max().date()}) | FF days {len(ff):,} (to {ff.date.max().date()})")
print("events with CRSP data:", len(chk), "| day 0 is a CRSP trading day with a stock record:", chk.day0_in_crsp.sum())
print("estimation window valid returns: min", chk.est_valid.min(), "| events < 120:", (chk.est_valid < 120).sum())
print("events with a missing return in [-1, +20]:", (chk.win_missing > 0).sum(), "| short window:", (chk.win_days < 22).sum(),
      "| delisting flag in window:", (chk.delist_in_window > 0).sum())
print("ln_mktcap on day -30: missing", chk.ln_mktcap.isna().sum(), "| range", round(chk.ln_mktcap.min(), 2), "-", round(chk.ln_mktcap.max(), 2))
print("missing-return flags in pull:", dsf.dlyretmissflg.value_counts(dropna=False).to_dict())
