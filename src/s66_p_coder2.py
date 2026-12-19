"""Phase 6 step 6.2: coder 2 blind check of shock type and outcome for every kept first disclosure (plan decision 4).

Coder 1 (Claude, at screening) coded shock_type and exit in data/interim/p_screen_decisions.csv. Coder 2 is Claude
Sonnet via `claude -p` under the user's login, isolated as in s43 (empty temp folder, no tools, settings, MCP or saved
session, fixed system prompt, JSON schema). Coder 2 sees only headlines (from the source URLs or quoted titles) and,
for 8-K hits, the relevant Item 5.02 sentences; never coder 1's codes or notes.

Usage (from src/):  python s66_p_coder2.py --build      write coding/p_coder2/packets.csv (no calls)
                    python s66_p_coder2.py --run        one call per packet; resumes, skips saved answers
                    python s66_p_coder2.py --compare    kappa + disagreement list (coding/p_coder2/disagreements.csv)
"""
import argparse, gzip, hashlib, json, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"coding"/"p_coder2"
RAW = OUT/"raw"
DEC = ROOT/"data"/"interim"/"p_screen_decisions.csv"
FP = ROOT/"data"/"interim"/"p_screen_firstpass.csv"
TXT = ROOT/"data"/"raw"/"edgar"/"text_5_02"
MODEL = "claude-sonnet-5-5"
PROMPT = (ROOT/"coding"/"p_coder2_prompt_v1.md").read_text()
TYPES = ["ILLNESS", "MEDLEAVE", "DEATH", "VIOLENCE", "FAMILY", "NONE", "UNCLEAR"]
SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["shock_type", "leaves_role_day0", "conduct_related", "comment"],
          "properties": {"shock_type": {"enum": TYPES}, "leaves_role_day0": {"enum": [0, 1]},
                         "conduct_related": {"enum": [0, 1]}, "comment": {"type": "string"}}}
ENV = {k: os.environ[k] for k in ("HOME", "USER", "PATH", "LANG", "TMPDIR") if k in os.environ}
KEY = re.compile(r"health|medical|leave of absence|illness|cancer|diagnos|surgery|hospital|stroke|heart|died|death|"
                 r"passed away|passing|deceased|killed|shot|attack|injur|treatment", re.I)


def headline(src):
    """Readable headline from a source string: a quoted title, else the URL slug, else nothing."""
    s = str(src)
    if s == "nan":
        return None
    q = re.search(r"'([^']{12,})'", s)
    if q:
        return q.group(1)
    u = re.search(r"https?://\S+", s)
    if not u:
        return None
    parts = [p for p in re.split(r"[/?=&]", u.group(0).split("://", 1)[1]) if re.search(r"[a-z]{3,}-[a-z]", p, re.I)]
    if not parts:
        return None
    t = max(parts, key=len)
    t = re.sub(r"\.(html?|php|aspx|cms|pdf)$|\b\d{5,}\b|_", " ", t)
    return re.sub(r"\s+", " ", t.replace("-", " ")).strip() or None


def filing_text(cid):
    """Item 5.02 sentences that carry a health/death keyword (8-K hits only)."""
    p = TXT/f"{cid[3:]}.txt.gz"
    if not cid.startswith("P8_") or not p.exists():
        return None
    t = re.sub(r"\s+", " ", gzip.decompress(p.read_bytes()).decode("utf-8", "replace"))
    t = t[t.find("Item 5.02"):] if "Item 5.02" in t else t
    sents = [s for s in re.split(r"(?<=[.!?])\s+", t) if KEY.search(s) and len(s) < 600]
    return " ".join(sents[:4])[:1200] or None


def build():
    d = pd.read_csv(DEC, dtype=str)
    f = pd.read_csv(FP, dtype=str).set_index("cand_id")
    k = d[(d.stage == "FIRST_DISCLOSURE") & (d.decision == "keep")]
    # page titles taken from search results for packets whose sources give no readable headline
    ov = pd.read_csv(OUT/"headline_overrides.csv").groupby("cand_id").headline.apply(list).to_dict()
    firm_by_cik = f.dropna(subset=["cik"]).assign(c=lambda x: x.cik.astype(int)).drop_duplicates("c").set_index("c").firm
    rows = []
    for r in k.itertuples():
        firm = f.loc[r.cand_id, "firm"] if r.cand_id in f.index else None
        cik = re.search(r"\(cik (\d+)\)", str(r.note))  # hand rows (PH*) carry the CIK in the note
        if not isinstance(firm, str) and cik:
            firm = firm_by_cik.get(int(cik.group(1)))
        lines = [f"Company: {firm}"] if isinstance(firm, str) else []
        if r.cand_id in f.index and f.loc[r.cand_id, "route"] == "P1":  # Gentry dataset description (a source, not coder 1)
            lines.append(f"Dataset description: {f.loc[r.cand_id, 'note']}")
        heads = [headline(r.source_1), headline(r.source_2)] + ov.get(r.cand_id, [])
        lines += [f"Headline: {h}" for h in dict.fromkeys(filter(None, heads))]
        ft = filing_text(r.cand_id)
        if ft:
            lines.append(f"SEC filing excerpt: {ft}")
        rows.append(dict(packet_id=r.cand_id, text="\n".join(lines), n_lines=len(lines)))
    p = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    p.to_csv(OUT/"packets.csv", index=False)
    print(f"packets: {len(p)} | with no headline or excerpt: {(p.n_lines <= 1).sum()}")


