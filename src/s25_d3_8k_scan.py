"""Step 2.5 / route D3: keyword scan of 8-K Item 5.02 filings for leader personal-conduct wording.

For each filing: download the full submission text file (one request), keep only the
8-K body and EX-99* exhibits, strip HTML, store extracted text (gzipped), then score.
Usage: python s25_d3_8k_scan.py 2024-01-01 [end_date]"""
import gzip, html, re, sys
import pandas as pd
from common import RAW, INTERIM, SecSession

START = sys.argv[1] if len(sys.argv) > 1 else "2024-01-01"
END = sys.argv[2] if len(sys.argv) > 2 else "2100-01-01"
TXT = RAW/"edgar/text_5_02"
TXT.mkdir(parents=True, exist_ok=True)

# --- patterns ------------------------------------------------------------------
LEADER = re.compile(r"chief executive officer|\bCEO\b|president and chief|executive chair|founder", re.I)
CONDUCT = {
    "policy_violation": r"violat\w*\W+(?:\w+\W+){0,6}(?:polic\w*|code of (?:business )?conduct|code of ethics)",
    "code_of_conduct": r"code of (?:business )?(?:conduct|ethics)",
    "relationship": r"(?:consensual|personal|romantic|undisclosed|inappropriate)\s+relationship",
    "personal_conduct": r"personal (?:conduct|behavio\w+)|conduct (?:that (?:was|is) )?(?:not consistent|inconsistent|unbecoming)",
    "misconduct": r"misconduct|inappropriate (?:conduct|behavio\w+|comments?)",
    "harassment": r"harass\w*|hostile work",
    "for_cause": r"for cause|without good reason",
    "investigation": r"(?:board|independent|internal|outside counsel)\W+(?:\w+\W+){0,5}investigat\w*|investigat\w* (?:conducted|led) by",
    "judgment": r"lapse in judgment|poor judgment|error in judgment|lack of candor|not (?:been )?(?:fully )?(?:candid|forthcoming)",
    "expenses": r"(?:personal|improper|unauthorized) (?:use|expenses?)|misuse of (?:company|corporate)",
    "legal_personal": r"\barrest\w*|criminal charge|indict\w*|\bDUI\b|driving under",
    "substance": r"substance|alcohol|intoxicat\w*",
}
DEPART = re.compile(r"resign\w*|terminat\w*|step(?:s|ped)? down|depart\w*|separat\w*|leave of absence|removed", re.I)
CONDUCT_RE = {k: re.compile(v, re.I) for k, v in CONDUCT.items()}
# Weak signal: CEO leaves abruptly (interim CEO named) and the filing gives no reason.
# Many conduct exits look like this in the 8-K (e.g. Intel, June 2018); these go to a news check.
INTERIM_CEO = re.compile(r"interim (?:president and )?chief executive officer|interim CEO|acting chief executive officer", re.I)
# "not due to any disagreement" is boilerplate, so it does not count as a stated reason.
REASON = re.compile(r"retire\w*|health|medical|pursue other|personal reasons|family|succession plan|death|passed away", re.I)

DOC = re.compile(r"<DOCUMENT>(.*?)</DOCUMENT>", re.S)
TYPE = re.compile(r"<TYPE>([^\n<]+)")


def extract(raw):
    parts = []
    for d in DOC.findall(raw):
        t = (TYPE.search(d).group(1).strip().upper() if TYPE.search(d) else "")
        if t.startswith("8-K") or t.startswith("EX-99"):
            body = re.sub(r"(?is)<(script|style).*?</\1>", " ", d)
            body = re.sub(r"(?s)<[^>]+>", " ", body)
            parts.append(f"[[{t}]] " + re.sub(r"\s+", " ", html.unescape(body)))
    return "\n".join(parts)


WORDY = re.compile(r"[A-Za-z]{2,}")
SENT = re.compile(r"(?<=[.;!?])\s+(?=[A-Z“\"(])")
CONTRACT = re.compile(r"\b(?:if|in the event|upon a|subject to|shall|would|defined|definition|means|including, without limitation|other than for|without cause|good reason|clawback|repay|forfeit\w*|risk|may|could|for any reason|in each case"
                      r"|within (?:\w+ )?(?:\(\d+\) )?(?:months|years)"
                      r"|terminat\w* (?:his |her )?(?:employment )?(?:for|due to) (?:certain )?(?:misconduct|cause|a violation))\b", re.I)
EXPENSE_FP = re.compile(r"personal use of (?:the )?(?:company|corporate|its)?\s*(?:-owned |owned |provided |leased )?(?:aircraft|plane|automobile|car)", re.I)


