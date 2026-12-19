"""Step 2.1b: filter Gentry to 2005+, drop code 9, split into conduct seeds / comparison / review.

The xlsx has no `cik` column (the docs list one), so CIK is recovered from the
EDGAR URLs in `eight_ks` (/Archives/edgar/data/<CIK>/...)."""
import re
import pandas as pd
from common import RAW, INTERIM

d = pd.read_excel(RAW/"gentry/CEO Dismissal Dataset Excel 26Nov25.xlsx")
n0 = len(d)
d["ref_date"] = d["date_departure_announced"].fillna(d["left_ceo_office"])
d["ref_date_source"] = d["date_departure_announced"].notna().map({True: "announced", False: "left_office"})


def ciks(s):
    found = sorted(set(re.findall(r"/edgar/data/(\d+)/", str(s))), key=int)
    return found


d["cik_list"] = d["eight_ks"].map(ciks)
d["cik"] = d["cik_list"].map(lambda l: l[0] if len(l) == 1 else None)
d["cik_ambiguous"] = d["cik_list"].map(len) > 1

steps = [("all rows", len(d))]
d = d[d["departure_code"] != 9]; steps.append(("drop code 9 (Execucomp error)", len(d)))
d = d[d["ref_date"] >= "2005-01-03"]; steps.append(("ref_date >= 2005-01-03", len(d)))

code = d["departure_code"]
conduct = d[code == 4]
comparison = d[code.isin([1, 2, 3, 5, 6])]
review = d[code.isin([7, 8]) | code.isna()]

cols = ["dismissal_dataset_id", "coname", "gvkey", "cik", "cik_ambiguous", "fyear", "co_per_rol",
        "exec_fullname", "departure_code", "ceo_dismissal", "interim_coceo", "left_ceo_office",
        "date_departure_announced", "ref_date", "ref_date_source", "notes", "sources", "eight_ks"]
for name, df in [("gentry_conduct_seeds", conduct), ("gentry_comparison", comparison), ("gentry_review", review)]:
    df[cols].to_csv(INTERIM/f"{name}.csv", index=False)

print("\n".join(f"{a:35s} {b:6d}" for a, b in steps))
print(f"conduct seeds (code 4)            {len(conduct):6d}")
print(f"comparison (codes 1,2,3,5,6)      {len(comparison):6d}")
print(f"review (codes 7, 8, missing)      {len(review):6d}")
print("CIK found / ambiguous / missing:",
      d["cik"].notna().sum(), d["cik_ambiguous"].sum(), (d["cik"].isna() & ~d["cik_ambiguous"]).sum())
print("announce date present:", d["date_departure_announced"].notna().mean().round(3))
print("by year (conduct):", conduct["ref_date"].dt.year.value_counts().sort_index().to_dict())
