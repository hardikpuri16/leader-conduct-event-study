"""Step 3.0b: +-1 trading-day check of day 0 from publishers' own publish times (user request 2026-11-26).

GDELT stamps an article when it crawls it, which can trail the real publish time by hours, so a D2 day 0 can sit one day
late. For each kept event (two_source_check status != hand_fail) this reads the publish time from the article page's
metadata (article:published_time, JSON-LD datePublished, ...) for the dating article and for the earliest on-topic article
of up to MAX_OUTLETS other outlets in [day0-3, day0+1] (pm1_candidates.parquet, written by s40b). Metadata only: one GET
per URL, 1 s apart, nothing but the publish time and the page title is kept. Results are cached in pubtime_cache.csv,
so a rerun only fetches new URLs.

A publish time counts when it has a time zone, is no later than GDELT's crawl time + 60 min (otherwise it is an update
time or a wrong zone) and no earlier than day0 - 10 days (otherwise an old article re-crawled). The earliest valid one
gives an implied day 0 under §7.2; `shift_td` = implied - current, in XNYS trading days.
Writes data/interim/date_pm1_check.csv. No prices involved.

Usage: python s40c_date_pm1.py [--no-fetch]
"""
import csv, html, re, sys, time
import pandas as pd
import requests
import exchange_calendars as xc
from common import INTERIM

NY = "America/New_York"
MAX_OUTLETS = 8
UA = {"User-Agent": "Mozilla/5.0 (compatible; academic research; publish-time metadata check)"}
CACHE = INTERIM/"pubtime_cache.csv"
SKIP = ("sec.gov",)  # filings are dated by EDGAR acceptance time already
AGGREGATORS = ("biztoc", "msn.com", "yahoo.com", "marketscreener", "newsbreak", "flipboard", "inkl.com", "headtopics",
               "newsnow", "ground.news")  # as in s40b: their pages show fetch-time or syndication dates
PAT = [("og_pub", r'property="article:published_time"\s+content="([^"]+)"'),
       ("og_pub", r'content="([^"]+)"\s+property="article:published_time"'),
       ("ld_pub", r'"datePublished"\s*:\s*"([^"]+)"'),
       ("meta_date", r'name="(?:pubdate|publishdate|publish-date|date|DC\.date\.issued|parsely-pub-date|sailthru\.date)"\s+content="([^"]+)"'),
       ("itemprop", r'itemprop="datePublished"\s+content="([^"]+)"'),
       ("time_tag", r'<time[^>]+datetime="([^"]+)"')]

cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions


def day0_of(ts_et):  # §7.2, as in s40
    d = ts_et.tz_localize(None).normalize()
    if d in sessions and ts_et.hour * 60 + ts_et.minute >= 16 * 60:
        return sessions[sessions.searchsorted(d) + 1]
    return sessions[sessions.searchsorted(d)]


def tdiff(a, b):
    return int(sessions.searchsorted(pd.Timestamp(a)) - sessions.searchsorted(pd.Timestamp(b)))


def gdelt_et(x):
    return pd.Timestamp(str(int(x)), tz="UTC").tz_convert(NY) if pd.notna(x) else pd.NaT


def parse_pub(raw):
    """-> (Timestamp in ET or None, kind): kind = ok / no_tz / unparsed."""
    try:
        ts = pd.Timestamp(raw)
    except (ValueError, TypeError):
        return None, "unparsed"
    if ts.tzinfo is None:
        return None, "no_tz"
    if (ts.hour, ts.minute, ts.second) == (0, 0, 0):  # a date stored as local midnight, not a time
        return None, "midnight"
    return ts.tz_convert(NY), "ok"


def fetch(url):
    try:
        r = requests.get(url, headers=UA, timeout=20, stream=True)
        raw = r.raw.read(600_000, decode_content=True).decode("utf-8", "ignore")
        r.close()
        if r.status_code >= 400:
            return dict(http=r.status_code, pub_raw="", how="", title="")
        how, d = next(((k, m.group(1)) for k, p in PAT for m in [re.search(p, raw, re.I)] if m), ("", ""))
        t = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I)
        return dict(http=r.status_code, pub_raw=d, how=how, title=html.unescape(t.group(1).strip())[:150] if t else "")
    except Exception as ex:  # network errors are recorded, not fatal
        return dict(http=f"ERR {type(ex).__name__}", pub_raw="", how="", title="")


# --- URLs to check ------------------------------------------------------------------------------------------------------
two = pd.read_csv(INTERIM/"two_source_check.csv")
ev = pd.read_csv(INTERIM/"event_dates_firstpass.csv").set_index("event_id").loc[two[two.status != "hand_fail"].event_id]
cand = pd.read_parquet(INTERIM/"pm1_candidates.parquet")
cand = cand[cand.event_id.isin(ev.index)]
pick = (cand.sort_values(["gdelt_datetime", "url"]).groupby(["event_id", "outlet"], as_index=False).first()
        .sort_values(["gdelt_datetime", "url"]).groupby("event_id").head(MAX_OUTLETS))
