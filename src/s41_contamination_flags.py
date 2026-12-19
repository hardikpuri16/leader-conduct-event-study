"""Step 2.7: contamination flags (codebook §8 rules 4a-4d, §9 overlap rule) for every event in the event list.

Inputs: data/interim/event_dates_list.csv (s40), edgar_8k_index.parquet (s24) + edgar_8k_index_extra.parquet and
macro_dates.csv (s41a). Every 8-K is dated with the same day-0 rule as the events (§7.2: EDGAR acceptance time, UTC,
converted to ET; at/after 16:00 ET or on a closed day -> next XNYS session). Windows are in XNYS trading days.

Flags (1 = flagged):
  earn_pm2            4a  8-K with Item 2.02 within +-2
  firmnews_pm2        4b  8-K within +-2 (not the event's own 8-K) that is business news: Items 1.01/2.01/4.02
                          without 5.02 by default (a hand check in HAND can override), any other 8-K with Items
                          7.01/8.01 or 1.01/2.01/4.02 + 5.02 only once HAND records business_news = 1.
  firmnews_check_pending  8-Ks in the window still waiting for a hand check. Sheet: firmnews_check_review.csv.
  near_same_firm_pm2  4b  another event of the same firm within +-2 (events with status out_* ignored)
  truncated_20        §9  a later event of the same firm within 20 trading days (same day: both)
  crisis              4c  day 0 in 2008-09-15..2009-03-31 or 2020-02-24..2020-04-30
  macro_day0          4d  a macro release from a source switched on in MACRO_ON falls on day 0 (see below)
  macro_fomc_day0     4d  scheduled FOMC decision on day 0
  macro_cpi_day0 / macro_jobs_day0  CPI / Employment Situation on day 0 (empty while that source has no dates)
  fomc_other_day0     --  unscheduled meeting / conference call / notation vote maps to day 0 (information only;
                          not every call produced an announcement)
  window_incomplete   --  the +2 window runs past the last filing date fetched for the firm
  pr_check            --  firm has >= 4 in-scope events: press-release-only news (no 8-K) still to check by hand
clean: 1 = no 4a/4b/4c flag and no pending hand check; 0 = flagged; empty = undecided (pending check or incomplete window).
"""
import re
import pandas as pd
import exchange_calendars as xc
from common import INTERIM

NY = "America/New_York"
cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions
CRISIS = [("2008-09-15", "2009-03-31"), ("2020-02-24", "2020-04-30")]
IN_SCOPE = {"in_scope_first_pass", "valid_user"}

# On/off switches for rule 4d (user, 2026-11-15: FOMC only for now, CPI/jobs to be switched on later).
# A source switched on must have dates in macro_dates.csv (kind FOMC / FOMC_other / CPI / EMPSIT) or the script stops.
MACRO_ON = {
    "FOMC": True,          # scheduled FOMC decisions (federalreserve.gov)
    "FOMC_other": False,   # unscheduled meetings, conference calls, notation votes
    "CPI": False,          # off: no date source yet (bls.gov blocks automated access; FRED or saved BLS pages later)
    "EMPSIT": False,       # off: same as CPI
}
INDEX_END = "2026-11-10"            # last filing date in the step 2.4 index
MATERIAL = ["item_1_01", "item_2_01", "item_4_02"]
CHECK = ["item_7_01", "item_8_01"]

