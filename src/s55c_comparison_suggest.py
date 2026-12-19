"""Step 4.6 hand check, Claude's first pass (2026-12-16): suggested values for data/interim/comparison_check.csv.

Writes data/interim/comparison_check_suggested.csv: the check sheet plus sugg_planned, sugg_forced, sugg_ann_date,
sugg_exclude, sugg_note and basis. Nothing here is final: the user confirms or changes, then the hand_* columns of
comparison_check.csv are filled. basis says where each suggestion comes from:
  rule      Parrino/Jenter-Kanaan rule applied to ExecuComp titles, Gentry notes or the 8-K text (sourced)
  memory    Claude's general knowledge, not looked up [VERIFY]
  open      no date or source found: the user decides
  your call a judgement the rules do not settle
Step 3 rule used for step-2 forced rows: step 2 does not apply when the CEO takes another position in the firm
(Parrino 1997 step 2 as summarised by exechange.com: under-60 CEOs who "accept another position elsewhere or within
the firm" are voluntary [VERIFY against Parrino 1997, JFE 46(2) 165-197]),
read here as chair / executive chair / vice chair (from ExecuComp titles after the exit, or Gentry notes); adviser,
consultant and board-member-only roles do not count. Personal or health reasons and a comparable job elsewhere -> voluntary.
Usage (from src/): ../.venv/bin/python s55c_comparison_suggest.py
"""
import re
import pandas as pd
from common import RAW, INTERIM

c = pd.read_csv(INTERIM/"comparison_check.csv")
e = pd.read_parquet(RAW/"wrds/execucomp_comparison.parquet")
c["ly"] = pd.to_datetime(c.left_ceo_office).dt.year

def titles_after(r):
    t = e[(e.co_per_rol == r.co_per_rol) & e.year.between(r.ly, r.ly + 1)]
    t = t[~t.title.fillna("").str.contains(r"ceo|chief executive", case=False)]
    return "; ".join(f"{int(y)}:{s}" for y, s in zip(t.year, t.title.fillna("?")))

c["ec_after"] = c.apply(titles_after, axis=1)
CHAIR = re.compile(r"(?<!former )(?:vice )?chair", re.I)
NOTE_CHAIR = re.compile(r"(?:remain|stay|continu|become|became|named|serve|retain|move|role of|position of|transition)\w*"
                        r"[^.]{0,60}(?<!vice )chair|executive chair|non.?exec\w* chair", re.I)
assert CHAIR.search("2014:Executive Chairman") and not CHAIR.search("2006:former chairman")

