"""D2 step G3 prep: company-name aliases for matching GDELT articles to S&P 500 firms (2015+).

GDELT writes organisations lower-case, without apostrophes, sometimes with or without the legal
suffix ('mcdonald', 'mcdonald corp', 'texas instruments inc'). For each S&P 500 interval overlapping
2015-02-18 onward, we build normalised aliases: full name and name without legal suffixes, plus a
few hand-added common names. `generic` marks aliases that are ordinary English words; those match
only as a GDELT organisation, never as a title word."""
import re
import pandas as pd
from common import INTERIM

SUFFIX = r"\b(inc|incorporated|corp|corporation|co|company|companies|ltd|limited|plc|llc|lp|nv|n v|sa|ag|se|holdings?|group|the|class [a-c]|cl [a-c]|com|new|de)\b"

# Tickers whose names are missing in the membership file (filled by hand from general knowledge; [VERIFY]).
NAME_FILL = {"AABA": "Altaba", "ABC": "AmerisourceBergen", "ANTM": "Anthem", "BBT": "BB&T", "BHGE": "Baker Hughes",
             "BK": "Bank of New York Mellon", "BLL": "Ball Corporation", "CBS": "CBS Corporation", "CTL": "CenturyLink",
             "EQR": "Equity Residential", "FI": "Fiserv", "HCP": "HCP Inc", "LB": "L Brands", "MMC": "Marsh & McLennan",
             "MWV": "MeadWestvaco", "MYL": "Mylan", "NLOK": "NortonLifeLock", "PARA": "Paramount Global", "PEAK": "Healthpeak",
             "PKI": "PerkinElmer", "PX": "Praxair", "SYMC": "Symantec", "TMK": "Torchmark", "UTX": "United Technologies",
             "VIAC": "ViacomCBS", "WRK": "WestRock", "WYND": "Wyndham Destinations"}
# Extra common names the legal name doesn't give.
EXTRA = {"Alphabet": ["google"], "Meta Platforms": ["facebook", "meta"], "Facebook": ["facebook"],
         "Amazon.com": ["amazon"], "Walt Disney": ["disney"], "Berkshire Hathaway": ["berkshire"],
         "Wynn Resorts": ["wynn resorts"], "CBS Corporation": ["cbs"], "ViacomCBS": ["cbs", "viacom"],
         "Paramount Global": ["paramount", "cbs"], "Cboe Global Markets": ["cboe", "chicago board options exchange"],
         "Bank of New York Mellon": ["bny mellon"], "Twenty-First Century Fox": ["21st century fox"],
         "JPMorgan Chase": ["jpmorgan", "jp morgan"], "Goldman Sachs Group": ["goldman sachs"],
         "Exxon Mobil": ["exxon", "exxonmobil"], "Hewlett Packard Enterprise": ["hpe"], "HP": ["hewlett packard", "hewlett-packard"]}
GENERIC = {"apple", "target", "ball", "gap", "visa", "dish", "fox", "meta", "oracle", "intel", "best buy", "progressive",
           "southern", "general mills", "alphabet", "discovery", "news", "loews", "corning", "sealed air", "hess", "harris",
           "crown castle", "nucor", "ross stores", "advance auto parts", "ford", "edison", "public storage", "ventas", "xylem",
           "american water works", "nike", "hp", "cbs", "cboe", "paramount", "linde", "ppl", "aes", "cms energy", "dte energy",
           "baxter", "mosaic", "graham", "carnival", "boeing", "chubb", "eaton", "moody s", "regions", "comerica", "fortive",
           "lowe s", "macy s", "kellogg", "hershey", "domino s", "whirlpool", "mattel", "hasbro", "tapestry", "under armour"}


def norm(s):
    s = str(s).lower().replace("&", " and ").replace("'s", "").replace("’s", "")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def short(s):
    return re.sub(r"\s+", " ", re.sub(SUFFIX, " ", norm(s))).strip()


import gzip, json
from common import RAW


def sec_names(cik):
    """Current and former company names from the SEC submissions file (e.g. Priceline -> Booking)."""
    p = RAW/f"edgar/submissions/CIK{int(cik):010d}.json.gz"
    if not p.exists():
        return []
    j = json.loads(gzip.decompress(p.read_bytes()))
    return [j.get("name") or ""] + [f["name"] for f in j.get("formerNames") or []]


m = pd.read_csv(INTERIM/"sp500_intervals_cik.csv")
m = m[m.end_date.isna() | (m.end_date >= "2015-02-18")].copy()
m["name"] = m.name.fillna(m.ticker.map(NAME_FILL))
m["name_source"] = m.name_source if "name_source" in m else ""
# current-name aliases per CIK, to keep former names from stealing another firm's name
CURRENT = {}
for _, r in m.dropna(subset=["name"]).iterrows():
    for a in {norm(r["name"]), short(r["name"])}:
        CURRENT.setdefault(a, set()).add(r.cik)
rows = []
for _, r in m.dropna(subset=["name"]).iterrows():
    al = {norm(r["name"]), short(r["name"])}
    if pd.notna(r.cik):
        for n in sec_names(r.cik):
            a = short(n)
            # a former name that is another firm's current name (Travelers Group -> Citigroup) is ambiguous: skip
            if not (CURRENT.get(a, {r.cik}) - {r.cik}):
                al |= {a}
    for k, extra in EXTRA.items():
        if re.search(rf"\b{re.escape(norm(k))}\b", norm(r["name"])):
            al |= set(extra)
    for a in al:
        if len(a) >= 3:
            rows.append({"ticker": r.ticker, "cik": r.cik, "name": r["name"], "start_date": r.start_date,
                         "end_date": r.end_date if pd.notna(r.end_date) else "2100-01-01", "alias": a,
                         "generic": a in GENERIC or len(a) <= 4,
                         "name_hand_filled": r.ticker in NAME_FILL and r.ticker not in m.dropna(subset=["cik"]).ticker.values})
out = pd.DataFrame(rows).drop_duplicates(["ticker", "start_date", "alias"])
out.to_csv(INTERIM/"firm_aliases_2015plus.csv", index=False)
dup = out.groupby("alias").ticker.nunique()
print(f"{out.ticker.nunique()} tickers, {len(out)} aliases; aliases shared by >1 ticker: {(dup > 1).sum()}")
print(out[out.alias.isin(dup[dup > 1].index)].sort_values("alias")[["alias", "ticker", "name"]].head(30).to_string(index=False))
print("no-name intervals left:", m.name.isna().sum(), m[m.name.isna()].ticker.tolist())
