"""Phase 6 step 6.1: apply the P2 hand-review decisions and merge all routes into one candidate list.

Inputs (data/interim):
  p2_8k_hits.csv       from s62 (one row per filing with a hit sentence)
  p2_decisions.csv     hand review, one row per hit, keyed by accessionNumber (keep yes/no, person, role, type, stage,
                       reason, status). Hand-written input; edit it, never the outputs.
  p1_gentry_seeds.csv  from s62;  p3_wikidata_deaths.csv  from s63;  p5_recall.csv  hand-written recall list
Outputs: p2_8k_review.csv (hits + decisions), p_candidates_raw.csv (all routes, one row per route hit).
Stops if any hit has no decision or a decision is still UNREAD. Usage (from src/): ../.venv/bin/python s64_p_candidates.py
"""
import pandas as pd

import p_lock_check  # noqa: F401
from common import INTERIM

h = pd.read_csv(INTERIM/"p2_8k_hits.csv")
d = pd.read_csv(INTERIM/"p2_decisions.csv", dtype=str)
assert d.accessionNumber.is_unique, "duplicate decisions"
missing = set(h.accessionNumber) - set(d.accessionNumber)
assert not missing, f"{len(missing)} hits have no decision, e.g. {sorted(missing)[:3]}"
assert not (d.status == "UNREAD").any(), "some decisions are still UNREAD"
assert d.keep.isin(["yes", "no"]).all()
r = h.merge(d, on="accessionNumber", how="left")
r.to_csv(INTERIM/"p2_8k_review.csv", index=False)

p1 = pd.read_csv(INTERIM/"p1_gentry_seeds.csv")
p3 = pd.read_csv(INTERIM/"p3_wikidata_deaths.csv")
p5 = pd.read_csv(INTERIM/"p5_recall.csv")
k = r[r.keep == "yes"]
c = pd.concat([
    pd.DataFrame({"cand_id": p1.cand_id, "route": "P1", "firm": p1.coname, "ticker": p1.ticker, "person": p1.exec_fullname,
                  "role_hint": "ceo", "type_hint": p1.shock_hint, "stage_hint": "EXIT?",
                  "date_hint": p1.date_departure_announced.fillna(p1.left_ceo_office), "note": p1.notes.astype(str).str[:200]}),
    pd.DataFrame({"cand_id": k.cand_id, "route": "P2", "firm": k.entity_name, "ticker": None, "person": k.person,
                  "role_hint": k.role_hint, "type_hint": k.type_hint, "stage_hint": k.stage_hint,
                  "date_hint": k.filingDate, "note": k.review_note, "url": k.url}),
    pd.DataFrame({"cand_id": p3.cand_id, "route": "P3", "firm": p3.company_wd, "ticker": None, "person": p3.person_name,
                  "role_hint": p3.role, "type_hint": "DEATH", "stage_hint": "FIRST_DISCLOSURE?", "date_hint": p3.death,
                  "note": p3.p3_reason}),
    pd.DataFrame({"cand_id": p5.cand_id, "route": "P5", "firm": p5.firm, "ticker": p5.ticker, "person": p5.person,
                  "role_hint": p5.role_hint, "type_hint": p5.type_hint, "stage_hint": p5.stage_hint,
                  "date_hint": p5.approx_date, "note": p5.note}),
], ignore_index=True)
c["date_hint"] = pd.to_datetime(c.date_hint, errors="coerce").dt.date
assert c.cand_id.is_unique and c.date_hint.notna().all()
c = c.sort_values(["date_hint", "firm", "cand_id"])
c.to_csv(INTERIM/"p_candidates_raw.csv", index=False)
print(f"P2: {len(h)} hits, {len(k)} kept | candidates: {len(c)}", c.route.value_counts().to_dict())
print("P2 kept by role:", k.role_hint.value_counts().to_dict())
