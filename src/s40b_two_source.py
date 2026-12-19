"""Step 3.0a: first pass of the §7.6 two-source check (§8 rule 5) for the 145 in-scope events.

source_1 = the dating source (s40). source_2 = an independent second source for the same story on or just before day 0:
  - news events (D2/D2E): a GDELT article from a different outlet, days [day0-3, day0+1], whose title names the leader
    (+1 added 2026-11-25, user decision: next-day coverage confirms a report whose time of day is unknown)
    (aggregators such as biztoc/msn/yahoo do not count);
  - 8-K events (D3): the filing is source_1; a news article as above is source_2;
  - events already dated by two independent routes (e.g. D2 news + D3 filing) pass on that basis.
Everything else is `needs_hand` (mostly pre-2015, recall-list and hand-dated events): sources go into HAND_SOURCES.
Writes data/interim/two_source_check.csv. No returns involved.
"""
import ast, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT/"data"/"interim"
AGGREGATORS = {"biztoc.com", "msn.com", "yahoo.com", "finance.yahoo.com", "news.yahoo.com", "marketscreener.com",
               "newsbreak.com", "flipboard.com", "inkl.com", "headtopics.com", "newsnow.co.uk", "ground.news"}
# event_id -> (source_1, source_2, note): filled by hand after the first pass
HN = "both named in the 2026-11-12/13 hand check (review column); URLs not stored"
HAND_SOURCES = {
    "E001": ("Boeing press release (8-K Ex. 99.1), 2005-03-07", "Seattle Times, 2005-03-07", HN),
    "E027": ("AP report citing WSJ, 2011-11-18", "Hartford Business 2011-11-18; Daily Caller 2011-11-19",
             HN + "; the second carries the AP/WSJ report, so it confirms the date, not independent reporting"),
    "E028": ("Best Buy press release, 2012-04-10", "AP, 2012-04-10", HN),
    "E047": ("Carlson's lawsuit filed in NJ court, 2016-07-06", "Fortune, 2016-07-06 12:17 ET", HN),
    "E057": ("JPMorgan Q2 earnings call, 2017-07-14 morning", "newser.com, 2017-07-14", HN),
    "E099": ("The Block, 2021-02-04 03:25 ET", "Sharecast, 2021-02-04", HN),
    "E102": ("NBC host announcement, 2021-04-24", "Business Insider 2021-04-25; TVLine 2021-04-26", HN),
    "E121": ("Fortune, 2022-06-16", "Bloomberg Law, 2022-06-16", HN),
    "E139": ("Mediaite, 2023-11-15 19:09 ET", "CNN, 2023-11-15 evening", HN),
    "E149": ("Al Jazeera, 2024-12-20", "UPI 2024-12-20; JTA 2024-12-20", HN),
    "E151": ("NPR, 2025-01-09", "AP, 2025-01-09", HN),
    "E153": ("JTA, 2025-01-25", "Global News 2025-01-25; NPR 2025-01-27", HN),
    "E155": ("PBS, 2025-02-20", "Washington Times 2025-02-20; Salon 2025-02-20", HN),
    "E162": ("Entrepreneur, 2025-08-04", "HR Grapevine, 2025-08-04", HN),
}
# 2026-11-25 web search for the 50 first-pass `needs_hand` events: headlines and publish metadata only (times ET).
WS = "web search 2026-11-25"
HAND_SOURCES.update({
    "E003": ("", "NBC News (AP), 2005-03-25 18:00 ET (Fri, after close)", WS),
    "E004": ("", "NBC News, 2005-06-10 20:15 ET (Fri, after close)", WS),
    "E014": ("", "NBC News 2007-05-31 11:08 ET; CFO.com 2007-05-31", WS),
    "E015": ("WSJ report, 2007-07-11 (via Salon/CNN Money)", "Salon 2007-07-11 22:37 ET; CNN Money 2007-07-11", WS),
    "E016": ("Pittsburgh Post-Gazette, 2007-12-21", "", WS + ": no other outlet until Jan 2008 (Post-Gazette follow-ups 01-08, UPI 01-14); dropped (user, 2026-11-25)"),
    "E017": ("LA Times, Tue 2008-05-20 afternoon (per HousingWire)", "HousingWire 2008-05-21; NBC News 2008-05-21; Consumerist 2008-05-21", WS),
    "E020": ("Daily Beast/CNBC (Gasparino), 2009-01-22", "ABC News 2009-01-22 16:41 ET; Consumerist 2009-01-22", WS),
    "E022": ("WSJ op-ed, online 2009-08-11 (per Austin Chronicle)", "Reason 2009-08-12 10:15 ET; Cato 2009-08-12 11:24 ET", WS),
    "E029": ("Third Point letter to Yahoo board, 2012-05-03 (SEC 13D exhibit)", "The Register, 2012-05-03 20:49 ET", WS),
    "E030": ("", "TechCrunch 2012-05-14 10:52 ET; Consumerist 2012-05-14", WS),
    "E031": ("WSJ report, cited by MassDevice 2012-05-23", "SmartCompany, 2012-05-23 15:02 ET", WS),
    "E032": ("", "Fox Business 2012-06-21 16:41 ET (after close); Insurance Journal 2012-06-22", WS),
    "E033": ("", "NPR 2012-11-09 17:13 ET (Fri, after close); Bloomberg 2012-11-09", WS),
    "E035": ("Business Insider, 2013-05-03", "", WS + ": no other outlet until HuffPost Canada 05-07, The Drum 05-08; "
             "dropped (user, 2026-11-25; also §8 rule 3)"),
    "E036": ("AllThingsD, 2013-08-28", "9to5Google 2013-08-28 18:49 ET; IBTimes 2013-08-29 16:36 ET", WS),
    "E045": ("", "Coconuts Bangkok, 2016-06-27", WS),
    "E048": ("21st Century Fox announcement, 2016-07-21 after close", "Fortune 2016-07-21; Mother Jones 2016-07-21", WS),
    "E049": ("", "Just Drinks 2016-11-18 04:53 ET; The Drum 2016-11-18", WS),
    "E052": ("", "CNBC, 2017-01-27 14:58 ET", WS),
    "E053": ("CNBC interview, 2017-02-07", "Fortune 2017-02-07 19:20 ET; Hypebeast 2017-02-07 21:29 ET", WS),
    "E056": ("", "Fox Business (MarketWatch) 2017-06-05 17:26 ET (after close); National Jeweler (undated)", WS),
    "E058": ("Barclays conference remarks, 2017-09-12", "Fortune 2017-09-12; CoinDesk 2017-09-12", WS),
    "E074": ("Recode interview, 2018-07-18", "Engadget 2018-07-18 17:18 ET; Fortune 2018-07-18 18:40 ET", WS),
    "E084": ("", "BioPharma Dive 2019-01-23 16:44 ET (after close); Fierce Pharma 2019-01-23 20:08 ET", WS),
    "E086": ("NYT front page, 2019-07-25", "Bloomberg, 2019-07-25 (L Brands confirms review)", WS),
    "E087": ("Blakely's Medium post, 2019-08-28", "CNBC 2019-08-28 17:30 ET; TechCrunch 2019-08-28 21:02 ET; Bloomberg 2019-08-28", WS),
    "E091": ("", "BizTimes Milwaukee (date not readable, site blocks fetches) [VERIFY]", WS),
    "E093": ("", "Pajiba 2020-07-20 10:00 ET; Mediaite 2020-07-20 09:44 ET", WS),
    "E100": ("", "CNBC 2021-02-09 08:00 ET; Bloomberg 2021-02-09", WS),
    "E101": ("MIT Technology Review interview, Sun 2021-02-14", "Futurism 2021-02-15 16:18 ET; AgFunder 2021-02-16", WS),
    "E105": ("CNN interview, aired Wed 2021-08-04 evening", "CBS News 2021-08-05; Rolling Stone 2021-08-05; GeekWire 2021-08-05", WS),
    "E108": ("", "Palo Alto Online, 2021-10-27", WS),
    "E112": ("", "Bloomberg 2022-02-17; Fortune 2022-02-17 18:11 ET", WS),
    "E113": ("", "Fox Business 2022-02-23 15:01 ET; Daily Beast 2022-02-23 16:08 ET", WS),
    "E119": ("Business Insider, 2022-05-19 evening", "Bloomberg 2022-05-19; NPR 2022-05-20 10:45 ET", WS),
    "E122": ("Business Insider, Wed 2022-07-06 evening", "Fortune 2022-07-06 19:56 ET; CBS News 2022-07-07 09:16 ET", WS),
    "E125": ("", "Fortune, 2022-10-03 19:00 ET", WS),
    "E126": ("", "Mediaite 2022-10-18 13:55 ET; Uproxx 2022-10-18 15:44 ET", WS),
    "E129": ("", "Dow Jones Newswires (via MarketScreener), 2023-02-07 [VERIFY date]", WS),
    "E133": ("WSJ report, 2023-06-29", "Fox Business 2023-06-29 10:43 ET; Daily Beast 2023-06-29 07:21 ET", WS),
    "E135": ("", "Fortune 2023-07-11 17:03 ET; Bloomberg 2023-07-11", WS),
    "E137": ("Zuckerberg's Threads post, Sun 2023-08-13", "CNBC 2023-08-13 18:23 ET; Fortune 2023-08-13", WS),
    "E136": ("Bloomberg 2023-08-11 ('David Solomon Scrutiny Spreads From Goldman to Alma Mater')",
             "Fortune, 2023-08-11 19:34 ET", "day 0 moved to 08-11 (user, 2026-12-11); the automatic pick was off-topic"),
    "E141": ("Forbes interview, ~2024-01-02/03", "Fortune, 2024-01-03 07:35 ET", WS),
    "E148": ("", "CBS News 2024-11-21 12:56 ET; TheWrap 2024-11-21 12:14 ET", WS),
    "E150": ("Joe Rogan Experience episode, 2025-01-10", "Bloomberg, 2025-01-10", WS),
    "E152": ("", "Gizmodo 2025-01-20 16:13 ET (market holiday); AZFamily 2025-01-20", WS),
    "E156": ("CNN analysis (Z. Wolf), 2025-03-05 17:38 ET; Rogan episode Fri 2025-02-28", "",
             WS + ": no second mainstream outlet before Snopes 03-10 (a personal blog 03-05 does not count); dropped "
             "under the rule applied to E016/E035"),
    "E160": ("", "Fortune 2025-06-05 16:13 ET; CBS News 2025-06-05", WS),
    "E167": ("404 Media, 2026-02-10 14:31 ET", "Gazetteer SF 2026-02-10 14:00 ET; KRON4 2026-02-10 18:32 ET", WS),
    "E175": ("The Builders podcast episode, released 2026-10-20",
             "Dallas Express 2026-10-21 18:40 ET; WLT Report 2026-10-22 00:44 ET",
             WS + "; low-profile outlets, as the hand check found"),
})
# Sources confirm the story but put the first report on a different trading day from day0: two-source check cannot
# pass until day0 is settled (step 3.0, report times / date flags).
DATE_CONFLICT = {}  # all 13 settled 2026-11-25: 10 by a day-0 fix or stage change in s40, 3 dropped
# Same calendar day, but the first item is after the close: for the §7.2 report-time step, not a two-source problem
TIME_NOTE = {
    "E015": "first dated item Salon 22:37 ET; WSJ time unknown", "E020": "first dated items 16:28-16:41 ET; Daily Beast time unknown",
    "E036": "first item 18:49 ET (after close): day0 may be 08-29", "E053": "CNBC airing time unknown; coverage from 19:20 ET",
    "E122": "BI 'Wednesday evening': day0 may be 07-07", "E125": "tweet time unknown; first dated coverage 19:00 ET",
    "E175": "first coverage 18:40 ET: day0 may be 10-22, or 10-20 if the episode's release time counts",
}
# auto matches checked by eye (2026-11-25) and rejected: the title is about something else in a large news cluster
OFF_TOPIC = {
    "E052": "Oculus lawsuit", "E074": "senators on another Facebook scandal", "E093": "FTC antitrust deposition",
    "E102": "Grimes on climate criticism", "E105": "fact check of a hoax", "E108": "anti-abortion video policy",
    "E112": "Tesla racism lawsuit", "E119": "Musk asks SEC to investigate Twitter", "E121": "Tesla job cuts",
    "E122": "fired Tesla staff", "E125": "Twitter texts", "E126": "Twitter buyout investigation",
    "E139": "apology for missing a minister's visit", "E150": "fact-checking policy video", "E151": "Ford chairman on Trump",
    "E155": "Musk's father", "E156": "Tesla sales in Europe", "E160": "black eye at the White House",
}

