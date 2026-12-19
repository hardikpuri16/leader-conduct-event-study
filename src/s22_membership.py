"""Step 2.2b: S&P 500 membership intervals (2005+) with CIKs, then filter Gentry to S&P 500 members.

Fallback until CRSP: fja05680 ticker intervals; CIK from (1) pitindex current roster,
(2) SEC current ticker map if the company name agrees, (3) exact normalized-name match
in SEC's historical name file. Anything else goes to a manual-review list."""
import json, re
import pandas as pd
from common import RAW, INTERIM

SUFFIX = r"\b(THE|INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|COS|COMPANIES|LTD|LIMITED|PLC|LLC|LP|HOLDINGS?|GROUP|NV|SA|AG|DE|NEW|CLASS [AB]|CL [AB])\b"


def norm(s):
    s = str(s).upper().replace("&", " AND ")
    s = re.sub(r"\(.*?\)|/[A-Z]{2}/?$", " ", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = re.sub(SUFFIX, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def similar(a, b):
    a, b = set(norm(a).split()), set(norm(b).split())
    return bool(a and b) and len(a & b) / min(len(a), len(b)) >= 0.5


# --- membership intervals --------------------------------------------------
iv = pd.read_csv(RAW/"sp500/fja05680/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
iv = iv[iv.end_date.isna() | (iv.end_date >= "2005-01-03")].reset_index(drop=True)
iv["n_intervals_ticker"] = iv.groupby("ticker").ticker.transform("size")

cur = pd.read_csv(RAW/"sp500/pitindex/sp500_current.csv", dtype={"cik": str})
chg = pd.read_csv(RAW/"sp500/pitindex/sp500_changes.csv")
names = chg.dropna(subset=["name"]).drop_duplicates("ticker", keep="last").set_index("ticker").name.to_dict()
# Wikipedia "Historical components of the S&P 500" changes table: names of added/removed firms
import io
wk = pd.read_html(io.StringIO(json.load(open(RAW/"sp500/wikipedia_sp500_historical_components.json"))["parse"]["text"]))[0]
wk.columns = ["date", "add_t", "add_n", "rem_t", "rem_n", "reason", "refs"]
for t_col, n_col in [("add_t", "add_n"), ("rem_t", "rem_n")]:
    for t, n in wk[[t_col, n_col]].dropna().itertuples(index=False):
        names.setdefault(str(t).strip(), str(n).strip())
names.update(cur.set_index("ticker").name.to_dict())

sec = pd.DataFrame(json.load(open(RAW/"sec/company_tickers.json")).values())
sec_t = sec.set_index("ticker")[["cik_str", "title"]].to_dict("index")

hist = {}
for line in open(RAW/"sec/cik-lookup-data.txt", encoding="latin1"):
    m = re.match(r"(.*):(\d{10}):\s*$", line)
    if m:
        hist.setdefault(norm(m.group(1)), set()).add(int(m.group(2)))

cur_cik = cur.set_index("ticker").cik.astype(int).to_dict()
rows = []
for r in iv.itertuples():
    name, cik, how = names.get(r.ticker), None, None
    is_current = pd.isna(r.end_date)
    if r.ticker in cur_cik and (is_current or r.n_intervals_ticker == 1):
        cik, how = cur_cik[r.ticker], "pitindex_current"
    elif r.ticker in sec_t and name and similar(name, sec_t[r.ticker]["title"]):
        cik, how = sec_t[r.ticker]["cik_str"], "sec_ticker+name"
    elif name and len(hist.get(norm(name), ())) == 1:
        cik, how = next(iter(hist[norm(name)])), "sec_hist_name"
    rows.append({**r._asdict(), "name": name, "cik": cik, "cik_source": how})
m = pd.DataFrame(rows).drop(columns="Index")
m["cik"] = m["cik"].astype("Int64")
m.to_csv(INTERIM/"sp500_intervals_cik.csv", index=False)
m[m.cik.isna()].to_csv(INTERIM/"sp500_intervals_cik_UNRESOLVED.csv", index=False)
print("intervals:", len(m), "| CIK by source:", m.cik_source.value_counts(dropna=False).to_dict())

# --- filter Gentry -----------------------------------------------------------
def gentry(name):
    g = pd.read_csv(INTERIM/f"{name}.csv", parse_dates=["ref_date", "left_ceo_office", "date_departure_announced"])
    # propagate CIK within gvkey (CIK is missing on rows without 8-K links)
    by_gv = g.dropna(subset=["cik"]).groupby("gvkey").cik.agg(lambda s: s.mode().iloc[0])
    g["cik"] = g["cik"].fillna(g.gvkey.map(by_gv))
    return g


all_g = pd.concat([pd.read_csv(INTERIM/f"{n}.csv") for n in ["gentry_conduct_seeds", "gentry_comparison", "gentry_review"]])
gv_cik = all_g.dropna(subset=["cik"]).groupby("gvkey").cik.agg(lambda s: s.mode().iloc[0])

mm = m.dropna(subset=["cik"])
for name in ["gentry_conduct_seeds", "gentry_comparison"]:
    g = pd.read_csv(INTERIM/f"{name}.csv", parse_dates=["ref_date", "left_ceo_office", "date_departure_announced"])
    g["cik"] = g["cik"].fillna(g.gvkey.map(gv_cik))
    j = g.reset_index().merge(mm[["cik", "ticker", "start_date", "end_date"]], on="cik", how="left")
    j["member"] = (j.ref_date >= j.start_date) & (j.end_date.isna() | (j.ref_date <= j.end_date))
    hit = j[j.member].drop_duplicates("index")
    # name fallback for rows with no CIK: same normalized name as an interval, date inside it
    nocik = g[g.cik.isna()].reset_index()
    nocik["nn"] = nocik.coname.map(norm)
    mn = m.assign(nn=m.name.map(norm))
    k = nocik.merge(mn[["nn", "ticker", "start_date", "end_date"]], on="nn")
    k = k[(k.ref_date >= k.start_date) & (k.end_date.isna() | (k.ref_date <= k.end_date))].drop_duplicates("index")
    k["member_source"] = "name_match"
    hit = pd.concat([hit.assign(member_source="cik"), k]).drop(columns=["member", "nn"], errors="ignore")
    hit.drop(columns="index").to_csv(INTERIM/f"{name}_sp500.csv", index=False)
    print(f"{name}: {len(g)} S&P 1500 rows -> {len(hit)} S&P 500 members on ref_date "
          f"(cik: {(hit.member_source=='cik').sum()}, name: {(hit.member_source=='name_match').sum()}); "
          f"rows still without CIK: {g.cik.isna().sum()}")

# --- conduct seeds: keep ALL code-4 rows with a membership status --------------
# The ticker->CIK map is incomplete (~25% of intervals unresolved), so a row that
# fails the automatic check is "unknown", not dropped. Membership of every conduct
# candidate is verified by hand in step 2.6 (or by CRSP when WRDS is ready).
seeds = pd.read_csv(INTERIM/"gentry_conduct_seeds.csv", parse_dates=["ref_date"])
seeds["cik"] = seeds["cik"].fillna(seeds.gvkey.map(gv_cik))
auto = pd.read_csv(INTERIM/"gentry_conduct_seeds_sp500.csv")
seeds["sp500_auto"] = seeds.dismissal_dataset_id.isin(auto.dismissal_dataset_id).map({True: "member", False: "unknown"})
seeds = seeds.merge(auto[["dismissal_dataset_id", "ticker"]], on="dismissal_dataset_id", how="left")
seeds.to_csv(INTERIM/"gentry_conduct_seeds_all_status.csv", index=False)
print("conduct seeds with status:", seeds.sp500_auto.value_counts().to_dict())
