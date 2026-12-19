"""Step 4.3: abnormal attention for H3 (PHASE4_PLAN 4.3, CODEBOOK §12 H3). Named s52b because s52 is the GDELT pull.

Abnormal attention = (mean daily value on trading days [-1, +1]) minus the baseline mean, over the baseline SD, where
the baseline is trading days [-250, -30] (CRSP calendar). Three measures per event:
  wiki_z_firm, wiki_z_leader: English Wikipedia pageviews (Wikimedia REST API, agent=user, from 2015-07-01) of the
    firm's and the leader's article. Views of an article = its own title plus every redirect to it, so views from before
    a page move (Facebook, Inc. -> Meta Platforms) are kept. Days the API omits are 0 views.
  news_z: GDELT articles naming the firm (s52 counts, from 2015-02-18). Days with no row are 0 articles.
Each also as *_log: the same z on log(1 + daily value) (primary for H3 since 2026-12-15, CODEBOOK §14: raw z explodes
for leaders with near-zero baseline views). Raw z is kept beside.
A value needs >= MIN_BASE baseline days inside the source's coverage, else NaN. Leaders without an article are NaN.
Titles: firms from Wikidata by SEC CIK (checked by hand, FIRM_TITLE), leaders by name lookup (checked, LEADER_TITLE).

Outputs: data/raw/wikimedia/pageviews.parquet (cached; delete to re-download), data/interim/attention.csv (no CARs).
Usage (from src/): ../.venv/bin/python s52b_attention.py
"""
import importlib.util
import time

import numpy as np
import pandas as pd
import requests

from common import RAW, INTERIM, log_download

UA = {"User-Agent": "leader-event-study/0.1 (academic event study; daily pageviews, low volume)"}  # no personal details
PV = RAW/"wikimedia"/"pageviews.parquet"
WIKI_FROM, NEWS_FROM, END = pd.Timestamp("2015-07-01"), pd.Timestamp("2015-02-18"), pd.Timestamp("2025-12-31")
MIN_BASE = 120  # of 221 baseline trading days

# Firm article per ticker (Wikidata P5531 CIK -> enwiki, checked 2026-12-11). Name changes: the article the firm had
# at its events. GOOGL uses Google, not Alphabet Inc. (readers look up Google).
FIRM_TITLE = {
    "AMZN": "Amazon (company)", "AOS": "A. O. Smith", "ATVI": "Activision Blizzard", "AVGO": "Broadcom",
    "BBY": "Best Buy", "BKNG": "Booking Holdings", "CBOE": "Cboe Global Markets", "CBS": "CBS Corporation",
    "CMCSA": "Comcast", "CPB": "Campbell's", "CRM": "Salesforce", "DIS": "The Walt Disney Company",
    "EL": "Estée Lauder Companies", "EQIX": "Equinix", "F": "Ford Motor Company", "FFIV": "F5, Inc.",
    "FOXA": "21st Century Fox", "GOOGL": "Google", "GS": "Goldman Sachs", "IBM": "IBM", "INTC": "Intel",
    "IPG": "Interpublic Group of Companies", "JBL": "Jabil", "JPM": "JPMorgan Chase", "KDP": "Keurig Dr Pepper",
    "KR": "Kroger", "LB": "L Brands", "LHX": "L3Harris", "LLY": "Eli Lilly and Company", "LRCX": "Lam Research",
    "LULU": "Lululemon", "MCD": "McDonald's", "META": "Meta Platforms", "MSFT": "Microsoft", "NFLX": "Netflix, Inc.",
    "NKE": "Nike, Inc.", "NSC": "Norfolk Southern Corporation", "NVDA": "Nvidia", "NWS": "News Corp",
    "PEP": "PepsiCo", "RL": "Ralph Lauren Corporation", "SBUX": "Starbucks", "SIG": "Signet Jewelers", "T": "AT&T",
    "TAP": "Molson Coors", "TPR": "Tapestry, Inc.", "TSLA": "Tesla, Inc.", "TSN": "Tyson Foods",
    "TWTR": "Twitter, Inc.", "TXN": "Texas Instruments", "UAA": "Under Armour", "UAL": "United Airlines Holdings",
    "VIAC": "Paramount Global", "VRTX": "Vertex Pharmaceuticals", "WFC": "Wells Fargo", "WMT": "Walmart",
    "WYNN": "Wynn Resorts", "ZTS": "Zoetis"}