key = pd.read_csv(ROOT/"coding"/"packet_key.csv")
ev = pd.read_csv(INTERIM/"event_dates_firstpass.csv", dtype=str)
ev = ev[ev.event_id.isin(key.event_id)].copy()
ev["day0"] = pd.to_datetime(ev.day0)
art = pd.read_parquet(INTERIM/"d2_gdelt_story_articles.parquet")
art["day"] = pd.to_datetime(art.day)
art["outlet"] = art.outlet.str.lower().str.removeprefix("www.")
src = (ROOT/"src"/"s42_packets.py").read_text()
LEADER_NAME = ast.literal_eval(re.search(r"^LEADER_NAME = (\{.*?^\})", src, re.S | re.M).group(1))
CONDUCT = re.compile(ast.literal_eval("(" + re.search(r"^CONDUCT = re\.compile\((.*?), re\.I\)", src, re.S | re.M).group(1)
                                      + ")"), re.I)  # s42's conduct-word regex: the title must be about the conduct story
ep = pd.read_csv(INTERIM/"d2_review_gdelt_episodes.csv").set_index("episode_id")


def surnames(e):
    names = re.sub(r"\(.*?\)", "", str(LEADER_NAME.get(e.case_id, e.leader))).split("/")
    return {n.split()[-1].lower() for n in names if n.split()}


