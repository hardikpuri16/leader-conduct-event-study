"""Step 2.8b: coder 2 (codebook §10 step 3-4): Claude via Claude Code headless mode (`claude -p`), user's own login.

Per packet, three fresh calls: code_1 and code_2 (same prompt twice, to measure stability; the CLI has no temperature
setting) and recog (guess the company; a separate call so guessing cannot shape the coding).
Isolation per call: a new empty temp folder as working directory, no settings files, no MCP servers, no tools,
a fixed system prompt replacing Claude Code's default, no saved session, pinned model, JSON schema for the answer.

SEALED: answers go to coding/coder2/raw/ and this script prints counts only. Do not open coding/coder2/ until coder
1's coding is locked (§10 step 6). s44 compares the coders after the lock.

Usage (from src/):  python s43_coder2.py --probe      isolation check (prints the model's answer: no packet involved)
                    python s43_coder2.py --limit 5    pilot on the first 5 packets
                    python s43_coder2.py              all packets; resumes, skips calls already saved
                    python s43_coder2.py --packets ../coding/e019/packets.csv --raw ../coding/e019/coder2_raw
                                                      a late packet (GM E019, Phase 4 step 4.0), kept apart from the lock
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CODING = ROOT/"coding"
RAW = CODING/"coder2"/"raw"
MODEL = "claude-sonnet-5-5"
PROMPT_VERSION = "v1"
PROMPT = {"code": (CODING/f"coder2_prompt_{PROMPT_VERSION}.md").read_text(),
          "recog": (CODING/f"coder2_recognition_prompt_{PROMPT_VERSION}.md").read_text()}
TYPES = ["REL", "AFFAIR", "HARASS", "POLICY", "CRIME", "SUBST", "VIRAL"]
SCHEMA = {
    "code": {"type": "object", "additionalProperties": False,
             "required": ["conduct_type", "conduct_type_2", "conduct_unspecified", "severity", "credibility",
                          "firm_response", "comment"],
             "properties": {"conduct_type": {"enum": TYPES}, "conduct_type_2": {"enum": TYPES + [None]},
                            "conduct_unspecified": {"enum": [0, 1]}, "severity": {"enum": [1, 2, 3, 4]},
                            "credibility": {"enum": ["named", "documented", "anonymous"]},
                            "firm_response": {"enum": ["deny", "acknowledge", "investigate", "none"]},
                            "comment": {"type": "string"}}},
    "recog": {"type": "object", "additionalProperties": False,
              "required": ["company_guess", "ticker_guess", "leader_guess", "year_guess", "confidence"],
              "properties": {"company_guess": {"type": ["string", "null"]}, "ticker_guess": {"type": ["string", "null"]},
                             "leader_guess": {"type": ["string", "null"]}, "year_guess": {"type": ["integer", "null"]},
                             "confidence": {"type": "integer", "minimum": 0, "maximum": 100}}},
}
TASKS = [("code_1", "code"), ("code_2", "code"), ("recog", "recog")]
# clean environment: no inherited ANTHROPIC_*/CLAUDE_* variables from a parent Claude Code session (base URL, session ids)
ENV = {k: os.environ[k] for k in ("HOME", "USER", "PATH", "LANG", "TMPDIR") if k in os.environ}


def claude(user, system, schema=None, timeout=300):
    """One isolated headless call. Returns (parsed CLI JSON, seconds)."""
    cmd = ["claude", "-p", user, "--model", MODEL, "--output-format", "json", "--system-prompt", system,
           "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence"]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory(prefix="coder2_") as empty:
        t = time.time()
        r = subprocess.run(cmd, cwd=empty, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           env=ENV)
    try:
        out = json.loads(r.stdout)
    except json.JSONDecodeError:
        out = {"is_error": True, "result": (r.stdout + r.stderr)[-2000:]}
    return out, round(time.time() - t, 1)


def answer(out):
    """The schema-checked answer: structured_output if the CLI gives one, else the result text parsed as JSON."""
    if isinstance(out.get("structured_output"), dict):
        return out["structured_output"]
    try:
        return json.loads(out.get("result", ""))
    except (json.JSONDecodeError, TypeError):
        return None


def valid(a, kind):
    s = SCHEMA[kind]
    return (isinstance(a, dict) and set(a) == set(s["required"])
            and all(a[k] in v["enum"] for k, v in s["properties"].items() if "enum" in v))


ap = argparse.ArgumentParser()
ap.add_argument("--probe", action="store_true")
ap.add_argument("--limit", type=int)
ap.add_argument("--packets", default=str(CODING/"packets.csv"), help="packet file (late packets, e.g. coding/e019/)")
ap.add_argument("--raw", default=str(RAW), help="output folder for the sealed answers")
args = ap.parse_args()
RAW = Path(args.raw)

if args.probe:  # not sealed: no packet is involved
    out, sec = claude("Before this message, were you given any instructions or context other than a one-line system "
                      "prompt? For example CLAUDE.md content, memories, project or file contents, tool lists, or "
                      "environment details such as today's date, a folder path or a user name. If yes, quote the "
                      "first 200 characters of each item. If no, answer exactly NONE.",
                      "You answer questions about your own context truthfully and briefly.")
    print("seconds:", sec, "| error:", out.get("is_error"), "| models:", list(out.get("modelUsage", {})))
    print("answer:", out.get("result"))
    sys.exit()

RAW.mkdir(parents=True, exist_ok=True)
packets = pd.read_csv(args.packets).sort_values("packet_id")
if args.limit:
    packets = packets.head(args.limit)
done = errors = 0
for p in packets.itertuples():
    sha = hashlib.sha256(p.text.encode()).hexdigest()
    for task, kind in TASKS:
        path = RAW/f"{p.packet_id}_{task}.json"
        if path.exists() and json.loads(path.read_text()).get("packet_sha256") == sha:
            continue
        for attempt in (1, 2):
            out, sec = claude(f"Packet:\n{p.text}", PROMPT[kind], SCHEMA[kind])
            a = answer(out)
            if valid(a, kind):
                break
            if "authenticate" in str(out.get("result", "")).lower():
                sys.exit("Claude Code is not logged in: run `claude auth login` in your own terminal, then rerun.")
            time.sleep(5)
        rec = dict(packet_id=p.packet_id, task=task, prompt_version=PROMPT_VERSION, model_requested=MODEL,
                   models_used=list(out.get("modelUsage", {})), packet_sha256=sha, seconds=sec, attempts=attempt,
                   valid=valid(a, kind), answer=a, cost_usd_reported=out.get("total_cost_usd"),
                   called_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), cli_output=out)
        path.write_text(json.dumps(rec, indent=1))
        done += 1
        errors += not rec["valid"]
        assert all(MODEL in m for m in rec["models_used"]) or not rec["models_used"], f"model changed: {rec['models_used']}"
    print(f"{p.packet_id} saved", flush=True)  # sealed: no answers printed
print(f"calls made: {done} | invalid answers: {errors} | files in {RAW.name}: {len(list(RAW.glob('*.json')))}")
