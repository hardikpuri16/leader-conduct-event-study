"""Phase 6 step 6.2: S&P 500 membership on day 0 from CRSP for the personal-shock candidates (codebook §3 primary source).
Runs in .venv-wrds. CIK -> GVKEY (comp.company) -> PERMNO (crsp.ccmxpf_lnkhist LC/LU, linked on day 0) ->
crsp.dsp500list_v2. Reads data/interim/p_screen_firstpass.csv (s65). No returns.
Output (CRSP-derived, research use only, not shared): data/raw/wrds/p_member.csv (cand_id, gvkey, permno, crsp_conm,
sp500_crsp: 1/0, or empty when no link or day 0 is after CRSP's last date).
Usage (from src/): ../.venv-wrds/bin/python s65a_p_crsp_member.py [--input FILE --output FILE]
"""
import argparse
import pandas as pd
import wrds

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
INTERIM, RAW = ROOT/"data/interim", ROOT/"data/raw"  # common.py needs requests, not in .venv-wrds

ap = argparse.ArgumentParser()  # s67 reuses this with the final day 0 of every kept row
ap.add_argument("--input", default=str(INTERIM/"p_screen_firstpass.csv"), help="needs cand_id, cik, day0")
ap.add_argument("--output", default=str(RAW/"wrds/p_member.csv"))
args = ap.parse_args()
c = pd.read_csv(args.input, parse_dates=["day0"]).dropna(subset=["cik"])
db = wrds.Connection(wrds_username="hardikpuri")
comp = db.raw_sql("select gvkey, conm, cik from comp.company where cik is not null")
comp["cik"] = comp.cik.astype(int)
ccm = db.raw_sql("select gvkey, lpermno as permno, linkdt, linkenddt from crsp.ccmxpf_lnkhist where linktype in ('LC','LU') "
                 "and linkprim in ('P','C')", date_cols=["linkdt", "linkenddt"])
sp = db.raw_sql("select permno, mbrstartdt, mbrenddt from crsp.dsp500list_v2", date_cols=["mbrstartdt", "mbrenddt"])
last = sp.mbrenddt.max()  # current members end on the file's last date
db.close()
ccm["linkenddt"] = ccm.linkenddt.fillna(pd.Timestamp("2099-12-31"))

rows = []
for r in c.itertuples():
    g = comp[comp.cik == int(r.cik)]
    l = ccm[ccm.gvkey.isin(g.gvkey) & (ccm.linkdt <= r.day0) & (ccm.linkenddt >= r.day0)]
    out = {"cand_id": r.cand_id, "gvkey": ",".join(g.gvkey), "crsp_conm": ",".join(g.conm),
           "permno": ",".join(str(int(p)) for p in sorted(l.permno.unique())), "sp500_crsp": pd.NA}
    if len(l) and r.day0 <= last:
        s = sp[sp.permno.isin(l.permno)]
        out["sp500_crsp"] = int(((s.mbrstartdt <= r.day0) & (s.mbrenddt >= r.day0)).any())
    rows.append(out)
o = pd.DataFrame(rows)
o.to_csv(args.output, index=False)
print(len(o), "rows; linked", (o.permno != "").sum(), "; member", (o.sp500_crsp == 1).sum(), "; not", (o.sp500_crsp == 0).sum(),
      "; CRSP last date", last.date())
