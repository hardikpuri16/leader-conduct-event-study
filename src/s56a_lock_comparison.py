"""Step 4.6 lock: the comparison event list (PHASE4_PLAN 4.6; CODEBOOK §14). Main .venv. No returns.

Starts from s55's first pass and applies the hand check (data/interim/comparison_check.csv): a non-empty
hand_ann_date, hand_planned or hand_forced replaces the first-pass value; a non-empty hand_exclude (takeover /
interim / data error) drops the row and is the exclude_reason; every check row needs a hand_note (write "ok" when the
first pass stands). Then include = 2005-01-03 <= ann_date <= 2023-12-31, planned = 0, in_conduct = 0.
day0 = the announcement date, moved to the next CRSP trading day when it is not one, or when the date comes from an 8-K
accepted at or after 16:00 ET. Each departure is one event (truncated_20 = 0).
Writes data/comparison_list_locked.csv and prints its sha256 (goes in CODEBOOK §14). --draft: allows unreviewed rows
and writes data/interim/comparison_list_draft.csv instead (for testing the pipeline; never used for results).
Usage (from src/): ../.venv/bin/python s56a_lock_comparison.py [--draft]
"""
import hashlib
import sys

import numpy as np
import pandas as pd

from common import DATA, INTERIM, RAW

DRAFT = "--draft" in sys.argv
OUT = INTERIM/"comparison_list_draft.csv" if DRAFT else DATA/"comparison_list_locked.csv"

c = pd.read_csv(INTERIM/"comparison_firstpass.csv", parse_dates=["ann_date", "left_ceo_office"])
h = pd.read_csv(INTERIM/"comparison_check.csv", dtype=str)[["dismissal_dataset_id", "hand_planned", "hand_forced",
                                                          "hand_ann_date", "hand_exclude", "hand_note"]]
h["dismissal_dataset_id"] = h.dismissal_dataset_id.astype(int)
todo = h.hand_note.fillna("").str.strip().eq("").sum()
assert DRAFT or todo == 0, f"{todo} check rows have no hand_note: finish data/interim/comparison_check.csv first"
c = c.merge(h, on="dismissal_dataset_id", how="left", validate="one_to_one")
for col, cast in [("ann_date", pd.to_datetime), ("planned", float), ("forced", float)]:
    v = c["hand_" + col].dropna()
    v = v[v.str.strip() != ""]
    c.loc[v.index, col] = v.map(cast)
    if col == "ann_date":
        c.loc[v.index, "ann_source"] = "hand"

sessions = pd.DatetimeIndex(pd.read_parquet(RAW/"wrds"/"index_daily.parquet").dlycaldt).sort_values()
et = pd.to_datetime(c.k8_time, utc=True).dt.tz_convert("America/New_York")
after_close = (c.ann_source == "8k") & (et.dt.hour >= 16)
p = np.where(after_close, sessions.searchsorted(c.ann_date, side="right"), sessions.searchsorted(c.ann_date))
assert (sessions[p[c.ann_date.notna() & ~after_close]] >= c.ann_date[c.ann_date.notna() & ~after_close]).all()
c["day0"] = [sessions[i] if i < len(sessions) else pd.NaT for i in p]
c["after_close_8k"] = after_close.astype(int)

hand_x = c.hand_exclude.fillna("").str.strip()
ok = c.ann_date.between("2005-01-03", "2023-12-31") & (c.planned == 0) & (c.in_conduct == 0) & hand_x.eq("")
c["include"] = np.where(ok, "yes", "no")
c["exclude_reason"] = np.select([hand_x.ne(""), ~c.ann_date.between("2005-01-03", "2023-12-31"), c.planned != 0,
                                 c.in_conduct == 1],
                                ["hand: " + hand_x, "outside 2005-2023", "planned or unknown", "in conduct sample"], "")
c["event_id"] = "C" + c.dismissal_dataset_id.astype(str).str.zfill(5)
c["truncated_20"] = 0
cols = ["event_id", "dismissal_dataset_id", "coname", "ticker", "gvkey", "cik", "co_per_rol", "exec_fullname",
        "departure_code", "interim_coceo", "ann_date", "ann_source", "after_close_8k", "day0", "left_ceo_office",
        "planned", "forced", "forced_rule", "age", "in_conduct", "include", "exclude_reason", "truncated_20", "hand_note"]
out = c[cols].sort_values("day0")
assert out.event_id.is_unique and out[out.include == "yes"].day0.notna().all()
assert out[out.include == "yes"].forced.isin([0, 1]).all() or DRAFT, "kept rows need forced = 0/1 after the check"
out.to_csv(OUT, index=False)
print(f"{'DRAFT ' if DRAFT else ''}comparison list: {len(out)} rows | include {int((out.include == 'yes').sum())} | "
      f"excluded {out[out.include == 'no'].exclude_reason.value_counts().to_dict()} | unreviewed check rows {todo}")
print("kept forced:", out[out.include == "yes"].forced.value_counts(dropna=False).to_dict(),
      "| after-close 8-K moved:", int(out.after_close_8k.sum()))
if not DRAFT:
    print("sha256", OUT.name, hashlib.sha256(OUT.read_bytes()).hexdigest())