def claude(user):  # same isolation as s43_coder2.claude (copied: importing s43 runs its CLI)
    cmd = ["claude", "-p", user, "--model", MODEL, "--output-format", "json", "--system-prompt", PROMPT,
           "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
           "--json-schema", json.dumps(SCHEMA)]
    with tempfile.TemporaryDirectory(prefix="pcoder2_") as empty:
        r = subprocess.run(cmd, cwd=empty, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL, env=ENV)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        out = {"is_error": True, "result": (r.stdout + r.stderr)[-2000:]}
    a = out.get("structured_output")
    if not isinstance(a, dict):
        try:
            a = json.loads(out.get("result", ""))
        except (json.JSONDecodeError, TypeError):
            a = None
    ok = isinstance(a, dict) and set(a) == set(SCHEMA["required"]) and a["shock_type"] in TYPES
    return out, a, ok


def run():
    RAW.mkdir(parents=True, exist_ok=True)
    n = bad = 0
    for p in pd.read_csv(OUT/"packets.csv").itertuples():
        sha = hashlib.sha256(p.text.encode()).hexdigest()
        path = RAW/f"{p.packet_id}.json"
        if path.exists() and json.loads(path.read_text()).get("packet_sha256") == sha:
            continue
        for attempt in (1, 2):
            out, a, ok = claude(f"Packet:\n{p.text}")
            if ok:
                break
            if "authenticate" in str(out.get("result", "")).lower():
                sys.exit("Claude Code is not logged in: run `claude auth login` in your own terminal, then rerun.")
            time.sleep(5)
        path.write_text(json.dumps(dict(packet_id=p.packet_id, model_requested=MODEL, packet_sha256=sha, valid=ok,
                                        attempts=attempt, models_used=list(out.get("modelUsage", {})), answer=a,
                                        called_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")), indent=1))
        n += 1
        bad += not ok
    print(f"calls: {n} | invalid: {bad} | saved: {len(list(RAW.glob('*.json')))}")


def kappa(a, b):
    """Cohen's kappa for two equal-length label lists."""
    labs = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b))/len(a)
    pe = sum((list(a).count(l)/len(a))*(list(b).count(l)/len(b)) for l in labs)
    return (po - pe)/(1 - pe) if pe < 1 else 1.0


def compare():
    d = pd.read_csv(DEC, dtype=str).set_index("cand_id")
    pk = pd.read_csv(OUT/"packets.csv").set_index("packet_id")
    rows = []
    for path in sorted(RAW.glob("*.json")):
        j = json.loads(path.read_text())
        a, c1 = j["answer"] or {}, d.loc[j["packet_id"]]
        gone1 = int(c1.shock_type == "DEATH" or c1.exit_same_day == "1")
        rows.append(dict(cand_id=j["packet_id"], role=c1.leader_role, type_1=c1.shock_type, type_2=a.get("shock_type"),
                         gone_1=gone1, gone_2=a.get("leaves_role_day0"), conduct_2=a.get("conduct_related"),
                         comment_2=a.get("comment"), packet=pk.loc[j["packet_id"], "text"]))
    r = pd.DataFrame(rows)
    assert len(r) == len(pk), f"answers {len(r)} != packets {len(pk)}"
    clear = r[~r.type_2.isin(["UNCLEAR"])]
    print(f"packets {len(r)} | UNCLEAR {(r.type_2 == 'UNCLEAR').sum()} | type agreement {(clear.type_1 == clear.type_2).mean():.3f}"
          f" | kappa {kappa(clear.type_1, clear.type_2):.3f} | gone_day0 agreement {(r.gone_1 == r.gone_2).mean():.3f}"
          f" kappa {kappa(r.gone_1, r.gone_2):.3f} | conduct flagged {int(r.conduct_2.sum())}")
    dis = r[(r.type_1 != r.type_2) | (r.gone_1 != r.gone_2) | (r.conduct_2 == 1)]
    dis.to_csv(OUT/"disagreements.csv", index=False)
    print(f"disagreements: {len(dis)} -> {OUT/'disagreements.csv'}")


ap = argparse.ArgumentParser()
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--build", action="store_true"); g.add_argument("--run", action="store_true")
g.add_argument("--compare", action="store_true")
args = ap.parse_args()
assert kappa(["A", "B", "A", "B"], ["A", "B", "A", "B"]) == 1.0 and abs(kappa(["A", "A", "B", "B"], ["A", "B", "A", "B"])) < 1e-9
build() if args.build else run() if args.run else compare()