pick = pick.assign(crawl_et=pick.gdelt_datetime.map(gdelt_et), role="other")[["event_id", "url", "outlet", "title", "crawl_et", "role"]]
dating = [dict(event_id=i, url=e.source_url, outlet=re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", e.source_url), title=e.first_headline,
               crawl_et=pd.Timestamp(e.report_time_et, tz=NY) if isinstance(e.report_time_et, str) and e.dated_by.startswith("D2") else pd.NaT,
               role="dating") for i, e in ev.iterrows() if isinstance(e.source_url, str) and e.source_url.startswith("http")]
urls = pd.concat([pd.DataFrame(dating), pick], ignore_index=True)
urls = urls[~urls.outlet.str.contains("|".join(SKIP + AGGREGATORS))].drop_duplicates(["event_id", "url"])

# --- fetch (cached) -----------------------------------------------------------------------------------------------------
cache = pd.read_csv(CACHE, dtype=str).fillna("") if CACHE.exists() else pd.DataFrame(columns=["url", "http", "pub_raw", "how", "title"])
todo = sorted(set(urls.url) - set(cache.url))
print(f"events: {len(ev)} | with URLs: {urls.event_id.nunique()} | URLs: {urls.url.nunique()} | to fetch: {len(todo)}", flush=True)
if todo and "--no-fetch" not in sys.argv:
    new = not CACHE.exists()
    with open(CACHE, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["url", "http", "pub_raw", "how", "title"])
        if new:
            w.writeheader()
        for k, u in enumerate(todo):
            w.writerow(dict(url=u, **fetch(u))); f.flush()
            if k % 50 == 0:
                print(f"  fetched {k}/{len(todo)}", flush=True)
            time.sleep(1)
    cache = pd.read_csv(CACHE, dtype=str).fillna("")

# --- evaluate -----------------------------------------------------------------------------------------------------------
u = urls.merge(cache.drop_duplicates("url").rename(columns={"title": "page_title"}), on="url", how="left")
p = u.pub_raw.fillna("").map(parse_pub)
u["pub_et"], u["kind"] = p.str[0], p.str[1]
d0 = u.event_id.map(lambda i: pd.Timestamp(ev.at[i, "day0"]))
u.loc[u.pub_raw.fillna("") == "", "kind"] = "none"
late = u.kind.eq("ok") & u.crawl_et.notna() & (pd.to_datetime(u.pub_et, utc=True) > pd.to_datetime(u.crawl_et, utc=True) + pd.Timedelta(minutes=60))
old = u.kind.eq("ok") & (pd.to_datetime(u.pub_et, utc=True).dt.tz_convert(NY).dt.tz_localize(None) < d0 - pd.Timedelta(days=10))
u.loc[late, "kind"], u.loc[old, "kind"] = "after_crawl", "too_old"
u["implied_day0"] = [day0_of(t) if k == "ok" else pd.NaT for t, k in zip(u.pub_et, u.kind)]
u.to_csv(INTERIM/"date_pm1_urls.csv", index=False)

rows = []
for i, e in ev.iterrows():
    g = u[(u.event_id == i) & (u.kind == "ok")].sort_values("pub_et")
    r = dict(event_id=i, case_id=e.case_id, stage_hint=e.stage_hint, route=re.match(r"^(D1|D2E|D2|D3|D5|HAND|hand)", e.dated_by).group(1),
             day0=e.day0, time_known=e.time_known, report_time_et=e.report_time_et, n_urls=(u.event_id == i).sum(), n_valid=len(g))
    if len(g):
        f = g.iloc[0]
        r.update(earliest_pub_et=f.pub_et.strftime("%Y-%m-%d %H:%M"), earliest_outlet=f.outlet, earliest_role=f.role,
                 earliest_url=f.url, earliest_title=f.page_title, implied_day0=f.implied_day0.date(),
                 shift_td=tdiff(f.implied_day0, e.day0), n_valid_on_implied=(g.implied_day0 == f.implied_day0).sum())
        dg = g[g.role == "dating"]
        if len(dg) and pd.notna(dg.iloc[0].crawl_et):
            r["dating_crawl_lag_min"] = round((dg.iloc[0].crawl_et - dg.iloc[0].pub_et).total_seconds() / 60)
    rows.append(r)
out = pd.DataFrame(rows).reindex(columns=[
    "event_id", "case_id", "stage_hint", "route", "day0", "time_known", "report_time_et", "n_urls", "n_valid",
    "earliest_pub_et", "earliest_outlet", "earliest_role", "earliest_url", "earliest_title", "implied_day0", "shift_td",
    "n_valid_on_implied", "dating_crawl_lag_min"])
