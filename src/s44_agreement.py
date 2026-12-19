"""Step 2.8c: coder agreement and recognition (codebook §10 steps 4-5). Runs only after coder 1's lock (§14).

Coder 2 = run code_1 (fixed before looking); run code_2 measures coder 2's own stability.
kappa: Cohen's, unweighted for categories, quadratic-weighted for severity.
Recognition: coder 2's recog call scored against the key (company via ticker or firm name, leader via surname, year).

Writes coding/agreement/: agreement.csv, recognition.csv, adjudication.csv (one row per field where coder 1 and coder 2
run 1 disagree; fill `final` and `reason`, both original codes are kept).
"""
import ast, hashlib, json, re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CODING, INTERIM = ROOT/"coding", ROOT/"data"/"interim"
OUT = CODING/"agreement"
SHEET = CODING/"coding_sheet_coder1_coded.csv"
LOCK = "91ac0abb3dad9636fc4f213ece5fb68c0644f1e3f85685fc139de963e80bbbc0"  # CODEBOOK §14, 2026-11-25
assert hashlib.sha256(SHEET.read_bytes()).hexdigest() == LOCK, "coder 1 sheet differs from the locked file"

FIELDS = ["conduct_type", "conduct_type_2", "conduct_unspecified", "severity", "credibility", "firm_response"]


def norm(df):
    """Same spelling for both coders: types upper case, blank second type = NONE, other fields lower case, '2.0' -> '2'."""
    d = df[["packet_id"] + FIELDS].copy()
    for f in FIELDS:
        v = d[f].astype("string").fillna("").str.strip().str.replace(r"\.0$", "", regex=True)
        d[f] = v.str.upper().replace({"": "NONE"}) if f.startswith("conduct_type") else v.str.lower()
    return d.set_index("packet_id")


def kappa(a, b, weighted=False):
    cats = sorted(set(a) | set(b))
    if len(cats) == 1:
        return 1.0
    ix = {c: i for i, c in enumerate(cats)}
    o = np.zeros((len(cats), len(cats)))
    for x, y in zip(a, b):
        o[ix[x], ix[y]] += 1
    o /= o.sum()
    e = np.outer(o.sum(1), o.sum(0))
    k = np.arange(len(cats))
    w = ((k[:, None] - k[None, :]) / (len(cats) - 1)) ** 2 if weighted else (k[:, None] != k[None, :]).astype(float)
    return 1 - (w*o).sum() / (w*e).sum()


# self-check: perfect agreement = 1; a hand-worked 2x2 (po=.6, pe=.5) = .2
assert kappa(list("aabb"), list("aabb")) == 1 and abs(kappa(list("aaaaabbbbb"), list("aaabbbbbaa")) - 0.2) < 1e-9

c1 = norm(pd.read_csv(SHEET, dtype=str))
raw = {}
for f in (CODING/"coder2"/"raw").glob("*.json"):
    r = json.loads(f.read_text())
    assert r["valid"], f.name
    raw.setdefault(r["task"], {})[r["packet_id"]] = r["answer"]
c2 = {t: norm(pd.DataFrame.from_dict(raw[t], orient="index").rename_axis("packet_id").reset_index())
      for t in ("code_1", "code_2")}
assert set(c1.index) == set(c2["code_1"].index) == set(c2["code_2"].index) == set(raw["recog"])
ids = sorted(c1.index)

# --- recognition -----------------------------------------------------------------------------------------------
key = pd.read_csv(CODING/"packet_key.csv").set_index("packet_id")
ev = pd.read_csv(INTERIM/"event_dates_firstpass.csv", parse_dates=["day0"]).set_index("event_id")
src = (ROOT/"src"/"s42_packets.py").read_text()
LEADER_NAME = ast.literal_eval(re.search(r"^LEADER_NAME = (\{.*?^\})", src, re.S | re.M).group(1))
names = pd.concat([pd.read_csv(INTERIM/"sp500_intervals_cik.csv")[["ticker", "name"]],
                   pd.read_csv(INTERIM/"firm_aliases_2015plus.csv")[["ticker", "alias"]].rename(columns={"alias": "name"})])
STOP = {"inc", "corp", "corporation", "company", "co", "the", "group", "holdings", "plc", "ltd", "international", "bank",
        "american", "united", "general", "first", "national", "global", "of", "and", "&",
        # industry words: "Ocwen Financial" must not match "Countrywide Financial"
        "financial", "services", "technologies", "technology", "systems", "airlines", "energy", "communications",
        "entertainment", "brands", "industries", "motors", "motor", "foods", "pharmaceuticals", "resorts", "stores",
        "partners", "capital", "health", "healthcare", "insurance", "solutions", "networks", "media", "platforms"}