ABBREV = re.compile(r"(?:\b(?:Mr|Ms|Mrs|Dr|Messrs|Jr|Sr|Inc|Co|Corp|No|St|U\.S)\.)$")


def split_sentences(text):
    """Split into sentences, re-joining pieces that ended on an abbreviation such as 'Mr.'."""
    out = []
    for piece in SENT.split(text):
        if out and ABBREV.search(out[-1]):
            out[-1] += " " + piece
        else:
            out.append(piece)
    return out


def clean_sentences(text):
    """Sentences that look like prose (not encoded data)."""
    out = []
    for sent in split_sentences(text):
        if len(sent) > 20 and len("".join(WORDY.findall(sent))) / max(len(sent), 1) > 0.55:
            out.append(sent)
    return out


def conduct_sentences(text):
    """Sentences stating a leader departure/finding together with conduct wording, not contract terms."""
    hits = []
    for sent in clean_sentences(text):
        if EXPENSE_FP.search(sent) or CONTRACT.search(sent):
            continue
        kinds = [k for k, rx in CONDUCT_RE.items() if rx.search(sent)]
        if kinds and (DEPART.search(sent) or re.search(r"determin\w*|found|concluded|investigat\w*", sent, re.I)):
            hits.append((kinds, sent))
    return hits


def snippets(text, rx, n=2, w=160):
    out = []
    for m in rx.finditer(text):
        out.append(text[max(0, m.start() - w): m.end() + w].replace("\n", " "))
        if len(out) >= n:
            break
    return " … ".join(out)


idx = pd.read_parquet(INTERIM/"edgar_8k_index.parquet")
idx = idx[idx.item_5_02 & (idx.filingDate >= START) & (idx.filingDate < END)].reset_index(drop=True)
s = SecSession(rate=8)
rows = []
for n, r in idx.iterrows():
    acc = r.accessionNumber
    p = TXT/f"{acc}.txt.gz"
    if p.exists():
        text = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
    else:
        resp = s.get(f"https://www.sec.gov/Archives/edgar/data/{r.cik}/{acc.replace('-', '')}/{acc}.txt")
        text = extract(resp.text) if resp is not None else ""
        p.write_bytes(gzip.compress(text.encode()))
    cs = conduct_sentences(text)
    hits = {k: sum(k in kinds for kinds, _ in cs) for k in CONDUCT_RE}
    strong = sum(v > 0 for k, v in hits.items() if k not in ("investigation", "for_cause", "code_of_conduct", "substance"))
    rows.append({
        "cik": r.cik, "entity_name": r.entity_name, "accessionNumber": acc, "form": r.form,
        "filingDate": r.filingDate, "acceptanceDateTime": r.acceptanceDateTime, "items": r["items"],
        "leader_mentioned": any(LEADER.search(sent) for _, sent in cs) or bool(LEADER.search(text)) and bool(cs), "departure_language": bool(DEPART.search(text)),
        **{f"kw_{k}": v for k, v in hits.items()},
        "n_conduct_types": sum(v > 0 for v in hits.values()), "n_strong_types": strong,
        "abrupt_interim_no_reason": bool(INTERIM_CEO.search(text)) and bool(DEPART.search(text)) and not REASON.search(text),
        "snippet": " … ".join(sent[:400] for _, sent in cs[:2]),
        "url": f"https://www.sec.gov/Archives/edgar/data/{r.cik}/{acc.replace('-', '')}/{acc}-index.htm",
        "text_chars": len(text),
    })
    if n % 250 == 0:
        print(n, "/", len(idx), flush=True)

out = pd.DataFrame(rows)
# Strong keyword, or (added v0.3, L3Harris 2026) a code-of-conduct finding together with an investigation.
# Since codebook v0.3 other senior executives count too, so a CEO/founder mention is no longer required
# (leader_mentioned is kept as a column for the review).
out["candidate"] = (out.n_strong_types >= 1) | ((out.kw_code_of_conduct > 0) & (out.kw_investigation > 0))
out["news_check"] = ~out.candidate & out.abrupt_interim_no_reason
tag = f"{START[:4]}plus" if END.startswith("2100") else f"{START}_{END}"
out.to_csv(INTERIM/f"d3_8k_scan_{tag}.csv", index=False)
print("filings scanned:", len(out), "| empty text:", (out.text_chars == 0).sum())
print("leader mentioned:", out.leader_mentioned.sum(), "| any conduct keyword:", (out.n_conduct_types > 0).sum(),
      "| candidates (leader + strong keyword):", out.candidate.sum(),
      "| abrupt-exit news checks:", out.news_check.sum())
print("keyword hit counts (filings):", {c[3:]: int((out[c] > 0).sum()) for c in out if c.startswith("kw_")})
