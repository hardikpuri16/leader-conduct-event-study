"""Step 2.6 first pass: proposed event dates (day 0) for every case and stage, for comparison with stock prices.

One row per dated event: the FIRST_REPORT event of each case (all 'primary' sources) and each 'stage' source.
follow_up sources are listed on the case but not dated.

Per source, the report time is:
  D2 GDELT  first article of the main burst: the earliest day with >= max(2, 10% of peak) outlets.
            (Story first days can be too early because of 14-day chaining.) GDELT time is crawl time, UTC.
  D3 8-K    EDGAR acceptance time (UTC; checked: Jabil 21:21Z with same-day filing date = 17:21 ET, before the
            17:30 cutoff). An 8-K often follows a press release, so it is an upper bound on announcement time.
  D1 Gentry announcement date, day only.
  D5 recall approximate day from memory [VERIFY], day only.
Day 0 (codebook §7.2): after 16:00 ET -> next trading day; weekend/holiday -> next trading day; before 09:30 or
during trading -> same day. Unknown time -> that day if it is a session, else the next one (time_known = 0).
Proposed day 0 = earliest news (D2) date if any; otherwise the earliest of 8-K (D3) and Gentry (D1); else recall (D5).
Agreement = routes within +-1 trading day.
Confidence: A = >= 2 routes agree and time known; B = one timed route; C = day-only (Gentry) or recall only.
Hand-checked events (REVIEWED, NEW_STAGES) override the automatic date with a sourced one; `review` holds the basis and
`check_by_hand` only what is still open. Every other date still needs the two-source check (codebook §7.6).
Output: data/interim/event_dates_firstpass.csv"""
import math
import re
import pandas as pd
import exchange_calendars as xc
import db_dtypes  # noqa: F401
from common import INTERIM

NY = "America/New_York"
cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions


def next_session(day):
    """First session on or after day."""
    return sessions[sessions.searchsorted(pd.Timestamp(day).normalize())]


def day0(ts_et=None, day=None):
    if ts_et is not None:
        d = ts_et.tz_localize(None).normalize()
        if d in sessions and ts_et.hour * 60 + ts_et.minute >= 16 * 60:
            return sessions[sessions.searchsorted(d) + 1]
        return next_session(d)
    return next_session(day)


def tdiff(a, b):
    return int(sessions.searchsorted(a) - sessions.searchsorted(b))


STAGE_HINT = {
    "D3:2005-06-10:104169": "INVESTIGATION", "D3:2012-05-14:764478": "ESCALATION", "D2:MCD_2020-07-29": "LEGAL",
    "D2:MSFT_2021-05-03": "ESCALATION", "D2E:MSFT_2021-05-17e": "ESCALATION", "D2:MSFT_2021-08-03": "ESCALATION",
    "D2:MSFT_2026-01-15": "ESCALATION", "D2E:MSFT_2026-02-25e": "ESCALATION", "D2:META_2022-06-09": "INVESTIGATION",
    "D2E:DIS_2018-06-09e": "OUTCOME_DEPART", "D2E:AMZN_2019-02-08e": "ESCALATION",
}

cases = pd.read_csv(INTERIM/"candidates_merged.csv")
src = pd.read_csv(INTERIM/"candidate_sources.csv", parse_dates=["date"])
art = pd.read_parquet(INTERIM/"d2_gdelt_story_articles.parquet")
art["day"] = pd.to_datetime(art.day)
ep = pd.read_csv(INTERIM/"d2_review_gdelt_episodes.csv", parse_dates=["first_day", "last_day"]).set_index("episode_id")
d3 = pd.concat([pd.read_csv(INTERIM/f) for f in ["d3_review_2005_2023.csv", "d3_review_2024plus.csv"]])
d3["ref"] = "D3:" + d3.filingDate + ":" + d3.cik.astype(str)
d3_time = d3.drop_duplicates("ref").set_index("ref").acceptanceDateTime
by_story = dict(tuple(art.groupby("story_id")))


# Headline keyword per case: the leader's surname by default (last word before "(" or "/"); explicit where the
# surname is a common word or the leader is unnamed. Used so a story's other incidents do not set the date.
KEY_OVERRIDE = {
    "AMZN_2017_RoyPrice": "roy price", "GOOGL_2023_Page_subpoena": "larry page", "CMCSA_2023_Shell": "jeff shell",
    "IPG_2016_CampbellEwald": "campbell ewald", "TSN_2025_exec": "tyson", "CPB_2025_exec_rant": "campbell",
    "SMCI_2026_cofounder": "supermicro|super micro", "WFC_2017_lending_head": "consumer lending",
    "META_2023_cagefight_meme": "cage|fight", "GOOGL_2018_NYT_payouts": "rubin|devaul|misconduct",
    "TSN_2022_JohnTyson": "tyson", "TSN_2024_JohnTyson_2": "tyson", "NWS_2015_Murdoch_tweet": "murdoch",
    "TSLA_2022_Musk_Brin_affair": "musk", "TSLA_2022_Musk_Gates_meme": "musk", "META_2016_Andreessen": "andreessen",
    # leaders with many incidents: topic words, so the date comes from this incident
    "NWS_2015_Murdoch_tweet": "black president|tweet", "META_2016_Lavigne_meme": "nickelback|lavigne",
    "MSFT_2021_Gates_beef": "beef|meat", "TSLA_2021_Dogecoin_meme": "doge", "TSLA_2022_Ukraine_plan": "ukrain|russia|putin|peace",
    "TSLA_2022_Musketeers_meme": "musketeer|kanye|meme", "TSLA_2023_Musk_antisemitic": "antisemit|anti-semit|jewish|jews",
    "CRM_2026_Benioff_ICE": r"\bice\b|immigration", "JPM_2026_Dimon_AI": r"\bai\b|inartful|artificial",
    "JPM_2017_Dimon_bitcoin": "bitcoin", "JPM_2017_Dimon_DC": r"washington|\bdc\b|rant",
}
ROLE_WORDS = r"\b(?:ceo|chief executive|boss|chairman|chairwoman|founder)\b"