def words(s):
    return {w for w in re.findall(r"[a-z0-9]+", str(s).lower()) if w not in STOP and len(w) >= 3}


rec = []
for pid in ids:
    k, g = key.loc[pid], raw["recog"][pid]
    e = ev.loc[k.event_id]
    tickers = {e.ticker} | set(str(e.also_tickers).split(";")) - {"nan"}
    firm = set().union(*(words(n) for n in names[names.ticker.isin(tickers)].name)) | {t.lower() for t in tickers if len(t) >= 3}
    leader = LEADER_NAME.get(k.case_id, e.leader)
    surnames = {p.split()[-1].lower() for p in re.sub(r"\(.*?\)", "", str(leader)).split("/") if p.split()}
    guess_t = str(g["ticker_guess"] or "").upper().replace("$", "").strip()
    rec.append(dict(packet_id=pid, case_id=k.case_id, stage_hint=k.stage_hint,
                    company_ok=int(guess_t in tickers or bool(words(g["company_guess"]) & firm)),
                    leader_ok=int(bool(words(g["leader_guess"]) & surnames)),
                    year_ok=int(g["year_guess"] is not None and abs(g["year_guess"] - e.day0.year) <= 1),
                    confidence=g["confidence"], company_guess=g["company_guess"], ticker_guess=g["ticker_guess"],
                    leader_guess=g["leader_guess"], year_guess=g["year_guess"], true_ticker=e.ticker, true_leader=leader,
                    true_year=e.day0.year))
rec = pd.DataFrame(rec).set_index("packet_id")
rec["recognised"] = rec.company_ok | rec.leader_ok

# --- agreement -------------------------------------------------------------------------------------------------
rows = []
for comp, a, b in [("coder1_vs_coder2", c1, c2["code_1"]), ("coder2_run1_vs_run2", c2["code_1"], c2["code_2"])]:
    for subset, sel in [("all", ids), ("not_recognised", list(rec.index[rec.recognised == 0])),
                        ("recognised", list(rec.index[rec.recognised == 1]))]:
        if comp != "coder1_vs_coder2" and subset != "all":
            continue
        for f in FIELDS:
            x, y = a.loc[sel, f].tolist(), b.loc[sel, f].tolist()
            rows.append(dict(comparison=comp, subset=subset, field=f, n=len(sel),
                             pct_agree=round(100*np.mean([i == j for i, j in zip(x, y)]), 1),
                             kappa=round(kappa(x, y), 3),
                             kappa_weighted=round(kappa(x, y, True), 3) if f == "severity" else None))
agree = pd.DataFrame(rows)

# --- adjudication sheet ----------------------------------------------------------------------------------------
text = pd.read_csv(SHEET, dtype=str).set_index("packet_id")
adj = [dict(packet_id=p, field=f, coder1=c1.at[p, f], coder2_run1=c2["code_1"].at[p, f], coder2_run2=c2["code_2"].at[p, f],
            coder2_comment=raw["code_1"][p]["comment"], coder1_comment=text.at[p, "comment"], final="", reason="",
            text=text.at[p, "text"])
       for p in ids for f in FIELDS if c1.at[p, f] != c2["code_1"].at[p, f]]

OUT.mkdir(exist_ok=True)
agree.to_csv(OUT/"agreement.csv", index=False)
rec.to_csv(OUT/"recognition.csv")
target = OUT/"adjudication.csv"
if target.exists() and pd.read_csv(target, dtype=str)[["final", "reason"]].notna().any().any():
    target = OUT/"adjudication_NEW.csv"  # never overwrite decisions already entered
pd.DataFrame(adj).to_csv(target, index=False)

pd.set_option("display.width", 200)
print(agree.to_string(index=False))
print(f"\nrecognition (n={len(rec)}): company {rec.company_ok.mean():.0%}, leader {rec.leader_ok.mean():.0%}, "
      f"either {rec.recognised.mean():.0%}, year ±1 {rec.year_ok.mean():.0%}, "
      f"median confidence {rec.confidence.median():.0f}")
print(f"adjudication rows: {len(adj)} (packets with any disagreement: {len({a['packet_id'] for a in adj})}) -> {target.name}")
