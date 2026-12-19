"""Step 3.0c: press-release / major-wire firm news check (codebook §8 rule 4b, "other sources") for the in-scope events
of firms with >= 4 events (s41 `pr_check`), whose `clean` flag is still undecided.

Scope (user decision 2026-11-26): business news = the 8-K hand-check categories (sales/delivery figures, earnings or
guidance, capital actions, M&A, legal/regulatory problems, investor days, flagship product events with financial
targets); sources = the firm's own releases AND company news from major wires (Reuters, Bloomberg, WSJ, CNBC, AP).

One GDELT GKG query, only over the event windows: articles from those outlets (plus press-release wires and the firms'
newsrooms) whose organisations or URL name the firm, published within +-2 XNYS sessions of day 0 (one extra calendar
day each side for UTC/ET). Each headline gets keyword categories (`cats`) for the hand review; nothing is decided here.
Writes data/interim/firmnews_wire_articles.parquet. Headlines/URLs only (GDELT metadata), no article text.

Usage: python s41b_firmnews_scan.py [--dry]
"""
import re, sys
import pandas as pd
import exchange_calendars as xc
from common import INTERIM

OUTLETS = ["reuters.com", "bloomberg.com", "wsj.com", "cnbc.com", "apnews.com",
           "prnewswire.com", "businesswire.com", "globenewswire.com",
           "tesla.com", "news.microsoft.com", "about.fb.com", "fb.com", "aboutamazon.com", "mcdonalds.com",
           "jpmorganchase.com", "nvidia.com"]
FIRM = {  # ticker -> regex on lower-case V2Organizations / URL
    "TSLA": r"tesla", "META": r"facebook|meta platforms|instagram|whatsapp", "MSFT": r"microsoft",
    "AMZN": r"amazon\b|amazon com|amazon web|whole foods", "MCD": r"mcdonald", "JPM": r"jpmorgan|jp morgan|j p morgan",
    "NVDA": r"nvidia"}
# Keyword tags for the hand review (8-K-type categories). Tags only flag a headline for a look; they decide nothing.
CATS = {
    "earnings_guidance": r"earnings|results|quarter|revenue|profit|guidance|forecast|outlook|q[1-4]\b",
    "sales_deliveries": r"deliver|sales|production|shipments|same.store|traffic",
    "capital": r"buyback|repurchase|dividend|bond|notes offering|stock split|share sale|raise[sd]? \$|capital",
    "mna": r"acqui|merger|deal|takeover|stake|buy[s]? |bid\b|purchase",
    "legal_reg": r"lawsuit|sue[sd]?\b|probe|investigat|ftc|doj|sec\b|antitrust|regulator|fine[sd]?\b|settle|recall|nhtsa|court|ruling|ban",
    "investor_event": r"investor day|ai day|battery day|shareholder meeting|annual meeting|unveil|launch|event",
    "ops_jobs": r"layoff|job cuts|cuts jobs|hiring freeze|plant|factory|price cut|raises prices|cuts prices|restructur",
}

cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions

fl = pd.read_csv(INTERIM/"contamination_flags.csv")
two = pd.read_csv(INTERIM/"two_source_check.csv").set_index("event_id")
ev = fl[(fl.in_scope == 1) & fl.clean.isna() & (fl.pr_check == "to do")].copy()
ev = ev[ev.event_id.map(two.status) != "hand_fail"]
ev["day0"] = pd.to_datetime(ev.day0)
p0 = sessions.searchsorted(ev.day0)
ev["win_lo"], ev["win_hi"] = sessions[p0 - 2], sessions[p0 + 2]
assert (sessions[p0] == ev.day0).all() and set(ev.ticker) <= set(FIRM), set(ev.ticker) - set(FIRM)
days = sorted({d for lo, hi in zip(ev.win_lo, ev.win_hi) for d in pd.date_range(lo - pd.Timedelta(days=1), hi + pd.Timedelta(days=1))})
print(f"events: {len(ev)} | firms: {sorted(ev.ticker.unique())} | GDELT day partitions: {len(days)}")

firm_rx = "|".join(f"(?:{r})" for r in FIRM.values())
outlet_rx = "|".join(re.escape(o) for o in OUTLETS)
sql = f"""
SELECT DATE AS gdelt_datetime, DocumentIdentifier AS url, SourceCommonName AS outlet,
       LOWER(V2Organizations) AS orgs,
       REGEXP_EXTRACT(Extras, r'<PAGE_TITLE>(.*?)</PAGE_TITLE>') AS title
FROM `gdelt-bq.gdeltv2.gkg_partitioned`
WHERE _PARTITIONTIME IN ({", ".join(f"TIMESTAMP('{d.date()}')" for d in days)})
  AND REGEXP_CONTAINS(LOWER(SourceCommonName), r'(?:^|\\.)(?:{outlet_rx})$')
  AND (REGEXP_CONTAINS(LOWER(V2Organizations), r'{firm_rx}') OR REGEXP_CONTAINS(LOWER(DocumentIdentifier), r'{firm_rx}'))"""

if __name__ == "__main__":
    from bq import run
    df = run(sql, "4b firm-news scan (pr_check events, +-2 sessions)", cap_gib=600, dry_only="--dry" in sys.argv)
    if df is None:
        sys.exit(0)
    df["crawl_et"] = pd.to_datetime(df.gdelt_datetime.astype(str), format="%Y%m%d%H%M%S").dt.tz_localize("UTC").dt.tz_convert("America/New_York")
    df["title"] = df.title.fillna("").where(df.title.fillna("") != "", df.url.str.replace(r"[-_/]+", " ", regex=True).str[-120:])
    rows = []
    for e in ev.itertuples():
        rx = FIRM[e.ticker]
        m = df[(df.orgs.fillna("").str.contains(rx) | df.url.str.lower().str.contains(rx))]
        d = m.crawl_et.dt.tz_localize(None)
        # session of publication by the §7.2 rule (GDELT crawl time: an upper bound on publish time)
        pos = sessions.searchsorted(d.dt.normalize())
        after = (d.dt.hour >= 16) & sessions[pos.clip(max=len(sessions) - 1)].isin(d.dt.normalize())
        rel = pos + after.astype(int) - sessions.searchsorted(e.day0)
        m = m.assign(event_id=e.event_id, ticker=e.ticker, day0=e.day0.date(), rel_day=rel)
        rows.append(m[m.rel_day.abs() <= 2])
    out = pd.concat(rows, ignore_index=True).drop(columns=["orgs"])
    out["cats"] = out.title.str.lower().map(lambda t: ";".join(k for k, r in CATS.items() if re.search(r, t)))
    out = out.sort_values(["event_id", "crawl_et"]).drop_duplicates(["event_id", "url"])
    out.to_parquet(INTERIM/"firmnews_wire_articles.parquet", index=False)
    print(f"articles: {len(out)} | events with any: {out.event_id.nunique()} | tagged: {(out.cats != '').sum()}")
    print(out.groupby("event_id").agg(n=("url", "size"), tagged=("cats", lambda s: (s != "").sum())).to_string())