# A publish time can only show that day 0 is too late (an earlier report exists); items timed after day 0 say nothing.
# Later stages: on-topic articles about the earlier stages of the same case predate them by construction.
out["verdict"] = [("unresolved" if pd.isna(s) else "confirmed" if s == 0 else "no_earlier_found" if s > 0 else
                   f"earlier_{-int(s)}" + ("" if st == "FIRST_REPORT" else " (later stage: check the topic)"))
                  for s, st in zip(out.shift_td, out.stage_hint)]
# GDELT crawl time 16:00-17:59 ET on a session day: a publish time before 16:00 would make day 0 one session earlier.
rt = pd.to_datetime(out.report_time_et)
out["near_close"] = (out.route.isin(["D2", "D2E"]) & rt.dt.hour.isin([16, 17]) & rt.dt.normalize().isin(sessions)).astype(int)
# Hand findings 2026-11-26 (web search + publish-time metadata; headlines and metadata only): event_id -> (verdict,
# new day 0 or "", basis). The 6 moves were approved and applied in s40 REVIEWED on 2026-11-26.
MANUAL = {
    "E038": ("moved (earlier_2), applied 2026-11-26", "2015-03-17", "Fortune 2015-03-16 17:26 ET (after close), BuzzFeed 03-16 23:54 ET report the Race "
             "Together launch; GDELT dated the 03-18 'defends after backlash' story. An earlier 03-16 item would make it 03-16."),
    "E061": ("moved (earlier_1), applied 2026-11-26", "2017-11-21", "THR investigation stamped 2017-11-21 12:29 (07:29 ET if UTC, 15:29 ET if Pacific); "
             "Bloomberg cites THR by 16:30 crawl. Before the close either way."),
    "E062": ("confirmed", "", "PR Newswire shows 'Jan 25, 2018, 04:08 ET' but every outlet is crawled from 16:30 and the 8-K is "
             "16:21: a 12-hour display error (16:08 ET)."),
    "E078": ("moved (earlier_1), applied 2026-11-26", "2018-10-25", "CNBC's story on Pichai's memo responding to the NYT Rubin piece is 2018-10-25 15:42 ET, so "
             "the NYT report was out during trading on 10-25 (NYT page blocks fetches)."),
    "E103": ("confirmed", "", "the earlier meaww item is about Epstein ties, not the board-relationship stage; AppleInsider "
             "Sun 2021-05-16 19:33 ET."),
    "E108": ("confirmed", "", "Daily Beast 2021-10-26 17:08 ET, NBC 19:38 ET (after close); Business Insider original not read."),
    "E121": ("confirmed", "", "Bloomberg Law 2022-06-16 10:43 ET, Fortune 11:58 ET (during trading)."),
    "E129": ("confirmed", "", "8-K 2023-02-07 06:45 ET; Dow Jones (MarketScreener) same day."),
    "E139": ("confirmed", "", "post on Wed 2023-11-15 night (Media Matters 19:39 ET), after the close."),
    "E140": ("moved (earlier_1), applied 2026-11-26", "2023-12-12", "O'Keefe released the Krishna video Mon 2023-12-11 evening; Denver Gazette 2023-12-12 "
             "13:17 ET (during trading); Bloomberg Law 17:08 ET."),
    "E149": ("confirmed", "", "ProtoThema 2024-12-20 09:47 ET, Al Jazeera 14:57 ET: the post was out before 09:47."),
    "E155": ("moved (later_1), applied 2026-11-26", "2025-02-21", "Musk's CPAC appearance was Thursday evening; first coverage PBS 2025-02-20 18:38 ET, "
             "Salon 20:14 ET (after close)."),
    "E163": ("moved (earlier_1), applied 2026-11-26", "2025-09-03", "Tyson statement late 2025-09-02; Bloomberg Law 2025-09-03 10:18 ET, TT News 10:38 ET."),
    "E177": ("confirmed", "", "earlier items are about the 10-29 spy-plot report (E176), not the 11-08 admission."),
    "E178": ("confirmed", "", "earlier items are about earlier stages, not the 11-11 second-affair report."),
    "E179": ("confirmed", "", "earlier items are about earlier stages, not the 11-12 resignation."),
}
out["manual_verdict"] = out.event_id.map(lambda i: MANUAL.get(i, ("", "", ""))[0])
out["manual_day0"] = out.event_id.map(lambda i: MANUAL.get(i, ("", "", ""))[1])
out["manual_basis"] = out.event_id.map(lambda i: MANUAL.get(i, ("", "", ""))[2])
assert set(MANUAL) <= set(out.event_id)
out.to_csv(INTERIM/"date_pm1_check.csv", index=False)
assert out.event_id.is_unique and len(out) == len(ev)
print(u.kind.value_counts().to_string())
print(pd.crosstab(out.route, out.verdict).to_string())
print("near the close (GDELT crawl 16:00-17:59 ET):", out.near_close.sum())
print("dating-article crawl lag (min):", out.dating_crawl_lag_min.describe().round(0).to_dict())