# Hand checks of 8-Ks in a +-2 window (rule 4b), keyed by accession: ("1" business news / "0" not, note).
# Items 1.01/2.01/4.02 without 5.02 count as business news unless overridden here; all others need an entry.
# Firm news found by hand that has no 8-K (press release only, 10-K/10-Q, delivery figures), keyed by event_id.
# Counts as firmnews_pm2 = 1. The rest of the press-release check (pr_check) is still to do.
OTHER_NEWS = {
    "E099": "Tesla 10-K filed 2021-02-08 (day +2) disclosed the $1.5bn bitcoin purchase (not an 8-K; dated in s40 review).",
    # Press-release / major-wire check, 2026-11-26 (s41b GDELT scan of Reuters, Bloomberg, WSJ, CNBC, AP, PR wires;
    # web search for 2022+ where GDELT barely crawls the wires). User rules: 8-K-type categories only; major-wire
    # company news counts; large recalls count; E043/E119/E160/E169 flagged by user decision.
    "E043": "India regulator bans Facebook Free Basics; French privacy regulator acts against Facebook (day -2).",
    "E058": "Dimon guides JPMorgan Q3 trading revenue down ~20% at the same conference (day 0).",
    "E085": "Amazon reconsiders New York HQ2 (WaPo/Reuters, day 0); Amazon to buy Eero (day +2).",
    "E093": "EU top court strikes down EU-US data-transfer deal in the Facebook case (day -2); FTC antitrust probe (day 0).",
    "E101": "Microsoft approached Pinterest about a potential deal (FT/Reuters, days -2/-1).",
    "E104": "Lawmakers press for new Facebook antitrust complaint (day 0); Trump sues Facebook (day +1).",
    "E112": "Tesla/Musk letter to court accusing the SEC of harassment over its subpoena (day 0).",
    "E119": "S&P removes Tesla from the S&P 500 ESG index (day -2).",
    "E133": "FTC v. Microsoft/Activision hearing, Canada competition filing, EU Teams probe (days -1 to +2).",
    "E139": "Tesla recall of ~321,000 US vehicles (taillights), reported Sun 11-19 (day +2).",
    "E142": "Tesla recall of 1.6 million cars in China (Autopilot) (day -1).",
    "E148": "Amazon invests another $4bn in Anthropic (day +1).",
    "E149": "Tesla recall of ~700,000 vehicles (day 0).",
    "E150": "US Supreme Court rejects Meta's bid to end advertisers' class action (day +1).",
    "E151": "NHTSA probe into 2.6 million Teslas (day -2); court approves directors' pay settlement (day 0); recall (day +1).",
    "E153": "China regulator announces recall of ~1.2 million Teslas (Fri 01-24, day -1).",
    "E155": "Tesla recall of ~375,000 vehicles (steering) (day 0); cited by regulators over a worker's death (day -1).",
    "E160": "Tesla May registrations in Europe (France about -67%) reported (days -3/-2).",
    "E169": "Microsoft and OpenAI joint statement on continuing their partnership (day +2).",
    "E176": "DOJ questions Nvidia's $12.9bn Hugging Face deal (day 0).",
}
# Press-release check done, no business news found in +-2 sessions (same sources and date as above).
PR_NONE = {
    "E045", "E051", "E052", "E059", "E071", "E074", "E083", "E088", "E089", "E095", "E103", "E105", "E109", "E111",
    "E117", "E120", "E121", "E137", "E152", "E154", "E170",
}
HAND = {
    "0001169232-05-003091": ("0", "hand-checked 2026-11-13: Item 1.01 is the 2005 Stock Incentive Plan approved at "
                                  "the annual meeting (employee compensation), not business news."),
    "0001140361-17-024409": ("1", "hand-checked 2026-11-13: servicing agreement with Genesis for non-prime credit "
                                  "receivables (business news)."),
    "0001193125-18-189555": ("1", "hand-checked 2026-11-13: $1.0bn convertible senior notes offering (business news)."),
    # Items 7.01 / 8.01 and 5.02 combinations (all hand-checked 2026-11-13 from the 8-K text / Ex. 99).
    # Rule: 1 = new information on operations, earnings/guidance, sales, capital actions other than routine straight
    # debt, legal/accounting problems, M&A, investor days. 0 = same conduct story, or routine administration.
    "0000950123-05-003095": ("1", "AIG: 10-K filing delayed by accounting review (also the CEO change itself)."),
    "0001193125-05-122279": ("0", "Walmart: files a debt pricing agreement dated 06-02 (routine notes; priced outside window)."),
    "0001104659-06-059471": ("0", "HP: Perkins resignation / pretexting disclosure - same story."),
    "0001299933-06-006945": ("1", "KB Home: notice of default under 2018 senior notes indenture."),
    "0001193125-06-244958": ("0", "UnitedHealth: leadership changes after the option-backdating review - same story."),
    "0000023082-07-000061": ("1", "CSC: fiscal 2007 earnings release and call delayed."),
    "0000950152-07-009806": ("0", "Mylan: bylaw amendment and 2008 annual-meeting date (routine)."),
    "0000950152-08-009421": ("1", "GM: materials sent to Congress for the bailout testimony (same hearings as the jet story, "
                                  "but the bailout request is business news)."),
    "0001193125-09-009753": ("1", "Bank of America: TARP preferred stock and warrants sold to Treasury."),
    "0000764478-12-000030": ("0", "Best Buy: Dunn resignation release - same story."),
    "0000829224-15-000009": ("1", "Starbucks: 2-for-1 stock split declared 03-18."),
    "0001193125-15-315616": ("1", "United: investor-conference slides (may contain guidance)."),
    "0001193125-15-315938": ("1", "United: August 2015 operating results."),
    "0001564708-15-000075": ("0", "News Corp: daily ASX buyback disclosure (routine)."),
    "0000037996-16-000127": ("1", "Ford: June 2016 U.S. sales."),
    "0001299933-16-002764": ("0", "21st Century Fox: Ailes resignation release - same story."),
    "0000019617-17-000474": ("1", "JPMorgan: Q2 earnings slides (also rule 4a)."),
    "0001193125-17-346258": ("0", "Wells Fargo: Codel dismissal - same story."),
    "0001174922-18-000008": ("0", "Wynn: special committee to investigate the WSJ allegations - same story."),
    "0001193125-18-033939": ("0", "Wynn: Steve Wynn resignation - same story."),
    "0000037996-18-000021": ("0", "Ford: Nair separation - same story."),
    "0000898822-18-000049": ("0", "CBS: board selecting counsel for the Moonves investigation; annual meeting postponed; "
                                  "regular dividend - same story / routine."),
    "0000104169-18-000098": ("0", "Walmart: Flipkart statement on Bansal leaving - same story."),
    "0000707549-18-000153": ("0", "Lam Research: Anstice resignation - same story."),
    "0001193125-20-046708": ("1", "A. O. Smith: COVID-19 impact on China operations."),
    "0001157523-20-000983": ("0", "Tapestry: date of the Q4 earnings call (routine notice)."),
    "0000898822-20-000056": ("0", "McDonald's: lawsuit against Easterbrook - same story."),
    "0001193125-20-281617": ("0", "FirstEnergy: management changes after the HB6 review - same story."),
    "0001193125-21-044940": ("0", "Microsoft: exchange offers for outstanding debt (routine liability management)."),
    "0001628280-21-016681": ("1", "Ares: Investor Day presentation."),
    "0001326801-21-000071": ("1", "Facebook: renamed Meta; new reporting segments."),
    "0001193125-22-070595": ("0", "Disney: renewal of 364-day credit facility (routine)."),
    "0001031296-22-000061": ("0", "FirstEnergy: management changes / executive review from the HB6 settlement - same story."),
    "0001555280-23-000023": ("0", "Zoetis: regular quarterly dividend (routine)."),
    "0000950103-23-006033": ("0", "Comcast: LIBOR-to-SOFR notice on floating notes (routine)."),
    "0001193125-23-211534": ("1", "Goldman Sachs: preferred stock offering launched."),
    "0000100493-24-000081": ("0", "Tyson: new board member (routine)."),
    "0000100493-24-000083": ("0", "Tyson: John R. Tyson suspended - same story."),
    "0001193125-24-200724": ("0", "Starbucks: Niccol appointment filing - the same news as the case's day 0 (see run notes: "
                                  "day 0 of SBUX_2024_Niccol is itself the CEO change)."),
    "0001193125-24-217556": ("0", "Norfolk Southern: Shaw termination - same story."),
    "0000731766-25-000134": ("1", "UnitedHealth: 2025 earnings guidance suspended (with Witty stepping down)."),
    "0001108524-25-000168": ("1", "Salesforce: Investor Day, new long-term revenue target."),
}

