"""Step 2.3: leader roster from Wikidata (fallback until ExecuComp).

For every CIK in the S&P 500 interval table: CEOs (P169) with start/end qualifiers,
founders (P112) and chairpersons (P488), each with their English Wikipedia article.
Gentry departing-CEO names are appended as a second source. Raw JSON is kept."""
import json, time
import pandas as pd
import requests
from common import RAW, INTERIM, log_download, EDGAR_UA

UA = f"leader-event-study/0.1 (research; {EDGAR_UA})"  # contact details come from .env
Q = """SELECT ?cik ?co ?coLabel ?role ?p ?pLabel ?start ?end ?art WHERE {
  VALUES ?cik { %s }
  ?co wdt:P5531 ?cik .
  { ?co p:P169 ?st . ?st ps:P169 ?p . BIND("ceo" AS ?role) }
  UNION { ?co p:P112 ?st . ?st ps:P112 ?p . BIND("founder" AS ?role) }
  UNION { ?co p:P488 ?st . ?st ps:P488 ?p . BIND("chair" AS ?role) }
  OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end }
  OPTIONAL { ?art schema:about ?p ; schema:isPartOf <https://en.wikipedia.org/> }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""

ivs = pd.read_csv(INTERIM/"sp500_intervals_cik.csv").dropna(subset=["cik"])
ciks = sorted({int(c) for c in ivs.cik})
out, raw_dir = [], RAW/"wikidata"
raw_dir.mkdir(parents=True, exist_ok=True)
for i in range(0, len(ciks), 25):
    batch = ciks[i:i + 25]
    values = " ".join(f'"{c:010d}"' for c in batch)
    for attempt in range(4):
        r = requests.get("https://query.wikidata.org/sparql", params={"query": Q % values},
                         headers={"User-Agent": UA, "Accept": "application/sparql-results+json"}, timeout=120)
        if r.status_code == 200:
            break
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    p = raw_dir/f"leaders_batch_{i // 25:03d}.json"
    p.write_bytes(r.content)
    log_download(p, "https://query.wikidata.org/sparql", f"leader roster batch {i // 25}")
    for b in r.json()["results"]["bindings"]:
        out.append({k: v["value"] for k, v in b.items()})
    time.sleep(1)

w = pd.DataFrame(out)
w["cik"] = w["cik"].astype(int)
w["person_qid"] = w["p"].str.rsplit("/", n=1).str[-1]
w["enwiki"] = w.get("art", pd.Series(dtype=str)).str.replace("https://en.wikipedia.org/wiki/", "", regex=False)
for c in ["start", "end"]:
    w[c] = pd.to_datetime(w.get(c), errors="coerce", utc=True).dt.date
w = w.rename(columns={"coLabel": "company_wd", "pLabel": "person_name"})
w = w[["cik", "company_wd", "role", "person_name", "person_qid", "start", "end", "enwiki"]].drop_duplicates()
w["source"] = "wikidata"

# Gentry departing CEOs (S&P 500 rows only) as a second source
g = pd.concat([pd.read_csv(INTERIM/f) for f in ["gentry_conduct_seeds_sp500.csv", "gentry_comparison_sp500.csv"]])
g = g.dropna(subset=["cik"])
g = pd.DataFrame({"cik": g.cik.astype(int), "company_wd": g.coname, "role": "ceo", "person_name": g.exec_fullname,
                  "person_qid": None, "start": None, "end": g.left_ceo_office, "enwiki": None, "source": "gentry"})
roster = pd.concat([w, g], ignore_index=True)
roster.to_csv(INTERIM/"leader_roster.csv", index=False)

ceo = w[w.role == "ceo"]
print("CIKs queried:", len(ciks), "| CIKs found in Wikidata:", w.cik.nunique(), "| with >=1 CEO:", ceo.cik.nunique())
print("person rows by role:", w.role.value_counts().to_dict())
print("CEO rows with start date:", ceo.start.notna().mean().round(2), "| with enwiki article:", ceo.enwiki.notna().mean().round(2))
print("Gentry CEO rows added:", len(g))
