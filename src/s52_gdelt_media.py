"""Step 4.2: daily GDELT article counts per sample firm and leader, and `ceo_media_share` (PHASE4_PLAN 4.2, CODEBOOK §5).

One BigQuery scan of `gdelt-bq.gdeltv2.gkg_partitioned` (V2Organizations, V2Persons; 2014-07-01..2025-12-31; dry run
191 GiB, ~$1.17). An article counts for a firm when one of its GDELT organisations, normalised as in s32, equals a firm
alias (no title match: page titles live in the costly Extras column). Among those, it names the leader when one of its
GDELT persons matches the leader's name pattern (LEADERS). The output is aggregated in BigQuery to
(day, ticker, leaders named, articles), so the download is small. GKG 2.0 starts 2015-02-18.

ceo_media_share = articles naming the firm and the leader / articles naming the firm, over days [-365, -30] (calendar)
before day 0, from the days GDELT covers (n_days_cov is kept). Then z-scored within period (2015-19, 2020-25; decision 1
bins) across included events with a value. Events before 2015-07-01 get NaN (decision 2). Placeholder leaders
("Campbell's executive") get NaN.

Outputs: data/interim/gdelt_firm_daily.parquet (counts; reused on rerun, so the query runs once),
         data/interim/media_share.csv (no CAR columns).
Usage (from src/): ../.venv/bin/python s52_gdelt_media.py [--dry] [--patch]
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT/"data"/"interim"
COUNTS = INTERIM/"gdelt_firm_daily.parquet"
START, END = "2014-07-01", "2025-12-31"
SHARE_FROM = pd.Timestamp("2015-07-01")

# Alias fixes for this count (the s31 table was built for conduct matching): 'news' alone is any news org.
DROP_ALIAS = {("NWS", "news")}
ADD_ALIAS = [("NWS", "news corp"), ("NWS", "news corporation"), ("FOXA", "21st century fox"),
             ("FOXA", "twenty first century fox"), ("LB", "limited brands")]
# GDELT drops digits and some leading words from org names (seen in Oct 2019 GKG): "AT&T Inc" -> "t inc", "F5 Networks
# Inc" -> "networks inc", "Under Armour Inc" -> "armour inc", "A.O. Smith Corp" -> "ao smith corp", "21st Century Fox"
# -> "century fox"; L3Harris shows as Harris. Added after the first pull; counted by `--patch` (event windows only).
# shortcut: "t inc" and "networks inc" also catch other names whose first token GDELT drops (e.g. A10 Networks); fine
# as a firm-volume denominator, recheck if a T or FFIV result hinges on it.
GDELT_ALIAS = [("LLY", "eli lilly"), ("UAA", "armour inc"), ("T", "t inc"), ("AOS", "ao smith"), ("FFIV", "networks inc"),
               ("LHX", "harris corporation"), ("LHX", "harris corp"), ("LHX", "harris technologies"),
               ("FOXA", "century fox")]
ADD_ALIAS += GDELT_ALIAS
# Leader name patterns on GDELT person names (lower case). key -> (ticker, regex).
LEADERS = {
    "bezos": ("AMZN", r"^(jeff|jeffrey) bezos$"), "mackey": ("AMZN", r"^john mackey$"), "price": ("AMZN", r"^roy price$"),
    "kotick": ("ATVI", r"^(bobby|robert) kotick$"), "nicholas": ("AVGO", r"^henry (t )?nicholas$"),
    "barry": ("BBY", r"^corie barry$"), "huston": ("BKNG", r"^darren huston$"), "tilly": ("CBOE", r"^(ed|edward) tilly$"),
    "moonves": ("CBS", r"^(les|leslie) moonves$"), "shell": ("CMCSA", r"^jeff shell$"), "benioff": ("CRM", r"^marc benioff$"),
    "lasseter": ("DIS", r"^john lasseter$"), "demsey": ("EL", r"^john demsey$"), "smith_eqix": ("EQIX", r"^(steve|stephen) smith$"),
    "edsel": ("F", r"^edsel ford( ii)?$"), "louisvictor": ("F", r"^franck louis.victor$"), "nair": ("F", r"^raj nair$"),
    "rivelo": ("FFIV", r"^manuel rivelo$"), "ailes": ("FOXA", r"^roger ailes$"),
    "rubin_devaul": ("GOOGL", r"^(andy rubin|(rich|richard) devaul)$"), "drummond": ("GOOGL", r"^david drummond$"),
    "page": ("GOOGL", r"^larry page$"), "solomon": ("GS", r"^david solomon$"), "ruemmler": ("GS", r"^kathryn ruemmler$"),
    "krishna": ("IBM", r"^arvind krishna$"), "krzanich": ("INTC", r"^brian krzanich$"),
    "wilson_jbl": ("JBL", r"^(kenny|kenneth) wilson$"), "dimon": ("JPM", r"^(jamie|james) dimon$"),
    "dokmecioglu": ("KDP", r"^ozan dokmecioglu$"), "mcmullen": ("KR", r"^(rodney|rod) mcmullen$"),
    "wexner": ("LB", r"^(les|leslie) wexner$"), "kubasik": ("LHX", r"^(chris|christopher) kubasik$"),
    "smiley": ("LLY", r"^josh smiley$"), "anstice": ("LRCX", r"^martin anstice$"), "wilson_lulu": ("LULU", r"^chip wilson$"),
    "kempczinski": ("MCD", r"^(chris|christopher) kempczinski$"), "easterbrook": ("MCD", r"^(steve|stephen) easterbrook$"),
    "andreessen": ("META", r"^marc andreessen$"), "zuckerberg": ("META", r"^mark zuckerberg$"),
    "sandberg": ("META", r"^sheryl sandberg$"), "gates": ("MSFT", r"^(bill|william) gates$"),
    "friedland": ("NFLX", r"^jonathan friedland$"), "sarandos": ("NFLX", r"^(ted|theodore) sarandos$"),
    "edwards": ("NKE", r"^trevor edwards$"), "shaw": ("NSC", r"^alan shaw$"), "huang": ("NVDA", r"^jensen huang$"),
    "murdoch": ("NWS", r"^rupert murdoch$"), "nooyi": ("PEP", r"^indra nooyi$"), "smith_rl": ("RL", r"^howard smith$"),
    "schultz": ("SBUX", r"^howard schultz$"), "morgan": ("SIG", r"^bryan morgan$"), "stankey": ("T", r"^john stankey$"),
    "restrepo": ("TAP", r" restrepo$"), "zeitlin": ("TPR", r"^jide zeitlin$"), "musk": ("TSLA", r"^elon musk$"),
    # shortcut: 'john tyson' also matches chairman John H. Tyson; no way to split them in GDELT person names
    "tyson": ("TSN", r"^john (r )?tyson$"), "dorsey": ("TWTR", r"^jack dorsey$"), "crutcher": ("TXN", r"^brian crutcher$"),
    "plank": ("UAA", r"^kevin plank$"), "munoz": ("UAL", r"^oscar munoz$"), "kirby": ("UAL", r"^scott kirby$"),
    "bakish": ("VIAC", r"^(bob|robert) bakish$"), "smith_vrtx": ("VRTX", r"^ian smith$"),
    "scharf": ("WFC", r"^(charlie|charles) scharf$"), "bansal": ("WMT", r"^binny bansal$"),
    "wynn": ("WYNN", r"^(steve|stephen) wynn$"), "david": ("ZTS", r"^glenn david$"),
}
# Event leader -> key. Placeholders without a name are left out (NaN share). META cage fight: the META leader.
LEADER_KEY = {"Zuckerberg / Musk": "zuckerberg", "Andy Rubin / Rich DeVaul": "rubin_devaul",
              "John Mackey (Whole Foods)": "mackey", "Roy Price (Amazon Studios)": "price", "Henry Nicholas": "nicholas",
              "Stephen Smith": "smith_eqix", "Edsel Ford II": "edsel", "Franck Louis-Victor": "louisvictor",
              "Roger Ailes (Fox News)": "ailes", "David Drummond (CLO)": "drummond", "Kathryn Ruemmler (GC)": "ruemmler",
              "Kenny Wilson": "wilson_jbl", "Chip Wilson": "wilson_lulu", "Josh Smiley (CFO)": "smiley",
              "Jonathan Friedland (comms chief)": "friedland", "Howard Smith (CCO)": "smith_rl", "Bryan Morgan (COO)": "morgan",
              "Restrepo (CFO)": "restrepo", "John R. Tyson (CFO)": "tyson", "Ian Smith (COO)": "smith_vrtx",
              "Binny Bansal (Flipkart)": "bansal", "Glenn David (EVP)": "david", "Jeff Shell (NBCU CEO)": "shell"}

ev = pd.read_csv(ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
ev = ev[ev.include.isin(["yes", "pending"])].copy()
def key(leader, ticker):
    k = LEADER_KEY.get(leader, leader.split()[-1].lower())
    return k if LEADERS.get(k, ("",))[0] == ticker else None  # Kubasik at LMT (2012) is not the LHX key
ev["key"] = [key(l, t) for l, t in zip(ev.leader, ev.ticker)]
tickers = sorted(ev[ev.day0 >= "2015-02-01"].ticker.unique())

al = pd.read_csv(INTERIM/"firm_aliases_2015plus.csv")[["ticker", "alias"]].dropna()
al = al[al.ticker.isin(tickers) & ~al.apply(lambda r: (r.ticker, r.alias) in DROP_ALIAS, axis=1)]
al = pd.concat([al, pd.DataFrame(ADD_ALIAS, columns=["ticker", "alias"])]).drop_duplicates()
assert set(tickers) <= set(al.ticker), set(tickers) - set(al.ticker)
assert all(LEADERS[k][0] == t for k, t in ev.dropna(subset=["key"])[["key", "ticker"]].itertuples(index=False))

# Same normalisation as s32 (copied: s32 uploads a table when imported).
NORM = lambda col: (f"TRIM(REGEXP_REPLACE(REGEXP_REPLACE(REPLACE(REPLACE(LOWER({col}), '&', ' and '), \"'s\", ''), "
                    f"r'[^a-z0-9 ]', ' '), r' +', ' '))")
SUFFIX_SQL = r"\b(inc|incorporated|corp|corporation|co|company|companies|ltd|limited|plc|llc|lp|nv|n v|sa|ag|se|holdings?|group|the|class [a-c]|cl [a-c]|com|new|de)\b"
SHORT = lambda col: f"TRIM(REGEXP_REPLACE(REGEXP_REPLACE({NORM(col)}, r'{SUFFIX_SQL}', ' '), r' +', ' '))"
sq = lambda s: "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"
LD = "[" + ", ".join(f"STRUCT({sq(k)} AS k, {sq(t)} AS tk, {sq(rx)} AS rx)" for k, (t, rx) in LEADERS.items()) + "]"
ON = "SPLIT(x, ',')[SAFE_OFFSET(0)]"
def make_sql(al, when):
    AL = "[" + ", ".join(f"STRUCT({sq(t)} AS tk, {sq(a)} AS alias)" for t, a in al.itertuples(index=False)) + "]"
    return f"""
