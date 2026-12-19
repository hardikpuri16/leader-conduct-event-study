"""Step 2.4: 8-K filing index for every S&P 500 CIK (2005+) from the EDGAR submissions API.

Metadata only (no documents). Raw JSON kept gzipped in data/raw/edgar/submissions/.
Output: data/interim/edgar_8k_index.parquet, one row per 8-K / 8-K/A with its item list."""
import gzip, json
import pandas as pd
from common import RAW, INTERIM, LOGS, SecSession

s = SecSession(rate=8)
raw = RAW/"edgar/submissions"
raw.mkdir(parents=True, exist_ok=True)
ciks = sorted({int(c) for c in pd.read_csv(INTERIM/"sp500_intervals_cik.csv").cik.dropna()})
KEEP = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument"]


def fetch(name):
    path = raw/(name + ".gz")
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    r = s.get(f"https://data.sec.gov/submissions/{name}")
    if r is None:
        return None
    path.write_bytes(gzip.compress(r.content))
    return r.json()


rows, missing = [], []
for n, cik in enumerate(ciks):
    main = fetch(f"CIK{cik:010d}.json")
    if main is None:
        missing.append(cik); continue
    blocks = [main["filings"]["recent"]] + [fetch(f["name"]) for f in main["filings"].get("files", [])]
    for b in blocks:
        if not b:
            continue
        df = pd.DataFrame({k: b.get(k, []) for k in KEEP})
        df = df[df.form.isin(["8-K", "8-K/A"]) & (df.filingDate >= "2004-12-01")]
        df.insert(0, "cik", cik); df.insert(1, "entity_name", main.get("name"))
        rows.append(df)
    if n % 100 == 0:
        print(n, "/", len(ciks), flush=True)

idx = pd.concat(rows, ignore_index=True).drop_duplicates("accessionNumber")
idx["items"] = idx["items"].fillna("")
for it in ["5.02", "2.02", "1.01", "2.01", "4.02", "7.01", "8.01"]:
    idx["item_" + it.replace(".", "_")] = idx["items"].str.split(",").map(lambda l: it in [x.strip() for x in l])
idx.to_parquet(INTERIM/"edgar_8k_index.parquet", index=False)
(LOGS/"edgar_missing_ciks.txt").write_text("\n".join(map(str, missing)))
print("CIKs:", len(ciks), "| not found:", len(missing), "| 8-K rows:", len(idx))
print("rows with Item 5.02:", idx.item_5_02.sum(), "| 2.02:", idx.item_2_02.sum(),
      "| 1.01:", idx.item_1_01.sum(), "| 2.01:", idx.item_2_01.sum(), "| 4.02:", idx.item_4_02.sum())
print("8-Ks with empty item list:", (idx["items"] == "").sum())
print("5.02 by year:", idx[idx.item_5_02].filingDate.str[:4].value_counts().sort_index().to_dict())