# Ticker -> CIK on the event date where the filer changed (checked by entity / former names in s41a).
CIK_BEFORE = {  # ticker: [(first day the later CIK applies, CIK before that day)]
    "DIS": [("2019-03-20", 1001039)], "FOXA": [("2019-03-19", 1308161)], "GM": [("2009-07-10", 40730)],
    "GOOGL": [("2015-10-02", 1288776)], "DXC": [("2017-04-03", 23082)],
}
CIK_FIXED = {"AABA": 1011006, "ARNC": 4281, "BRCM": 1054374, "CBS": 813828, "VIAC": 813828, "IPG": 51644,
             "JNS": 1065865, "KSS": 885639, "LB": 701985, "MYL": 69499, "WFM": 865436}


def pos(day):
    """Index of the first session on or after day."""
    return int(sessions.searchsorted(pd.Timestamp(day).normalize()))


def day0_pos(ts_utc):
    t = ts_utc.tz_convert(NY)
    d = t.tz_localize(None).normalize()
    p = pos(d)
    if p < len(sessions) and sessions[p] == d and t.hour * 60 + t.minute >= 16 * 60:
        p += 1
    return p


# ---------- events ----------
ev = pd.read_csv(INTERIM/"event_dates_list.csv")
ev["day0"] = pd.to_datetime(ev.day0)
ev["p0"] = ev.day0.map(pos)
assert (sessions[ev.p0] == ev.day0).all(), "day0 not a trading session"
ev["in_scope"] = (ev.status.isin(IN_SCOPE) & (ev.sp500_member == "yes")).astype(int)

