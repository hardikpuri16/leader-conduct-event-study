"""Step 4.6 helper: announcement-date candidates for comparison rows dated only by the left-office date (date_check).

These rows have no CIK in Gentry, so s55 found no 8-K. CIK from Compustat (data/raw/wrds/comparison_cik.csv, gvkey ->
cik, pulled 2026-12-16). For each row: 8-Ks with Item 5.02 filed in [left - 400 days, left + 5 days]; the candidate is
the earliest whose text names the CEO's surname next to CEO-change wording. Candidates are suggestions for the hand
check, not final dates. Submissions JSON and 8-K text are cached in the existing data/raw/edgar folders.
Output: data/interim/comparison_date_candidates.csv. Usage (from src/): ../.venv/bin/python s55b_comparison_dates.py
"""
import gzip, json, re
import pandas as pd
from common import RAW, INTERIM, SecSession
import html

DOC, TYPE = re.compile(r"<DOCUMENT>(.*?)</DOCUMENT>", re.S), re.compile(r"<TYPE>([^\n<]+)")
def extract(raw):
    """Copy of s25_d3_8k_scan.extract (importing s25 runs its whole scan): 8-K body + EX-99 exhibits as plain text."""
    parts = []
    for d in DOC.findall(raw):
        t = (TYPE.search(d).group(1).strip().upper() if TYPE.search(d) else "")
        if t.startswith("8-K") or t.startswith("EX-99"):
            body = re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", " ", d))
            parts.append(f"[[{t}]] " + re.sub(r"\s+", " ", html.unescape(body)))
    return "\n".join(parts)

s = SecSession(rate=8)
SUB, TXT = RAW/"edgar/submissions", RAW/"edgar/text_5_02"
CHANGE = re.compile(r"retire\w*|resign\w*|step(?:s|ped)? down|succeed\w*|successor|transition\w*|will (?:leave|depart)", re.I)
CEO = re.compile(r"chief executive officer|\bCEO\b", re.I)

def sub(name):
    p = SUB/(name + ".gz")
    if not p.exists():
        r = s.get(f"https://data.sec.gov/submissions/{name}")
        if r is None:
            return None
        p.write_bytes(gzip.compress(r.content))
    return json.loads(gzip.decompress(p.read_bytes()))

def filings(cik):
    m = sub(f"CIK{cik:010d}.json")
    if m is None:
        return pd.DataFrame()
    bl = [m["filings"]["recent"]] + [sub(f["name"]) for f in m["filings"].get("files", [])]
    k = ["accessionNumber", "filingDate", "acceptanceDateTime", "form", "items"]
    d = pd.concat([pd.DataFrame({x: b.get(x, []) for x in k}) for b in bl if b])
    return d[d.form.eq("8-K") & d["items"].fillna("").str.contains("5.02", regex=False)]

def text(cik, acc):
    p = TXT/f"{acc}.txt.gz"
    if not p.exists():
        r = s.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt")
        p.write_bytes(gzip.compress((extract(r.text) if r is not None else "").encode()))
    return gzip.decompress(p.read_bytes()).decode("utf-8", "replace")

def surname(full):
    """'Arthur D. Collins, Jr.' -> 'Collins'; 'Raymond V. Gilmartin' -> 'Gilmartin'."""
    w = [x for x in re.split(r"[ ,]+", full.split(",")[0]) if x and not re.fullmatch(r"(?:jr|sr|ii|iii|iv)\.?", x, re.I)]
    return w[-1]

assert surname("Arthur D. Collins, Jr.") == "Collins" and surname("Robert Holmes Swan") == "Swan"
assert surname("Hans Christian Helmerich, III") == "Helmerich"

c = pd.read_csv(INTERIM/"comparison_check.csv")
c = c[c.date_check == 1].merge(pd.read_csv(RAW/"wrds/comparison_cik.csv")[["gvkey", "cik"]].rename(columns={"cik": "cik_cs"}),
                               on="gvkey", how="left")
c["cik"] = c.cik.fillna(c.cik_cs)
rows = []
for _, r in c.iterrows():
    left, name = pd.Timestamp(r.left_ceo_office), surname(r.exec_fullname)
    f = filings(int(r.cik))
    f = f[pd.to_datetime(f.filingDate).between(left - pd.Timedelta(days=400), left + pd.Timedelta(days=5))].sort_values("filingDate") if len(f) else f
    hit = None
    for _, k in f.iterrows():
        t = text(int(r.cik), k.accessionNumber)
        near = [m for m in re.finditer(re.escape(name), t) if CEO.search(t[max(0, m.start()-300):m.end()+300])
                and CHANGE.search(t[max(0, m.start()-300):m.end()+300])]
        if near:
            m = near[0]
            hit = (k.filingDate, k.acceptanceDateTime, k.accessionNumber, re.sub(r"\s+", " ", t[max(0, m.start()-200):m.end()+250]))
            break
    rows.append({"dismissal_dataset_id": r.dismissal_dataset_id, "ticker": r.ticker, "exec_fullname": r.exec_fullname,
                 "left_ceo_office": r.left_ceo_office, "cik": int(r.cik), "n_5_02": len(f),
                 "cand_date": hit[0] if hit else None, "cand_time": hit[1] if hit else None,
                 "cand_acc": hit[2] if hit else None, "cand_snippet": hit[3] if hit else None})
out = pd.DataFrame(rows)
out.to_csv(INTERIM/"comparison_date_candidates.csv", index=False)
print(f"date_check rows {len(out)} | with any 5.02 8-K {int((out.n_5_02 > 0).sum())} | candidate found {out.cand_date.notna().sum()}")