# Leader article per s52 key (name lookup, descriptions checked 2026-12-11). None = no article of their own
# (Corie Barry redirects to Best Buy; same-name pages of other people: Ian Smith, Brian Crutcher, Trevor Edwards...).
NO_ARTICLE = ["anstice", "barry", "crutcher", "david", "demsey", "dokmecioglu", "edwards", "friedland", "louisvictor",
              "morgan", "nair", "restrepo", "rivelo", "smiley", "smith_eqix", "smith_rl", "smith_vrtx", "tilly",
              "wilson_jbl", "zeitlin"]
LEADER_TITLE = {
    "ailes": "Roger Ailes", "andreessen": "Marc Andreessen", "bakish": "Bob Bakish", "bansal": "Binny Bansal",
    "benioff": "Marc Benioff", "bezos": "Jeff Bezos", "dimon": "Jamie Dimon", "dorsey": "Jack Dorsey",
    "drummond": "David Drummond (businessman)", "easterbrook": "Steve Easterbrook", "edsel": "Edsel Ford II",
    "gates": "Bill Gates", "huang": "Jensen Huang", "huston": "Darren Huston", "kempczinski": "Chris Kempczinski",
    "kirby": "Scott Kirby", "kotick": "Bobby Kotick", "krishna": "Arvind Krishna", "krzanich": "Brian Krzanich",
    "kubasik": "Chris Kubasik", "lasseter": "John Lasseter", "mackey": "John Mackey (businessman)",
    "mcmullen": "Rodney McMullen", "moonves": "Les Moonves", "munoz": "Oscar Munoz (executive)",
    "murdoch": "Rupert Murdoch", "musk": "Elon Musk", "nicholas": "Henry Nicholas", "nooyi": "Indra Nooyi",
    "page": "Larry Page", "plank": "Kevin Plank", "price": "Roy Price", "rubin_devaul": "Andy Rubin",
    "ruemmler": "Kathryn Ruemmler", "sandberg": "Sheryl Sandberg", "sarandos": "Ted Sarandos",
    "scharf": "Charles Scharf", "schultz": "Howard Schultz", "shaw": "Alan H. Shaw", "shell": "Jeff Shell",
    "solomon": "David M. Solomon", "stankey": "John Stankey", "tyson": "John R. Tyson (businessman)",
    "wexner": "Les Wexner", "wilson_lulu": "Chip Wilson", "wynn": "Steve Wynn", "zuckerberg": "Mark Zuckerberg",
    **{k: None for k in NO_ARTICLE}}

spec = importlib.util.spec_from_file_location("s52", "s52_gdelt_media.py")  # reuse its event list and leader keys
s52 = importlib.util.module_from_spec(spec); spec.loader.exec_module(s52)
ev = s52.ev[s52.ev.day0.between(NEWS_FROM, END)].copy()  # sources end 2025-12-31
assert set(ev.ticker) <= set(FIRM_TITLE), set(ev.ticker) - set(FIRM_TITLE)
assert set(ev.key.dropna()) <= set(LEADER_TITLE), set(ev.key.dropna()) - set(LEADER_TITLE)
ev["firm_title"] = ev.ticker.map(FIRM_TITLE)
ev["leader_title"] = ev.key.map(LEADER_TITLE)


def get(url, params=None):
    """GET with polite pacing; on 429/5xx waits Retry-After (or backs off) and retries."""
    for i in range(6):
        time.sleep(0.2)
        r = requests.get(url, headers=UA, timeout=60, params=params)
        if r.status_code not in (429, 500, 502, 503, 504):
            return r
        time.sleep(float(r.headers.get("Retry-After", 5 * 2 ** i)))
    r.raise_for_status()


def api(params):
    r = get("https://en.wikipedia.org/w/api.php", {**params, "format": "json", "formatversion": 2})
    r.raise_for_status()
    return r.json()


def resolve(titles):
    """title -> (canonical title, [redirect titles]) ; raises on a missing page."""
    canon, reds = {}, {}
    for i in range(0, len(titles), 50):  # the API takes 50 titles per call
        batch, cont = titles[i:i + 50], {}
        while True:
            q = api(dict(action="query", titles="|".join(batch), redirects=1, prop="redirects", rdnamespace=0,
                         rdlimit="max", **cont))
            hop = {x["from"]: x["to"] for x in q["query"].get("normalized", []) + q["query"].get("redirects", [])}
            for t in batch:
                canon[t] = hop.get(hop.get(t, t), hop.get(t, t))
            for pg in q["query"]["pages"]:
                assert not pg.get("missing"), pg["title"]
                reds.setdefault(pg["title"], set()).update(x["title"] for x in pg.get("redirects", []))
            if "continue" not in q:
                break
            cont = q["continue"]
    return {t: (canon[t], sorted(reds[canon[t]])) for t in titles}


