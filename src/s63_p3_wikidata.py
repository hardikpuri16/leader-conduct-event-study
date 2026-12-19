"""Phase 6 step 6.1, route P3 (CODEBOOK §1.3): deaths in office from Wikidata.

Takes the Wikidata people already in data/interim/leader_roster.csv (CEOs P169, chairs P488, founders P112 of every
S&P 500 CIK, built by s23) and asks Wikidata for their date of death (P570). Keeps deaths from 2005-01-03 to
2025-12-31 where the person held the CEO or chair role at death (start <= death, end missing or >= death - 31 days),
or is a founder (role at death checked at screening). Raw JSON kept in data/raw/wikidata/deaths_batch_*.json.
User-Agent is generic (no personal details). Usage (from src/): ../.venv/bin/python s63_p3_wikidata.py
"""
import json
import time

import pandas as pd
import requests

import p_lock_check  # noqa: F401
from common import INTERIM, RAW, log_download

UA = "leader-event-study/0.1 (academic research script)"
Q = """SELECT ?p ?death WHERE { VALUES ?p { %s } ?p wdt:P570 ?death . }"""

r_ = pd.read_csv(INTERIM/"leader_roster.csv")
w = r_[(r_.source == "wikidata") & r_.person_qid.notna()].copy()
qids = sorted(w.person_qid.unique())
deaths = []
for i in range(0, len(qids), 200):
    p = RAW/"wikidata"/f"deaths_batch_{i // 200:03d}.json"
    if not p.exists():
        for attempt in range(4):
            resp = requests.get("https://query.wikidata.org/sparql",
                                params={"query": Q % " ".join(f"wd:{q}" for q in qids[i:i + 200])},
                                headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=120)
            if resp.status_code == 200:
                break
            time.sleep(10 * (attempt + 1))
        resp.raise_for_status()
        p.write_bytes(resp.content)
        log_download(p, "https://query.wikidata.org/sparql", f"P3 death dates batch {i // 200}")
        time.sleep(1)
    for b in json.loads(p.read_bytes())["results"]["bindings"]:
        deaths.append({"person_qid": b["p"]["value"].rsplit("/", 1)[-1], "death": b["death"]["value"][:10]})

d = pd.DataFrame(deaths).drop_duplicates("person_qid")
d["death"] = pd.to_datetime(d.death, errors="coerce")
m = w.merge(d, on="person_qid")
m = m[(m.death >= "2005-01-03") & (m.death <= "2025-12-31")]
for c in ["start", "end"]:
    m[c] = pd.to_datetime(m[c], errors="coerce")
in_role = (m.role.isin(["ceo", "chair"]) & (m.start.isna() | (m.start <= m.death))
           & (m.end.isna() | (m.end >= m.death - pd.Timedelta(days=31))))
m["p3_reason"] = None
m.loc[in_role, "p3_reason"] = "role held at death"
m.loc[~in_role & (m.role == "founder"), "p3_reason"] = "founder: role at death to check"
m = m[m.p3_reason.notna()].sort_values("death")
m.insert(0, "cand_id", [f"PW{i:03d}" for i in range(1, len(m) + 1)])
m.to_csv(INTERIM/"p3_wikidata_deaths.csv", index=False)
print(f"people queried {len(qids)}, with a death date {len(d)}, in 2005-2025 and kept {len(m)}:",
      m.p3_reason.value_counts().to_dict())
