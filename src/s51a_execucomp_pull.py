"""Step 4.1a: ExecuComp rows for the sample firms (PHASE4_PLAN 4.1). Runs in .venv-wrds (wrds pins pandas < 2.3).

PERMNO -> GVKEY through the CRSP-Compustat link history (crsp.ccmxpf_lnkhist, primary links LC/LU, LINKPRIM P/C),
then every executive-year in comp_execucomp.anncomp for those GVKEYs, 2000-2026. No returns involved.

Outputs (WRDS-derived, research use only, not shared): data/raw/wrds/ccm_link.csv, data/raw/wrds/execucomp_events.parquet.
Usage: ../.venv-wrds/bin/python s51a_execucomp_pull.py
"""
from pathlib import Path

import pandas as pd
import wrds

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/"data"/"raw"/"wrds"

link = pd.read_csv(RAW/"event_permno_link.csv")
permnos = sorted(link.permno.dropna().astype(int).unique())

db = wrds.Connection(wrds_username="hardikpuri")
ccm = db.raw_sql("select gvkey, lpermno as permno, linkdt, linkenddt, linktype, linkprim from crsp.ccmxpf_lnkhist "
                 "where linktype in ('LC','LU') and linkprim in ('P','C') and lpermno in (" + ",".join(map(str, permnos)) + ")",
                 date_cols=["linkdt", "linkenddt"])
gv = sorted(ccm.gvkey.unique())
ec = db.raw_sql("select gvkey, year, execid, exec_fullname, exec_fname, exec_lname, ceoann, pceo, title, age, "
                "becameceo, joined_co, leftofc, leftco, co_per_rol from comp_execucomp.anncomp "
                "where year between 2000 and 2026 and gvkey in (" + ",".join(f"'{g}'" for g in gv) + ")",
                date_cols=["becameceo", "joined_co", "leftofc", "leftco"])

missing = sorted(set(permnos) - set(ccm.permno.astype(int)))
assert not ccm.duplicated(["permno", "gvkey", "linkdt"]).any()
ccm.to_csv(RAW/"ccm_link.csv", index=False)
ec.to_parquet(RAW/"execucomp_events.parquet", index=False)
print(f"PERMNOs {len(permnos)} | linked {ccm.permno.nunique()} | no link: {missing} | GVKEYs {len(gv)}")
print(f"ExecuComp rows {len(ec)} | firms {ec.gvkey.nunique()} | years {ec.year.min()}-{ec.year.max()}")
