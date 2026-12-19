"""Match 8-K scan hits (route D3) against Gentry code-4 dismissals (route D1), 2005-2023.

A D3 filing and a Gentry case match if they share a CIK and the filing date is within
60 days of Gentry's reference date. Output shows overlap and what each route adds."""
import re
import pandas as pd
from common import INTERIM

d3 = pd.read_csv(INTERIM/"d3_8k_scan_2005-01-01_2024-01-01.csv", parse_dates=["filingDate"])
d3 = d3[d3.candidate | d3.news_check].copy()
g = pd.read_csv(INTERIM/"gentry_conduct_seeds_all_status.csv", parse_dates=["ref_date"])
g = g[g.ref_date < "2024-01-01"]
# Some Gentry rows have no CIK (e.g. Equinix, Cboe). Fill from the D3 filer whose name starts
# with the same first word and who filed within 60 days of the Gentry date.
first = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower().split()[0]) if str(s).split() else ""
d3["first"] = d3.entity_name.map(first)
for i, r in g[g.cik.isna()].iterrows():
    near = d3[(d3["first"] == first(r.coname)) & ((d3.filingDate - r.ref_date).dt.days.abs() <= 60)]
    if near.cik.nunique() == 1:
        g.loc[i, "cik"] = near.cik.iloc[0]
g = g.dropna(subset=["cik"])
g["cik"] = g.cik.astype(int)

m = d3.merge(g[["dismissal_dataset_id", "cik", "coname", "exec_fullname", "ref_date", "sp500_auto"]], on="cik", how="left")
m["days"] = (m.filingDate - m.ref_date).dt.days.abs()
m = m[m.days.isna() | (m.days <= 60)]
m = m.sort_values("days").drop_duplicates("accessionNumber")
d3 = d3.merge(m[["accessionNumber", "dismissal_dataset_id", "exec_fullname", "ref_date"]], on="accessionNumber", how="left")
d3["in_gentry_code4"] = d3.dismissal_dataset_id.notna()
d3.to_csv(INTERIM/"d3_2005_2023_vs_gentry.csv", index=False)

g_hit = g.dismissal_dataset_id.isin(d3.dismissal_dataset_id)
print("D3 hits 2005-2023:", len(d3), "| keyword:", d3.candidate.sum(), "| abrupt-exit:", d3.news_check.sum())
print("D3 keyword hits also in Gentry code 4:", (d3.candidate & d3.in_gentry_code4).sum(),
      "| keyword hits NOT in Gentry code 4 (new):", (d3.candidate & ~d3.in_gentry_code4).sum())
print("Gentry code-4 cases with a CIK:", len(g), "| found by D3:", g_hit.sum(),
      "| found by D3 among auto S&P 500 members:", (g_hit & (g.sp500_auto == "member")).sum(), "of", (g.sp500_auto == "member").sum())