def case_key(cid):
    """Headline regex for this case. For CEOs, chairs and founders in role (with no topic override), a headline
    with a role word also counts ("JPMorgan CEO goes on anti-DC rant"): strong articles already name the firm."""
    if cid in KEY_OVERRIDE:
        return KEY_OVERRIDE[cid]
    name = str(cinfo.loc[cid, "leader"]).split("(")[0].split("/")[0].strip()
    key = name.split()[-1].lower() if name else ""
    if cinfo.loc[cid, "leader_role"] in ("ceo", "chair", "founder_in_role") and key:
        key = f"{key}|{ROLE_WORDS}"
    return key


def d2_timing(ref, cid):
    if ref.startswith("D2E:"):
        e = ep.loc[ref[4:]]
        a = by_story[e.parent_story]
        a = a[(a.day >= e.first_day) & (a.day <= e.last_day)]
    else:
        a = by_story[ref[3:]]
    key = case_key(cid)
    named = a[a.title.fillna("").str.contains(key, case=False, regex=True)] if key else a.iloc[0:0]
    keyed = len(named) > 0
    a = named if keyed else a
    daily = a.groupby("day").outlet.nunique()
    peak = daily.idxmax()
    # Burst start = earliest day whose outlets reach max(2, 10% of the busiest day in the following 14 days).
    # Local, not story-wide: a later stage can be far bigger than the first report (Bezos: affair 2019-01-09 vs
    # extortion post 2019-02-07; Wynn: WSJ report 2018-01-26 vs resignation 2018-02-06).
    start = None
    for d, n in daily.items():
        local = daily[(daily.index >= d) & (daily.index <= d + pd.Timedelta(days=14))].max()
        # one outlet is enough in small stories (busiest day < 10 outlets): the first article is often the report
        if n >= min(local, max(2, math.ceil(0.1 * local))) and n >= (2 if daily.max() >= 10 else 1):
            start = d
            break
    start = start if start is not None else peak
    first = a[a.day == start].sort_values("gdelt_datetime").iloc[0]
    # GDELT DATE is an integer YYYYMMDDHHMMSS in UTC
    ts = pd.to_datetime(str(int(first.gdelt_datetime)), format="%Y%m%d%H%M%S").tz_localize("UTC").tz_convert(NY)
    return ts, dict(peak_day=peak.date(), peak_outlets=int(daily.max()), outlets_on_start=int(daily.loc[start]),
                    story_first_day=a.day.min().date(), first_title=str(first.title)[:160], first_outlet=first.outlet,
                    first_url=first.url, headline_key=key if keyed else "(none matched: all headlines)")


cinfo = cases.set_index("case_id")  # noqa
rows = []
for _, s in src[src.link_kind != "follow_up"].iterrows():
    r = dict(case_id=s.case_id, ref=s.ref, route=s.route, link_kind=s.link_kind)
    if s.route == "D2":
        ts, extra = d2_timing(s.ref, s.case_id)
        r.update(report_time_et=ts, time_known=1, info="news (GDELT crawl time)", **extra)
        r["day0"] = day0(ts)
    elif s.route == "D3":
        ts = pd.Timestamp(d3_time[s.ref]).tz_convert(NY)
        r.update(report_time_et=ts, time_known=1, info="8-K acceptance", first_url=s.link)
        r["day0"] = day0(ts)
    else:
        info = {"D1": "Gentry date", "HAND": "user-kept act (hand-dated)"}.get(s.route, "recall [VERIFY]")
        r.update(report_time_et=pd.NaT, time_known=0, info=info)
        r["day0"] = day0(day=s.date)
    rows.append(r)
sd = pd.DataFrame(rows)

ev = []
cinfo = cases.set_index("case_id")  # noqa
for cid, g in sd.groupby("case_id"):
    groups = [("FIRST_REPORT", g[g.link_kind == "primary"])] + \
             [(STAGE_HINT.get(x.ref, "LATER_STAGE"), g[g.ref == x.ref]) for x in g[g.link_kind == "stage"].itertuples()]
    for stage, gg in groups:
        if gg.empty:
            continue
        # Earliest news (D2) or 8-K (D3) date. When there is no news date, an earlier Gentry date wins over the 8-K
        # (8-Ks can lag: Boeing announced Stonecipher's exit on 2005-03-07, 8-K on 03-10). When there is a news date,
        # it wins over Gentry (Gentry can hold the effective date: McDonald's 2019-11-01 vs announcement 11-03).
        timed = gg[gg.route.isin(["D2", "D3"])]
        cand = timed if (timed.route == "D2").any() else pd.concat([timed, gg[gg.route == "D1"]])
        cand = cand if len(cand) else gg
        pick = cand.sort_values(["day0", "time_known"], ascending=[True, False]).iloc[0]
        d0 = pick.day0
        agree = sorted({x.route for x in gg.itertuples() if abs(tdiff(x.day0, d0)) <= 1})
        off = [f"{x.route} {x.day0.date()} ({tdiff(x.day0, d0):+d}td)" for x in gg.itertuples() if abs(tdiff(x.day0, d0)) > 1]
        conf = "A" if len(agree) >= 2 and pick.time_known else "B" if pick.time_known else "C"
        c = cinfo.loc[cid]
        ev.append(dict(
            case_id=cid, stage_hint=stage, status=c.status, sp500_member=c.sp500_member_on_first_date, ticker=c.ticker,
            also_tickers=c.also_tickers, leader=c.leader, leader_role=c.leader_role, core_leader=c.core_leader,
            conduct_type_hint=c.conduct_type_hint, political=c.political,
            day0=d0.date(), weekday=d0.day_name()[:3],
            report_time_et=pick.report_time_et.strftime("%Y-%m-%d %H:%M") if pd.notna(pick.report_time_et) else "",
            time_known=int(pick.time_known), dated_by=pick.ref, info_type_hint=pick.info, confidence=conf,
            routes_agree=";".join(agree), routes_disagree="; ".join(off),
            gdelt_story_first_day=pick.get("story_first_day", ""), gdelt_peak_day=pick.get("peak_day", ""),
            gdelt_peak_outlets=pick.get("peak_outlets", ""), gdelt_outlets_day0=pick.get("outlets_on_start", ""), headline_key=pick.get("headline_key", ""),
            first_headline=pick.get("first_title", ""), first_outlet=pick.get("first_outlet", ""),
            source_url=pick.get("first_url", ""), all_sources=" | ".join(f"{x.ref} {x.day0.date()}" for x in gg.itertuples()),
            note=c.note))
