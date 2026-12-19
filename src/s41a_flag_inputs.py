"""Step 2.7 inputs: extra 8-K filings and FOMC dates for the contamination flags (s41).

1. SEC submissions API (sec.gov User-Agent, <= 8 requests/second, metadata only):
   - firms whose event-date CIK is not in data/interim/edgar_8k_index.parquet (EXTRA_CIK below);
   - a refresh of firms with an event after the index was built (filings after 2026-11-10).
   Output: data/interim/edgar_8k_index_extra.parquet (same columns as the step 2.4 index).
2. FOMC meeting dates from federalreserve.gov (calendar page 2021+, historical pages 2005-2020).
   Output: data/interim/macro_dates.csv (date, kind, label, source).
   CPI and Employment Situation dates: NOT fetched. bls.gov returns 403 "Access Denied" to automated
   requests (tested 2026-11-13); per the project rule we stop and ask the user before using another source.
"""
import datetime as dt
import gzip, json, re, time
import pandas as pd
import requests
from common import RAW, INTERIM, SecSession, log_download

# ---------- 1. SEC ----------
# CIKs looked up by name in SEC's cik-lookup-data.txt; each is checked after the fetch (entity name, 8-Ks near the event).
EXTRA_CIK = {
    1011006: "Yahoo! Inc. / Altaba (AABA)", 4281: "Arconic Inc., formerly Alcoa (ARNC)",
    1054374: "Broadcom Corp (BRCM)", 813828: "CBS Corp / ViacomCBS (CBS, VIAC)",
    51644: "Interpublic Group (IPG)", 1065865: "Janus Capital Group (JNS)", 885639: "Kohl's (KSS)",
    701985: "L Brands (LB)", 69499: "Mylan Inc. (MYL)", 865436: "Whole Foods Market (WFM)",
    1001039: "Walt Disney Co before the 2019 Fox deal (DIS)", 1308161: "Twenty-First Century Fox (FOXA)",
    40730: "General Motors Corp, old GM (GM)", 1288776: "Google Inc. (GOOGL)", 23082: "Computer Sciences Corp (DXC)",
}
REFRESH_AFTER = "2026-11-04"   # firms with an event on/after this date get fresh filings
TODAY = dt.date.today().isoformat()
KEEP = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument"]
ITEMS = ["5.02", "2.02", "1.01", "2.01", "4.02", "7.01", "8.01"]
sub = RAW/"edgar/submissions"
s = SecSession(rate=8)


def fetch(name, fresh=False):
    """Cached like step 2.4; fresh=True saves a dated copy instead of reusing the cache."""
    path = sub/(name.replace(".json", f"_{TODAY}.json") + ".gz" if fresh else name + ".gz")
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    url = f"https://data.sec.gov/submissions/{name}"
    r = s.get(url)
    if r is None:
        return None
    path.write_bytes(gzip.compress(r.content))
    log_download(path, url, "step 2.7 contamination flags (gzipped)")
    return r.json()


def filings(cik, fresh=False):
    main = fetch(f"CIK{cik:010d}.json", fresh)
    if main is None:
        print("not found:", cik); return pd.DataFrame()
    blocks = [main["filings"]["recent"]] + ([] if fresh else [fetch(f["name"]) for f in main["filings"].get("files", [])])
    out = []
    for b in filter(None, blocks):
        df = pd.DataFrame({k: b.get(k, []) for k in KEEP})
        df = df[df.form.isin(["8-K", "8-K/A"]) & (df.filingDate >= "2004-12-01")]
        df.insert(0, "cik", cik); df.insert(1, "entity_name", main.get("name"))
        out.append(df)
    print(cik, main.get("name"), "| former:", [f["name"] for f in main.get("formerNames", [])][:4], flush=True)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


ev = pd.read_csv(INTERIM/"event_dates_list.csv")
iv = pd.read_csv(INTERIM/"sp500_intervals_cik.csv").dropna(subset=["cik"])
tk_cik = iv.groupby("ticker").cik.first().astype(int)
refresh = sorted({int(tk_cik[t]) for t in ev[ev.day0 >= REFRESH_AFTER].ticker if t in tk_cik})

