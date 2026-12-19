"""Step 4.7: Phase 4 report (PHASE4_PLAN 4.7). Main .venv.

Runs the result scripts in order and collects their output:
  s53_cross_section.py (H2, H3, H6, robustness) -> logs/h2_h6_results.csv
  s54_h4_reversal.py   (H4)                     -> logs/h4_results.csv
  s57_h5.py            (H5)                     -> logs/h5_results.csv
Writes logs/phase4_results.txt (their printouts) and logs/phase4_results.csv (all rows, with a `part` column).
Run only after the hand checks: leader_vars_check.csv applied in s51 (founder_ceo, leader_outcome) and the comparison
list locked (s56a) with its sealed CARs (s56b, s47 --comparison, s48 --real --comparison).
--simulated: every script on random CARs; prints only, writes nothing.
Usage (from src/): ../.venv/bin/python s58_phase4_report.py [--simulated]
"""
import subprocess
import sys

import pandas as pd

from common import LOGS

SIM = "--simulated" in sys.argv
PARTS = [("H2, H3, H6", "s53_cross_section.py", "h2_h6_results.csv"), ("H4", "s54_h4_reversal.py", "h4_results.csv"),
         ("H5", "s57_h5.py", "h5_results.csv")]
text = []
for part, script, _ in PARTS:
    r = subprocess.run([sys.executable, script] + (["--simulated"] if SIM else []), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 0, f"{script} failed:\n{r.stderr[-2000:]}"
    text.append(f"{'=' * 20} {part} ({script}) {'=' * 20}\n{r.stdout}")
if SIM:
    print("\n".join(text)[:3000], "\n... SIMULATED run: nothing written")
else:
    (LOGS/"phase4_results.txt").write_text("\n".join(text))
    pd.concat([pd.read_csv(LOGS/f).assign(part=p) for p, _, f in PARTS]).to_csv(LOGS/"phase4_results.csv", index=False)
    print("wrote logs/phase4_results.txt and logs/phase4_results.csv")