# id -> (ann_date, planned, forced, exclude, basis, note). None = keep the first pass.
# forced "keep" (None) on code-3 rows keeps Parrino step 1 = forced.
O = {
    # --- rows dated only by the left-office date (Gentry has no CIK; s55b searched the 8-Ks) ---
    2344: ("2005-05-05", 0, None, None, "memory", "Merck announced the exit 2005-05-05, effective at once [VERIFY]"),
    2346: ("2021-02-04", 0, 0, None, "rule", "8-K 2021-02-04; became executive chairman (ExecuComp)"),
    8882: ("2011-01-20", 0, 0, None, "memory", "Page named CEO with Q4 results after the close 2011-01-20 [VERIFY]; Schmidt executive chairman"),
    7975: (None, None, None, None, "open", "no announcement found in the 8-Ks; Gentry exit 2016-01-01 may be a placeholder"),
    1858: ("2021-01-13", 0, None, None, "memory", "Gelsinger named 2021-01-13 [VERIFY]; the 8-K match (2020-01-21) is an unrelated chair change"),
    3662: ("2021-06-02", 0, None, None, "rule", "notes: successor took over immediately; announced the same day"),
    2149: ("2007-07-06", 0, 1, None, "rule", "8-K: press release 2007-07-06, retiring at once; age 55, no new role"),
    2323: (None, None, None, None, "open", "announcement date not found (no 8-K match)"),
    3105: ("2008-10-31", 0, 1, None, "rule", "8-K 2008-10-31; age 57, no new role"),
    3434: ("2006-11-14", 0, 0, None, "rule", "8-K 2006-11-14; remains chairman"),
    4114: ("2009-09-10", 0, 0, None, "memory", "Gorman named 2009-09-10 [VERIFY] (8-K of 2009-12-14 says 'as previously announced'); Mack stays chairman"),
    1369: (None, None, 0, None, "open", "date not found (8-K match is a 2006 chair appointment); stays chairman, so forced 0 either way"),
    1472: ("2005-07-14", 0, 0, None, "rule", "8-K: resigned 2005-07-14 to become Invesco CEO (comparable job elsewhere); co-CEO"),
    2250: (None, None, None, None, "open", "date not found (no 8-K)"),
    2628: ("2007-10-16", 0, 0, None, "rule", "8-K 2007-10-16; remains chairman"),
    2502: (None, None, None, None, "open", "8-K match (2006-12-20) only names a likely successor; exit date not found"),
    4548: ("2013-06-25", 0, 0, None, "rule", "8-K filed 2013-06-25 (release may be 06-24 [VERIFY]); executive chairman"),
    4829: ("2008-06-17", 0, 0, None, "rule", "8-K 2008-06-17; retains chairman"),
    6514: ("2006-09-18", 0, 0, None, "memory", "board acted Sun 2006-09-17, 8-K filed 09-20; release date 09-18 [VERIFY]; stays chairman"),
    2126: ("2008-01-24", 0, None, None, "memory", "notes say announced 'on Thursday' = 2008-01-24 [VERIFY]"),
    4084: (None, None, 0, None, "open", "date not found; age 64, so forced 0 either way"),
    6367: (None, None, 0, None, "open", "date not found; age 61, so forced 0 either way"),
    1395: (None, None, 0, None, "open", "date not found (8-K match unrelated); stays chairman"),
    5907: ("2009-11-03", 0, 0, None, "rule", "8-K release 2009-11-03; executive chairman"),
    1405: ("2006-07-18", 0, 0, None, "rule", "8-K: announced 2006-07-18; age 62"),
    1396: (None, None, 0, None, "open", "date not found; stays vice chairman, age 62"),
    1406: (None, None, 0, None, "open", "date not found (8-K match unrelated); executive chairman (ExecuComp)"),
    5650: (None, None, None, "takeover", "your call", "left when Aetna's takeover closed (May 2013): stock pinned to the deal price"),
    4781: ("2007-01-31", 0, None, None, "memory", "Dell announced Rollins's exit 2007-01-31 [VERIFY]; Gentry date 2007-01-01 is a placeholder"),
    4113: ("2005-06-13", 0, None, None, "rule", "8-K release 2005-06-13"),
    3370: ("2009-10-22", 0, 0, None, "rule", "8-K 2009-10-22; non-executive chairman"),
    6382: (None, 1, None, None, "rule", "8-K: exit under a year-long transition plan, so announced > 6 months ahead"),
    5649: ("2009-01-26", 0, None, None, "rule", "notes: departure announced four days before 2009-01-30"),
    3182: ("2011-07-21", 0, 0, None, "rule", "8-K 2011-07-21; age 64"),
    4569: (None, None, None, None, "open", "date not found (8-K match unrelated)"),
    3713: ("2017-08-16", 0, 0, None, "rule", "8-K 2017-08-16; executive chairman"),
    8119: ("2006-05-30", 0, 0, None, "rule", "8-K: nominated Treasury Secretary 2006-05-30 (job elsewhere)"),
    8181: ("2014-09-09", 0, 0, None, "rule", "notes: announced 2014-09-09 (173 days ahead); age 62"),
    1473: ("2019-11-20", 0, 0, None, "rule", "8-K 2019-11-20; executive chairman"),
    8461: ("2005-04-26", 1, None, None, "rule", "8-K: announced 2005-04-26, retiring spring 2006"),
    4085: (None, None, None, None, "open", "date not found (no 8-K); notes say announced on a Friday"),
    5761: ("2007-10-23", 1, None, None, "rule", "8-K 2007-10-23, 191 days ahead"),
    1788: ("2009-01-14", 0, 0, None, "rule", "8-K: announced 2009-01-14; age 60"),
    1184: (None, None, None, None, "open", "date not found (no 8-K)"),
    8614: (None, 1, None, None, "rule", "notes: retirement announced April 2006, 20 months ahead"),
    8615: ("2018-09-12", 0, 0, None, "rule", "8-K filed 2018-09-12 [VERIFY release day]; non-executive chairman"),
    8120: ("2018-07-17", 0, None, None, "rule", "8-K 2018-07-17"),
    4830: ("2011-04-25", 0, 0, None, "rule", "8-K release 2011-04-25; becomes chairman"),
    8302: ("2014-09-11", 0, 0, None, "rule", "death (code 1): announced the day it happened"),
    2324: (None, None, None, None, "open", "date not found (no 8-K)"),
    6847: (None, None, None, None, "open", "date not found (no 8-K)"),
    5908: ("2015-02-25", 1, None, None, "rule", "8-K 2015-02-25, 310 days ahead"),
    3477: (None, None, 0, None, "open", "date not found; executive chairman, age 67"),
    8757: ("2012-03-12", 0, None, None, "rule", "8-K 2012-03-12"),
    8758: (None, None, None, None, "open", "date not found; Gentry exit 2016-01-01 may be a placeholder"),
    8495: (None, None, 0, None, "open", "date not found; moved to chairman"),
    6819: ("2018-04-19", 1, None, None, "rule", "8-K: told the board 2018-04-19, 226 days ahead"),
    6660: ("2019-08-01", 0, 0, None, "rule", "8-K 2019-08-01; executive chairman"),
    3815: ("2009-05-14", 0, 0, None, "rule", "8-K release 2009-05-14; remains chairman"),
    3816: ("2013-02-27", 0, None, None, "rule", "8-K 2013-02-27"),
    3371: (None, 1, None, None, "rule", "notes: succession announced about a year ahead"),
    6506: ("2015-02-15", 0, None, None, "rule", "8-K: release Sun 2015-02-15 (day 0 moves to the next session)"),
    8860: ("2012-05-01", 0, None, None, "rule", "8-K 2012-05-01"),
    7360: ("2011-04-12", 0, None, None, "rule", "8-K 2011-04-12"),
    3285: ("2019-09-19", 1, None, None, "rule", "8-K 2019-09-19, 225 days ahead"),
    1379: (None, None, None, None, "open", "date not found (8-K match is a 2009 COO appointment)"),
    8014: ("2020-03-16", 0, 0, None, "memory", "left to become Lockheed Martin CEO [VERIFY] (job elsewhere); code 6"),
    1380: ("2018-04-25", 0, 0, None, "rule", "8-K 2018-04-25; age 61"),
    6368: (None, None, None, None, "open", "date not found (8-K match is a 2013 board change)"),
    8877: ("2010-04-12", 0, 0, None, "rule", "8-K: successor elected 2010-04-12; executive vice chairman"),
    9173: ("2011-03-16", 0, 0, None, "rule", "8-K 2011-03-16; non-executive chairman"),
    9175: ("2016-09-29", 0, 0, None, "rule", "8-K: announced 2016-09-29; executive chairman"),
    3106: ("2013-03-07", 1, None, None, "rule", "notes: release 2013-03-07, a year ahead"),
    7197: ("2019-01-07", 1, None, None, "rule", "8-K 2019-01-07, 358 days ahead"),
    4970: (None, None, 0, None, "open", "date not found (8-K match unrelated); health reasons (code 2), so forced 0"),
    2325: ("2019-08-28", 1, None, None, "rule", "8-K 2019-08-28, 242 days ahead"),
    8579: ("2012-12-17", 0, 0, None, "rule", "8-K 2012-12-17; executive chairman"),
    9532: (None, None, None, None, "open", "date not found (8-K match unrelated)"),
    1684: ("2020-10-05", 0, None, None, "rule", "8-K: stepped down 2020-10-05, effective at once"),
    4001: ("2018-05-13", 0, None, None, "memory", "exit in the Icahn/Deason settlement, announced 2018-05-13 [VERIFY]"),
    9534: ("2018-10-08", 0, None, None, "memory", "Perrigo announced the exit 2018-10-08 [VERIFY]"),
    # --- placeholder exit dates (announced after the recorded exit) ---
    3157: (None, 0, 0, None, "rule", "exit was Jan 2016 (placeholder 2015-01-01); about 4 months ahead; stays chairman"),
    1739: (None, 0, 0, None, "rule", "exit Nov 2014 (placeholder); executive chairman (ExecuComp)"),
    3693: (None, 0, 0, None, "rule", "exit 2014-07-01 per notes; executive chairman (ExecuComp)"),
    4324: (None, 0, 0, None, "rule", "exit April 2015 (placeholder); non-executive chairman"),
    # --- step 2 forced rows the chair rule does not settle ---
    2846: (None, None, 0, None, "rule", "personal reasons (family), Parrino step 3"),
    1716: (None, None, 0, None, "rule", "family health matter, Parrino step 3"),
    10167: (None, None, 0, None, "rule", "health: hospitalised before the exit, Parrino step 3"),
    301:  (None, None, 0, None, "rule", "executive chairman (notes)"),
    3721: (None, None, 0, None, "memory", "stayed non-executive chairman [VERIFY]; notes do not say"),
    3999: (None, None, 0, None, "memory", "Mulcahy stayed chairman to May 2010 [VERIFY]"),
    557:  (None, None, 0, None, "memory", "left to become 3M CEO (job elsewhere) [VERIFY]"),
    3238: (None, None, 0, None, "rule", "notes: kept an executive role to end-2016, then board; ExecuComp silent"),
    4706: (None, None, None, None, "your call", "demoted back to COO: a position in the firm, but a demotion; suggest forced 1"),
    7882: (None, None, None, None, "your call", "notes contradict (called executive chairman retiring in May); suggest forced 1"),
    8883: ("2019-12-03", 0, None, None, "memory", "Page's step-down was announced 2019-12-03 [VERIFY]; the June 2019 8-K is unrelated"),
    289: (None, None, None, "takeover", "your call", "AGL under Southern's pending takeover (announced Aug 2015): stock pinned to the deal"),
    2942: (None, None, None, "takeover", "your call", "Pepco under Exelon's pending takeover: stock pinned to the deal"),
    97:   (None, None, None, "takeover", "your call", "left at the FirstEnergy merger close: no return series after"),
    1197: (None, 1, None, None, "your call", "notes: intention announced Sep 2016, ~6.5 months ahead; check the day [VERIFY]"),
    # --- interim / co-CEO ---
    2597: (None, None, None, "data error", "your call", "co-president, not a CEO exit; his death was 2019, not 2015"),
    2421: (None, None, None, "interim", "your call", "end of a returning chair's stint (interim)"),
    8258: (None, None, None, "interim", "your call", "former CEO back as interim; left board 2020"),
    2270: (None, None, None, "interim", "your call", "interim CEO after Stockton's exit"),
    10770: (None, None, None, "interim", "your call", "former CEO back short-term"),
}