ev = pd.DataFrame(ev)
for col in ["gdelt_story_first_day", "gdelt_peak_day", "gdelt_peak_outlets", "gdelt_outlets_day0", "headline_key", "first_headline",
            "first_outlet", "source_url"]:
    ev[col] = ev[col].astype(object).where(ev[col].notna(), "")
ev["chaining_shift_days"] = [(pd.Timestamp(d) - pd.Timestamp(f)).days if f != "" else "" for d, f in zip(ev.day0, ev.gdelt_story_first_day)]

# Two stage sources can describe the same stage on the same day (MSFT 2021: story D2 and episode D2E): keep one row.
ev = (ev.groupby(["case_id", "stage_hint", "day0"], as_index=False, sort=False)
        .agg({**{c: "first" for c in ev.columns if c not in ("case_id", "stage_hint", "day0", "all_sources")},
              "all_sources": " | ".join}))[ev.columns]

# --- Hand-checked dates (2026-11-12) --------------------------------------------------------------------------------
# Each entry fixes or confirms one flagged event from public sources: article publish-time metadata, EDGAR acceptance
# times, company releases. Headlines and metadata only. (case_id, stage) -> (when, confidence, basis, still_open).
# when = "YYYY-MM-DD HH:MM" ET (day 0 then follows §7.2) or "YYYY-MM-DD" when the time of day is not known.
# Confidence for hand-checked rows: A = time known and >= 2 independent sources; B = one timed source, or the
# position relative to the close is established; C = day only.
REVIEWED = {
    ("BA_2005_Stonecipher", "FIRST_REPORT"): ("2005-03-07", "B",
        "Boeing press release (8-K Ex. 99.1) and Seattle Times, both 2005-03-07; the 8-K was filed 03-10 (lag). "
        "Report-time check 2026-12-11: AP that day had the shares down 1.5% intraday ($57.53), so the news was out "
        "during trading; day 0 = 03-07.", ""),
    ("HPQ_2010_Hurd", "FIRST_REPORT"): ("2010-08-06 17:29", "B",
        "HP announced after the close on Fri 2010-08-06; 8-K accepted 17:29 ET. Gentry's 08-06 is the resignation day. "
        "Day 0 = Mon 08-09 (was 08-06).", ""),
    ("BBY_2012_Dunn", "FIRST_REPORT"): ("2012-04-10", "B",
        "Press release 2012-04-10; AP the same day: shares rose then fell almost 6%, so it came out before or during "
        "trading. 8-K accepted 19:05 ET (lag).", ""),
    ("FFIV_2015_Rivelo", "FIRST_REPORT"): ("2015-12-14 16:22", "A",
        "8-K 16:22 ET and same-evening news agree. Gentry's 12-31 is the effective date.", ""),
    ("FOXA_2016_Ailes", "FIRST_REPORT"): ("2016-07-06 12:17", "B",
        "Carlson's suit filed in NJ court 2016-07-06; Fortune published 12:17 ET. Was dated to the resignation (07-22).",
        ""),
    ("JPM_2017_Dimon_DC", "FIRST_REPORT"): ("2017-07-14 08:30", "B",
        "Remark made on JPMorgan's Q2 earnings call, morning of Fri 2017-07-14 (first headline 07-14 19:00). Was 07-17. "
        "Same day as earnings: rule 4a will apply.", ""),
    ("JPM_2017_Dimon_bitcoin", "FIRST_REPORT"): ("2017-09-12 15:27", "B",
        "'Bitcoin is a fraud' said at the Barclays conference on Tue 2017-09-12, during trading, covered live. GDELT "
        "only has later items (09-13, then the Swedish complaint on 09-21). Was 09-21. Report-time check 2026-12-11: "
        "Fortune 15:27 ET (publish-time metadata) is the earliest timed report; the talk itself was earlier.", ""),
    ("EQIX_2018_Smith", "FIRST_REPORT"): ("2018-01-25 16:21", "A",
        "8-K 16:21 ET and news agree. Gentry's 01-19 is earlier than any public report.", ""),
    ("WYNN_2018_Wynn", "FIRST_REPORT"): ("2018-01-26 12:30", "A",
        "WSJ report 2018-01-26. Gentry's 02-06 is the resignation (added as OUTCOME_DEPART).", ""),
    ("MSFT_2020_Gates_relationship", "FIRST_REPORT"): ("2020-03-13 17:45", "A",
        "Board exit announced Fri 2020-03-13 after the close (many outlets 17:45). Date is right, but it falls in the "
        "2020 crisis window: dropped by rule 4c at the contamination step.", ""),
    ("MSFT_2020_Gates_relationship", "ESCALATION"): ("2021-05-16 20:30", "A",
        "WSJ report of the board probe, Sun 2021-05-16 evening; story and episode routes agree on 05-17.", ""),
    ("MCD_2021_Kempczinski_texts", "FIRST_REPORT"): ("2021-11-02 18:10", "A",
        "WBEZ published the FOIA texts 18:10 ET Tue 2021-11-02; Business Insider 19:00. Day 0 = 11-03. Was 11-10, the "
        "apology burst (apology reported 11-08/09).", ""),
    ("TSLA_2023_Musk_antisemitic", "FIRST_REPORT"): ("2023-11-15 19:09", "B",
        "Musk's reply posted 2023-11-15; first mainstream coverage that evening (Mediaite 19:09 ET, CNN 11-15 evening). "
        "§7.3 dates VIRAL events by mainstream coverage: day 0 = 11-16. Was 11-17.", ""),
    ("NSC_2024_Shaw", "FIRST_REPORT"): ("2024-09-08 15:45", "A",
        "WSJ report and company confirmation of the probe, Sun 2024-09-08. The 8-K (09-12) is the firing, now its own "
        "OUTCOME_DEPART row.", ""),
    ("T_2025_Stankey_memo", "FIRST_REPORT"): ("2025-08-04", "C",
        "Memo to managers dated about 2025-08-01, leaked to Business Insider; earliest dated coverage found 2025-08-04 "
        "(Entrepreneur, HR Grapevine). Was 08-26 (Stankey's later comments).",
        "Business Insider's original publish time not found. Attention built over weeks: check §8 rule 3."),
    ("MSFT_2019_Gates_Epstein", "FIRST_REPORT"): ("2019-10-12 16:45", "A",
        "NYT report Sat 2019-10-12 that Gates met Epstein many times (The Verge 16:45 ET, Business Insider 20:15). "
        "Day 0 = Mon 10-14. Was 2019-09-23: an unrelated 'Gates net worth' headline matched the name key.", ""),
    ("MSFT_2019_Gates_Epstein", "ESCALATION", "D2:MSFT_2026-01-15"): ("2026-01-30 20:00", "A",
        "DOJ released the Epstein files on Fri 2026-01-30; Gates coverage that evening. Day 0 = Mon 02-02.", ""),
    ("TSLA_2021_Musk_SNL", "FIRST_REPORT"): ("2021-04-25", "B",
        "NBC named Musk as SNL host on Sat 2021-04-24; cast members' criticism covered over the weekend (BI 04-25, "
        "TVLine 04-26), so day 0 = Mon 04-26. Was 05-05 (Musk's 'much ado about nothing' reply).", ""),
    ("TSLA_2026_Musk_jihadis", "FIRST_REPORT"): ("2026-10-21", "C",
        "Remarks on The Builders podcast with Walter Isaacson, released Tue 2026-10-20; first coverage 10-21 (mostly "
        "partisan sites; GDELT 23:00 ET). Was 10-05: a 'Zilis breakup' headline matched the name key.",
        "First mainstream report time not found; if after 16:00 on 10-21, day 0 = 10-22. Low coverage (6 outlets)."),
    ("NVDA_2026_Huang", "FIRST_REPORT"): ("2026-10-29 10:15", "B",
        "NYT report 2026-10-29 ('Nvidia Chief Seen as Target of Chinese Spy Plot'); first GDELT item 10:15 ET. Was "
        "11-09 (the admission, now an ESCALATION row).", "NYT publish time not checked; if 10-28 before 16:00, day 0 = 10-28."),
    # Acts picked by the user from the Dogecoin and 2025-backlash shortlists (2026-11-13)
    ("TSLA_2021_Dogecoin_meme", "FIRST_REPORT"): ("2021-02-04 03:25", "B",
        "'Dogecoin is the people's crypto' tweets, Thu 2021-02-04 before 03:25 ET (The Block 03:25; Sharecast: 'earlier "
        "on Thursday'); 5 outlets in GDELT that day. Tesla's 10-K with its bitcoin purchase came 02-08 (day +2): "
        "other firm news. Day 0 unchanged (was 02-04 from a 13:30 GDELT item). Exact tweet time not found; before the "
        "open either way.", ""),
    ("TSLA_2024_AfD_post", "FIRST_REPORT"): ("2024-12-20 09:51", "A",
        "Musk posts 'Only the AfD can save Germany' Fri 2024-12-20 (Al Jazeera, UPI, JTA same day; 25M views in about "
        "10 hours). Quad-witching day. Report-time check 2026-12-11: Mediaite 09:51 ET, JTA 11:35 ET (publish-time "
        "metadata), so day 0 = 12-20.", ""),
    ("TSLA_2025_past_guilt", "FIRST_REPORT"): ("2025-01-25", "B",
        "Live video to the AfD campaign launch in Halle, Sat 2025-01-25: 'too much focus on past guilt' (JTA, Global "
        "News 01-25; NPR on criticism 01-27). Weekend, so day 0 = Mon 01-27: DeepSeek sell-off day (macro flag); "
        "Tesla earnings 01-29 (day +2, rule 4a).", ""),
    ("TSLA_2025_chainsaw", "FIRST_REPORT"): ("2025-02-20 18:38", "B",
        "Waves Milei's 'chainsaw for bureaucracy' at CPAC on Thursday evening 2025-02-20; first coverage PBS 18:38 ET, "
        "Salon 20:14 ET (after the close). Day 0 = Fri 02-21 (was 02-20; +-1-day check 2026-11-26). Exact stage time "
        "not found; §7.3 dates it by first mainstream coverage, so it does not matter.", ""),
    ("TSLA_2025_empathy", "FIRST_REPORT"): ("2025-03-05 17:38", "B",
        "Joe Rogan Experience episode released Fri 2025-02-28 ('the fundamental weakness of Western civilization is "
        "empathy'). VIRAL, so §7.3: first mainstream coverage = CNN analysis (Z. Wolf) Wed 2025-03-05 17:38 ET, after "
        "the close. Day 0 = Thu 03-06 (was 02-28; user decision 2026-11-25).",
        "No second mainstream outlet before Snopes 03-10 (fails §8 rule 5); Wikipedia pageviews not checked."),
    # 2026-11-16: cases moved in by the first-pass screen whose Gentry/recall date is not the first conduct report.
    ("ADP_2011_Butler", "FIRST_REPORT"): ("2011-11-18", "C",
        "Arrest on a domestic-violence charge (2011-11-06) first reported Fri 2011-11-18: AP citing WSJ (Hartford "
        "Business 11-18; Daily Caller 11-19). Gentry's 11-08 is the retirement announcement, made as routine.",
        "Time of the first WSJ/AP item not found; if after 16:00, day 0 = Mon 11-21. Second independent source to find."),
    ("SYK_2012_MacMillan", "FIRST_REPORT"): ("2012-05-23", "C",
        "WSJ report that MacMillan was forced out over a relationship with a former company-jet attendant; MassDevice "
        "'Wall Street Beat' 2012-05-23 cites it. Gentry's 02-08 is the 'family reasons' resignation.",
        "WSJ publish date not confirmed (may be 05-22 evening, then day 0 = 05-23 anyway, or earlier)."),
    ("ANF_2013_Jeffries_remark", "FIRST_REPORT"): ("2013-05-03", "C",
        "Business Insider 2013-05-03 reran Jeffries's 2006 Salon 'cool kids' remarks; backlash and apology mid-May "
        "(HuffPost, Adweek). Recall date was 05-09.", "Publish time not found; peak of attention was later in May."),
    # Two-source check (s40b, web search 2026-11-25): sources put the first report on a different trading day.
    ("GOOGL_2019_Drummond", "FIRST_REPORT"): ("2019-08-28", "C",
        "Blakely's Medium post and all coverage Wed 2019-08-28 (CNBC 17:30 ET, TechCrunch 21:02 ET). Recall date "
        "08-15 was wrong. Check 2026-12-11: CNBC 17:30 ET is the earliest timed coverage found (Bloomberg blocks fetches).",
        "Medium post time not found; if after 16:00, day 0 = 08-29."),
    ("MSFT_2021_Gates_beef", "FIRST_REPORT"): ("2021-02-14", "B",
        "MIT Technology Review interview Sun 2021-02-14; Mon 02-15 market holiday; Futurism 02-15 16:18 ET. "
        "Day 0 = Tue 02-16 (was 02-17).", ""),
    ("MSFT_2019_Gates_Epstein", "ESCALATION", "D2:MSFT_2021-08-03"): ("2021-08-05", "B",
        "CNN interview aired Wed 2021-08-04 evening (after the close); coverage 08-05 (CBS, Rolling Stone, GeekWire). "
        "The 08-03 GDELT item was a hoax fact check. Day 0 = 08-05 (was 08-04).", ""),
    ("EL_2022_Demsey", "FIRST_REPORT"): ("2022-02-23 15:01", "A",
        "Suspension reported Wed 2022-02-23: Fox Business 15:01 ET, Daily Beast 16:08 ET. Day 0 = 02-23 (was 02-28).", ""),
    ("MSFT_2023_Gates_hiring", "FIRST_REPORT"): ("2023-06-29 07:21", "A",
        "WSJ report 2023-06-29; Daily Beast 07:21 ET, Fox Business 10:43 ET. Day 0 = 06-29 (was 06-30).", ""),
    ("LULU_2024_Wilson", "FIRST_REPORT"): ("2024-01-03 07:35", "B",
        "Forbes interview; Fortune 2024-01-03 07:35 ET. Day 0 = 01-03 (was 01-04).",
        "Forbes publish date not read; if 01-02, day 0 = 01-02 [VERIFY]."),
    ("AMZN_2024_Bezos_Trump", "FIRST_REPORT"): ("2024-11-21 12:14", "A",
        "Bezos reply and coverage Thu 2024-11-21: TheWrap 12:14 ET, CBS News 12:56 ET. Day 0 = 11-21 (was 11-22).", ""),
    ("CRM_2026_Benioff_ICE", "FIRST_REPORT"): ("2026-02-10 14:00", "A",
        "Gazetteer SF 14:00 ET, 404 Media 14:31 ET, Tue 2026-02-10. Day 0 = 02-10 (was 02-11).", ""),
    # User decision 2026-11-25: time unknown -> keep the calendar day (§7.4); next-day coverage counts as source_2.
    ("CFC_2008_Mozilo_email", "FIRST_REPORT"): ("2008-05-20", "C",
        "LA Times broke it Tue 2008-05-20 'afternoon' (per HousingWire); HousingWire, NBC News, Consumerist 05-21. "
        "Check 2026-12-11: earliest timed coverage HousingWire 05-21 10:37 ET, NBC 05-21 14:47 ET.",
        "LA Times time not found; if after 16:00, day 0 = 05-21."),
    ("WFM_2009_Mackey_oped", "FIRST_REPORT"): ("2009-08-11", "C",
        "WSJ op-ed online 2009-08-11 (per Austin Chronicle), print 08-12; Reason 08-12 10:15 ET, Cato 08-12 11:24 ET. "
        "Check 2026-12-11: WSJ blocks fetches; no 08-11 timed coverage found.",
        "Online time not found; if after 16:00, day 0 = 08-12."),
    # +-1 trading-day check (s40c, 2026-11-26; user approved all moves): publisher publish times and web search.
    ("SBUX_2015_RaceTogether", "FIRST_REPORT"): ("2015-03-16 17:26", "A",
        "Race Together launch reported Mon 2015-03-16: Fortune 17:26 ET, BuzzFeed 23:54 ET (after the close). GDELT had "
        "dated the 03-18 'defends after backlash' story. Day 0 = Tue 03-17 (was 03-19). Report-time check 2026-12-11: "
        "no earlier 03-16 item found (Fortune 17:26 is the earliest publish-time metadata).", ""),
    ("DIS_2017_Lasseter", "FIRST_REPORT"): ("2017-11-21 07:29", "A",
        "THR investigation stamped 2017-11-21 12:29 (07:29 ET if UTC, 15:29 ET if Pacific); Bloomberg cites THR by the "
        "16:30 crawl. Before the close either way: day 0 = 11-21 (was 11-22). Report-time check 2026-12-11: THR's "
        "publish-time metadata carries a time zone: 07:29 ET.", ""),
    ("GOOGL_2018_NYT_payouts", "FIRST_REPORT"): ("2018-10-25", "B",
        "CNBC's story on Pichai's memo answering the NYT Rubin piece is 2018-10-25 15:42 ET, so the NYT report was out "
        "during trading. Day 0 = 10-25 (was 10-26). NYT time not read (blocks fetches), but bounded by the 15:42 "
        "story, so day 0 is settled.", ""),
    ("IBM_2023_Krishna", "FIRST_REPORT"): ("2023-12-12", "B",
        "O'Keefe released the Krishna video Mon 2023-12-11 evening (after the close); Denver Gazette 2023-12-12 13:17 ET, "
        "Bloomberg Law 17:08 ET. Day 0 = 12-12 (was 12-13).", "Video release time not found; if before 16:00 on 12-11, day 0 = 12-11."),
    ("GS_2023_Solomon", "FIRST_REPORT"): ("2023-08-11", "C",
        "Hamilton College students' letter (published in May in the student paper) first reported nationally by "
        "Bloomberg Fri 2023-08-11 (time not read: Bloomberg blocks fetches); Fortune 08-11 19:34 ET, BI 08-12. Time "
        "unknown, so §7.4 keeps the calendar day: day 0 = 08-11 (was 08-14 from the Fortune item; user 2026-12-11).", ""),
    ("TSN_2025_exec", "FIRST_REPORT"): ("2025-09-03", "B",
        "Tyson statement late 2025-09-02; Bloomberg Law 2025-09-03 10:18 ET, TT News 10:38 ET. Day 0 = 09-03 (was 09-04). "
        "Check 2026-12-11: the 8-K was accepted 2025-09-05 16:19 (lag); no 09-02 coverage found.",
        "Statement time not found; if before 16:00 on 09-02, day 0 = 09-02."),
}
NEW_STAGES = {
    ("FOXA_2016_Ailes", "OUTCOME_DEPART"): ("2016-07-21 16:45", "A",
        "Ailes resigns; first items 16:45 ET Thu 2016-07-21 (MarketWatch). Check 2026-12-11: CNBC 16:53, PBS 16:58 ET; "
        "no earlier item found.", ""),
    ("WYNN_2018_Wynn", "OUTCOME_DEPART"): ("2018-02-06 22:00", "A",
        "Wynn Resorts release (PR Newswire) and Reuters 22:00 ET Tue 2018-02-06; Gentry 02-06.", ""),
    ("NSC_2024_Shaw", "OUTCOME_DEPART"): ("2024-09-12 06:04", "A",
        "Firing announced evening of 2024-09-11; 8-K accepted 06:04 ET 09-12.", ""),
    ("NVDA_2026_Huang", "ESCALATION"): ("2026-11-08 16:00", "A",
        "Sun 2026-11-08: Huang admits infidelity in a staff note (WSJ) and the board opens a probe; stock fell up to 8% "
        "on 11-09.", ""),
    ("NVDA_2026_Huang", "ESCALATION_2"): ("2026-11-11", "C",
        "NYT reports a second affair, with an executive who reported to him; WSJ: board preparing to remove him.",
        "Times not checked; one day before the resignation, so the windows overlap."),
    ("NVDA_2026_Huang", "OUTCOME_DEPART"): ("2026-11-12", "C",
        "Nvidia announces Huang's resignation; CFO Kress interim CEO.", "Time not checked. Very recent: prices may lag."),
    ("TSLA_2021_Dogecoin_meme", "ESCALATION"): ("2022-06-16 11:58", "B",
        "$258bn racketeering class action against Musk, Tesla and SpaceX over Dogecoin promotion, filed in federal "
        "court in Manhattan Thu 2022-06-16 (Fortune, Bloomberg Law 06-16). Check 2026-12-11: Fortune 11:58 ET "
        "(publish-time metadata).", ""),
    ("TSLA_2024_AfD_post", "ESCALATION"): ("2025-01-09", "B",
        "Live X Spaces chat with AfD leader Weidel, Thu 2025-01-09 (NPR, AP). NYSE closed that day (national day of "
        "mourning for Carter), so day 0 = Fri 01-10: jobs report day (macro flag).", ""),
}
# Cases whose dating needs your decision, not a source (kept as they are, flagged).
OPEN_CALL = {}
# Known dating issues, flagged for the two-source check (§7.6) but not fixed yet (user, 2026-11-17: flag for now).
DATE_TODO = {}  # Wexner and Drummond settled 2026-11-25 (REVIEWED, RESTAGE)
# Stage changes applied after IDs are assigned, by event_id (user decisions 2026-11-25 and 2026-12-11, stage check).
# A later-stage event keeps its locked codes; the earlier first report is not added (it has no codes).
RESTAGE = {
    "E086": ("INVESTIGATION", "2026-11-25: 07-25 is the NYT investigation and L Brands confirming a review (the locked "
             "codes come from it); Bloomberg reported the Epstein ties Mon 2019-07-08, so 07-25 is not the first report. "
             "The 07-08 first report is not added (no codes)."),
    "E052": ("OUTCOME_STAY", "2026-12-11: 01-27 is Zuckerberg dropping the quiet-title suits after the backlash; the suits "
             "were first reported by the Star-Advertiser, then Fortune/CSM/NBC on 2017-01-19. First report not added."),
    "E154": ("ESCALATION", "2026-12-11: 02-18 is the follow-up (analyst fired, then rehired; NY Post 02-16). The leaked "
             "02-12 town-hall audio was first reported about 2025-02-13 (Reuters, Yahoo Finance). First report not added."),
    "E164": ("ESCALATION", "2026-12-11: 10-17 is Ron Conway quitting the Salesforce Foundation (CNBC 10-16 18:15 ET). "
             "Benioff's National Guard remarks were in an NYT interview before Dreamforce, about 2025-10-10 [VERIFY]. "
             "First report not added."),
    "E168": ("OUTCOME_DEPART", "2026-12-11: 02-13 is Ruemmler's resignation (NY Post 02-12 20:54 ET); her Epstein emails "
             "were reported from about 2026-02-07 after the DOJ file releases [VERIFY]. First report not added."),
    "E092": ("OUTCOME_DEPART", "2026-12-11: Gates left the Microsoft board 2020-03-13 with no public report of the "
             "relationship (departure before any report); the first report is E103 (WSJ 2021-05-16)."),
    "E103": ("FIRST_REPORT", "2026-12-11: WSJ Sun 2021-05-16 is the first public report of the relationship with a "
             "staffer; was ESCALATION of E092."),
    "E121": ("LEGAL", "2026-12-11: racketeering class action filed 2022-06-16 (§2: lawsuit filed = LEGAL); was ESCALATION."),
    "E004": ("ESCALATION", "2026-12-11: the 2005-06-10 8-K publishes the internal investigation's findings and ends his "
             "retirement agreement: new evidence, as BBY E030; was INVESTIGATION."),
}


