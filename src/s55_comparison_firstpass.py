"""Step 4.6: comparison-sample first pass (PHASE4_PLAN 4.6; CODEBOOK §1 T, §5 Parrino rule). Main .venv. No returns.

Input: Gentry S&P 500 CEO departures, codes 1, 2, 3, 5, 6 (data/interim/gentry_comparison_sp500.csv, 782 rows).
  ann_date   announcement: Gentry's date_departure_announced; else the first Gentry-linked 8-K with Item 5.02 (EDGAR
             index, by accession number) filed within [left office - 730, left office + 30] days (Gentry also links
             unrelated 8-Ks). If neither exists, the left-office date stands in and date_check = 1.
  planned    1 if ann_date is >= 183 days before left office, 0 if less; unknown when only the left-office date exists
             (dismissals, code 3, count as 0).
  age        ExecuComp age (by Gentry's co_per_rol) in the departure year, aged forward from the nearest earlier year.
  forced     Parrino first pass. Step 1: Gentry code 3 (dismissed for performance) = forced; another code whose
             notes use forced-out wording is flagged (step1_flag) for the hand check. Step 2: age < 60, reason not
             death (1), illness (2) or another position (6), and not planned = forced (step 3, a convincing
             unrelated reason, is the hand check). Age unknown -> forced unknown.
  in_conduct same firm, the departing CEO's surname in a conduct event's leader, conduct day 0 within
             [ann_date - 365, left office + 30]: dropped from the comparison sample.
  keep       2005-01-03 <= ann_date <= 2023-12-31, planned = 0, not in_conduct (H5's unplanned non-conduct exits).
Outputs: data/interim/comparison_firstpass.csv (all rows), data/interim/comparison_check.csv (rows for the hand check).
Usage (from src/): ../.venv/bin/python s55_comparison_firstpass.py
"""
import re

import numpy as np
import pandas as pd

from common import INTERIM, ROOT

g = pd.read_csv(INTERIM/"gentry_comparison_sp500.csv", parse_dates=["left_ceo_office", "date_departure_announced"])
assert g.dismissal_dataset_id.is_unique and set(g.departure_code) <= {1, 2, 3, 5, 6}
ix = pd.concat([pd.read_parquet(INTERIM/f) for f in ["edgar_8k_index.parquet", "edgar_8k_index_extra.parquet"]])
ix = ix.drop_duplicates("accessionNumber").set_index("accessionNumber")

# Gentry 8-K links -> accession numbers -> filing date in our EDGAR index
acc = lambda s: re.findall(r"/data/\d+/(\d{10})(\d{2})(\d{6})", s or "")
g["k8"] = [[f"{a}-{b}-{c}" for a, b, c in acc(s)] for s in g.eight_ks.fillna("")]
def first_8k(ks, lo):
    """Earliest Gentry-linked 8-K filed within [left office - 730, left office + 30]: (filing date, acceptance time)."""
    f = [(pd.Timestamp(ix.at[k, "filingDate"]), ix.at[k, "acceptanceDateTime"]) for k in ks
         if k in ix.index and ix.at[k, "item_5_02"]]  # Gentry also links unrelated 8-Ks
    f = [x for x in f if lo - pd.Timedelta(days=730) <= x[0] <= lo + pd.Timedelta(days=30)]
    return min(f) if f else (pd.NaT, None)
g["k8_date"], g["k8_time"] = zip(*[first_8k(ks, lo) for ks, lo in zip(g.k8, g.left_ceo_office)])
g["k8_date"] = pd.to_datetime(g.k8_date)
g["ann_date"] = g.date_departure_announced.fillna(g.k8_date)
g["date_check"] = g.ann_date.isna().astype(int)
g["ann_source"] = np.select([g.date_check == 1, g.ann_date == g.date_departure_announced], ["left_office", "gentry"],
                            "8k")
g["ann_date"] = g.ann_date.fillna(g.left_ceo_office)
lead = (g.left_ceo_office - g.ann_date).dt.days
g["planned"] = np.where(g.date_check == 1, np.where(g.departure_code == 3, 0, np.nan), (lead >= 183).astype(float))
g.loc[lead < -30, "planned"] = np.nan  # announced after the exit date: a Gentry placeholder date (e.g. 2015-01-01)

ec = pd.read_parquet(ROOT/"data"/"raw"/"wrds"/"execucomp_comparison.parquet").dropna(subset=["age"])
yr = g.ann_date.dt.year
def age(cpr, y):
    r = ec[(ec.co_per_rol == cpr) & (ec.year <= y)]
    return r.age.iloc[r.year.argmax()] + y - r.year.max() if len(r) else np.nan