# Web-checked 2026-12-16 (sources in logs/run_notes.md). Replaces the memory/open entries above. Hand dates skip
# s56a's after-close shift, so announcements made after the close are entered as the next trading day.
W = "web-checked 2026-12-16"
O.update({
    2344: ("2005-05-05", 0, None, None, "rule", "Merck release 2005-05-05, effective at once (NPR, CNN); " + W),
    8882: ("2011-01-21", 0, 0, None, "rule", "announced with Q4 results after the close 2011-01-20, so day 0 = 01-21; executive chairman; " + W),
    1858: ("2021-01-13", 0, None, None, "rule", "Intel 8-K release 2021-01-13 (Gelsinger named); " + W),
    4114: ("2009-09-10", 0, 0, None, "rule", "Morgan Stanley release 2009-09-10; Mack stays chairman; " + W),
    6514: ("2006-09-18", 0, 0, None, "rule", "Allstate release 2006-09-18; Liddy chairman to spring 2008; " + W),
    2126: ("2008-01-29", 0, None, None, "rule", "release 2008-01-28 after the close, so day 0 = 01-29; " + W),
    4781: ("2007-02-01", 0, None, None, "rule", "Dell 8-K 2007-01-31, stock moved after hours, so day 0 = 02-01; " + W),
    8014: ("2020-03-16", 0, 0, None, "rule", "Lockheed named him CEO 2020-03-16 (job elsewhere); " + W),
    4001: ("2018-05-02", 0, None, None, "your call", "first settlement announced late 2018-05-01 (day 0 05-02), lapsed, final deal 2018-05-13; suggest the first; " + W),
    9534: ("2018-10-08", 0, None, None, "rule", "Perrigo 8-K 2018-10-08; " + W),
    3721: ("2007-10-15", 0, 1, None, "rule", "announced 2007-10-15 (UPS 8-K; the row's 2007-08-30 8-K is unrelated); did NOT stay chairman, director only; " + W),
    3999: (None, None, 0, None, "rule", "stayed chairman to May 2010 (NPR, Computerworld); " + W),
    557:  (None, None, 0, None, "rule", "3M named him CEO 2005-12-07 (job elsewhere); " + W),
    8883: ("2019-12-04", 0, None, None, "rule", "Alphabet release 2019-12-03 after the close, so day 0 = 12-04; " + W),
    1197: ("2016-09-22", 1, None, None, "rule", "Flowserve 8-K: notice 2016-09-22, 190 days ahead; " + W),
    7975: ("2016-03-14", 0, 1, None, "rule", "Quanta release 2016-03-14 (exit 2016-01-01 is a placeholder); left the board; age 57; " + W),
    2323: ("2007-02-28", 0, None, None, "rule", "announced about 2007-02-28 (MD+DI 'yesterday' on 03-01) [VERIFY day]; 176 days ahead, just under 6 months; " + W),
    1369: ("2007-01-16", 0, 0, None, "rule", "Fifth Third 8-K 2007-01-16; non-executive chairman; " + W),
    2250: ("2006-12-21", 0, None, None, "rule", "M&I release 2006-12-21, 124 days ahead; " + W),
    2502: ("2007-07-23", 0, None, None, "rule", "National City 8-K 2007-07-23; chairman to year end; " + W),
    4084: (None, 1, None, None, "rule", "retirement for April 2007 announced in spring 2006 (NGI, OGJ), over a year ahead; " + W),
    6367: ("2007-08-02", 0, 0, None, "rule", "Watson 8-K 2007-08-02; executive chairman; " + W),
    1395: ("2005-06-22", 0, 0, None, "rule", "M&T release 2005-06-22; stays chairman; " + W),
    1396: ("2006-11-22", 0, 0, None, "rule", "M&T release 2006-11-22; age 62; " + W),
    1406: ("2017-01-17", 0, 0, None, "rule", "U.S. Bancorp release 2017-01-17; executive chairman; " + W),
    4569: ("2008-02-19", 0, None, None, "rule", "MBIA 8-K release 2008-02-19 (resigned Sat 02-16); " + W),
    4085: ("2007-09-21", 0, None, None, "rule", "CNBC 2007-09-21 (notes: 'said Friday'); " + W),
    1184: ("2009-11-12", 0, 0, None, "rule", "8-K filed 2009-11-13, release on Thursday = 11-12 [VERIFY]; stays chairman; " + W),
    2324: ("2010-12-20", 0, None, None, "rule", "Medtronic release 2010-12-20, 130 days ahead; " + W),
    6847: ("2008-11-12", 0, None, None, "rule", "ProLogis release 2008-11-12; " + W),
    3477: ("2010-08-04", 0, 0, None, "rule", "board named Ramil 2010-08-04, release 08-05 says 'yesterday' [VERIFY day]; executive chairman; " + W),
    8758: ("2016-11-10", 0, 1, None, "rule", "CME release 2016-11-10 (2016-01-01 is a placeholder); left the board; age 55; " + W),
    8495: ("2005-10-26", 0, 0, None, "rule", "Janus 8-K 2005-10-26; stays chairman; " + W),
    1379: ("2009-12-17", 0, None, None, "rule", "Regions 8-K: successor elected 2009-12-17, 104 days ahead; " + W),
    6368: ("2014-05-15", 0, 0, None, "rule", "Actavis plc 8-K 0001193125-14-199310: release dated 2014-05-14 (no time), "
                 "8-K accepted 17:22 ET -> next session; executive chairman; found 2026-12-16 (s55b missed it: first match "
                 "was a 2013 board 8-K)"),
    4970: ("2017-07-17", 0, 0, None, "rule", "Signet release 2017-07-17; health reasons; " + W),
    9532: ("2007-12-14", 0, None, None, "rule", "SLM 8-K: board appointed Lord 2007-12-14 [VERIFY release day]; " + W),
    4548: ("2013-06-25", 0, 0, None, "rule", "Carnival release 2013-06-25 (8-K event date 06-24); executive chairman; " + W),
    8615: ("2018-09-12", 0, 0, None, "rule", "Prudential 8-K 2018-09-12; non-executive chairman; " + W),
})