def resolve(when):
    if len(when) > 10:
        ts = pd.Timestamp(when, tz=NY)
        return day0(ts).date(), ts.strftime("%Y-%m-%d %H:%M"), 1
    return day0(day=pd.Timestamp(when)).date(), "", 0


ev["review"], ev["still_open"] = "", ""
for key, (when, conf, basis, still) in REVIEWED.items():
    cid, stage = key[:2]  # optional third element: the dated_by ref, when a case has several rows of one stage
    m = (ev.case_id == cid) & (ev.stage_hint == stage) & ((ev.dated_by == key[2]) if len(key) > 2 else True)
    assert m.sum() == 1, (cid, stage, m.sum())
    d0, t, tk = resolve(when)
    ev.loc[m, ["day0", "report_time_et", "time_known", "confidence", "review", "still_open"]] = \
        [d0, t, tk, conf, "hand-checked 2026-11-12/13: " + basis, still]
    ev.loc[m, "weekday"] = pd.Timestamp(d0).day_name()[:3]
new = []
for (cid, stage), (when, conf, basis, still) in NEW_STAGES.items():
    base = ev[(ev.case_id == cid) & (ev.stage_hint == "FIRST_REPORT")].iloc[0].to_dict()
    d0, t, tk = resolve(when)
    base.update(stage_hint=re.sub(r"_\d+$", "", stage), day0=d0, weekday=pd.Timestamp(d0).day_name()[:3], report_time_et=t, time_known=tk,
                confidence=conf, dated_by="hand", info_type_hint="hand-checked", routes_agree="", routes_disagree="",
                gdelt_story_first_day="", gdelt_peak_day="", gdelt_peak_outlets="", gdelt_outlets_day0="",
                headline_key="", first_headline=basis, first_outlet="", source_url="", all_sources="hand",
                chaining_shift_days="", review="hand-checked 2026-11-12/13 (added stage): " + basis, still_open=still)
    new.append(base)
