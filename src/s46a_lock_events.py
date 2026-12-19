"""Step 3.0 lock: one locked event list (codebook §8, §14) built from s40 (dates, stage, tier), s40b (two sources) and
s41 (flags). Writes data/event_list_locked.csv and prints its sha256, which goes in CODEBOOK §14.

`include` = passes rules 1-3 and 5 (in scope, S&P 500 member on day 0, two sources). GM E019 (old-GM membership) is
`include = pending` until CRSP settles it in step 3.1 (done: member on day 0, so included). Rule 6 (price data) is applied in step 3.3.
`h1_headline` = the headline H1 sample (user, 2026-12-11): included, FIRST_REPORT, core tier, core leader, clean.

Usage: python s46a_lock_events.py
"""
import hashlib

import pandas as pd

from common import INTERIM, ROOT

ev = pd.read_csv(INTERIM/"event_dates_firstpass.csv")
two = pd.read_csv(INTERIM/"two_source_check.csv")[["event_id", "status", "source_1", "source_2"]]
fl = pd.read_csv(INTERIM/"contamination_flags.csv")
FLAGS = ["earn_pm2", "firmnews_pm2", "near_same_firm_pm2", "truncated_20", "crisis", "macro_day0", "clean", "flag_reasons"]

d = (ev.merge(two.rename(columns={"status": "two_source"}), on="event_id", how="left", validate="one_to_one")
       .merge(fl[["event_id"] + FLAGS], on="event_id", how="left", validate="one_to_one"))
scope = d.status.isin(["in_scope_first_pass", "valid_user"])
d["include"] = "no"
d.loc[scope & (d.sp500_member == "yes") & (d.two_source != "hand_fail"), "include"] = "yes"
d.loc[scope & (d.sp500_member == "check_old_GM"), "include"] = "pending"
# Step 3.1 settles old GM's membership from crsp.dsp500list_v2 (s46_crsp_link.py; codebook §14 2026-12-11).
link = ROOT/"data"/"raw"/"wrds"/"event_permno_link.csv"
if link.exists():
    crsp_yes = set(pd.read_csv(link).query("sp500_crsp == 'yes'").event_id)
    d.loc[(d.include == "pending") & d.event_id.isin(crsp_yes), "include"] = "yes"
d["exclude_reason"] = ""
d.loc[~scope, "exclude_reason"] = "status " + d.status
d.loc[scope & (d.sp500_member == "no"), "exclude_reason"] = "not an S&P 500 member (rule 2)"
d.loc[scope & (d.two_source == "hand_fail"), "exclude_reason"] = "fails the two-source rule (rule 5)"
d["h1_headline"] = ((d.include == "yes") & (d.stage_hint == "FIRST_REPORT") & (d.tier == "core") & d.core_leader
                    & (d.clean == 1)).astype(int)
assert d.loc[d.include == "yes", "clean"].notna().all(), "an included event still has clean undecided"
assert d.loc[d.include == "yes", ["day0", "stage_hint", "tier"]].notna().all().all()

cols = ["event_id", "case_id", "ticker", "leader", "leader_role", "core_leader", "conduct_type_hint", "political",
        "stage_hint", "day0", "weekday", "report_time_et", "time_known", "confidence", "tier", "tier_note",
        "exit_same_day", "include", "exclude_reason", "h1_headline", "two_source", "source_1", "source_2"] + FLAGS
out = d[cols].rename(columns={"stage_hint": "stage", "conduct_type_hint": "conduct_type_screen"}).sort_values("event_id")
path = ROOT/"data"/"event_list_locked.csv"
out.to_csv(path, index=False)
inc = out[out.include == "yes"]
print("events:", len(out), "| include:", out.include.value_counts().to_dict())
print("included first reports:", (inc.stage == "FIRST_REPORT").sum(), "| core:", ((inc.stage == "FIRST_REPORT") & (inc.tier == "core")).sum(),
      "| h1_headline:", out.h1_headline.sum(), "(before 2026:", (out.h1_headline.astype(bool) & (out.day0 < "2026-01-01")).sum(), ")")
print("sha256", hashlib.sha256(path.read_bytes()).hexdigest(), path.relative_to(ROOT))