iv = pd.read_csv(INTERIM/"sp500_intervals_cik.csv").dropna(subset=["cik"])
tk_cik = iv.groupby("ticker").cik.first().astype(int).to_dict() | CIK_FIXED


def cik_for(tk, day):
    for start, old in CIK_BEFORE.get(tk, []):
        if day < pd.Timestamp(start):
            return old
    return tk_cik.get(tk)


ev["cik"] = [cik_for(t, d) for t, d in zip(ev.ticker, ev.day0)]
assert ev.cik.notna().all(), ev[ev.cik.isna()].ticker.unique()
ev["cik"] = ev.cik.astype(int)

# ---------- filings ----------
f = pd.concat([pd.read_parquet(INTERIM/"edgar_8k_index.parquet"),
               pd.read_parquet(INTERIM/"edgar_8k_index_extra.parquet")], ignore_index=True)
f = f[f.cik.isin(ev.cik)].drop_duplicates("accessionNumber").copy()
f["acc_ts"] = pd.to_datetime(f.acceptanceDateTime, utc=True)     # EDGAR acceptance time is UTC (run_notes 2026-11-12)
f["p0"] = f.acc_ts.map(day0_pos)
f["accept_et"] = f.acc_ts.dt.tz_convert(NY).dt.strftime("%Y-%m-%d %H:%M")
f["url"] = ("https://www.sec.gov/Archives/edgar/data/" + f.cik.astype(str) + "/"
            + f.accessionNumber.str.replace("-", "") + "/" + f.primaryDocument.fillna(""))
data_end = f.groupby("cik").filingDate.max().clip(lower=INDEX_END)   # coverage end per firm (refresh may extend it)