def views(title):
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{requests.utils.quote(title.replace(' ', '_'), safe='')}/daily/{WIKI_FROM:%Y%m%d}00/{END:%Y%m%d}00")
    r = get(url)
    if r.status_code == 404:  # no views recorded for this title in the span
        return pd.Series(dtype=float)
    r.raise_for_status()
    it = r.json()["items"]
    return pd.Series([x["views"] for x in it], index=pd.to_datetime([x["timestamp"][:8] for x in it]))


if not PV.exists():
    titles = sorted(set(ev.firm_title) | set(ev.leader_title.dropna()))
    res = resolve(titles)
    rows = []
    for i, (t, (canon, reds)) in enumerate(res.items()):
        for name in [canon] + reds:
            s = views(name)
            rows.append(pd.DataFrame({"title": t, "page": name, "day": s.index, "views": s.values}))
        print(f"{i + 1}/{len(res)} {t} -> {canon}: {len(reds)} redirects", flush=True)
    PV.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(rows).to_parquet(PV, index=False)
    log_download(PV, "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/",
                 f"4.3 daily user pageviews {WIKI_FROM.date()}..{END.date()}, {len(res)} articles plus redirects")

pv = pd.read_parquet(PV).groupby(["title", "day"]).views.sum()
c = s52.read_counts()
news = c.groupby(["ticker", "day"]).n.sum()
gdelt_days = pd.DatetimeIndex(c.day.unique())
sessions = pd.DatetimeIndex(pd.read_parquet(RAW/"wrds"/"index_daily.parquet").dlycaldt).sort_values()  # CRSP trading days


def z(series, p, covered):
    """Abnormal attention at session position p; series is indexed by date; covered(d) says the source has day d."""
    base, win = sessions[p - 250:p - 29], sessions[p - 1:p + 2]
    base = base[[covered(d) for d in base]]
    if len(base) < MIN_BASE or not all(covered(d) for d in win):
        return np.nan, len(base)
    b, w = series.reindex(base, fill_value=0), series.reindex(win, fill_value=0)
    return ((w.mean() - b.mean()) / b.std() if b.std() > 0 else np.nan), len(base)


rows = []
for e in ev.itertuples():
    p = sessions.searchsorted(e.day0)
    assert sessions[p] == e.day0, e.event_id  # day0 is a trading day
    in_wiki = lambda d: WIKI_FROM <= d <= END
    in_news = lambda d: d in gdelt_days
    empty = pd.Series(dtype=float)
    sf, sn = pv.get(e.firm_title, empty), news.get(e.ticker, empty)
    sl = pv[e.leader_title] if pd.notna(e.leader_title) and e.leader_title in pv else None
    r = dict(event_id=e.event_id, ticker=e.ticker, leader=e.leader, day0=e.day0.date(), firm_title=e.firm_title,
             leader_title=e.leader_title)
    for sfx, f in [("", lambda x: x), ("_log", np.log1p)]:
        r["wiki_z_firm" + sfx], r["n_base_wiki"] = z(f(sf), p, in_wiki)
        r["wiki_z_leader" + sfx] = z(f(sl), p, in_wiki)[0] if sl is not None else np.nan
        r["news_z" + sfx], r["n_base_news"] = z(f(sn), p, in_news)
    rows.append(r)
a = pd.DataFrame(rows)
assert a.event_id.is_unique and not a.columns.str.contains("car|ret", case=False).any()  # no returns in variable files
assert a[a.leader_title.isna()].wiki_z_leader.isna().all()
assert all(a[c].isna().eq(a[c + "_log"].isna()).all() for c in ["wiki_z_firm", "wiki_z_leader", "news_z"])
a.to_csv(INTERIM/"attention.csv", index=False)
print(f"attention: {len(a)} events from {NEWS_FROM.date()} | with value: firm wiki {a.wiki_z_firm.notna().sum()}, "
      f"leader wiki {a.wiki_z_leader.notna().sum()}, news {a.news_z.notna().sum()}")
Z = ["wiki_z_firm", "wiki_z_leader", "news_z"]
print(a[Z + [c + "_log" for c in Z]].describe().round(2).to_string())
print(a[[c + "_log" for c in Z]].corr(method="spearman").round(2).to_string())