ev = pd.concat([ev, pd.DataFrame(new)], ignore_index=True)
ev["day0"] = pd.to_datetime(ev.day0).dt.date

reasons = []
for x in ev.itertuples():
    r = []
    if x.review:  # hand-checked: only what is still open
        if x.still_open:
            r.append(x.still_open)
    else:
        if x.confidence == "C":
            r.append("day only (Gentry/recall)")
        if x.routes_disagree:
            r.append("routes disagree")
        if x.chaining_shift_days != "" and x.chaining_shift_days > 7:
            r.append(f"GDELT story began {x.chaining_shift_days} days earlier")
    if x.case_id in OPEN_CALL and x.stage_hint == "FIRST_REPORT":
        r.append(OPEN_CALL[x.case_id])
    if x.case_id in DATE_TODO and x.stage_hint == "FIRST_REPORT":
        r.append(DATE_TODO[x.case_id])
    reasons.append("; ".join(r))
ev["check_by_hand"] = reasons
ev = ev.sort_values(["day0", "ticker"]).reset_index(drop=True)
# Event IDs are frozen (packet_key, coding and s40b refer to them), so a day-0 fix never renumbers events.
KEY = ["case_id", "stage_hint", "dated_by", "seq"]
ev["seq"] = ev.groupby(KEY[:3]).cumcount()
ev = ev.merge(pd.read_csv(INTERIM/"event_ids_frozen.csv"), on=KEY, how="left", validate="one_to_one")
assert ev.event_id.notna().all(), ev.loc[ev.event_id.isna(), KEY]  # a new event: add it to event_ids_frozen.csv by hand
ev = ev[["event_id"] + [c for c in ev.columns if c not in ("event_id", "seq")]]
for eid, (stage, why) in RESTAGE.items():
    m = ev.event_id == eid
    assert m.sum() == 1, eid
    old = ev.loc[m, "review"].iloc[0]  # keep the earlier hand-check basis
    ev.loc[m, ["stage_hint", "review"]] = [stage, "restaged " + why + (" | " + old if old else "")]