# The event's own 8-K (events dated from an 8-K, route D3): accession taken from the review sheet URL.
d3 = pd.concat([pd.read_csv(INTERIM/x) for x in ["d3_review_2005_2023.csv", "d3_review_2024plus.csv"]])
d3["ref"] = "D3:" + d3.filingDate + ":" + d3.cik.astype(str)
d3["acc"] = d3.url.str.extract(r"/(\d{18})/")[0].map(lambda s: f"{s[:10]}-{s[10:12]}-{s[12:]}" if isinstance(s, str) else None)
own_acc = d3.dropna(subset=["acc"]).groupby("ref").acc.apply(set).to_dict()

# ---------- macro ----------
macro = pd.read_csv(INTERIM/"macro_dates.csv")
macro["p0"] = macro.date.map(pos)          # FOMC statement ~14:00-14:15 ET, before the close; Sunday 2020-03-15 -> 03-16
macro.loc[macro.kind.str.startswith("FOMC_"), "kind"] = macro.kind.where(macro.kind == "FOMC", "FOMC_other")
fomc_other = macro[macro.kind == "FOMC_other"].groupby("p0").label.apply(lambda s: "; ".join(s)).to_dict()
mdays = {k: set(macro[macro.kind == k].p0) for k in MACRO_ON}
missing = [k for k, on in MACRO_ON.items() if on and not mdays[k]]
assert not missing, f"MACRO_ON switches on {missing}, but macro_dates.csv has no dates for them"

# ---------- per event ----------
# Sample events only (§9): events dropped by the two-source rule (§8 rule 5) are not "another event of the same firm".
dropped = set(pd.read_csv(INTERIM/"two_source_check.csv").query("status == 'hand_fail'").event_id)
active = ev[~ev.status.str.startswith("out_") & ~ev.event_id.isin(dropped)]
rows, check_rows = [], []
for e in ev.itertuples():
    own = own_acc.get(e.dated_by, set())
    g = f[(f.cik == e.cik) & (f.p0 - e.p0).abs().le(2) & ~f.accessionNumber.isin(own)].copy()
    g["rel"] = g.p0 - e.p0
    desc = lambda h: "; ".join(f"{r.accept_et} d{r.rel:+d} [{r['items']}] {r.accessionNumber}" for _, r in h.iterrows())
    earn = g[g.item_2_02]
    mat = g[MATERIAL].any(axis=1) & ~g.item_2_02
    rev = g[mat | (g[CHECK].any(axis=1) & ~g.item_2_02)]
    for _, r in rev.iterrows():
        auto = "1" if (r[MATERIAL].any() and not r.item_5_02) else ""
        bn, note = HAND.get(r.accessionNumber, (auto, "auto: Item 1.01/2.01/4.02" if auto else ""))
        check_rows.append({"event_id": e.event_id, "case_id": e.case_id, "ticker": e.ticker, "in_scope": e.in_scope,
                           "event_day0": e.day0.date(), "rel_day": r.rel, "accept_et": r.accept_et,
                           "items": r["items"], "has_5_02": int(r.item_5_02), "accession": r.accessionNumber,
                           "url": r.url, "business_news": bn, "check_note": note})
    bn = pd.Series([HAND.get(a, ("1" if (m and not five) else "",))[0] for a, m, five in
                    zip(rev.accessionNumber, rev[MATERIAL].any(axis=1), rev.item_5_02)], index=rev.index, dtype=str)
    news, pending = rev[bn == "1"], rev[bn == ""]

    same = active[(active.cik == e.cik) & (active.event_id != e.event_id)]
    dd = same.p0 - e.p0
    near = same[dd.abs() <= 2]
    later = same[(dd >= 0) & (dd <= 20)]
    p_end = pos(data_end.get(e.cik, INDEX_END))
    if sessions[min(p_end, len(sessions) - 1)] > pd.Timestamp(data_end.get(e.cik, INDEX_END)):
        p_end -= 1                                     # last session on or before the coverage end
    rows.append({
        "event_id": e.event_id, "case_id": e.case_id, "ticker": e.ticker, "cik": e.cik, "day0": e.day0.date(),
        "status": e.status, "in_scope": e.in_scope, "confidence": e.confidence,
        "earn_pm2": int(len(earn) > 0), "earn_detail": desc(earn),
        "firmnews_pm2": int(len(news) > 0 or e.event_id in OTHER_NEWS),
        "firmnews_detail": "; ".join(filter(None, [desc(news), OTHER_NEWS.get(e.event_id, "")])),
        "firmnews_check_pending": len(pending),
        "near_same_firm_pm2": int(len(near) > 0),
        "near_detail": "; ".join(f"{x.event_id} d{x.p0 - e.p0:+d}" for x in near.itertuples()),
        "truncated_20": int(len(later) > 0),
        "trunc_detail": "; ".join(f"{x.event_id} d{x.p0 - e.p0:+d}" for x in later.itertuples()),
        "crisis": int(any(pd.Timestamp(a) <= e.day0 <= pd.Timestamp(b) for a, b in CRISIS)),
        "macro_day0": int(any(on and e.p0 in mdays[k] for k, on in MACRO_ON.items())),
        "macro_fomc_day0": int(e.p0 in mdays["FOMC"]),
        "macro_cpi_day0": int(e.p0 in mdays["CPI"]) if mdays["CPI"] else "",
        "macro_jobs_day0": int(e.p0 in mdays["EMPSIT"]) if mdays["EMPSIT"] else "",
        "fomc_other_day0": fomc_other.get(e.p0, ""),
        "window_incomplete": int(e.p0 + 2 > p_end),
    })

