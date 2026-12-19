"""Step 4.6: link comparison events to CRSP (PHASE4_PLAN 4.6). Runs in .venv-wrds. No returns.

Gentry gives the Compustat GVKEY, so the PERMNO comes from the CRSP-Compustat link (crsp.ccmxpf_lnkhist, LC/LU, primary
P/C) valid on day 0, not from tickers (Gentry tickers can be later ones). Several valid PERMNOs: keep the S&P 500 one.
S&P 500 membership on day 0 from crsp.dsp500list_v2 (kept for the record; Gentry's list is already S&P 500).
Input: data/comparison_list_locked.csv, or with --draft data/interim/comparison_list_draft.csv (testing only).
Output (CRSP-derived, research use only, not shared): data/raw/wrds/comparison_permno_link.csv (list_file column says
which list it came from; s48 --comparison refuses a link made from another list).
Usage: ../.venv-wrds/bin/python s56b_comparison_link.py [--draft]
"""
import sys
from pathlib import Path

import pandas as pd
import wrds

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT/"data"/("interim/comparison_list_draft.csv" if "--draft" in sys.argv else "comparison_list_locked.csv")
OUT = ROOT/"data"/"raw"/"wrds"/"comparison_permno_link.csv"

ev = pd.read_csv(LIST, parse_dates=["day0"])
ev = ev[ev.include == "yes"].copy()
ev["gvkey"] = ev.gvkey.astype(int).astype(str).str.zfill(6)
db = wrds.Connection(wrds_username="hardikpuri")
ccm = db.raw_sql("select gvkey, lpermno as permno, linkdt, linkenddt from crsp.ccmxpf_lnkhist where linktype in ('LC','LU') "
                 "and linkprim in ('P','C') and gvkey in (" + ",".join(f"'{g}'" for g in sorted(set(ev.gvkey))) + ")",
                 date_cols=["linkdt", "linkenddt"])
sp = db.raw_sql("select permno, mbrstartdt, mbrenddt from crsp.dsp500list_v2", date_cols=["mbrstartdt", "mbrenddt"])
db.close()
ccm["linkenddt"] = ccm.linkenddt.fillna(pd.Timestamp("2099-12-31"))

# Hand links where Gentry's GVKEY has no CCM link valid on day 0 but the firm traded (checked in crsp.stocknames
# 2026-12-17). C06616 (Keurig Green Mountain/Kelley, GVKEY 028877 -> PERMNO 79588) has no fix: delisted 2016-03-03 at
# JAB's takeover, before day 0 2016-03-23, so it stays unlinked.
HAND_PERMNO = {"C09532": 66325}  # SLM Corp (Sallie Mae): GVKEY 020430 links only from 2014-05-30 (post-Navient split)

rows = []
for e in ev.itertuples():
    m = ccm[(ccm.gvkey == e.gvkey) & (ccm.linkdt <= e.day0) & (ccm.linkenddt >= e.day0)].drop_duplicates("permno")
    if e.event_id in HAND_PERMNO:
        assert m.empty, f"{e.event_id} now has a CCM link: drop its hand link"
        m = pd.DataFrame({"permno": [HAND_PERMNO[e.event_id]]})
    inx = [int(p) for p in m.permno if ((sp.permno == p) & (sp.mbrstartdt <= e.day0) & (sp.mbrenddt >= e.day0)).any()]
    pick = inx if len(inx) == 1 else [int(p) for p in m.permno]
    rows.append(dict(event_id=e.event_id, gvkey=e.gvkey, day0=e.day0.date(), n_match=len(m),
                     permno=pick[0] if len(pick) == 1 else None, sp500_crsp="yes" if inx else "no",
                     link_source="hand" if e.event_id in HAND_PERMNO else "ccm", list_file=LIST.name))
out = pd.DataFrame(rows)
assert out.event_id.is_unique
out.to_csv(OUT, index=False)
print(f"events {len(out)} | one PERMNO {out.permno.notna().sum()} | none {(out.n_match == 0).sum()} | "
      f"several, unresolved {(out.permno.isna() & (out.n_match > 1)).sum()} | S&P 500 on day 0 (CRSP) "
      f"{out.sp500_crsp.value_counts().to_dict()} | from {LIST.name}")
