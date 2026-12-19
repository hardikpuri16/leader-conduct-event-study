"""Phase 6 step 6.1: personal-shock discovery routes P1 (Gentry seeds) and P2 (8-K rescan). CODEBOOK §1.3 (locked).

P1: Gentry S&P 500 CEO exits with departure code 1 (death) or 2 (illness), from the same S&P 500 subset as the
    comparison sample (data/interim/gentry_comparison_sp500.csv). Each is a seed to be traced to its first disclosure.
P2: the stored Item 5.02 texts (data/raw/edgar/text_5_02, no network) rescanned for the §1.3 keyword list. The terms
    are split (2026-12-18 review fix) into STRONG (they name a personal event: "passed away", "medical leave", ...) and
    WEAK (common in biographies and contracts: "death", "cancer", "treatment", ...).
    - a STRONG-term prose sentence is a hit whenever the filing names a leader role anywhere (roles are often named in
      the sentence before), with no contract-wording filter;
    - a WEAK-term sentence is a hit only with a role word in the same sentence and no contract wording (s25's filter).
    Every hit goes to hand review (s64); the filters only limit the review, they never decide inclusion.
Writes data/interim/p1_gentry_seeds.csv and data/interim/p2_8k_hits.csv. Usage (from src/): ../.venv/bin/python s62_p_discovery.py
"""
import gzip
import re

import pandas as pd

import p_lock_check  # noqa: F401  (stops if CODEBOOK §1.3 / §12.1 changed since the lock)
from common import INTERIM, RAW

# --- P1 ---
g = pd.read_csv(INTERIM/"gentry_comparison_sp500.csv")
p1 = g[g.departure_code.isin([1, 2])].copy()
assert len(p1) == 34, len(p1)  # CODEBOOK §1.3: 34 seeds
p1["shock_hint"] = p1.departure_code.map({1: "DEATH", 2: "ILLNESS"})
p1 = p1[["dismissal_dataset_id", "coname", "ticker", "cik", "exec_fullname", "departure_code", "shock_hint",
         "date_departure_announced", "left_ceo_office", "notes", "sources", "eight_ks"]]
p1.insert(0, "cand_id", [f"PG{i:02d}" for i in range(1, len(p1) + 1)])
p1.to_csv(INTERIM/"p1_gentry_seeds.csv", index=False)
print("P1 seeds:", len(p1), p1.shock_hint.value_counts().to_dict())

# --- P2 ---
TERMS = ["passed away", "died", "death", "medical leave", "leave of absence", "health reasons", "health issue",
         "medical condition", "diagnosed", "cancer", "illness", "surgery", "hospitalized", "hospitalised",
         "heart attack", "stroke", "treatment"]  # CODEBOOK §1.3, fixed before collection
TERM_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in TERMS) + r")\b", re.I)
WEAK = ["death", "cancer", "illness", "surgery", "stroke", "treatment"]
STRONG_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in TERMS if t not in WEAK) + r")\b", re.I)
LEADER = re.compile(r"chief executive|\bCEO\b|chairman|chairwoman|chair of the board|executive chair|founder|"
                    r"\bpresident\b", re.I)
# Copied from s25_d3_8k_scan.py (importing s25 would run its download loop): contract-wording filter and sentence split.
CONTRACT = re.compile(r"\b(?:if|in the event|upon a|subject to|shall|would|defined|definition|means|including, without limitation|other than for|without cause|good reason|clawback|repay|forfeit\w*|risk|may|could|for any reason|in each case"
                      r"|within (?:\w+ )?(?:\(\d+\) )?(?:months|years)"
                      r"|terminat\w* (?:his |her )?(?:employment )?(?:for|due to) (?:certain )?(?:misconduct|cause|a violation))\b", re.I)
SENT = re.compile(r"(?<=[.;!?])\s+(?=[A-Z“\"(])")
ABBREV = re.compile(r"(?:\b(?:Mr|Ms|Mrs|Dr|Messrs|Jr|Sr|Inc|Co|Corp|No|St|U\.S)\.)$")
WORDY = re.compile(r"[A-Za-z]{2,}")


def clean_sentences(text):
    out = []
    for piece in SENT.split(text):
        if out and ABBREV.search(out[-1]):
            out[-1] += " " + piece
        else:
            out.append(piece)
    return [s for s in out if len(s) > 20 and len("".join(WORDY.findall(s))) / max(len(s), 1) > 0.55]

meta = pd.concat([pd.read_csv(f, usecols=["cik", "entity_name", "accessionNumber", "filingDate", "acceptanceDateTime",
                                          "items", "url"]) for f in sorted(INTERIM.glob("d3_8k_scan_*.csv"))])
meta = meta.drop_duplicates("accessionNumber").set_index("accessionNumber")
rows, n_files = [], 0
for p in sorted((RAW/"edgar/text_5_02").glob("*.txt.gz")):
    n_files += 1
    text = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
    if not TERM_RE.search(text):
        continue
    role_in_filing = bool(LEADER.search(text))
    hits = [s for s in clean_sentences(text)
            if (STRONG_RE.search(s) and role_in_filing) or (TERM_RE.search(s) and LEADER.search(s) and not CONTRACT.search(s))]
    if hits:
        acc = p.name[:-7]
        m = meta.loc[acc] if acc in meta.index else {}
        rows.append({"accessionNumber": acc, **{k: m.get(k) for k in ["cik", "entity_name", "filingDate",
                     "acceptanceDateTime", "items", "url"]},
                     "terms": ";".join(sorted({t.lower() for s in hits for t in TERM_RE.findall(s)})),
                     "n_sent": len(hits), "snippet": " … ".join(s[:400] for s in hits[:3])})
p2 = pd.DataFrame(rows).sort_values(["filingDate", "accessionNumber"])
p2.insert(0, "cand_id", "P8_" + p2.accessionNumber)  # stable id: the accession number, not the row order
p2.to_csv(INTERIM/"p2_8k_hits.csv", index=False)
print(f"P2: {n_files} texts scanned, {len(p2)} with a hit sentence; missing metadata {p2.entity_name.isna().sum()}")
print("term counts (filings):", {t: int(p2.terms.str.contains(rf"\b{t}\b").sum()) for t in TERMS})