missing_ids = set(O) - set(c.dismissal_dataset_id)
assert not missing_ids, missing_ids
rows = []
for _, r in c.iterrows():
    ann, pl, fo, ex, basis, note = O.get(r.dismissal_dataset_id, (None,) * 6)
    if basis is None:  # rule defaults
        chair = bool(CHAIR.search(r.ec_after)) or bool(NOTE_CHAIR.search(str(r.notes)))
        if r.forced_rule == "step2_age" and chair:
            fo, basis, note = 0, "rule", "moved to chair / executive chair " + ("(ExecuComp)" if CHAIR.search(r.ec_after) else "(notes)")
        elif r.forced_rule == "step2_age":
            basis, note = "rule", "no new role in the firm, job elsewhere or personal reason in notes or ExecuComp: forced stands"
        elif isinstance(r.interim_coceo, str) and r.interim_coceo == "CO-CEO":
            basis, note = "rule", "co-CEO exit: first pass stands"
        else:
            basis, note = "rule", "first pass stands (no sign of a forced exit in notes; code not 3)"
    rows.append({"dismissal_dataset_id": r.dismissal_dataset_id, "sugg_ann_date": ann, "sugg_planned": pl,
                 "sugg_forced": fo, "sugg_exclude": ex, "basis": basis, "sugg_note": note})
s = c.drop(columns="ly").merge(pd.DataFrame(rows), on="dismissal_dataset_id")
assert len(s) == len(c) and s.basis.notna().all()
s.to_csv(INTERIM/"comparison_check_suggested.csv", index=False)
print("ids in overrides but not in sheet:", sorted(missing_ids))
print("basis:", s.basis.value_counts().to_dict(), "| sugg_exclude:", s.sugg_exclude.value_counts().to_dict())
print("sugg planned=1:", int((s.sugg_planned == 1).sum()), "| sugg forced 0:", int((s.sugg_forced == 0).sum()),
      "| dates suggested:", int(s.sugg_ann_date.notna().sum()))
