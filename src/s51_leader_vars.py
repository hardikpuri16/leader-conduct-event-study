"""Step 4.1: leader variables, first pass (PHASE4_PLAN 4.1, CODEBOOK §5). Main .venv. No returns are read here.

One row per included event (include = yes/pending in the locked list):
  founder_ceo      1 if leader_role is founder_*, or the Wikidata roster lists the leader as a founder of the firm,
                   or ExecuComp's title says "founder"; HAND overrides with a reason. Hand-checked by the user.
  ceo_chair        ExecuComp title contains "chair" (not "vice chair") in the fiscal year of day 0, else the year before.
  ceo_age          ExecuComp age in that year, plus years since.        } exploratory only (§12);
  ceo_tenure_yrs   (day 0 - becameceo) / 365.25, CEOs only.             } NaN when the leader is not in ExecuComp
  repeat_conduct   1 if the same person has a sample story with an earlier first day 0.
  leader_outcome   first pass, per story (case_id):
                     departed  the story has an OUTCOME_DEPART stage or an exit_same_day first report (date = earliest);
                     check     ExecuComp/Gentry show the leader leaving within 365 days of the first report: is it
                               linked to the story? (user decides departed / stayed);
                     stayed    still in the same role 365 days after the first report (ExecuComp, or by hand);
                     open      under 365 days of follow-up by 2025-12-31 and no departure;
                     out_of_h4 by hand: no role to leave (no-role founders), left before the first report, or the
                               later status is unknown (user decision 2026-12-15).
                   shortcut: the 365-day horizon is this script's rule, not the codebook's; logged in §14.
  days_to_outcome  trading days (CRSP index calendar) from the story's first report to the outcome date.

Outputs: data/interim/leader_vars.csv (no CAR columns), data/interim/leader_vars_check.csv (rows for the hand check).
Usage (from src/): ../.venv/bin/python s51_leader_vars.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, INTERIM = ROOT/"data"/"raw"/"wrds", ROOT/"data"/"interim"
END = pd.Timestamp("2025-12-31")
HORIZON = pd.Timedelta(days=365)

# Hand overrides: case_id -> (founder_ceo, reason). Claude's first pass 2026-12-11; the user checks.
HAND_FOUNDER = {
    "TSN_2022_JohnTyson": (0, "great-grandson of founder John W. Tyson; roster full-name match is the founder"),
    "TSN_2024_JohnTyson_2": (0, "as TSN_2022_JohnTyson"),
    "META_2016_Andreessen": (0, "early investor and director, not a Facebook founder"),
    "META_2022_Sandberg": (0, "joined Facebook in 2008, not a founder"),
    "CFC_2008_Mozilo_email": (1, "co-founded Countrywide in 1969; missing from roster and ExecuComp title"),
    "SBUX_2015_RaceTogether": (0, "bought Starbucks in 1987, did not found it (user 2026-12-15); ExecuComp title only"),
    "NWS_2015_Murdoch_tweet": (1, "founded News Corp; the 2013 NWS spin-off carries it on (user 2026-12-15)"),
}
# Hand outcomes: case_id -> (leader_outcome, outcome_date or None, source). Claude's first pass 2026-12-11; the user
# checks. "check" rows carry Claude's suggestion and wait for the user's decision.
WEB = "checked by web search 2026-12-15"
USER = "user decision 2026-12-15"
HAND_OUTCOME = {
    "AABA_2012_Thompson": ("departed", "2012-05-13", "ExecuComp/Gentry exit date; resigned over the CV story"),
    "AMZN_2017_RoyPrice": ("departed", "2017-10-17", "resigned 10-17 after suspension on 10-12 (CNBC, Bloomberg); " + WEB),
    "CBS_2018_Moonves": ("departed", "2018-09-09", "CBS announced his exit after the second New Yorker story (NPR); " + WEB),
    "GOOGL_2018_NYT_payouts": ("departed", "2018-10-30", "DeVaul resigned, no exit package (Axios, CNN); " + WEB),
    "EL_2022_Demsey": ("departed", "2022-02-28", "company told him to leave; NPR/CNBC/Bloomberg 2022-02-28"),
    "JBL_2024_Wilson": ("departed", "2024-05-18", "ceased as CEO and director after the investigation; Jabil 8-K 2024-05"),
    "CFC_2008_Mozilo_email": ("stayed", None, "left at the Bank of America takeover (2008-07-01), a deal agreed in Jan 2008"),
    "NWS_2015_Murdoch_tweet": ("stayed", None, "chair until Nov 2023 (step-down announced 2023-09-21, CNBC); " + WEB),
    "META_2016_Andreessen": ("stayed", None, "Meta director since June 2008, still listed (Meta IR, 2025 proxy); " + WEB),
    "MSFT_2016_Gates_Thailand": ("stayed", None, "left the board 2020-03-13 (Microsoft release); " + WEB),
    "F_2016_EdselFord": ("stayed", None, "Ford director until May 2021 (Ford release 2021-03-12); " + WEB),
    "PEP_2018_Nooyi": ("stayed", None, "exit announced 2018-08-06 under a planned succession (Gentry date matches)"),
    "AMZN_2018_Mackey_audio": ("stayed", None, "Whole Foods CEO until retiring 2022-09-01 (CNBC 2021-09-30); " + WEB),
    "GOOGL_2023_Page_subpoena": ("stayed", None, "Alphabet director in 2024 and 2025 proxies; " + WEB),
    "ATVI_2023_Kotick_remark": ("stayed", None, "left 2023-12-29 after the Microsoft takeover closed (Variety); " + WEB),
    "GM_2008_Wagoner_jet": ("stayed", None, "forced out 2009-03-29 by the auto task force over the bailout, not the jet; " + USER),
    "MSFT_2019_Gates_Epstein": ("stayed", None, "left the board 2020-03-13; later reports tie it to the 2020 story; " + USER),
    "LB_2019_Wexner_Epstein": ("departed", "2020-05-14", "stepped down as CEO amid Epstein scrutiny, with the VS sale; " + USER),
    "META_2022_Sandberg": ("departed", "2022-06-01", "exit announced during the internal review; " + USER),
    "GOOGL_2019_Drummond": ("departed", "2020-01-10", "retired amid board scrutiny of his conduct; " + USER),
    "SYK_2012_MacMillan": ("out_of_h4", None, "left 2012-02-08, before the first report (2012-05-23); " + USER),
    "MSFT_2020_Gates_relationship": ("out_of_h4", None, "left the board 2020-03-13, before the first report; " + USER),
    "AVGO_2018_Nicholas": ("out_of_h4", None, "founder with no role: nothing to leave; " + USER),
    "MSFT_2021_Gates_beef": ("out_of_h4", None, "founder with no role; " + USER),
    "MSFT_2023_Gates_hiring": ("out_of_h4", None, "founder with no role; " + USER),
    "LULU_2024_Wilson": ("out_of_h4", None, "founder with no role; " + USER),
    "F_2023_LouisVictor": ("out_of_h4", None, "Ford Next CEO arrested July 2023; later status not found; " + USER),
}

ev = pd.read_csv(ROOT/"data"/"event_list_locked.csv", parse_dates=["day0"])
ev = ev[ev.include.isin(["yes", "pending"])].copy()
link = pd.read_csv(RAW/"event_permno_link.csv")[["event_id", "permno"]]
ccm = pd.read_csv(RAW/"ccm_link.csv", parse_dates=["linkdt", "linkenddt"], dtype={"gvkey": str})
ec = pd.read_parquet(RAW/"execucomp_events.parquet")
ec = ec.assign(year=ec.year.astype(int), age=ec.age.astype(float), title=ec.title.fillna("").astype(str),
               lname=ec.exec_lname.fillna("").str.lower(), fname=ec.exec_fname.fillna("").str.lower())
roster = pd.read_csv(INTERIM/"leader_roster.csv")
cik = pd.read_csv(INTERIM/"sp500_intervals_cik.csv").dropna(subset=["cik"]).groupby("ticker").cik.first()
gentry = pd.read_csv(INTERIM/"gentry_comparison.csv", dtype={"gvkey": str}, parse_dates=["left_ceo_office"])
sessions = pd.DatetimeIndex(pd.read_parquet(RAW/"index_daily.parquet").dlycaldt).sort_values()  # CRSP trading days


def people(leader):
    """'Jeff Shell (NBCU CEO)' -> [('jeff', 'shell')]; placeholders like 'ILFC CEO' give no usable name."""
    out = []
    for p in str(leader).split("/"):
        w = [x for x in re.sub(r"\(.*?\)", "", p).replace(",", " ").split() if x[:1].isupper() and x.upper() != x]
        w = [x for x in w if x.lower() not in {"ii", "iii", "jr", "jr.", "president", "head", "executive"}]
        if len(w) >= 1 and not re.search(r"\b(CEO|executive|Head of|President,)\b", p):
            out.append((w[0].lower() if len(w) > 1 else "", w[-1].lower()))
    return out


def gvkey(permno, day):
    c = ccm[(ccm.permno == permno) & (ccm.linkdt <= day) & (ccm.linkenddt.fillna(END) >= day)]
    return c.gvkey.iloc[0] if len(c) else None


def ec_rows(g, ppl):
    r = ec[ec.gvkey == g]
    keep = np.zeros(len(r), bool)
    for f, l in ppl:
        hit = (r.lname == l).values
        # surname alone, since first names vary (Bobby/Robert, Rick/G. Richard); first name only breaks a tie
        if r[hit].execid.nunique() > 1 and f:
            hit &= (r.fname.str[:3] == f[:3]).values
        keep |= hit
    return r[keep]


ev = ev.merge(link, on="event_id", how="left")
first = ev.groupby("case_id").day0.min()
ev["case_start"] = ev.case_id.map(first)
ev["ppl"] = ev.leader.map(people)
ev["gvkey"] = [gvkey(p, d) for p, d in zip(ev.permno, ev.day0)]

# repeat_conduct: same person (last name + first initial) with a story that started earlier
key = lambda ppl: {f"{f[:1]}{l}" for f, l in ppl}
starts = ev.drop_duplicates("case_id")[["case_id", "case_start", "ppl"]]
ev["repeat_conduct"] = [int(any(key(p) & key(q) and s2 < s for q, s2 in zip(starts.ppl, starts.case_start)))
                        for p, s in zip(ev.ppl, ev.case_start)]

rows = []
for e in ev.itertuples():
    r = ec_rows(e.gvkey, e.ppl) if e.gvkey else ec.iloc[:0]
    yr = r[r.year <= e.day0.year].sort_values("year")
    cur = yr.iloc[-1] if len(yr) else None
    out = dict(event_id=e.event_id, case_id=e.case_id, execucomp_match=int(len(r) > 0),
               execucomp_name=r.exec_fullname.iloc[0] if len(r) else "")
    # founder
    rost = roster[(roster.role == "founder") & (roster.cik == cik.get(e.ticker, -1))]
    # full name (first and last), so a founder's descendant with the same surname does not count
    rost_hit = any(re.search(rf"^{f}\b.*\b{l}$", str(n).lower()) for n in rost.person_name for f, l in e.ppl if f)
    title_hit = bool(r.title.str.contains("founder", case=False).any())
    out.update(founder_role=int(str(e.leader_role).startswith("founder")), founder_roster=int(rost_hit),
               founder_title=int(title_hit))
    out["founder_ceo"] = int(out["founder_role"] or rost_hit or title_hit)
    if e.case_id in HAND_FOUNDER:
        out["founder_ceo"] = HAND_FOUNDER[e.case_id][0]
    # chair, age, tenure (exploratory)
    if cur is not None:
        t = cur.title.lower()
        out.update(ceo_chair=int("chair" in t.replace("vice chair", "")), ceo_age=cur.age + (e.day0.year - cur.year),
                   ec_title=cur.title, ec_year=cur.year)
        bc = r.becameceo.dropna()
        out["ceo_tenure_yrs"] = round((e.day0 - bc.max()).days / 365.25, 2) if e.leader_role == "ceo" and len(bc) and bc.max() <= e.day0 else np.nan
    # exit dates seen in ExecuComp and Gentry after the story's first report
    left = pd.concat([r.leftofc, r.leftco]).dropna()
    g = gentry[(gentry.gvkey == e.gvkey) & gentry.exec_fullname.fillna("").str.lower().str.contains(
        "|".join(rf"\b{l}\b" for _, l in e.ppl) or "^$")] if e.gvkey and e.ppl else gentry.iloc[:0]
    left = pd.concat([left, g.left_ceo_office.dropna()])
    left = left[left >= e.case_start]
    out["exit_seen"] = left.min().date() if len(left) else None
    out["in_ec_after_1y"] = int((r.year >= (e.case_start + HORIZON).year).any())
    rows.append(out)

v = pd.DataFrame(rows)
ev = ev.merge(v, on=["event_id", "case_id"])

# leader_outcome per story
case = ev.groupby("case_id").agg(start=("case_start", "first"),
                                  dep=("day0", lambda s: s[(ev.loc[s.index, "stage"] == "OUTCOME_DEPART") |
                                                           (ev.loc[s.index, "exit_same_day"] == 1)].min()),
                                  stay=("stage", lambda s: int((s == "OUTCOME_STAY").any())),
                                  exit_seen=("exit_seen", "min"), in_ec=("in_ec_after_1y", "max"),
                                  role=("leader_role", "first"))
def outcome(c):
    if c.name in HAND_OUTCOME:
        o, d, src = HAND_OUTCOME[c.name]
        return o, pd.Timestamp(d) if d else pd.NaT, src
    if pd.notna(c.dep):
        return "departed", c.dep, "event list (OUTCOME_DEPART / exit_same_day)"
    if pd.notna(c.exit_seen) and pd.Timestamp(c.exit_seen) <= c.start + HORIZON:
        return "check", pd.Timestamp(c.exit_seen), "ExecuComp/Gentry exit within 365 days: linked to the story?"
    if c.start + HORIZON > END:
        return "open", pd.NaT, "under 365 days of follow-up by 2025-12-31"
    if c.in_ec:
        return "stayed", pd.NaT, "ExecuComp: still listed a year later"
    return "check", pd.NaT, "not in ExecuComp a year later: source needed"
case[["leader_outcome", "outcome_date", "outcome_source"]] = case.apply(outcome, axis=1, result_type="expand")
case["days_to_outcome"] = [sessions.searchsorted(d) - sessions.searchsorted(s) if pd.notna(d) and o == "departed" else np.nan
                           for s, d, o in zip(case.start, case.outcome_date, case.leader_outcome)]
ev = ev.merge(case[["leader_outcome", "outcome_date", "outcome_source", "days_to_outcome"]], left_on="case_id", right_index=True)

cols = ["event_id", "case_id", "ticker", "leader", "leader_role", "stage", "day0", "founder_ceo", "founder_role",
        "founder_roster", "founder_title", "ceo_chair", "ceo_age", "ceo_tenure_yrs", "repeat_conduct", "leader_outcome",
        "outcome_date", "days_to_outcome", "outcome_source", "gvkey", "execucomp_match", "execucomp_name", "ec_title", "ec_year"]
out = ev[cols].sort_values("event_id")
assert out.event_id.is_unique and len(out) == len(ev)
assert not out.columns.str.contains("car|ret", case=False).any()  # no returns in variable files
assert (out.days_to_outcome.dropna() >= 0).all()
assert not (out.leader_outcome == "check").any(), out[out.leader_outcome == "check"].case_id.unique()  # all decided
out.to_csv(INTERIM/"leader_vars.csv", index=False)

# hand-check sheet: one row per person-firm for founder_ceo (any source says founder, or a hand override), and
# every story whose outcome is not read straight off the event list or ExecuComp
f = out[(out[["founder_role", "founder_roster", "founder_title"]].max(axis=1) == 1) | out.case_id.isin(HAND_FOUNDER)]
chk_f = (f.groupby(["leader", "ticker"]).agg(founder_ceo=("founder_ceo", "first"), stories=("case_id", "nunique"),
                                             role=("founder_role", "max"), roster=("founder_roster", "max"),
                                             title=("founder_title", "max"), ec_title=("ec_title", "first"))
         .reset_index().assign(check="founder_ceo"))
chk_f["hand_reason"] = [next((HAND_FOUNDER[c][1] for c in f[(f.leader == l) & (f.ticker == k)].case_id if c in HAND_FOUNDER), "")
                        for l, k in zip(chk_f.leader, chk_f.ticker)]
chk_o = out[out.case_id.isin(HAND_OUTCOME) | (out.leader_outcome == "check")].drop_duplicates("case_id")[
    ["case_id", "leader", "leader_role", "leader_outcome", "outcome_date", "outcome_source"]].assign(check="leader_outcome")
pd.concat([chk_f, chk_o]).to_csv(INTERIM/"leader_vars_check.csv", index=False)
print(f"hand check: {len(chk_f)} founder rows, {len(chk_o)} outcome rows")

print("events", len(out), "| stories", out.case_id.nunique(), "| ExecuComp matched", out.execucomp_match.sum())
print("founder_ceo by source:", out.drop_duplicates("case_id")[["founder_role", "founder_roster", "founder_title", "founder_ceo"]].sum().to_dict())
print("repeat_conduct", out.repeat_conduct.sum())
print("leader_outcome (stories):", out.drop_duplicates("case_id").leader_outcome.value_counts().to_dict())
