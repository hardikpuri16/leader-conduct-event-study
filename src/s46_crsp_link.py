"""Step 3.1: link locked events to CRSP (PHASE3_PLAN 3.1). Runs in .venv-wrds (wrds pins pandas < 2.3).

For each event with include = yes/pending in data/event_list_locked.csv:
  - PERMNO whose ticker was the event's ticker on day 0 (crsp.stocknames_v2, namedt <= day0 <= nameenddt); firms whose
    ticker changed use the old ticker on day 0 (ALIAS); dual-class firms are pinned by hand (PIN).
  - CRSP issuer name on day 0, for the hand name check.
  - S&P 500 membership on day 0 from crsp.dsp500list_v2 (replaces the GitHub list used so far, codebook §3).
Events after CRSP's last date (2025-12-31) keep their latest PERMNO; membership stays pending until the next update.

Output (CRSP-derived, research use only, not shared): data/raw/wrds/event_permno_link.csv.
Usage: ../.venv-wrds/bin/python s46_crsp_link.py
"""
import re
from pathlib import Path

import pandas as pd
import wrds

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"data"/"raw"/"wrds"/"event_permno_link.csv"
CRSP_END = pd.Timestamp("2025-12-31")

# Older CRSP tickers, tried in order when the event ticker has no common-stock match on day 0.
ALIAS = {"ELV": ["WLP", "ANTM"], "WFM": ["WFMI"], "AABA": ["YHOO"], "GOOGL": ["GOOG"], "META": ["FB"], "BKNG": ["PCLN"]}
# Two share classes under one ticker: keep the main traded class (the S&P 500 class).
PREFER_CLASS = {"TAP": "B", "CBS": "B"}
# Pinned by hand: event_id -> (permno, reason).
PIN = {"E040": (13963, "News Corp class A (NWSA), the more liquid of its two S&P 500 classes")}

ev = pd.read_csv(ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
ev = ev[ev.include.isin(["yes", "pending"])].copy()


tickers = sorted(set(ev.ticker) | {a for v in ALIAS.values() for a in v})
assert all(re.fullmatch(r"[A-Z.]{1,6}", t) for t in tickers), tickers

db = wrds.Connection(wrds_username="hardikpuri")
names = db.raw_sql("select permno, permco, ticker, issuernm, namedt, nameenddt, shareclass, securitytype, primaryexch "
                   "from crsp.stocknames_v2 where ticker in (" + ",".join(f"'{t}'" for t in tickers) + ")",
                   date_cols=["namedt", "nameenddt"])
names = names[names.securitytype == "EQTY"]  # drops ETFs that held a ticker before or after the firm
pins = sorted({p for p, _ in PIN.values()})
if pins:
    names = pd.concat([names, db.raw_sql("select permno, permco, ticker, issuernm, namedt, nameenddt, shareclass, "
                                         "securitytype, primaryexch from crsp.stocknames_v2 where permno in ("
                                         + ",".join(map(str, pins)) + ")", date_cols=["namedt", "nameenddt"])])
sp = db.raw_sql("select permno, mbrstartdt, mbrenddt from crsp.dsp500list_v2", date_cols=["mbrstartdt", "mbrenddt"])
db.close()

rows = []
for e in ev.itertuples():
    d = min(e.day0, CRSP_END)
    if e.event_id in PIN:
        m = names[(names.permno == PIN[e.event_id][0]) & (names.namedt <= d) & (names.nameenddt >= d)]
        how = "pinned: " + PIN[e.event_id][1]
        tk = None
    else:
        for tk in [e.ticker] + ALIAS.get(e.ticker, []):
            m = names[(names.ticker == tk) & (names.namedt <= d) & (names.nameenddt >= d)]
            if len(m):
                break
        how = "ticker" if tk == e.ticker else f"old ticker {tk}"
        if m.permno.nunique() > 1 and e.ticker in PREFER_CLASS:
            m = m[m.shareclass == PREFER_CLASS[e.ticker]]
            how += f", class {PREFER_CLASS[e.ticker]}"
    m = m.drop_duplicates("permno")
    r = dict(event_id=e.event_id, ticker=e.ticker, day0=e.day0.date(), crsp_ticker=tk, n_match=len(m), how=how,
             permno=None, permco=None, issuernm="", shareclass="", sp500_crsp="", sp500_list=e.include)
    if len(m) == 1:
        x = m.iloc[0]
        r.update(permno=int(x.permno), permco=int(x.permco), issuernm=x.issuernm, shareclass="" if pd.isna(x.shareclass) else x.shareclass)
        if e.day0 > CRSP_END:
            r["sp500_crsp"] = "pending (after CRSP end)"
        else:
            s = sp[(sp.permno == x.permno) & (sp.mbrstartdt <= e.day0) & (sp.mbrenddt >= e.day0)]
            r["sp500_crsp"] = "yes" if len(s) else "no"
    rows.append(r)
out = pd.DataFrame(rows)
OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False)

print("events:", len(out), "| one PERMNO:", (out.n_match == 1).sum(), "| none:", (out.n_match == 0).sum(),
      "| several:", (out.n_match > 1).sum())
print("S&P 500 on day 0 (CRSP):", out.sp500_crsp.value_counts().to_dict())
pd.set_option("display.width", 200, "display.max_rows", 200)
bad = out[(out.n_match != 1) | (out.sp500_crsp == "no")]
if len(bad):
    print("\nTo resolve:\n", bad[["event_id", "ticker", "day0", "crsp_ticker", "n_match", "issuernm", "sp500_crsp"]].to_string(index=False))
print("\nName check (one row per PERMNO-name):\n",
      out.dropna(subset=["permno"]).groupby(["ticker", "permno", "issuernm", "shareclass"]).event_id.apply(", ".join)
      .reset_index().to_string(index=False))