def domain(url):
    m = re.match(r"https?://(?:www\.)?([^/]+)", str(url))
    return m.group(1).lower() if m else ""


rows, cand = [], []
for e in ev.itertuples():
    route = re.match(r"^(D1|D2E|D2|D3|D5|HAND|hand)", e.dated_by).group(1)
    routes = set(str(e.routes_agree).split(";")) - {"nan"}
    s1 = e.source_url if isinstance(e.source_url, str) else ""
    s1_outlet = domain(s1) if route != "D3" else "sec.gov"
    tickers = {e.ticker} | set(str(e.also_tickers).split(";")) - {"nan"}
    sn = surnames(e)
    if route == "D2":  # same GDELT story as the dating article: topic already matched
        a = art[art.story_id == e.dated_by[3:]]
    elif route == "D2E":
        a = art[art.story_id == ep.at[e.dated_by[4:], "parent_story"]]
    else:
        a = art[art.ticker.isin(tickers)]
    a = a[a.day.between(e.day0 - pd.Timedelta(days=3), e.day0 + pd.Timedelta(days=1)) & ~a.outlet.isin(AGGREGATORS)]
    text = a.title.fillna("")
    # D2/D2E: the same headline key that dated the event (leader's surname, or a role word for CEOs/chairs/founders)
    hk = e.headline_key if route in ("D2", "D2E") and isinstance(e.headline_key, str) and not e.headline_key.startswith("(") else ""
    ok = text.map(lambda t: bool(CONDUCT.search(t)) and (any(re.search(rf"\b{re.escape(s)}\b", t, re.I) for s in sn)
                                                          or bool(hk and re.search(hk, t, re.I))))
    a = a.loc[ok.astype(bool)].sort_values(["gdelt_datetime", "url"])
    if e.event_id not in OFF_TOPIC:  # on-topic articles, dating outlet included, for the s40c publish-time check
        cand.append(a.assign(event_id=e.event_id))
    a = a[a.outlet != s1_outlet]
    r = dict(event_id=e.event_id, case_id=e.case_id, stage_hint=e.stage_hint, day0=e.day0.date(), route=route,
             routes_agree=";".join(sorted(routes)), source_1=s1 or e.dated_by, n_other_outlets=a.outlet.nunique(),
             source_2="", source_2_title="", status="needs_hand", note="")
    if len(a) and e.event_id in OFF_TOPIC:
        r.update(note=f"auto match rejected by eye: {OFF_TOPIC[e.event_id]}")
    elif len(a):
        first = a.iloc[0]
        r.update(source_2=first.url, source_2_title=first.title, status="auto_pass",
                 note=f"{a.outlet.nunique()} other outlet(s) name the leader in [day0-3, day0+1]")
    elif len(routes & {"D1", "D2", "D3", "D5"}) >= 2 and "D3" in routes and routes & {"D2", "D1"}:
        r.update(status="auto_pass", note="two independent routes agree on the date: news (D1/D2) and 8-K (D3)")
    if e.event_id in HAND_SOURCES:
        s1h, s2h, note = HAND_SOURCES[e.event_id]
        r.update(source_1=s1h or r["source_1"], source_2=s2h, status="hand_pass" if s2h else "hand_fail", note=note)
    if e.event_id in DATE_CONFLICT:
        r["status"] = "date_conflict"
    r["date_check"] = DATE_CONFLICT.get(e.event_id) or TIME_NOTE.get(e.event_id, "")
    r["review"] = e.review if isinstance(e.review, str) else ""
    rows.append(r)

out = pd.DataFrame(rows).sort_values("day0")
out.to_csv(INTERIM/"two_source_check.csv", index=False)
pd.concat(cand).drop(columns=["tone", "conduct_themes"]).to_parquet(INTERIM/"pm1_candidates.parquet", index=False)
print(out.status.value_counts().to_string())
print(pd.crosstab(out.route, out.status).to_string())