out = pd.DataFrame(rows)
chk = pd.DataFrame(check_rows)
chk.sort_values(["event_id", "rel_day"]).to_csv(INTERIM/"firmnews_check_review.csv", index=False)
n_scope = ev[ev.in_scope == 1].groupby("cik").size()
out["pr_check"] = out.cik.map(n_scope).fillna(0).ge(4).map({True: "to do", False: ""})
out.loc[(out.pr_check == "to do") & out.event_id.isin(PR_NONE | set(OTHER_NEWS) - {"E099"}), "pr_check"] = "done"
assert not (PR_NONE & set(OTHER_NEWS)), PR_NONE & set(OTHER_NEWS)

FLAGS = ["earn_pm2", "firmnews_pm2", "near_same_firm_pm2", "crisis"]
out["flag_reasons"] = out[FLAGS].apply(lambda r: ",".join(c for c in FLAGS if r[c]), axis=1)
undecided = (out.firmnews_check_pending > 0) | (out.window_incomplete == 1) | (out.pr_check == "to do")
out["clean"] = ""
out.loc[out.flag_reasons != "", "clean"] = "0"
out.loc[(out.flag_reasons == "") & ~undecided, "clean"] = "1"
out.to_csv(INTERIM/"contamination_flags.csv", index=False)

# ---------- summary ----------
s = out[out.in_scope == 1]
print(f"events: {len(out)} | in scope: {len(s)} | firms: {s.cik.nunique()}")
for c in ["earn_pm2", "firmnews_pm2", "near_same_firm_pm2", "truncated_20", "crisis", "macro_day0", "macro_fomc_day0", "window_incomplete"]:
    print(f"  {c:20s} {int(s[c].sum()):3d}")
print("  fomc_other_day0     ", int((s.fomc_other_day0 != "").sum()))
print("  macro sources on:", [k for k, on in MACRO_ON.items() if on], "| off:", [k for k, on in MACRO_ON.items() if not on])
print("  8-Ks still to check by hand:", int((s.firmnews_check_pending > 0).sum()), "events,",
      int(s.firmnews_check_pending.sum()), "filings")
print("  pr_check firms:", sorted(s[s.pr_check == "to do"].ticker.unique()))
print("  any 4a-4c flag (so far):", int((s.flag_reasons != "").sum()))
print("  clean = 1:", int((s.clean.astype(str) == "1").sum()), "| clean = 0:", int((s.clean.astype(str) == "0").sum()),
      "| undecided:", int((s.clean.astype(str) == "").sum()))