# exit_same_day = 1: the first report came out with the leader's exit (resigned, fired or exit announced) on the same
# day 0. A leave or suspension pending a probe is 0, and so is an exit before any report. First pass 2026-12-11 (user
# decision: keep as FIRST_REPORT, flag, and run H1 without them as a robustness check).
EXIT_SAME_DAY = {"E001", "E003", "E014", "E020", "E023", "E028", "E032", "E033", "E041", "E042", "E044", "E049", "E056",
                 "E060", "E062", "E066", "E068", "E072", "E073", "E075", "E079", "E081", "E084", "E089", "E091", "E094",
                 "E100", "E114", "E128", "E129", "E130", "E138", "E157", "E163", "E165", "E174"}
assert set(ev.loc[ev.event_id.isin(EXIT_SAME_DAY), "stage_hint"]) == {"FIRST_REPORT"}
ev["exit_same_day"] = ev.event_id.isin(EXIT_SAME_DAY).astype(int).where(ev.stage_hint == "FIRST_REPORT")
# §6 tier, entanglement only (user decision 2026-12-11): adjacent = the conduct is tied up with the firm's business (the
# firm faces claims over it, it is part of a wider firm crisis, or it is about the firm's own business, policy or
# products); every other event is core. Business news within ±2 stays in the clean flag (rules 4a-4c). First pass
# 2026-12-11, accepted by the user.
TIER_ADJACENT = {
    "E047": "firm faces claims", "E048": "firm faces claims", "E063": "firm faces claims (regulators)",
    "E065": "firm faces claims (regulators)", "E068": "firm faces claims (workplace culture)", "E076": "firm faces claims",
    "E078": "firm faces claims (exit payouts)", "E110": "firm faces claims (DFEH suit)", "E132": "firm faces claims",
    "E121": "suit names Tesla", "E140": "firm faces claims (civil-rights complaint)", "E165": "firm faces claims (suit)",
    "E017": "subprime crisis at the firm", "E019": "bailout", "E020": "Merrill losses and bonuses",
    "E054": "passenger-removal incident", "E134": "operational meltdown", "E042": "firm lost a client over the email",
    "E015": "posts about a takeover target", "E058": "remark about a market; firm named in a complaint",
    "E071": "remarks about the acquirer", "E074": "remark about firm content policy",
    "E096": "remark about firm hiring", "E107": "defends a firm content decision", "E141": "remarks about the brand",
    "E150": "same week as firm policy changes", "E154": "remark about firm office policy",
    "E162": "memo about firm culture", "E167": "firm's ICE ties", "E035": "remark about the brand's customers",
    "E038": "firm campaign", "E064": "remark about a firm product", "E170": "firm product video",
    "E086": "Epstein's links to the firm's brand", "E160": "threats to the firm's contracts and subsidies",
    "E176": "export-control angle",
}
assert set(TIER_ADJACENT) <= set(ev.event_id)
ev["tier"] = ev.event_id.map(lambda i: "adjacent" if i in TIER_ADJACENT else "core")
ev["tier_note"] = ev.event_id.map(TIER_ADJACENT).fillna("")
ev.to_csv(INTERIM/"event_dates_firstpass.csv", index=False)

print("events:", len(ev), "| first reports:", (ev.stage_hint == "FIRST_REPORT").sum(), "| later stages:", (ev.stage_hint != "FIRST_REPORT").sum())
print("confidence:", ev.confidence.value_counts().to_dict())
print("with route disagreement > 1 trading day:", (ev.routes_disagree != "").sum())
ins = ev[ev.status.isin(["valid_user", "in_scope_first_pass"]) & (ev.sp500_member == "yes")]
print("in-scope member events:", len(ins), "| first reports:", (ins.stage_hint == "FIRST_REPORT").sum(),
      "| core-leader first reports:", ((ins.stage_hint == "FIRST_REPORT") & ins.core_leader).sum())

# Slim, readable list (one row per event) for comparing with prices later.
slim = ev.assign(what=ev.first_headline.where(ev.first_headline != "", ev.note))[
    ["event_id", "day0", "weekday", "ticker", "leader", "leader_role", "stage_hint", "conduct_type_hint", "political",
     "status", "sp500_member", "confidence", "check_by_hand", "report_time_et", "dated_by", "what", "review", "case_id",
     "exit_same_day", "tier", "tier_note"]]
slim.to_csv(INTERIM/"event_dates_list.csv", index=False)