g["age"] = [age(c, y) for c, y in zip(g.co_per_rol, yr)]

FORCED_WORDS = (r"forc(?:ed|ing) (?:out|to (?:resign|step down|leave))|ouste?d?\b|\bfired\b|terminat(?:ed|ion)|"
                r"dismiss|pressure|disagree|differences|asked (?:him |her )?to (?:resign|step down|leave)|request of the board|"
                r"without cause|abrupt")
g["step1_flag"] = ((g.departure_code != 3) & g.notes.fillna("").str.contains(FORCED_WORDS, case=False)).astype(int)
step2 = (g.age < 60) & ~g.departure_code.isin([1, 2, 6]) & (g.planned != 1)
g["forced"] = np.where(g.departure_code == 3, 1.0,
              np.where(g.age.isna() | g.planned.isna(), np.nan, step2.astype(float)))
g["forced_rule"] = np.select([g.departure_code == 3, g.forced == 1], ["step1_code3", "step2_age"], "")

ev = pd.read_csv(ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
ev = ev[ev.include.isin(["yes", "pending"])]
surname = (g.exec_fullname.str.split(",").str[0].str.replace(r" (?:Jr\.?|Sr\.?|I{2,3}|IV)$", "", regex=True)
           .str.split().str[-1].str.lower())  # "Indra K. Nooyi, M.P.P.M." -> nooyi
g["in_conduct"] = [int(any((ev.ticker == t) & ev.leader.str.lower().str.contains(s, regex=False) &
                           ev.day0.between(a - pd.Timedelta(days=365), lo + pd.Timedelta(days=30))))
                   for t, s, a, lo in zip(g.ticker, surname, g.ann_date, g.left_ceo_office)]
g["keep"] = (g.ann_date.between("2005-01-03", "2023-12-31") & (g.planned == 0) & (g.in_conduct == 0)).astype(int)

why = {"date_check": g.date_check == 1, "announced after exit date": lead < -30, "planned unknown": g.planned.isna(), "step1 wording, not code 3": g.step1_flag == 1,
       "step2 forced: check step 3": g.forced_rule == "step2_age", "age missing": g.age.isna() & (g.planned == 0),
       "in conduct sample": g.in_conduct == 1, "interim / co-CEO": g.interim_coceo.notna()}
g["check_reason"] = ["; ".join(k for k, m in why.items() if m.iloc[i]) for i in range(len(g))]
cols = ["dismissal_dataset_id", "coname", "ticker", "cik", "gvkey", "co_per_rol", "exec_fullname", "departure_code",
        "interim_coceo", "date_departure_announced", "k8_date", "k8_time", "left_ceo_office", "ann_date", "ann_source",
        "date_check", "planned", "age", "step1_flag", "forced", "forced_rule", "in_conduct", "keep", "check_reason"]
out = g[cols].sort_values(["ann_date", "ticker"])
assert out.dismissal_dataset_id.is_unique
out.to_csv(INTERIM/"comparison_firstpass.csv", index=False)
chk = g[(g.check_reason != "") & g.ann_date.between("2005-01-03", "2023-12-31") & ((g.keep == 1) | g.planned.isna())]
# rows already out as planned (announced >= 6 months ahead) need no check
chk[cols + ["notes"]].assign(hand_planned="", hand_forced="", hand_ann_date="", hand_note="").to_csv(
    INTERIM/"comparison_check.csv", index=False)

print(f"Gentry rows {len(g)} | 2005-2023 {g.ann_date.between('2005-01-03', '2023-12-31').sum()} | "
      f"ann source {g.ann_source.value_counts().to_dict()} | with age {g.age.notna().sum()}")
print("planned:", g.planned.value_counts(dropna=False).to_dict(), "| forced:", g.forced.value_counts(dropna=False).to_dict(),
      "| in_conduct:", g.in_conduct.sum(), "| keep:", g.keep.sum())
print("kept by code:", g[g.keep == 1].departure_code.value_counts().sort_index().to_dict(),
      "| kept forced:", g[g.keep == 1].forced.value_counts(dropna=False).to_dict())
print(f"hand-check rows {len(chk)}:", {k: int((m & g.index.isin(chk.index)).sum()) for k, m in why.items()})
print("in conduct:", g[g.in_conduct == 1][["ticker", "exec_fullname", "ann_date"]].to_string(index=False))
