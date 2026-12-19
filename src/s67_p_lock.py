"""Phase 6 step 6.2 (end): lock the personal-shock list. No returns are read or computed here.

Step 1  python s67_p_lock.py --prep     kept rows with their final day 0 and CIK -> data/interim/p_lock_input.csv
Step 2  ../.venv-wrds/bin/python s65a_p_crsp_member.py --input ../data/interim/p_lock_input.csv
            --output ../data/raw/wrds/p_member_lock.csv          (S&P 500 membership on the final day 0, CRSP)
Step 3  python s67_p_lock.py --lock     checks, then data/shock_list_locked.csv and its sha256

Run only after coder 2 disagreements are settled in data/interim/p_screen_decisions.csv.
"""
import argparse, hashlib, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEC, FP = ROOT/"data/interim/p_screen_decisions.csv", ROOT/"data/interim/p_screen_firstpass.csv"
INP, MEM = ROOT/"data/interim/p_lock_input.csv", ROOT/"data/raw/wrds/p_member_lock.csv"
OUT = ROOT/"data/shock_list_locked.csv"
CORE = {"ceo", "chair", "founder_in_role"}
EXT = {"director", "executive", "unit_ceo", "founder_no_role", "family_heir"}
TYPES = {"ILLNESS", "MEDLEAVE", "DEATH", "VIOLENCE", "FAMILY"}
PERIOD = (pd.Timestamp("2005-01-03"), pd.Timestamp("2025-12-31"))


def kept():
    d = pd.read_csv(DEC, dtype=str)
    f = pd.read_csv(FP, dtype=str).set_index("cand_id")
    k = d[d.decision == "keep"].copy()
    fp = lambda c, col: f.loc[c, col] if c in f.index else None
    k["day0"] = [h if isinstance(h, str) else fp(c, "day0") for c, h in zip(k.cand_id, k.day0_hand)]
    # cik: first pass, else the "(cik N)" a hand row carries in its note
    k["cik"] = [fp(c, "cik") if isinstance(fp(c, "cik"), str) else
                (m.group(1) if (m := re.search(r"\(cik (\d+)", str(n))) else None) for c, n in zip(k.cand_id, k.note)]
    k["firm"] = [fp(c, "firm") for c in k.cand_id]
    k["person"] = [fp(c, "person") if c in f.index else str(n).split(" (cik")[0] for c, n in zip(k.cand_id, k.note)]
    # time_known: the first pass knew the time and day 0 was not moved, or the hand basis names a clock time
    k["time_known"] = [int((fp(c, "time_known") == "1" and (not isinstance(h, str) or h == fp(c, "day0")))
                           or bool(re.search(r"\b\d{1,2}:\d\d\b", str(b))))
                       for c, h, b in zip(k.cand_id, k.day0_hand, k.date_basis)]
    return k


def prep():
    k = kept()
    k[["cand_id", "cik", "day0"]].to_csv(INP, index=False)
    print(f"{len(k)} kept rows -> {INP.name} (missing cik {k.cik.isna().sum()}, missing day0 {k.day0.isna().sum()})")


def lock():
    k = kept()
    m = pd.read_csv(MEM, dtype=str).set_index("cand_id")
    k["permno"] = k.cand_id.map(m.permno)
    k["sp500_crsp"] = k.cand_id.map(m.sp500_crsp)
    k["core"] = k.leader_role.isin(CORE).astype(int)
    k["gone_day0"] = ((k.shock_type == "DEATH") | (k.exit_same_day == "1")).astype(int)
    k["soft_verify"] = k[["note", "date_basis", "source_1", "source_2"]].fillna("").apply(
        lambda r: int("VERIFY" in " ".join(r)), axis=1)
    fd = k.stage == "FIRST_DISCLOSURE"
    cal = set(pd.read_parquet(ROOT/"data/raw/wrds/dsf_events.parquet", columns=["dlycaldt"]).dlycaldt.dt.normalize())
    d0 = pd.to_datetime(k.day0)
    problems = {
        "role not in §2 lists": k[~k.leader_role.isin(CORE | EXT)].cand_id.tolist(),
        "type not in §1.3": k[~k.shock_type.isin(TYPES)].cand_id.tolist(),
        "FD without two sources": k[fd & (k.source_1.isna() | k.source_2.isna())].cand_id.tolist(),
        "FD day 0 outside period": k[fd & ~d0.between(*PERIOD)].cand_id.tolist(),
        "FD day 0 not a trading day": k[fd & ~d0.isin(cal)].cand_id.tolist(),
        "FD not an S&P 500 member on day 0 (CRSP)": k[fd & (k.sp500_crsp != "1")].cand_id.tolist(),
        "story with two first disclosures at one firm": k[fd].groupby(["story_id", "cik"]).filter(lambda g: len(g) > 1).cand_id.tolist(),
    }
    bad = {p: v for p, v in problems.items() if v}
    if bad:
        for p, v in bad.items():
            print(f"FAIL {p}: {v}")
        raise SystemExit("not locked: fix the rows above in p_screen_decisions.csv (or record a ruling), then rerun")
    cols = ["cand_id", "story_id", "stage", "shock_type", "leader_role", "core", "exit_same_day", "gone_day0", "day0",
            "time_known", "firm", "cik", "permno", "person", "date_basis", "source_1", "source_2", "soft_verify"]
    k.sort_values(["day0", "cand_id"])[cols].to_csv(OUT, index=False)
    h = hashlib.sha256(OUT.read_bytes()).hexdigest()
    f1 = k[fd]
    print(f"locked {len(k)} rows ({fd.sum()} first disclosures: core {f1.core.sum()}, extended {(f1.core == 0).sum()}) "
          f"-> {OUT.name}\nsha256 {h}\ncore FD by type {f1[f1.core == 1].shock_type.value_counts().to_dict()}")


ap = argparse.ArgumentParser()
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--prep", action="store_true"); g.add_argument("--lock", action="store_true")
prep() if ap.parse_args().prep else lock()