parts = [filings(c) for c in EXTRA_CIK] + [filings(c, fresh=True) for c in refresh]
extra = pd.concat(parts, ignore_index=True).drop_duplicates("accessionNumber")
extra["items"] = extra["items"].fillna("")
for it in ITEMS:
    extra["item_" + it.replace(".", "_")] = extra["items"].str.split(",").map(lambda l: it in [x.strip() for x in l])
extra["source"] = extra.cik.map(lambda c: "refresh " + TODAY if c in refresh else "extra CIK")
extra.to_parquet(INTERIM/"edgar_8k_index_extra.parquet", index=False)
print("extra 8-K rows:", len(extra), "| refreshed CIKs:", refresh,
      "| latest refreshed filing:", extra[extra.cik.isin(refresh)].filingDate.max())

# ---------- 2. FOMC ----------
FED = RAW/"fed"
FED.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "leader-event-study (research)"}   # not the EDGAR UA (sec.gov only)
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def fed_page(name):
    path, url = FED/name, f"https://www.federalreserve.gov/monetarypolicy/{name}"
    if not path.exists() or path.stat().st_size < 20000:
        r = requests.get(url, headers=UA, timeout=60); r.raise_for_status()
        path.write_bytes(r.content); log_download(path, url, "step 2.7 FOMC dates")
        time.sleep(1.0)
    return path.read_text(errors="ignore"), url


rows = []
# Historical pages: headings such as "January 31-February 1 Meeting - 2006", "March 15 (unscheduled) Meeting - 2020",
# "January 21 Conference Call - 2008", "March 19 (notation vote) - 2020".
for y in range(2005, 2021):
    html, url = fed_page(f"fomchistorical{y}.htm")
    for h in re.findall(r"<h5[^>]*>([^<]+)</h5>", html):
        h = " ".join(h.split())
        m = re.match(r"([\w/]+) (\d+)(?:-(?:(\w+) )?(\d+))? (.*?)- (\d{4})$", h)
        if not m:
            continue
        mon1, d1, mon2, d2, what, yr = m.groups()
        # end month: "January 31-February 1" -> February; "April/May 30-1", "Jan/Feb 31-1" -> the part after "/"
        end_mon = next((k for k in MONTHS if k.startswith((mon2 or mon1.split("/")[-1])[:3])), None)
        if not end_mon:
            continue
        last = dt.date(int(yr), MONTHS[end_mon], int(d2 or d1))
        w = what.lower()
        if "cancelled" in w:
            continue
        kind = ("FOMC_unscheduled" if "unscheduled" in w else "FOMC" if "meeting" in w else
                "FOMC_call" if "conference call" in w else "FOMC_notation_vote" if "notation" in w else None)
        if kind:
            rows.append((last.isoformat(), kind, h, url))

# Current calendar page (2021+): per year panel, month cells ("January", "Jan/Feb") and date cells ("28-29", "17-18*").
html, url = fed_page("fomccalendars.htm")
for yr, body in re.findall(r"(\d{4}) FOMC Meetings</a></h4>(.*?)(?=\d{4} FOMC Meetings</a></h4>|$)", html, re.S):
    for mon, day in re.findall(r'fomc-meeting__month[^>]*>\s*(?:<strong>)?([^<]+?)(?:</strong>)?\s*</div>\s*'
                               r'<div class="fomc-meeting__date[^>]*>([^<]+)</div>', body):
        mon = mon.split("/")[-1].strip()
        mon = next((k for k in MONTHS if k.startswith(mon[:3])), None)
        d = re.match(r"\s*(?:\d+-)?(\d+)", day)
        if not mon or not d:
            continue
        kind = "FOMC_unscheduled" if "unscheduled" in day.lower() else "FOMC_notation_vote" if "notation" in day.lower() else "FOMC"
        rows.append((dt.date(int(yr), MONTHS[mon], int(d.group(1))).isoformat(), kind,
                     f"{yr} {mon} {day.strip()}", url))

macro = pd.DataFrame(rows, columns=["date", "kind", "label", "source"]).drop_duplicates(["date", "kind"])
macro = macro.sort_values("date").reset_index(drop=True)
macro.to_csv(INTERIM/"macro_dates.csv", index=False)
print(macro.groupby([macro.date.str[:4], "kind"]).size().unstack(fill_value=0).to_string())