WITH g AS (
  SELECT DATE(_PARTITIONTIME) AS day, V2Organizations AS o, LOWER(V2Persons) AS p
  FROM `gdelt-bq.gdeltv2.gkg_partitioned`
  WHERE {when} AND V2Organizations IS NOT NULL),
f AS (
  SELECT day, tk, p FROM g,
  UNNEST(ARRAY(SELECT DISTINCT a.tk FROM UNNEST(SPLIT(o, ';')) AS x, UNNEST({AL}) AS a
               WHERE a.alias IN ({NORM(ON)}, {SHORT(ON)}))) AS tk)
SELECT day, tk AS ticker,
       ARRAY_TO_STRING(ARRAY(SELECT DISTINCT l.k FROM UNNEST({LD}) AS l, UNNEST(SPLIT(IFNULL(p, ''), ';')) AS y
                             WHERE l.tk = f.tk AND REGEXP_CONTAINS(SPLIT(y, ',')[SAFE_OFFSET(0)], l.rx) ORDER BY l.k), '|') AS leaders,
       COUNT(*) AS n
FROM f GROUP BY 1, 2, 3"""
sql = make_sql(al, f"_PARTITIONTIME BETWEEN TIMESTAMP('{START}') AND TIMESTAMP('{END}')")
read_counts = lambda: (__import__("pyarrow.parquet").parquet.read_table(COUNTS).to_pandas(ignore_metadata=True)
                       .assign(day=lambda d: pd.to_datetime(d.day)))  # BigQuery saves a 'dbdate' type plain pandas can't read

if __name__ == "__main__":
    import sys
    if not COUNTS.exists():
        from bq import run
        df = run(sql, "4.2 GDELT firm/leader daily counts (media share, H3 news volume)", cap_gib=200,
                 dry_only="--dry" in sys.argv)
        if df is None:
            sys.exit()
        df.to_parquet(COUNTS, index=False)
    if "--patch" in sys.argv:  # re-count the GDELT_ALIAS firms over [day0-370, day0+5] of their events; replace their rows
        from bq import run
        pt = sorted({t for t, _ in GDELT_ALIAS})
        when = " OR ".join(f"_PARTITIONTIME BETWEEN TIMESTAMP('{max(d - pd.Timedelta(days=370), pd.Timestamp(START)).date()}') "
                           f"AND TIMESTAMP('{min(d + pd.Timedelta(days=5), pd.Timestamp(END)).date()}')"
                           for d in ev[ev.ticker.isin(pt) & (ev.day0 >= "2015-02-01")].day0)
        df = run(make_sql(al[al.ticker.isin(pt)], f"({when})"), "4.2 patch: GDELT-spelling aliases", cap_gib=150,
                 dry_only="--dry" in sys.argv)
        if df is None:
            sys.exit()
        old = read_counts()
        pd.concat([old[~old.ticker.isin(pt)], df.assign(day=pd.to_datetime(df.day))]).to_parquet(COUNTS, index=False)
    c = read_counts()
    print(f"counts: {len(c):,} rows | firms {c.ticker.nunique()} of {len(tickers)} | days {c.day.min().date()}..{c.day.max().date()}"
          f" | articles {c.n.sum():,}")

    firm = c.groupby(["ticker", "day"]).n.sum()
    lead = c.assign(k=c.leaders.str.split("|")).explode("k").query("k != ''").groupby(["ticker", "k", "day"]).n.sum()
    rows = []
    for e in ev[ev.day0 >= SHARE_FROM].itertuples():
        lo, hi = e.day0 - pd.Timedelta(days=365), e.day0 - pd.Timedelta(days=30)
        f = firm.get(e.ticker, pd.Series(dtype=float)).loc[lo:hi]
        l = lead.get((e.ticker, e.key), pd.Series(dtype=float)).loc[lo:hi] if pd.notna(e.key) else pd.Series(dtype=float)
        rows.append(dict(event_id=e.event_id, key=e.key, n_days_cov=f.index.nunique(), n_firm=int(f.sum()),
                         n_leader=int(l.sum()), media_share_raw=l.sum() / f.sum() if pd.notna(e.key) and f.sum() > 0 else np.nan))
    m = pd.DataFrame(rows).merge(ev[["event_id", "ticker", "leader", "day0"]], on="event_id")
    m["period"] = np.where(m.day0.dt.year < 2020, "2015-19", "2020-25")
    z = lambda s: (s - s.mean()) / s.std()
    m["ceo_media_share"] = m.groupby("period").media_share_raw.transform(z)
    assert (m.n_leader <= m.n_firm).all() and m.media_share_raw.isna().eq(m.key.isna()).all()  # placeholders only are NaN
    assert not m.columns.str.contains("car|ret", case=False).any()  # no returns in variable files
    m.to_csv(INTERIM/"media_share.csv", index=False)
    print(f"media share: {m.media_share_raw.notna().sum()} of {len(m)} events from 2015-07 | min days covered "
          f"{m.n_days_cov.min()} | median firm articles {m.n_firm.median():,.0f}")
    print(m.groupby("leader").media_share_raw.median().sort_values(ascending=False).round(3).head(15).to_string())
