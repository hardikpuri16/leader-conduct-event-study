"""Step 4.6a: ExecuComp rows for the comparison-sample CEOs (PHASE4_PLAN 4.6, Parrino step 2 age). Runs in .venv-wrds.

Gentry carries ExecuComp's co_per_rol (company-person-role id), so rows are pulled by that id: no name matching.
Output (WRDS-derived, research use only, not shared): data/raw/wrds/execucomp_comparison.parquet. No returns involved.
Usage: ../.venv-wrds/bin/python s55a_execucomp_comparison.py
"""
from pathlib import Path

import pandas as pd
import wrds

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/"data"/"raw"/"wrds"

g = pd.read_csv(ROOT/"data"/"interim"/"gentry_comparison_sp500.csv")
ids = sorted(g.co_per_rol.dropna().astype(int).unique())
db = wrds.Connection(wrds_username="hardikpuri")
ec = db.raw_sql("select co_per_rol, gvkey, year, exec_fullname, age, ceoann, title, becameceo, leftofc "
                "from comp_execucomp.anncomp where co_per_rol in (" + ",".join(map(str, ids)) + ")",
                date_cols=["becameceo", "leftofc"])
assert not ec.duplicated(["co_per_rol", "year"]).any()
ec.to_parquet(RAW/"execucomp_comparison.parquet", index=False)
print(f"Gentry rows {len(g)} | co_per_rol ids {len(ids)} | found {ec.co_per_rol.nunique()} | rows {len(ec)} | "
      f"with age {ec.age.notna().mean():.2f} | years {ec.year.min()}-{ec.year.max()}")
