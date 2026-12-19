"""Phase 6 step 6.2 first pass: screening worksheet for the personal-shock candidates (CODEBOOK §1.3). No returns.

For each row of p_candidates_raw.csv (s64): CIK, proposed day 0 (§7.2), in-period flag, S&P 500 member on day 0 (fallback
membership file, as in Phase 2; CRSP confirms in step 6.3), core vs extended leader, and a story key (CIK + surname) to
group rows of one shock story. P2 rows are dated from the 8-K acceptance time, an upper bound on announcement time
(the press release often comes first). Other routes give a day only (time_known = 0).
Output: data/interim/p_screen_firstpass.csv. Usage (from src/): ../.venv/bin/python s65_p_screen.py
"""
import gzip
import re

import pandas as pd
import exchange_calendars as xc

import p_lock_check  # noqa: F401
from common import INTERIM, RAW

cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions


def day0(ts_et=None, day=None):
    """Copy of s40_event_dates.day0 (importing s40 runs its whole first pass)."""
    if ts_et is not None:
        d = ts_et.tz_localize(None).normalize()
        if d in sessions and ts_et.hour * 60 + ts_et.minute >= 16 * 60:
            return sessions[sessions.searchsorted(d) + 1]
        return sessions[sessions.searchsorted(d)]
    return sessions[sessions.searchsorted(pd.Timestamp(day).normalize())]


c = pd.read_csv(INTERIM/"p_candidates_raw.csv")
iv = pd.read_csv(INTERIM/"sp500_intervals_cik.csv").dropna(subset=["cik"])
iv["cik"] = iv.cik.astype(int)
iv["end_date"] = iv.end_date.fillna("2099-12-31")
h = pd.read_csv(INTERIM/"p2_8k_hits.csv").set_index("cand_id")
p1 = pd.read_csv(INTERIM/"p1_gentry_seeds.csv").set_index("cand_id")
p3 = pd.read_csv(INTERIM/"p3_wikidata_deaths.csv").set_index("cand_id")
tick_cik = iv.drop_duplicates("ticker", keep="last").set_index("ticker").cik

cik = pd.Series(index=c.index, dtype="float")
for src, s in [("P2", h.cik), ("P1", p1.cik), ("P3", p3.cik)]:
    m = c.route == src
    cik[m] = c.loc[m, "cand_id"].map(s)
m = cik.isna()
cik[m] = c.loc[m, "ticker"].map(tick_cik)
# Tickers that left the list or changed before the fallback file resolved a CIK; CRSP names in s65a confirm them.
HAND_CIK = {"PGN": 1094093, "BRK": 1067983, "HCBK": 921847, "TRV": 86312, "CBS": 813828, "SIG": 832988,
            "MTB": 36270, "ACN": 1467373, "CNC": 1071739, "EXC": 1109357}
m = cik.isna()
cik[m] = c.loc[m, "ticker"].map(HAND_CIK)
c.insert(3, "cik", cik.astype("Int64"))

c["acceptance_et"] = c.cand_id.map(h.acceptanceDateTime)
c["acceptance_et"] = pd.to_datetime(c.acceptance_et, utc=True).dt.tz_convert("America/New_York")
c["time_known"] = c.acceptance_et.notna().astype(int)
c["day0"] = [day0(ts_et=t) if pd.notna(t) else day0(day=d) for t, d in zip(c.acceptance_et, c.date_hint)]
c["acceptance_et"] = c.acceptance_et.dt.strftime("%Y-%m-%d %H:%M")
DATE = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})")


def text_date(acc, filed):
    """Earliest 'Month D, YYYY' in the 8-K within 10 days before filing: a hint for the press-release or event date."""
    f = RAW/"edgar/text_5_02"/f"{acc}.txt.gz"
    if not f.exists():
        return None
    ds = pd.to_datetime([" ".join(m) for m in DATE.findall(gzip.decompress(f.read_bytes()).decode("utf-8", "replace"))],
                        format="%B %d %Y", errors="coerce")
    ds = [d for d in ds if pd.notna(d) and filed - pd.Timedelta(days=10) <= d <= filed]
    return min(ds).date() if ds else None


c["text_date"] = [text_date(cid[3:], pd.Timestamp(d)) if r == "P2" else None
                  for cid, r, d in zip(c.cand_id, c.route, c.date_hint)]
c["in_period"] = ((c.day0 >= "2005-01-03") & (c.day0 <= "2025-12-31")).astype(int)


def member(k, d):
    if pd.isna(k):
        return pd.NA
    r = iv[iv.cik == k]
    return int(((r.start_date <= d.strftime("%Y-%m-%d")) & (r.end_date >= d.strftime("%Y-%m-%d"))).any())


c["sp500_fallback"] = [member(k, d) for k, d in zip(c.cik, c.day0)]
crsp = INTERIM.parent/"raw/wrds/p_member.csv"  # from s65a (CRSP); preferred when present, as in Phase 3
if crsp.exists():
    c = c.merge(pd.read_csv(crsp, dtype={"gvkey": str, "permno": str}), on="cand_id", how="left")
    c["sp500_day0"] = c.sp500_crsp.fillna(c.sp500_fallback)
else:
    c["sp500_day0"] = c.sp500_fallback
c["core"] = c.role_hint.isin(["ceo", "chair", "founder_in_role"]).astype(int)
c["surname"] = c.person.fillna("").str.replace(r"\(.*?\)|,.*|\b(Jr|Sr|II|III)\b\.?|\?", "", regex=True).str.split().str[-1]
c["story_key"] = c.cik.astype(str) + "_" + c.surname.str.lower()
c["day0"] = c.day0.dt.date
c = c.sort_values(["story_key", "day0", "cand_id"])
c.to_csv(INTERIM/"p_screen_firstpass.csv", index=False)

assert c.cand_id.is_unique and len(c) == len(pd.read_csv(INTERIM/"p_candidates_raw.csv"))
print(len(c), "rows;", c.cik.isna().sum(), "no CIK;", (c.in_period == 0).sum(), "out of period;",
      (c.sp500_day0 == 0).sum(), "not S&P 500 on day 0;", c.story_key.nunique(), "story keys")
ok = c[(c.in_period == 1) & (c.sp500_day0 == 1)]
print("in period and S&P 500:", len(ok), "rows,", ok.story_key.nunique(), "stories; core:",
      ok[ok.core == 1].story_key.nunique(), "| by route", ok.route.value_counts().to_dict())
