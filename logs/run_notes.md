# Run notes

## 2026-11-11 — Phase 2 steps 2.1–2.4 + D3 (2024+)
- Gentry v26Nov25: 9,509 rows; 2005+ excl. code 9: 5,815. Code 4: 164 (S&P 1500). xlsx has no `cik` column; CIK recovered from `eight_ks` URLs, propagated by gvkey.
- S&P 500 intervals (fja05680, 2005+): 1,012; CIK resolved 761 (75%), 251 unresolved (names missing for old removals). CRSP will replace this.
- Conduct seeds kept regardless of auto-membership: 35 member / 129 unknown -> verify by hand.
- Leader roster: Wikidata covers 348/718 CIKs, CEOs for 215. Too thin for D2/D4; needs ExecuComp or a filings-based roster.
- EDGAR 8-K index: 718 CIKs, 187,095 8-Ks; 34,521 with Item 5.02.
- D3 scan 2024+ (4,534 Item 5.02 filings): 6 keyword candidates (3 look in scope: Norfolk Southern 2024-09-12, Kroger 2025-03-03, Perrigo 2026-06-08) + 15 abrupt-exit filings for news check. Review file: data/interim/d3_review_2024plus.csv.
- Validation: catches McDonald's 2019-11-04 (stated reason); misses Intel 2018-06-21 (8-K states no reason) -> abrupt-exit flag added.
- [VERIFY] EDGAR `acceptanceDateTime` carries a "Z" suffix; confirm whether it is UTC or Eastern before using it for the 16:00 ET rule.

## 2026-11-11 — D3 scan 2005–2023 (step 2.5, route D3)
- 29,893 Item 5.02 filings scanned (all text cached in data/raw/edgar/text_5_02/).
- Fixes after first run, re-scored from cache (2024+ re-scored too):
  - Sentence splitter no longer breaks after "Mr." / "Ms." / "Inc." etc. (Cboe/Tilly was missed because "The Board determined that Mr." was split off).
  - "not due to any disagreement" boilerplate no longer counts as a stated reason (Tapestry/Zeitlin 8-K).
  - s26 fills missing Gentry CIKs by first-word name match within 60 days (Equinix, Cboe).
- Result: 71 keyword candidates + 127 abrupt-exit filings → data/interim/d3_review_2005_2023.csv.
  9 in scope (all already Gentry conduct seeds), 2 borderline, 37 comparison, 141 out.
- D3 recall vs Gentry code-4 S&P members: 13 of 31. Missed cases (TI/Crutcher, Tapestry/Zeitlin, Wynn, Stryker/MacMillan) have 8-Ks with no conduct wording → news route D2 is required.
- No new parent-CEO conduct case 2005–2023 came from D3 alone; D3 mainly gives exact filing timestamps for known cases.

## 2026-11-12 — D2 GDELT (route D2), G1–G3
- Spend so far $17.77 of the $25 cap (logs/bigquery_costs.jsonl). Full GKG scan 2015-02-18 → 2026-11-12: 18.26M articles staged in leader_event_study.gdelt_conduct_stage.
- GDELT page titles (Extras PAGE_TITLE) exist only from ~2019-09 (0% before 2019Q3, 100% from 2019Q4). Before that, the URL slug is used as a stand-in title (s33).
  Consequence: for 2015-02 → 2019-09 the stage only holds articles with a GDELT conduct THEME; affair/relationship stories without one are missing (e.g. Priceline/Huston 2016, Equinix/Smith 2018, Bezos 2019).
  A supplement scan of that period using URL words was dry-run at 1,173.9 GiB ≈ $7.17 (not run; over the remaining budget once re-matching is included).
- Bug fixed: s32 first keyed articles with ROW_NUMBER() OVER (), which BigQuery recomputed differently in two CTE references, so firms were joined to wrong articles. Now FARM_FINGERPRINT(url|datetime).
- Firm matching: 3.34M article–firm pairs, 621 firms. Stories (s33, strong = conduct word + firm/leader named + leader role in title): 2,321; ≥10 outlets: 384.
- Known-case recall: found MCD 2019, CBOE 2023, NSC 2024, TPR 2020, KR 2025, JBL 2024, WYNN 2018, INTC 2018, TXN 2018, CBS 2018 (only 2 outlets), LRCX 2018 (2 outlets). Missed: PCLN 2016, FFIV 2015, EQIX 2018, AMZN/Bezos 2019.
- Noise: large stories are mostly corporate/business (Wells Fargo accounts, Boeing 737 MAX) and platform mentions (Facebook/Twitter posts). Needs a personal-conduct pre-filter before first-pass review.
- (later, 2026-11-12) Cap raised to $30. Supplement scan 2015-02-18 → 2019-10-01 on URL words: $7.17, 548,911 rows. Matching fixed (SEC former names as aliases, suffix-stripped GDELT orgs, URL text for pre-2019 name matching): 3.85M article–firm pairs, 729 firms. Tracker total $25.16 (user's bill showed ~CAD 16; free tier/credits).
- Stories: 3,857; personal-conduct filter keeps 1,326 (≥10 outlets: 294). Known-case recall: 15/15 found as stories; 13/15 pass the filter (CBS 2018 exit and Jabil 2024 do not).
- First pass on the 294 (data/interim/d2_review_gdelt_10plus.csv): 25 in scope (15 new incl. 3 [VERIFY] from after my knowledge), 19 borderline, 15 follow-ups, 12 comparison, 28 duplicates, 195 out. 3–9 outlet stories (334) not yet reviewed.
- (2026-11-12) Codebook v0.3 scope: user approved founders without a role, political/offensive posts, directors, heirs, trivial memes, and other senior executives / unit CEOs (extended leaders; primary regression stays on core leaders).
- D3 rule changes: "conduct that was not consistent with" added (L3Harris 2026 missed before); code-of-conduct + investigation now counts; CEO mention no longer required. Re-scored from cache. 2005–2023 8-K sheet: 24 in scope (was 9), incl. Walmart/Coughlin 2005, PVH 2006, Signet 2017, Zoetis 2023 and the CFO/COO/unit-CEO cases formerly out.
- (2026-11-12) First pass on the 334 GDELT stories with 3–9 outlets (data/interim/d2_review_gdelt_3to9.csv): 32 in scope (30 new; several [VERIFY], esp. 2026 items after my knowledge), 1 borderline (Supermicro co-founder arrest, business-related), 7 follow-ups, 1 comparison (Tim Cook 2026 [VERIFY]), 28 duplicates, 265 out. Positive viral moments (praise) marked out under the codebook rule that VIRAL needs mockery or criticism. Some stories need re-assigning to the right ticker (Campbell Ewald → IPG, Ailes → FOXA, Cook → AAPL).

## 2026-11-12 — Merge of all routes (src/s37_merge_candidates.py)
- Inputs: Gentry code-4 S&P seeds (D1, 35), 8-K review rows (D3, 40), GDELT review rows ≥10 and 3–9 outlets (D2, 108), recall list from memory (D5, 40; every row [VERIFY]). D4 not built.
- Each source row is linked by hand to a case (SRC dict): primary / stage / follow_up. The script fails if a row is unlinked. Dates alone were not used, because several firms have separate incidents close together (Gates, Dimon, Musk).
- Output: data/interim/candidates_merged.csv (144 cases), candidate_sources.csv (223 rows), d2_extra_comparison.csv (13 ordinary departures seen in GDELT).
- Status: valid (user) 37, in scope (first pass) 56, open 7, Gentry seeds still to screen 21, recall-only to check 23.
- In scope (valid or first pass): 93 cases, 57 core leaders. Found by D2 76, D3 30, D1 14, D5 15.
- S&P 500 membership on first-report date (fja05680 list): not a member, so out unless CRSP disagrees: PVH 2006, Ares 2021, Perrigo 2026, Kohl's 2025. Old GM (2008) is missing from the list; check by hand. Ticker histories handled: FB→META, ANTM→ELV.
- Recall-only cases: 11 are before 2015 (expected, no GDELT). 12 are from 2015 on:
  - Inside very long GDELT stories (14-day chaining never breaks for leaders in the news daily): Musk ×5 (SpaceX harassment report, Zilis twins, WSJ drug report, inauguration gesture, Trump feud), Zuckerberg Rogan remarks, Dorsey Myanmar tweets. My first pass judged these long stories on sample titles and marked them out.
  - Story exists but failed the conduct filter: Netflix/Friedland (4 outlets), L Brands/Wexner–Epstein.
  - No story: Under Armour/Plank, Equifax/Ying, Google/Drummond, Kohl's.
- 75 stories span more than 60 days (65 pass the filter); concentrated in TSLA, FB/META, TWTR, DIS, MCD, WFC, BA, MSFT, WYNN, GS. Proposed fix: split these into daily spike episodes from the local article file (no BigQuery cost) and review the episodes. Awaiting approval.
- Known date issue: some GDELT first days are earlier than the incident because chaining pulled in earlier coverage (e.g. MCD 2019 story starts 2019-10-19; Easterbrook exit was 2019-11-03). Dates are set in 2.6, not from story first days.

## 2026-11-12 — Long-story split (s38, s39) and first-pass event dates (s40)
- Approved by user: split long GDELT stories and date every event separately.
- s38: 75 stories spanning > 60 days split into 379 episodes (active day = ≥5 outlets; gaps ≤3 days). 168 pass the conduct filter. Local data only, $0.
- s39 review (d2_review_gdelt_episodes.csv): 19 in scope, 2 borderline (Google NYT payouts 2018; Disney/Chapek 2022), 27 follow-ups, 7 duplicates, 2 comparison, 111 out. Musk items before 2020-12-21 are out (Tesla not yet in the S&P 500).
  - New cases: Andreessen colonialism tweet (FB 2016), Zuckerberg Hawaii lawsuits (2017), Wells Fargo consumer-lending head fired (2017) [VERIFY nature], Dorsey Chick-fil-A (2018) and placard (2018), Zuckerberg sunscreen meme (2020), Musk SNL (2021), Zuckerberg household-staff suit (2021), Musk Trudeau meme, Ukraine plan, three-musketeers meme (2022).
  - Found by news now (were recall-only): SpaceX harassment report, Trump feud, Dorsey Myanmar tweets.
- Merge after episodes: 157 cases; 107 in scope (valid or first pass), 69 core leaders.
- s40 first-pass dates (data/interim/event_dates_firstpass.csv, slim list event_dates_list.csv): 168 events (157 first reports, 11 later stages).
  - Day 0 per codebook §7.2 with the NYSE calendar (exchange_calendars, handles special closures).
  - Times: GDELT crawl time (UTC); EDGAR acceptance time is UTC (checked: Jabil 21:21Z with same-day filing date); Gentry and recall are day only.
  - GDELT dating uses only headlines naming the case's leader (or topic words for leaders with many incidents) and the first day of the local burst (≥10% of the busiest day in the next 14 days). Story first days were often too early (chaining) or the later stage was bigger (Bezos, Wynn).
  - Choice rule: news date if any; otherwise the earlier of 8-K and Gentry (8-Ks can lag: Boeing 2005).
  - Checked against known cases: Intel 06-21, Priceline 04-28, Cboe 09-19, Kroger 03-03, McDonald's 2019-11-04 (Sunday evening → Monday), Norfolk Southern 2024-09-09 (WSJ Sunday report), Wynn 2018-01-26, Moonves 2018-07-27, Bezos 2019-01-10, SpaceX report 2022-05-20, Trump feud 2025-06-05.
  - In-scope events at S&P members: 115 (confidence A 23, B 89, C 3); 20 flagged in check_by_hand (e.g. Dimon remarks made on calls/conferences, Ailes first report = Carlson suit, Musk antisemitic post 11-16).
- Not yet done: two-source check (§7.6), stage coding, contamination flags (2.7), prices (needs CRSP/WRDS).

## 2026-11-12: Hand check of flagged event dates (s40 REVIEWED / NEW_STAGES; s37 WITHDRAWN)
Checked the 20 flagged in-scope events, plus 2 more found by reading every news-dated headline, against public
sources. Used only publish-time metadata, EDGAR acceptance times, company releases and headlines.
- Dates moved:
  - HP/Hurd 08-06 → 08-09 (announced after the close).
  - Ailes 07-22 → 07-06 (Carlson suit; Fortune 12:17 ET).
  - Dimon DC rant 07-17 → 07-14 (earnings call).
  - Dimon bitcoin 09-21 → 09-12 (Barclays conference).
  - Kempczinski texts 11-10 → 11-03 (WBEZ 18:10 ET 11-02).
  - Musk antisemitic post 11-17 → 11-16 (Mediaite 19:09 ET 11-15).
  - Stankey memo 08-26 → 08-04 (approximate).
  - Gates–Epstein first report 2019-09-23 → 2019-10-14 (NYT, Sat 10-12).
  - Musk SNL 05-05 → 04-26.
  - Musk "jihadis" 10-05 → 10-21.
  - Huang first report 11-09 → 10-29 (NYT).
- Confirmed unchanged: Boeing, Best Buy, F5, Equinix, Wynn, Gates 2020 (in the crisis window: rule 4c), Gates 2021
  WSJ probe, Gates 2026 Epstein files (DOJ release Fri 01-30), Norfolk Southern.
- Stages added:
  - Ailes, Wynn and Norfolk Southern: OUTCOME_DEPART.
  - Huang: ESCALATION 11-09 (admission and board probe), ESCALATION 11-11, OUTCOME_DEPART 11-12.
- Duplicate stage rows (same case, stage and day) are now merged; this removed one MSFT 2021 row.
- Withdrawn: JPM_2026_Dimon_AI. The viral AI comment was Standard Chartered CEO Bill Winters's; Dimon only called it
  "inartful". It was a coding error from a headline.
- Method lesson: surname keys can match unrelated headlines ("Gates net worth", "Musk Zilis breakup"). I read every
  news-dated in-scope headline once; those two were the only mismatches.
- Result: 173 events. 119 in-scope events at member firms (A 32, B 82, C 5); 26 hand-checked; 10 still flagged:
  - two decisions for the user: the Dogecoin memes and the 2025 Musk backlash
  - announcement times not found: Boeing, Ailes resignation, Dimon bitcoin, Stankey, Musk jihadis, Huang ×3

## 2026-11-13: Dogecoin and 2025 Musk backlash dated to specific acts (user decision: keep, use the shortlist)
Candidate acts were listed and dated from public sources (headlines and publish metadata only); the user took the
recommended shortlist.
- TSLA_2021_Dogecoin_meme:
  - FIRST_REPORT: "people's crypto" tweets, Thu 2021-02-04 before 03:25 ET. Day 0 02-04 (unchanged). B.
    Tesla's 10-K with its bitcoin purchase came 02-08 (day +2): other firm news.
  - ESCALATION added: $258bn Dogecoin racketeering suit against Musk/Tesla/SpaceX, 2022-06-16. C.
  - Not taken: SEC-probe rumour 2021-02-25 (weak sources), SNL "hustle" 05-08 (overlaps the SNL case),
    bitcoin "breakup" meme 06-03 (about bitcoin, a Tesla asset).
- TSLA_2025_Musk_backlash: status out_split (s37 SPLIT). Its old date (Q2 deliveries 2025-07-02) was earnings-type news.
  Replaced by four cases with route HAND (user-kept acts; not a discovery route, not counted in recall):
  - TSLA_2024_AfD_post: "Only the AfD can save Germany", Fri 2024-12-20. C (post time not found).
    ESCALATION: X Spaces chat with Weidel, Thu 2025-01-09; NYSE closed (Carter mourning day), day 0 Fri 01-10
    (jobs report: macro flag). B.
  - TSLA_2025_past_guilt: Halle rally video, Sat 2025-01-25, day 0 Mon 01-27 (DeepSeek sell-off: macro flag;
    Tesla earnings 01-29, rule 4a). B.
  - TSLA_2025_chainsaw: CPAC, Thu 2025-02-20. C (appearance time not found).
  - TSLA_2025_empathy: Rogan episode, Fri 2025-02-28. C (release time not found).
  - Not taken: Tesla's 15% fall on 2025-03-10 (a market move, not an act). The salute and the Trump feud are
    separate cases already.
- Result: 179 events (161 first reports, 18 later stages). 124 in-scope events at member firms (A 32, B 83, C 9);
  33 hand-checked; 13 still flagged, all report times not found: Boeing, Ailes resignation, Dimon bitcoin, Stankey,
  Musk jihadis, Huang ×3, Dogecoin tweet time, Dogecoin suit, AfD post, chainsaw, Rogan episode.
- The Musk acts cluster in Dec 2024 – Feb 2025, when Tesla had heavy other news; longer windows will overlap
  (01-10 / 01-27 are 11 trading days apart). The contamination step must handle this.

## 2026-11-13: Decision on contaminated and uncertain events
User decision: keep events that fail the contamination tests (earnings ±2, other firm news ±2, crisis windows,
macro day 0, nearby same-firm events, unknown report time), flag them, and run the analysis both with and without
the flagged events. This changes codebook §8 rules 4a–4c from "drop" to "flag" (codebook change pending; plan for
step 2.7 to be approved before code).

## 2026-11-13: Non-member cases set out (rule 2)
User confirmed: cases at firms not in the S&P 500 on the first-report date are out. s37 now gives them status
out_not_member: PVH_2006_Russo, ARES_2021_McFerran, PRGO_2026_CEO, KSS_2025_Buchanan (recall list). In-scope
member events unchanged at 124 (they were already outside that count). GM_2008_Wagoner_jet still needs a hand check
(pre-bankruptcy GM is not in the membership list).

## 2026-11-13: Personal-shock sample added as deferred (codebook §1.3)
User decision: add health and other personal shocks (illness, medical leave, death in office, violence against the
leader, family tragedy) to the design, but do not collect them yet. The analysis keeps one independent variable for
now: conduct news. Seeds for later: Gentry codes 1 and 2 (34 S&P 500 CEO departures since 2005). No files created.

## 2026-11-13: Step 2.7 contamination flags (s41a, s41)
- s41a_flag_inputs.py: 8-K metadata from the SEC submissions API (sec.gov UA, <= 8 req/s) for 15 filer CIKs missing
  from the step 2.4 index (CBS/VIAC 813828, IPG 51644, Yahoo, Arconic, Broadcom Corp, Janus, Kohl's, L Brands, Mylan,
  Whole Foods, and predecessors: Disney pre-2019 1001039, 21st Century Fox 1308161, old GM 40730, Google Inc 1288776,
  CSC 23082); each confirmed by entity / former names. NVDA refreshed (filings to 2026-11-12). 4,853 extra 8-K rows.
- FOMC: 23 pages from federalreserve.gov (calendar 2021-2027, historical 2005-2020); 8 scheduled decisions a year
  (7 in 2020: March 17-18 cancelled). Unscheduled meetings, calls and notation votes kept separately.
- CPI / Employment Situation: NOT fetched. bls.gov (robots.txt included) returns 403 "Access Denied" to automated
  requests, citing its bot policy. Stopped per project rule; waiting for the user's choice of source.
- s41_contamination_flags.py on all 179 events. 124 in-scope: earn_pm2 13, firmnews_pm2 9, near_same_firm_pm2 3,
  crisis 2 (24 events with a 4a-4c flag); truncated_20 17; macro_fomc_day0 3 (AMZN 2018-06-13, MCD 2021-11-03,
  IBM 2023-12-13); window_incomplete 2 (Huang 11-11, 11-12). clean = 1: 61, clean = 0: 24, undecided: 39.
- Hand checks: all 45 8-Ks in event windows (all 179 events) read on sec.gov (item text and Ex. 99): 18 business
  news, 27 not (same story or routine). Decisions in the HAND dict of s41.
- Correction: TSLA_2025_past_guilt (day 0 2025-01-27) is NOT an earnings-window event. Tesla's Q4 2024 release was
  accepted 2025-01-29 16:09 ET, so its day 0 is 01-30 = day +3.
- SBUX_2024_Niccol (open case): its day 0 (2024-08-13) is the CEO change itself, which is business news. Relevant
  when the user decides the open cases.
- Undecided 39: all at the 7 firms with >= 4 in-scope events (AMZN, JPM, MCD, META, MSFT, NVDA, TSLA), waiting for
  the press-release-only news check (e.g. Tesla delivery figures). One found so far: Tesla's 10-K on 2021-02-08
  (bitcoin purchase) at day +2 of the Dogecoin event.
- Known limit: 10-K/10-Q filings are not in the 8-K test; covered only by the hand check above.

## 2026-11-15: Macro flag (4d) on/off switches
User decision: keep the macro flag as is (scheduled FOMC days) and make sources switchable for later. s41 now has
MACRO_ON = {FOMC: on, FOMC_other: off, CPI: off, EMPSIT: off}; macro_day0 combines the sources switched on.
Tested: FOMC_other on -> macro_day0 3 -> 4 (adds MSFT_2020_Gates_relationship, 2020-03-16); CPI on without dates
-> script stops with a clear error. Results unchanged: macro_day0 = 3 of 124 in-scope events.
To switch CPI/jobs on later: add their dates to macro_dates.csv (kind CPI / EMPSIT) via s41a, then set True.

## 2026-11-16: User decisions on 6 of the 9 open cases (s37 USER_OPEN)
- Valid (now valid_user): SBUX_2015_RaceTogether (E038), GOOGL_2018_NYT_payouts (E078).
- Not valid (new status out_user, kept in the file): HPQ_2006_Dunn_pretexting, DIS_2022_Chapek_DontSayGay,
  SBUX_2024_Niccol, SMCI_2026_cofounder.
- Still open: ARNC_2017_Kleinfeld, UAL_2017_Munoz, EFX_2018_Ying.
- Reran s37, s40, s41. No event IDs or dates changed; only these 6 statuses. In scope: 126 events (was 124), 60 firms.
- Both new events are clean = 0: E038 has a Starbucks 8-K on day +1 (2-for-1 stock split announced at the same
  2015-03-18 annual meeting; HAND = 1); E078 has Alphabet Q3 earnings at 16:01 ET on 2018-10-25, 14 minutes
  before the NYT story, same day 0 (rule 4a). Clean sample stays at 61.

## 2026-11-16 (later): User decisions on the last 3 open cases
- Valid (valid_user): UAL_2017_Munoz (E054).
- Not valid (out_user): ARNC_2017_Kleinfeld, EFX_2018_Ying.
- No open cases left (status open: 0). Reran s37, s40, s41; no event IDs or dates changed.
  In scope: 127 events, 109 first reports.
- E054 is clean = 0: United filed an 8-K with item 2.02 (plus 7.01) at 16:16 ET on 2017-04-10, the same day 0 as the
  event (2017-04-11) (rule 4a). It is the April investor update, not the Q1 earnings release (2017-04-18) [VERIFY].
  Clean sample stays at 61.

## 2026-11-16: First-pass screen of the 21 Gentry and 19 recall-only cases (s37 SCREEN; Claude, not user decisions)
User asked Claude to screen the remaining cases. Rules: codebook §1.1-1.2. Recorded in s37 SCREEN with a note per case.
- Gentry (21): 17 out_first_pass (options backdating, accounting, bribery, mine safety, Reg FD, sales practices,
  company probes: all business conduct, §1.2). 2 in: ADP_2011_Butler (domestic-violence arrest, CRIME),
  SYK_2012_MacMillan (relationship with ex-jet attendant, REL). 2 open for the user: CHK_2013_McClendon (personal
  loans tied to company deals: POLICY or personal finances?), JNPR_2014_Kheradpir (undisclosed conduct in a customer
  negotiation; leaning out).
- Recall (19): 16 in (facts checked by web search for the uncertain ones: Bresch degree, Nicholas role, Jeffries
  date; the rest are well known but every date still needs the §7.6 two-source check). 1 out: BRK_2011_Sokol, by
  analogy with the user's EFX_2018_Ying decision (trading on company information). 2 open: BRCM_2008_Nicholas (drug
  indictment the same day as a backdating indictment; founder with no role since 2003), LB_2019_Wexner_Epstein
  (association with Epstein: own conduct or not?).
- New status out_first_pass. Open cases now 4 (all from this screen).
- s40 REVIEWED: three first-report dates moved off the Gentry/recall date: ADP 2011-11-08 -> 11-18 (AP citing WSJ),
  SYK 2012-02-08 -> 05-23 (WSJ via MassDevice) [VERIFY WSJ date], ANF 2013-05-09 -> 05-03 (Business Insider).
  Event IDs E028-E031 reordered as a result (SYK now E031, AABA E029); E099 (ID-keyed in s41 OTHER_NEWS) unchanged.
- Result: in scope 144 events (was 127), 70 firms. Clean 73 (was 61), clean 0: 29, undecided 42 (adds TSLA drug
  use, META Rogan, TSLA salute to the press-release check). GM_2008_Wagoner_jet stays out of scope until the
  old-GM membership check. No flags changed for previously in-scope events.
- New clean = 0: BAC_2009_Thain (BAC 8-K on day +1 with items 1.01/3.02/5.02; also the crisis period),
  TSLA_2022_Zilis_twins (Tesla 2.02 8-K on day -1).

## 2026-11-16 (later): User decisions on the 4 borderline cases from the screen
- Valid (valid_user): LB_2019_Wexner_Epstein (E086, clean = 1 on the recall date 2019-07-25).
- Not valid (out_user): CHK_2013_McClendon, JNPR_2014_Kheradpir, BRCM_2008_Nicholas.
- Open cases: 0. Reran s37, s40, s41; no event IDs or dates changed. In scope 145 events, 127 first reports,
  86 core-leader first reports. Clean 74, clean 0: 29, undecided 42.
- To date (s40): Wexner's Epstein ties were reported from soon after Epstein's arrest (2019-07-06), before the
  07-25 NYT piece [VERIFY first report]; the event date may move earlier.

## 2026-11-17: Pending checks left as flags (user: "just flag them for now")
- Recall/Gentry dates without a second source: check_by_hand "day only (Gentry/recall)" in event_dates_list.csv.
- Wexner first-report date: new s40 DATE_TODO dict, appended to check_by_hand for E086.
- Press-release check: clean = "" and pr_check = "to do" in contamination_flags.csv (42 events, 7 firms).
- Old-GM membership: sp500_member = check_old_GM (E019 stays out of scope until checked).
Results unchanged: 145 in scope, clean 74 / 0: 29 / undecided 42.

## 2026-11-20: Step 2.8a blind-coding packets (s42_packets.py; user approved the packet plan 2026-11-17)
- 145 packets, one per in-scope event, in coding/: packets.csv (coder 1 and 2), coding_sheet_coder1.csv (you),
  packet_key.csv (packet -> event; never shown to coder 2), CODING_GUIDE.md.
- Text: GDELT headlines of the event's story (day 0 and up to 3 days before, max 6), kept only if they name the
  leader or the firm plus a conduct word, minus price/market lines, non-Latin-script headlines (can spell names
  the scrub misses) and a DROP list of off-topic headlines found by reading; plus 8-K item sentences that name the
  leader or describe conduct. 43 events had no usable text or the wrong story (e.g. META Holocaust remark got
  data-privacy headlines): filled with contemporaneous headlines from web-search results (HAND_TEXT, titles only).
  Kinds: see the leak-fix line below.
- Anonymised: firm names, brands/units (BRANDS), leader names and nicknames (LEADER_NAME), people and firms that
  would identify a case (FAMOUS, OTHER_FIRMS), dates and years. Self-check: the script stops if any listed term or
  a year is left. Bugs found and fixed on review: 1-2 letter tickers (T, F) hit letters inside words, now matched
  in capitals only; generic first words ("Bank" of America) no longer hidden.
- Limits: residual hints remain (e.g. "casino mogul", "Morgantown", "Holocaust deniers"); the recognition check
  (§10 step 4) measures this. Packets are headlines, not first paragraphs (codebook §10 updated, v0.4 change log).
- Re-running s42 never overwrites a coding sheet that already has codes (writes coding_sheet_coder1_NEW.csv).
  Packet IDs change if the event list changes.
- Dating found while building: GOOGL_2019_Drummond recall date 08-15 looks wrong (Medium post and coverage 08-28):
  flagged in s40 DATE_TODO, not fixed (user: flag for now).
- Leak fix (same day): a first-report packet could carry text from the case's next stage (NSC 2024: the firing 8-K
  in the investigation packet). Text now stops the day before the case's next stage (else day 0 + 1 for headlines,
  + 7 for late 8-Ks). TSLA_2021_Musk_SNL is dated to the hosting announcement (04-26), so its hand headlines are the
  cast backlash, not the show. Final: 145 packets (131 headlines, 8 8-K only, 6 both), no gaps, self-checks pass.

## 2026-11-20: Step 2.8b coder 2 built, pilot blocked on login
- User approved the coder-2 plan (Sonnet 5.5 pinned, two coding runs + separate recognition call, sealed).
- Files: coding/coder2_prompt_v1.md (coding prompt: §1.1 and §5 definitions, "code only from the packet"),
  coding/coder2_recognition_prompt_v1.md, src/s43_coder2.py (--probe, --limit N, resume; prints counts only;
  raw replies with model, prompt version and packet hash in coding/coder2/raw/).
- `--bare` (minimal mode) needs an API key, so isolation uses: empty temp folder, --setting-sources "",
  --strict-mcp-config, --tools "", --system-prompt, --no-session-persistence, --model, --json-schema.
- Pilot not run: `claude auth status` says loggedIn false ("OAuth session expired"), also outside the sandbox.
  The user must run `claude auth login` in their own terminal. The script exits on the auth error without saving.
- Not yet verified: where the CLI puts schema output (structured_output vs result text; the script handles both)
  and whether the user's ~/.claude/CLAUDE.md still loads (the --probe call checks this).

## 2026-11-23: coder-2 pilot
- CLI login fixed by the user (`claude auth login`, Pro plan). s43 now runs `claude -p` with a clean environment (HOME/USER/PATH/LANG/TMPDIR only), so no ANTHROPIC_*/CLAUDE_* variables from a parent session reach it.
- Isolation probe: no CLAUDE.md, memories, project files or tools reach the model. It does get the account email, the empty temp folder path and today's date (Claude Code's environment block): none identifies a case.
- Pilot `--limit 5` (P001-P005, 15 calls): 15/15 valid on the first attempt, structured_output present, model claude-sonnet-5-5 every call, ~3.5 s per coding call and 4-12 s per recognition call, reported cost ~$0.004-0.015 per call (Pro plan: counts toward usage limits, not billed). Answers sealed in coding/coder2/raw/, not looked at.
- Full run 2026-11-23: 435/435 calls valid (145 packets × code_1, code_2, recog), 0 retries, 0 errors, all claude-sonnet-5-5, median 3.4 s (coding) / 4.8 s (recog), 31 min of calls, reported cost $2.67 (Pro plan, not billed). Seal: sha256 of the sorted per-file sha256 list of coding/coder2/raw/*.json = c82fb7e036b4f6407c741480f3006432203cc4954c76b6cdfcb1043ae1228c49. Still sealed: not opened until coder 1's coding is locked (§10 step 6).

## 2026-11-25: coder 1 locked
- User coded all 145 packets in coding/coding_sheet_coder1_coded.csv (validated: same ids, text unchanged, all values valid; 81 comments). User confirms coding from packets only, without seeing coder 2's answers (their 2026-11-24 "read through all of them" meant the packets).
- Locked: sha256 91ac0abb3dad9636fc4f213ece5fb68c0644f1e3f85685fc139de963e80bbbc0, file set read-only, recorded in CODEBOOK §14. Coder 2 seal re-checked unchanged (c82fb7e0…).
- s44_agreement.py built and run (checks the locked hash first). Coder 2 = run code_1 for kappa (fixed before looking); run code_2 = stability.
  - Coder 1 vs coder 2 kappa: conduct_type 0.90, conduct_unspecified 0.91, severity 0.81 (quadratic-weighted 0.91), firm_response 0.68, credibility 0.54, conduct_type_2 0.23 (rare second type).
  - Coder 2 run 1 vs run 2: kappa 0.78-0.95 (conduct_type 0.95, credibility 0.78).
  - Recognition: coder 2 named the company or the leader for 55% of packets (company 50%, leader 53%, year ±1 54%, median confidence 50). Agreement is about the same on recognised and not-recognised packets (conduct_type 0.87 vs 0.92). Scoring spot-checked by eye; a false company match ("Ocwen Financial" vs Countrywide Financial) fixed by an industry-word stoplist.
  - Disagreements: 116 field rows in 76 packets in coding/agreement/adjudication.csv. Patterns: credibility documented (c1) vs named (c2) 27 of 42; firm_response acknowledge vs investigate 13 of 27; severity 3 vs 2 (8) and 1 vs 2 (8).

## 2026-11-25: adjudication
- User asked Claude to draft tie-break rules and resolve the disagreements. Rules A1-A6 added to CODEBOOK §10 (credibility source ladder, firm-response = firm only with outcome over process, second type only for a distinct act, main-type order, severity counts allegations, §1.1 unspecified rule as written).
- s45_adjudicate.py: 116 rows decided. Final = coder 1 in 110, coder 2 in 6, judgement (not settled by a rule) in 8 rows: P027 type, P030 type, P032 type, P044 type, P051 unspecified, P079 type/unspecified/severity. Consistency pass on agreed rows: 2 changes (P043, P088 severity 1 -> 2 under A6).
- Wrote coding/coded_final.csv (sha256 c84ee52a856afac2086fc6196cd7091fa7d28f4619ae1835f7b8223bda47cc9b). Kappa stays the pre-adjudication figure. Caveat for the paper: rules were written after seeing the disagreements, by Claude (same family as coder 2), and mostly match coder 1's reading.
- User accepted A1-A6 as written (incl. A2, A5). coded_final.csv locked: sha256 c84ee52a856afac2086fc6196cd7091fa7d28f4619ae1835f7b8223bda47cc9b, read-only, recorded in CODEBOOK §14. The 8 judgement rows were accepted with the rules, not reviewed one by one.

## 2026-11-25: WRDS setup
- Installing `wrds` (3.5.0) into .venv downgraded pandas 3.1.1 -> 2.2.3 (wrds pins pandas<2.3). Undone: wrds removed from .venv, pandas 3.1.1 restored. WRDS gets its own venv `.venv-wrds` (requirements-wrds.txt); pull scripts there only write files to data/raw/wrds.
- Login route: user runs wrds.Connection() once in their own terminal and saves ~/.pgpass; Claude never sees the password.
- WRDS login saved by the user (username hardikpuri, ~/.pgpass). Access test OK: crsp.dsf (legacy) to 2024-12-31, crsp.dsf_v2 (CIZ) to 2025-12-31, crsp.dsi to 2024-12-31, crsp.stocknames, ff.factors_daily to 2026-09-30. No data pulled yet.
- Coverage: 134 of 145 events fall before CRSP's end (2025-12-31); 11 events have day0 in 2026 and need another price source or must wait for CRSP's next annual update.

## 2026-11-25: Phase 3 approved; step 3.0a two-source first pass
- PHASE3_PLAN.md approved as drafted (4 decisions in CODEBOOK §14; §9 estimation-window range fixed at [−1, +20]).
- src/s40b_two_source.py -> data/interim/two_source_check.csv. Second source = an article from a different outlet in the event's own GDELT story (D2/D2E) or the firm's GDELT articles (other routes), days [day0−3, day0], title naming the leader (or the s40 headline key) and carrying a conduct word; aggregators excluded. Two agreeing routes (news + 8-K) also pass.
- Result: 81 auto_pass (18 surname-only matches rejected by eye as off-topic, listed in OFF_TOPIC), 14 hand_pass from sources named in the 2026-11-12/13 hand checks (E027's second source carries the first: date confirmed, not independent), 50 needs_hand (15 pre-2015 with no GDELT, 35 from 2015 on).
- Web search for the 50 needs_hand events (user: "Yes, search all 50"). Headlines and publish metadata only (publish times read from page meta tags, 1 request/s; no article text kept). Sources in s40b HAND_SOURCES; new columns status `date_conflict` and `date_check`.
- Result: 131 pass (81 auto + 50 hand), 1 hand_fail, 13 date_conflict.
  - hand_fail: E016 Bresch degree. The Post-Gazette had it alone on 2007-12-21; no other outlet until January 2008. §8 rule 5 drops it unless the user accepts the later follow-ups.
  - date_conflict (the story is confirmed but the sources put the first report on another trading day): E017, E022, E035, E086 (Wexner: ties reported 2019-07-08), E087 (Drummond: 2019-08-28, confirms the flag), E101, E105, E113 (02-23 not 02-28), E133, E141, E148, E156, E167. Each reason is in DATE_CONFLICT.
  - 7 of the 13 are D2 (GDELT-dated) events where the first report came 1 day (E113: 5 days) before GDELT's first article. The 55 D2 auto_pass events could have the same lag, and this check can't catch it (GDELT has no earlier article).
  - TIME_NOTE: 7 more pass but the first item was after the close (E015, E020, E036, E053, E122, E125, E175): for the §7.2 report-time step.
  - [VERIFY] dates: E091 (BizTimes blocks fetches), E129 (Dow Jones via MarketScreener).

### 2026-11-25: step 3.0a, 8 clear day-0 fixes from the two-source check
User chose "fix clear ones first". Added to `s40_event_dates.py` REVIEWED (sources from the s40b web search):

| Event | day 0 was | now | basis | time_known |
|---|---|---|---|---|
| E087 Drummond | 2019-08-15 | 2019-08-28 | Medium post + all coverage 08-28; Drummond flag closed | 0 (post time unknown; 08-29 if after close) |
| E101 Gates beef | 2021-02-17 | 2021-02-16 | interview Sun 02-14, Mon 02-15 holiday | 0 |
| E105 Gates/Epstein (ESC) | 2021-08-04 | 2021-08-05 | CNN interview aired 08-04 evening | 0 |
| E113 Demsey | 2022-02-28 | 2022-02-23 | Fox Business 15:01 ET | 1 |
| E133 Gates hiring | 2023-06-30 | 2023-06-29 | Daily Beast 07:21 ET | 1 |
| E141 Wilson | 2024-01-04 | 2024-01-03 | Fortune 07:35 ET; Forbes piece date not read [VERIFY 01-02] | 1 |
| E148 Bezos | 2024-11-22 | 2024-11-21 | TheWrap 12:14 ET | 1 |
| E167 Benioff | 2026-02-11 | 2026-02-10 | Gazetteer SF 14:00 ET | 1 |

- Wexner flag in DATE_TODO updated with the 07-08 Bloomberg finding; day 0 not changed (judgement case).
- Checks: only these 8 rows changed in event_dates_firstpass.csv; event_ids, case_ids, stages unchanged. Contamination
  flags (s41) rerun: no flag changed. Two-source check rerun: auto_pass 81, hand_pass 58, date_conflict 5
  (E017, E022, E035, E086, E156), hand_fail 1 (E016).
- s42 packets and coding not rerun (coding is locked and does not use day 0).

### 2026-11-25: step 3.0a, judgement cases decided (user, one by one)
| Event | Decision | Result |
|---|---|---|
| E017 Mozilo, E022 Mackey | keep calendar day, time_known = 0 (§7.4); second-source window widened to [day0-3, day0+1] for all events | both hand_pass; auto_pass unchanged at 81 |
| E016 Bresch, E035 Jeffries | drop: single outlet for days (§8 rule 5; E035 also rule 3) | hand_fail |
| E086 Wexner | restage 07-25 as INVESTIGATION (matches locked codes: firm_response = investigate); 07-08 Bloomberg first report not added (no codes) | hand_pass, out of the FIRST_REPORT sample |
| E156 Musk empathy | §7.3 VIRAL: first mainstream coverage CNN 2025-03-05 17:38 ET, day 0 = Thu 03-06 | no second mainstream outlet before Snopes 03-10, so hand_fail under the same rule as E016/E035 (applied by me; user can override) |

- Event IDs are now frozen in `data/interim/event_ids_frozen.csv` (s40 merges on case_id, stage_hint, dated_by, seq), because
  E156's new date would otherwise have renumbered E156/E157 and broken packet_key and coding links. New events need a row there.
- Checks: only E156 (day 0, time, confidence) and E086 (stage) changed in the event list; IDs unchanged. Flags (s41): only
  E155's trunc_detail moved (E156 d+6 -> d+10); E155 is still `truncated_20 = 1` because of E156, which is now dropped.
  At the lock, truncation and estimation-window cleaning must ignore dropped events.
- Two-source totals: auto_pass 81, hand_pass 61, hand_fail 3 (E016, E035, E156), date_conflict 0.
- Not checked: Wikipedia pageviews for E156 (§7.3 b); the LA Times and WSJ online times for E017/E022.

### 2026-11-26: step 3.0b, +-1 trading-day check of day 0 (user request)
- New `src/s40c_date_pm1.py`: publisher publish times (page metadata only, 1 request/s, cached in
  `data/interim/pubtime_cache.csv`) for the dating article and the earliest on-topic article of up to 8 other outlets in
  [day0-3, day0+1] (`pm1_candidates.parquet`, now written by s40b; s40b output unchanged apart from tie order, now fixed).
  Output `data/interim/date_pm1_check.csv` (+ per-URL `date_pm1_urls.csv`). A time counts only with a time zone, not
  midnight, not later than the GDELT crawl + 60 min, not older than day0 - 10 days.
- Incident: the project folder was moved mid-run (user). The move dropped the python symlinks in `.venv` and
  `.venv-wrds` (relinked to uv's cpython 3.12; imports checked) and made 266 fetches fail with OSError (refetched).
- Fetch: 540 URLs, 290 pages loaded, 200 usable times. Dating-article crawl lag: median 44 min, max 8.8 h.
- Hand checks (web search + metadata) for the near-close crawls, the evening crawls without a time, and the open
  time-unknown cases: recorded in s40c MANUAL.
- Result (142 kept events): confirmed 68, no earlier report found 6, unresolved 62, proposed moves 6:
  E038 03-19 -> 03-17 (2 sessions), E061 11-22 -> 11-21, E078 10-26 -> 10-25, E140 12-13 -> 12-12, E163 09-04 -> 09-03,
  E155 02-20 -> 02-21. Not applied yet (waiting for the user).
- Unresolved = no usable publish time in this check; most are pre-2015, recall/hand-dated or 8-K-dated events already
  covered by the two-source web searches. The GDELT-dated unresolved ones (27) can still hide an earlier-day report from an
  outlet the story missed (as E038 did).
- 2026-11-26, user approved all 6 moves; added to s40 REVIEWED (E155 entry replaced). Reran s40, s40b, s41, s40c.
  Event list: only these 6 rows changed (day 0, report time, time_known, confidence); IDs unchanged. Two-source
  statuses unchanged. Flags: E038 now clean (the 03-19 8-K falls at d+3); E078 earnings 8-K now d+1 (still flagged);
  E140 no longer an FOMC day; truncation details of E153/E155 shifted by one session. MANUAL verdicts in s40c describe
  the pre-move dates.

### 2026-11-26: step 3.0c, press-release / major-wire check (rule 4b) for the 41 undecided events
- Scope (user): 8-K-type categories only; firm releases and major-wire company news both count; large recalls count.
- New `src/s41b_firmnews_scan.py`: one GDELT GKG query over the event windows (347 day partitions, 72.6 GiB,
  $0.44; BigQuery total now $25.60 of $30) for Reuters, Bloomberg, WSJ, CNBC, AP, PR wires and firm newsrooms naming the
  firm; keyword tags for the review. 9,629 articles -> 237 tagged headlines naming the firm, read by hand.
- GDELT's crawl of the major wires collapses over time (Reuters ~0 from 2022, Bloomberg from 2019, WSJ from 2021), so
  the 14 thin-coverage events (mostly 2022+) got one targeted web search each (headlines/metadata only).
- Result in s41 (OTHER_NEWS / PR_NONE): 20 flagged (firmnews_pm2 = 1, clean = 0), 21 clean. E043, E119, E160, E169
  flagged by user decision (E119 against my lean). Recalls decided E139, E142, E149, E153, E155.
- In-scope clean: 96 clean, 48 flagged, 1 undecided (E156, dropped). CODEBOOK §14 rows added for this and the §7.6 window.
- Limits: web search can miss items (negative results for 2022+ are weaker than for 2016-2021); E120's Netherlands
  data-centre pause was not dated, treated as not found.

### 2026-12-11: step 3.0d, stage-coding check
- Checked all in-scope events: the 14 multi-event stories, the 42 Gentry/8-K/recall/hand-dated single events, a keyword
  scan of news-dated first reports for later-stage wording, and first reports whose GDELT story began >3 days before
  day 0. Short web searches (headlines/metadata only) for E052, E090, E136, E154, E164, E168, E042.
- Applied in s40 RESTAGE (user decisions; codes stay as locked, the earlier first report is not added):
  E052 OUTCOME_STAY, E154 ESCALATION, E164 ESCALATION, E168 OUTCOME_DEPART, E092 OUTCOME_DEPART, E103 FIRST_REPORT,
  E121 LEGAL. Kept: E177 ESCALATION, E151 ESCALATION (user left them unticked). Restages now append to the earlier
  hand-check note instead of replacing it.
- New column `exit_same_day` (s40 EXIT_SAME_DAY, first pass): 35 of 122 in-scope first reports. Leave or suspension = 0
  (E059 Roy Price, E061 Lasseter, E113 Demsey, E143 Jabil, E144 Tyson CFO). [VERIFY] E003 (board resignation),
  E091, E135, E143, E165, E174.
- Reran s40, s40b, s41: only the 7 restaged rows changed in the event list and two-source file (stage, review);
  contamination_flags.csv byte-identical. In-scope: 145 events, 122 first reports (82 core-leader).
- Still open: E136 day 0 may be Fri 08-11 if the New York Magazine profile ran before the close [VERIFY]; WMT E004
  (INVESTIGATION) vs BBY E030 (ESCALATION) for published probe findings: label consistency; tier (§6) not coded yet.

### 2026-12-11: step 3.0e, tier (§6)
- User decisions: tier = entanglement only (business news ±2 stays in the clean flag; codebook §6 clarification added);
  product/campaign viral items E038, E064, E162, E170 kept as adjacent; first-pass list accepted as drafted.
- s40 `TIER_ADJACENT` (36 events with a one-line reason) -> columns `tier`, `tier_note` in event_dates_firstpass.csv
  and event_dates_list.csv; all other events core.
- Reran s40, s40b, s41: only the new columns changed; contamination_flags.csv and two_source_check.csv byte-identical.
- Counts (in scope, member, two-source pass; GM E019 not counted until 3.1): 142 events, 108 core / 34 adjacent.
  First reports 119: core 90 (58 clean), adjacent 29 (22 clean). Core clean first reports before 2026 (CRSP ends
  2025-12-31): 57, of which 33 by core leaders and 32 without a same-day exit (all leaders).
- Open for 3.5: whether H1 uses all leader roles or core leaders only (§2 restricts the primary regression to core
  leaders; §12 H1 says only "core-tier FIRST_REPORT").

### 2026-12-11: step 3.0f, open report times
- 23 kept events had an open time note. Publish-time metadata (TZ-aware only, 1 request/s; scratch fetcher with the
  s40c patterns) for ~40 candidate pages found by web search; headlines and metadata only. WSJ, Bloomberg, CNN Money,
  UPI, Times of Israel, Hartford Business and MassDevice blocked or failed: not retried.
- Settled in s40 REVIEWED / NEW_STAGES (no day 0 changed):
  E001 Boeing (AP: shares down 1.5% intraday on 03-07, so out during trading), E058 Dimon bitcoin (Fortune 15:27),
  E061 Lasseter (THR metadata 07:29 ET), E149 AfD post (Mediaite 09:51, JTA 11:35), E121 Dogecoin suit (Fortune 11:58),
  E048 Ailes exit (CNBC 16:53, PBS 16:58; after the close), E038 (no earlier 03-16 item), E078 (bounded by the 15:42
  CNBC memo story), E099 and E155 (day 0 the same whatever the exact time).
- Still open (kept on the calendar day, time_known = 0, §7.4): E017, E022, E027, E031, E087, E140, E141, E162, E163;
  2026 events E175, E176, E178, E179 (no CRSP prices before the next annual update). E017, E022 and E087 lean
  after-close (earliest timed coverage next morning or 17:30 ET), so they could move a day; they drop out in the
  time_known = 0 robustness run. Tyson E163: 8-K accepted 09-05 (lag), no 09-02 coverage found.
- Reran s40, s40b, s41: changes only in time/confidence/review columns of those rows; contamination flags changed
  only in `confidence` (E001, E048, E061, E121, E149). Kept events with time_known = 0: 31 of 143.

### 2026-12-11: step 3.0 finished, event list locked
- User decisions: H1 uses core leaders only (codebook §12 H1 wording and headline-sample note updated); E136 day 0
  -> 2023-08-11 by §7.4 (first report Bloomberg 08-11, time unreadable); E004 -> ESCALATION; E165 exit_same_day = 1
  (Campbell's said 11-26 his employment had ended). Checked E091, E174 (8-K departures: 1), E143 (paid leave: 0),
  E135 (Ford: no exit reported: 0), E003 (board resignation: 1).
- E136's automatic second source became an off-topic Benzinga item after the move; set by hand in s40b HAND_SOURCES
  (Bloomberg 08-11, Fortune 08-11 19:34 ET). Two-source totals: auto 80, hand pass 62, fail 3.
- s41 fix: §9 overlap flags now ignore events that fail the two-source rule (E016, E035, E156). Only change:
  E155 truncated_20 1 -> 0.
- New src/s46a_lock_events.py -> data/event_list_locked.csv (179 rows; include yes 142 / pending 1 (GM E019) / no 36
  with reasons; h1_headline flag). sha256 f9ee1ad0e3c002ec0e7b6e4fd0ad31cfaa3342e025b867c700c0fb76cb3dc68e, same on
  two rebuilds. Recorded in CODEBOOK §14; PHASE3_PLAN status updated.
- Headline H1 sample: 34 events (33 before 2026). Included first reports 119, core tier 90.
- No returns computed or looked at. Next: step 3.1 (CRSP link, WRDS env).

### 2026-12-11: step 3.1, CRSP link (WRDS)
- WRDS login: the wrds library fell back to a password prompt on the first try (likely the 2FA step was slow); a
  direct psycopg2 connection with ~/.pgpass then worked, and the library connected on the next run. Note: `%` in
  raw_sql must be written `%%`.
- Tables: crsp.stocknames_v2 (ticker history), crsp.dsp500list_v2 (S&P 500 membership, to 2025-12-31).
- New src/s46_crsp_link.py (.venv-wrds) -> data/raw/wrds/event_permno_link.csv (research use only). Common stock only
  (securitytype EQTY: ETFs once held the ELV, META, FB and PCLN tickers). Old tickers tried when the event ticker has
  no match on day 0: WLP, WFMI, YHOO, GOOG (class A before 2014-04-03), FB, PCLN. Two classes under one ticker: TAP
  and CBS class B. E040 News Corp pinned to class A NWSA (13963), the more liquid S&P 500 class (event ticker NWS is
  class B) [user may change].
- Result: 143/143 events one PERMNO; CRSP names all match the firms (checked by hand). S&P 500 on day 0: 132 yes,
  0 no, 11 pending (2026). No disagreement with the GitHub list. Old GM (12079) member on 2008-11-19 -> E019 included.
- s46a now reads the link file to settle pending membership; locked list rebuilt: 143 included, 36 excluded;
  sha256 e36deb0e4a1013914937289ac0849f82d98581d9153cdc7b5012e006923b37d7 (CODEBOOK §14). H1 headline still 34
  (E019 is adjacent and in the 2008 crisis window).
- No returns pulled. Next: step 3.2 (prices).

### 2026-12-11: step 3.2, prices (WRDS)
- New src/s47_crsp_pull.py (.venv-wrds) -> data/raw/wrds/: dsf_events.parquet (crsp.dsf_v2, 44,794 rows, 67 PERMNOs,
  day 0 -400 to +40 calendar days), index_daily.parquet (vwretd = CIZ INDNO 1000200 total return; sprtrn = 1000502
  S&P 500 price return; 2003-01-02 to 2025-12-31), ff_daily.parquet (ff.factors_daily mktrf/smb/hml/rf, to
  2026-10-30), event_mktcap.csv (coverage checks + ln_mktcap on trading day -30, log of dlycap x 1000).
- Index check: INDNO 1000200 equals old crsp.dsi vwretd (max abs diff 8e-6 over 5,285 days, 2004-2024); 1000502
  equals dsi sprtrn (1e-6). crsp.dsi itself ends 2024-12-31, so the CIZ series is used.
- Coverage (counts only, no returns printed): 132 events (2026 events have no CRSP data yet); all 132 have day 0 as a
  CRSP trading day with a stock record; estimation-window valid returns min 221 (rule: >= 120); no missing return,
  short window or delisting flag in [-1, +20]; ln_mktcap present for all (21.7 to 28.5). No duplicate PERMNO-dates.
  So §8 rule 6 drops nothing. Delisting: CIZ dlyret includes delisting returns, but none fall in any window.
- WRDS-env pandas warned on pd.Timedelta(days=...) (numpy deprecation); switched to np.timedelta64.
- No returns looked at. Next: step 3.3 (abnormal returns; placebo runs first, real-event CARs stay sealed).

### 2026-12-11: step 3.3, abnormal returns (placebo first, real sealed)
- s47 widened: dsf_v2 pull now covers 2003-01-01 to 2025-12-31 for the same 67 PERMNOs (346,796 rows), so placebo
  dates on the same firms have data. Event coverage checks unchanged.
- New src/s48_abnormal_returns.py (main .venv). Calendar = CRSP index trading days. Estimation [-250, -30] minus every
  same-firm sample event's [-1, +20] (§9); >= 120 valid returns and complete [-1, +20] (rule 6). Market model on
  vwretd (CIZ 1000200) and FF3 on excess returns, OLS. var(CAR) = s^2 (L + i'Xw (X'X)^-1 Xw' i). truncated_20
  events: [0, +20] and [+2, +20] set missing. Asserts: OLS residuals orthogonal to regressors; FF factors in decimals
  (corr with vwretd > 0.99); no factor gaps on trading days.
- Placebo (--placebo; 20 samples x 132 firm-events = 2,640, seed 20261211, dates redrawn until they miss all sample
  windows and pass rule 6): -2% day-0 injection recovered exactly in every event, both models ([+2, +20] unchanged).
  Means (mm): CAR[-1,+1] +0.07%, [0,+5] +0.04%, [0,+20] +0.39%, [+2,+20] +0.33%; sd of the 20 sample means 0.33%,
  0.60%, 1.03%, 0.96%. FF3 similar. Standardized CAR sd 1.04-1.05; share |SCAR| > 1.96: 5.6-6.5% (fat tails, as
  usual for daily returns; the formal size and power checks are step 3.4).
  First placebo run dropped 392 draws (dates before IPOs, e.g. META, TSLA, ZTS); fixed by redrawing.
- Real (--real): 132 events with CRSP data -> 130 with CARs; rule 6 drops E125 and E126 (TSLA 2022-10-04 and
  2022-10-18, 115 valid estimation returns after removing other Tesla windows; both clean = 0, not headline).
  13 events truncated_20. data/exclusions.csv: those 2 + 11 price_data_pending (2026). Headline H1 with CARs: 33.
- Sealed (not printed or opened): data/sealed/car_events.parquet sha256 0161e70c...4b74d37, ar_events.parquet
  b851560b...41815c3 (full hashes in CODEBOOK §14); identical on a second run.
- Next: step 3.4 (tests validated on 1,000 placebo samples before any real-event test).

### 2026-12-11: step 3.4, tests validated on placebo samples
- s48 refactored into fit() / car() so tests reuse per-event fits; sealed hashes and placebo printout unchanged.
- New src/s49_tests.py: Patell, BMP, KP (paper's form, `kp`) and window-overlap KP (`kp_win`), multi-day Corrado rank
  (Campbell-Wasley), Cowan generalized sign; t p-values by numerical integration (scipy not installed; asserted
  against t(32), t(129) and normal 5% critical values).
- --validate: 1,000 placebo samples at 33 events (headline firms) and 130 (all), seed 20261212, ~4 min. Outputs:
  logs/s49_placebo_validation.csv (rates), .txt (printout), data/interim/s49_placebo_stats.parquet (all statistics).
  Monte Carlo band for a true 5% rate: 3.6-6.4%.
- Size, H1 window CAR[-1,+1], mm, 33 events: Patell 5.6%, BMP 4.7%, KP 4.2%, kp_win 4.7%, rank 4.9%, sign 6.0%.
  Power (-2% day 0), same cell: 95-99%. [0,+20] power at 33 events only 18-44% (a 2% effect is small next to 21
  days of noise). [+2,+20] power equals size, as it should (the injection is on day 0).
- Issues found and handled:
  - KP paper's form over-corrects with spread-out dates (rbar 0.004 from same-firm pairs whose estimation windows
    overlap but event windows don't): 1-2% at 130 events. kp_win weights each pair by calendar overlap of the CAR
    windows (rbar ~0.0001 in placebo): 4-6%. User: paper's form reported, kp_win beside.
  - Rank test: first version under-rejected; rescaling Ubar_t by n_t/N (days with fewer events) changed little.
    Still conservative for 6+ day windows (sd of statistic 0.88). GRANK (Kolari-Pynnonen 2011; formulas checked
    against eventstudytools.com, S_Ubar weighting unconfirmed) over-rejected 6.5-8.5%. User: keep Corrado
    cumulative rank; GRANK removed.
  - Patell over-rejects for [0,+5] (7-8%), the known fat-tail effect; BMP is the robust parametric test.
- Real-event tests not run. Next: step 3.5 (unseal H1).

### 2026-12-11: step 3.5, H1 unsealed
- New src/s50_h1_unseal.py: verifies the sealed hashes, refits all events and asserts the refit CARs equal the sealed
  ones, then reports first reports by sample, model and window with mean, median, share negative, firm-clustered t,
  and the s49 tests. Output logs/h1_results.csv (incl. leave-one-firm-out rows) and logs/h1_results.txt (printout).
- GM E019 has no coding packet (pending at coding time); not in the headline sample, so only the
  conduct_unspecified robustness check needs it and it is not affected. It needs coding before Phase 4 regressions.
- Headline (33 events, 27 firms), mm, CAR[-1,+1]: mean -0.62%, median -0.50%, 61% negative; BMP p 0.140, KP p 0.169
  (two-sided; one-sided p would be about half: 0.07, 0.085); clustered 95% CI -1.54% to +0.30%. Not significant.
  Other windows: [0,+5] -1.28% (BMP p 0.119); [0,+20] -1.26% (p 0.66); [+2,+20] -0.82% (p 0.98). FF3 similar.
- Wider samples, CAR[-1,+1], mm: core tier incl. not clean -1.57% (n 55, BMP p 0.002, KP 0.019); core tier all
  roles clean -1.03% (n 57, 0.002 / 0.004); adjacent tier core leaders clean -2.40% (n 14, 0.124; Patell p < 0.001
  but BMP not: a few large moves); all first reports -1.21% (n 113, < 0.001 / 0.005).
- Headline robustness: without exit_same_day -0.56% (n 22, p 0.31); without political -0.48% (n 28, p 0.14);
  without conduct_unspecified -0.16% (n 24, p 0.60); max 3 per firm = same sample (no firm has more than 3);
  leave-one-firm-out mean -0.78% to -0.37%, BMP p 0.045 to 0.252.
- Reading: in the clean, core-leader headline sample the mean move is small and not distinguishable from zero; the
  placebo power check (95% power for -2% at this size) means an average effect as large as -2% is unlikely there.
  The larger significant moves appear once not-clean events (business news within +-2 days) or other leader roles
  are added, so contamination by firm news may explain part of them.

### 2026-12-11: Phase 4 approved; steps 4.0-4.2 started
- Plan approved as drafted (PHASE4_PLAN.md, all four recommended decisions; CODEBOOK §14).
- 4.2 dry run (free): GDELT GKG V2Organizations + V2Persons, 2014-07-01..2025-12-31 = 191.1 GiB, ~$1.17; spent $25.60 of $30.
  Fits, so option (a). GKG 2.0 starts 2015-02, so 2015 events have partial [-365, -30] windows. Not run yet.
- 4.0 GM E019: packet P146 by hand (UPI 2008-11-19 "Luxury jets flew pleading execs to Capitol"; ABC News 2008-11-19
  "Big Three CEOs Flew Private Jets to Plead for Public Funds"). Files in coding/e019/ (locked coding files untouched).
  s43_coder2.py gained --packets/--raw; coder 2 ran sealed (3 calls, 0 invalid). Waiting for coder 1 (user).
- 4.1 ExecuComp (comp_execucomp.anncomp) via crsp.ccmxpf_lnkhist: 69/69 PERMNOs linked, 70 GVKEYs, 9,436 exec-years.
  s51_leader_vars.py: 143 events, 125 stories; ExecuComp matched 95 events. Surname match (first names vary:
  Bobby/Robert Kotick); Wikidata founders matched on full name (surname alone flagged Edsel Ford II and John R. Tyson).
  founder_ceo 1 for 49 stories (5 hand overrides). repeat_conduct 44 events. leader_outcome: 54 stayed, 48 departed,
  11 open, 12 check (user decides). Several hand outcomes are from general knowledge and marked [VERIFY] in the sheet.
  Two departures came before the story's first report (SYK MacMillan, Gates 2020): suggested out of H4.

### 2026-12-11: Step 4.2 GDELT media share done
  s52_gdelt_media.py: GKG scan billed 191.13 GiB ($1.17). 247,841 (day, firm, leaders) rows, 56 of 58 firms.
  Under Armour 3 articles, F5 and L3Harris 0: GDELT drops digits and some leading words from org names (Oct 2019
  lookups, $0.02: "t inc", "networks inc", "armour inc", "ao smith corp", "century fox", "harris corporation").
  Added as GDELT_ALIAS; `--patch` re-counted the 7 firms over [day0-370, day0+5] (98.02 GiB, $0.60). Now 58 of 58 firms.
  Bug fixed: placeholder leaders got share 0 (pandas None -> NaN is truthy); now NaN, with an assert.
  media_share.csv: 119 of 124 events; median raw share 0.007 (2015-19), 0.044 (2020-25). Top: Musk 0.41, Benioff 0.33,
  Bezos 0.20. E174 (2026) covers only 47 days (pull ends 2025-12-31). BigQuery total $27.38 of $30.

### 2026-12-11: Step 4.3 attention done
  s52b_attention.py: 105 Wikipedia articles (firm and leader) plus their redirects, daily user views 2015-07-01..2025-12-31
  -> data/raw/wikimedia/pageviews.parquet (9.4 MB). First run hit HTTP 429 on the title lookups (one call per title);
  now 50 titles per call, 0.2 s pacing and Retry-After. Fixed: calendar path (data/raw/wrds), 2026 events beyond CRSP.
  attention.csv: 114 events; news_z 113, wiki_z_firm 110, wiki_z_leader 86. Spearman: firm-leader pageviews 0.59,
  news-pageviews 0.40. Leader z extreme for low-profile leaders: Easterbrook 761, Munoz 615, Roy Price 459, Shell 300.

### 2026-12-11: Step 4.4 regression script written and validated (not run on real CARs)
  s53_cross_section.py: H2 / H3 / H6 and §12 robustness; OLS + CR1 firm-clustered t(G-1) + wild-cluster restricted
  bootstrap (Webb, 9,999). Primary sample 57 events, 55 with CARs (E125, E126 dropped by §8 rule 6 in s48); 47 from
  2015-07 (24 firms).
  s53a_validate.py (simulated CARs on the real designs, 1,000 sims, 199 draws; logs/s53_validation.csv):
  - Size at 5% with no true effect: bootstrap 4.4-6.5% for every slope except ceo_media_share in the primary model
    (10.2%); clustered t over-rejects, 6.6-12.7%, and 21% for ceo_media_share.
  - Cause: TSLA has 13 of 47 events, all with high media share (leverage 1.13 of 6), so one cluster drives that slope.
  - Power for a true -1.5 pp per severity level: 20% (primary, bootstrap), 25% (all years).
  Decisions pending: attention skew (leader z up to 761), headline test (bootstrap vs clustered t), a without-TSLA run.

### 2026-12-15: Step 4.4 method changes applied (user approved; CODEBOOK §14)
  s52b: *_log attention z (log 1 + value) beside raw. Leader pageview z max 761 -> 19.6; news 35.6 -> 4.6; firm pageviews
  243.5 -> 32.6 (UAL, 2017 dragging incident, a real spike).
  s53: H3 on log z (raw z as a robustness model), bootstrap p reported first, without-TSLA runs added.
  s53a_validate: all 24 model designs full rank on the real events. H3 full model n 37, only 14 firms (leader
  pageviews missing for 20 leaders); without leader pageviews n 45, 22 firms. Simulated size at 5%, bootstrap: H3
  attention terms 5.1-7.6%, H2/H6 4.2-8.6%; clustered t up to 25%. Smallest robustness samples: primary without
  exit_same_day (36 events, 14 firms), primary without conduct_unspecified (38, 16).
  Real-CAR run waits for the user's founder hand check (leader_vars_check.csv).

### 2026-12-15: Step 4.5 H4 script written (simulated CARs only)
  s54_h4_reversal.py --simulated: runs; outcome groups partition each sample (assert). Group sizes (no returns involved),
  primary sample without truncated_20: stayed 26 (15 firms), departed 16, check 3, open 1. Without exit_same_day the
  departed group is 2: the primary departed arm is almost all same-day exits. All first reports: stayed 45, departed 42
  (7 without exit_same_day), check 11, open 4; 4 departures fall inside [+2, +20].
  Real run waits for the leader_outcome hand check (leader_vars_check.csv).

### 2026-12-15: Step 4.6 comparison-sample first pass
  s55a (.venv-wrds): ExecuComp rows for Gentry co_per_rol ids: 775/775 found, 10,867 rows. Age for 781 of 782 departures.
  s55: Gentry 782 -> 650 kept. Two first-run bugs fixed: min(Gentry date, first linked 8-K) picked unrelated earlier 8-Ks
  (Waste Mgmt 2016: May 8-K vs November announcement) -> Gentry date first, else Item 5.02 8-Ks only; surname from
  "Indra K. Nooyi, M.P.P.M." was "m.p.p.m." -> split at the comma. Two Gentry exit dates are placeholders (2015-01-01)
  before the announcement -> flagged. Retirement lead time (exit - announcement): median 80 days, 90th pct 176, so only
  57 departures are planned under the 6-month rule. Hand-check list 211 rows: 107 step-2 forced (step 3 check),
  81 dated by exit only, 59 planned unknown, 15 forced wording outside code 3, 12 interim/co-CEO, 4 placeholder exits.

### 2026-12-15: H5 and report pipeline built (tested on simulated data; no comparison event CARs)
  s56a --draft: 650 kept (unreviewed), 133 day 0s moved one session for 8-Ks accepted after 16:00 ET. Without --draft
  it refuses: 211 check rows lack hand_note.
  s56b --draft (.venv-wrds): 648 of 650 linked by gvkey (2 no link); 642 S&P 500 on day 0 in CRSP, 8 not.
  s47 --comparison: 408 PERMNOs, 2.1M rows -> dsf_comparison.parquet, comparison_mktcap.csv; conduct files untouched.
  s48 --placebo --comparison: 12,960 placebo events, no drops, -2% injection recovered exactly, means ~0.
  s50 rerun: refit still equals the sealed conduct CARs (s48's normal mode unchanged).
  s57 --simulated: conduct 19 (headline), 17 (CEO only), 40 (all roles) vs 650 / 294 forced. s58 --simulated runs all.
  Run order once both hand checks are in:
    1. apply leader_vars_check.csv in s51 (HAND_FOUNDER, HAND_OUTCOME); ../.venv/bin/python s51_leader_vars.py
    2. ../.venv/bin/python s56a_lock_comparison.py   (hash -> CODEBOOK §14)
    3. ../.venv-wrds/bin/python s56b_comparison_link.py; ../.venv-wrds/bin/python s47_crsp_pull.py --comparison
    4. ../.venv/bin/python s48_abnormal_returns.py --real --comparison   (sealed hashes -> §14, s57 check)
    5. ../.venv/bin/python s58_phase4_report.py

### 2026-12-15: Step 4.1 hand check applied
  User answered the founder and outcome items in chat. Web search confirmed all 11 [VERIFY] outcomes (Roy Price
  2017-10-17, Moonves 2018-09-09, DeVaul 2018-10-30, Gates board exit 2020-03-13, Mackey retired 2022-09-01, Kotick
  2023-12-29, Murdoch chair to Nov 2023, Andreessen still a Meta director, Edsel Ford director to May 2021, Page
  Alphabet director 2024-25, Nooyi 2018-08-06 per Gentry). s51 rerun: no 'check' left (assert); outcomes 56 stayed,
  51 departed, 11 open, 7 out_of_h4; founder stories 48. H2-H4 inputs final; real runs not done yet.

### 2026-12-15: H2, H3, H6, H4 on real CARs (reported test: wild-cluster bootstrap p)
  H2 primary (2015-07+, n 47, 24 firms), CAR[-1,+1] mm: severity -1.46 pp per level (p_wcb 0.055);
    media share -0.89 pp per SD (0.046); ln_mktcap -0.93 pp (0.007); founder +0.87 pp (0.35).
  Robustness: severity keeps sign and size everywhere (-1.2 to -1.4 pp), p_wcb 0.07-0.19; extended leaders
    -1.0 pp (0.032). Media share does not survive without TSLA (-0.52, 0.43), year FE (0.41) or FF3 (0.14).
  All years (n 55): severity -0.85 pp (0.15). Clean-only: nothing.
  H3 (|CAR|): attention adds R2 0.01-0.03; no term p_wcb < 0.13 (raw news_z 0.063).
  H6: interactions null (0.54, 0.98).
  H4: no reversal. Stayed minus departed CAR[+2,+20] -3.6 pp primary (p_wcb 0.59), -2.0 pp all FRs (0.62);
    stayed mean CAR[+2,+20] -4.5 pp (cluster p 0.29) continues rather than reverses. Departed group without
    exit_same_day is n 2 (primary) / 9 (all).

### 2026-12-16: Comparison hand check, first pass (suggestions only)
  s55b: CIKs for 62 firms from Compustat; 8-K date candidates for 62/81 date_check rows (each read by hand; ~15 were
  unrelated filings and are overridden in s55c). Note: s55b first imported s25_d3_8k_scan, which re-ran the s25 scan
  and rewrote data/interim/d3_8k_scan_2024plus.csv from the unchanged cache/index (same inputs); s55b now has its own
  copy of extract().
  s55c suggestions: basis rule 163, memory [VERIFY] 14, your call 12, open 22. Kept rows 178 (forced 72 / voluntary
  106) vs first pass 152 (136 / 16): 63 of 107 step-2 rows flip to voluntary under the chair rule. 12 rows newly planned
  (announced >= 6 months ahead), 9 suggested exclusions (4 takeover, 4 interim, 1 data error).

### 2026-12-16: Comparison check, web check of memory/open items (s55c O.update block)
  User decision: chair / executive chair / vice chair = voluntary under Parrino step 3 (CODEBOOK §14).
  Checked by web search; changes from the memory guesses: Eskew did NOT stay UPS chairman (forced 1) and was
  announced 2007-10-15, not the 2007-08-30 8-K on the row; after-close announcements moved to the next session
  (Schmidt 2011-01-21, Rollins 2007-02-01, Mason 2008-01-29, Page 2019-12-04); Xerox/Jacobson first announced late
  2018-05-01 (settlement lapsed, final 2018-05-13): your call. 21 of 22 open dates found (company releases / 8-Ks /
  press: Quanta 2016-03-14, Medtronic 2007-02-28 [inferred] and 2010-12-20, Fifth Third 2007-01-16, M&I 2006-12-21,
  National City 2007-07-23, Noble/Day planned (spring 2006), Watson 2007-08-02, M&T 2005-06-22 and 2006-11-22,
  U.S. Bancorp 2017-01-17, MBIA 2008-02-19, Noble/Jackson 2007-09-21, D&B 2009-11-12 [VERIFY], ProLogis 2008-11-12,
  TECO 2010-08-04 [VERIFY], CME 2016-11-10, Janus 2005-10-26, Regions 2009-12-17, Signet 2017-07-17, SLM 2007-12-14
  [VERIFY]). Still open: Actavis/Bisaro (May 2014, day not found).
  Draft now: kept 189 (forced 75, voluntary 114), 13 planned, 9 suggested exclusions, 12 'your call', 1 open.
  Limitation: dates taken from 8-K filing dates carry no time of day; a release after the close would be one day early.

### 2026-12-16: Comparison check, 9 exclusions accepted (user decision)
  New hand_exclude column in data/interim/comparison_check.csv, read by s56a (drops the row; exclude_reason
  "hand: <reason>", which now wins over the automatic reasons). Filled with hand_note "(user 2026-12-16)" for:
  takeover ×4 (Allegheny/Evanson 97, Pepco/Rigby 2942, AGL/Somerhalder 289, Coventry/Wise 5650 — the last was already
  out as planned-unknown), interim ×4 (Molex/Krehbiel 2421, F5/McAdam 8258, Mattel/Sinclair 2270, Teledyne/Mehrabian
  10770), data error ×1 (Nordstrom/Blake Nordstrom 2597). Draft run: include 650 → 642. Other hand_* columns untouched
  (202 check rows still unreviewed). Backups of sheet and s56a in the session scratchpad.

### 2026-12-16: Comparison check, Hein and Wiehoff forced (user decision)
  Fastenal/Hein 4706 (demoted back to COO) and C.H. Robinson/Wiehoff 7882 (notes contradict) set hand_forced = 1 with
  hand_note; first-pass dates and planned = 0 stand. Unchanged in the draft list (first pass was already forced 1).

### 2026-12-16: Comparison check, Xerox/Jacobson date (user decision)
  Xerox/Jacobson 4001: hand_ann_date 2018-05-02 (first settlement with Icahn/Deason announced after the close on
  2018-05-01; it lapsed and the final deal came 2018-05-13). Replaces the first-pass left-office date 2018-05-14.
  planned 0, forced 1 stand. Entered as the trading day because s56a does not shift hand dates.

### 2026-12-16: Comparison check, Actavis/Bisaro date found
  Actavis plc (CIK 1578845) 8-K 0001193125-14-199310, Items 5.02/7.01: board announced 2014-05-14 that Bisaro becomes
  executive chairman and Saunders CEO at the Forest close (effective 2014-07-01). Release (EX-99.1) dated 2014-05-14
  with no time; 8-K accepted 17:22 ET, so suggested day 0 = 2014-05-15 (one day late if released in session; inside
  CAR[-1,+1] either way). 48 days ahead -> planned 0; executive chairman -> forced 0 (Parrino step 3).
  s55b had picked an Oct 2013 board 8-K (earliest name match). Sources:
  https://www.sec.gov/Archives/edgar/data/0001578845/000119312514199310/d726286d8k.htm and d726286dex991.htm.
  s55c: override updated; dropped a duplicate ec_after column (_x/_y) from its output. Basis now rule 199 / your call 12
  (all 12 decided by the user) / open 0. Side effect: importing s55b twice re-ran it from cache (same totals, own file only).

### 2026-12-16: Comparison check complete (user accepted remaining suggestions)
  User accepted the 4 inferred dates (Medtronic/Collins 2007-02-28, D&B/Alesio 2009-11-12, TECO/Hudson 2010-08-04,
  SLM/Andrews 2007-12-14; notes now say "[inferred day; user accepted 2026-12-16]") and, with them, all remaining s55c
  suggestions: 199 rows filled from data/interim/comparison_check_suggested.csv (148 with a changed date/planned/forced,
  51 "ok" = first pass stands); 12 rows were decided individually earlier today. 0 unreviewed rows.
  Draft s56a: 782 rows, include 687 (forced 232, voluntary 455); excluded planned/unknown 70, outside 2005-2023 15,
  hand 9, in conduct 1. Check rows: 189 kept (74 forced, 115 voluntary). Sheet backup before fill in the scratchpad.
  Known limit: Collins sits 176 days ahead; if the true announcement was >= 7 days earlier he is planned.

### 2026-12-16: Comparison list locked and CARs sealed (user: "lock and seal")
  s56a: data/comparison_list_locked.csv sha256 1c237e6e399ac51ffc175573b1c8c252a9f3d00638bbc58ab51cae714c952e3d
    782 rows, include 687 (forced 232, voluntary 455), after-close 8-K moved 131.
  s56b (.venv-wrds): 687 events, one PERMNO 685, none 2 (SLM/Andrews C09532 2007-12-14 and Keurig Dr Pepper/Kelley
    C06616 2016-03-23: Gentry's GVKEY is the later company, so no CCM link valid on day 0), S&P 500 on day 0: 679 yes / 8 no.
  s47 --comparison: 2,211,342 stock rows, 427 PERMNOs, 685 events with data.
  s48 --real --comparison: 682 events with CARs; 3 dropped by rule 6 (returns stop inside [-1,+20]: Novellus C04801
    2012-06-05 (Lam deal), Progress Energy C00669 2012-07-02 (Duke merger), First Republic C10644 2023-05-01 (failure)).
    sealed car_comparison.parquet 8d7a11bcae5945647f318b7c94ac0e69085680c5505fe99cc93c2b626f6c7962
    sealed ar_comparison.parquet  9a66d6d9486b237ed5d71692b3412df0fe0d58a58a249fbcac8c5c7fba9631f2
  No CAR printed.

### 2026-12-17: Comparison CARs re-sealed with a hand CRSP link (user: "fix and re-seal")
  s56b: HAND_PERMNO {"C09532": 66325} (SLM Corp/Andrews 2007-12-14; GVKEY 020430's CCM link starts 2014-05-30, but
  CRSP PERMNO 66325 is "S L M CORP" throughout 1984-2024). New link_source column (ccm / hand).
  Correction to the 2026-12-16 entry: C06616 (Kelley) is Keurig Green Mountain (PERMNO 79588, GMCR), not Dr Pepper
  Snapple. It delisted 2016-03-03 at JAB's takeover, before day 0 2016-03-23, so it has no returns and stays unlinked
  (a takeover exit the check sheet did not flag).
  Locked list unchanged (sha256 1c237e6e…952e3d). Reran s56b, s47 --comparison, s48 --real --comparison:
    686 linked, 683 with CARs, 3 rule-6 drops as before.
    sealed car_comparison.parquet eaff37033fd3defd86724b691cdbc3f7e975cdbbff3b8e069e7aae51e7e6e464
    sealed ar_comparison.parquet  7fc3f100b68e84ae88b74a5a819a84e96d49164bf3a8b34844c16c0e5e42f00b
  These supersede the 2026-12-16 seal (8d7a11bc… / 9a66d6d9…; copies in the session scratchpad seal_v1/). No CAR printed.

### 2026-12-17: H5 real run (s57; user: "run H5")
  s57 now asserts the §14 hashes of comparison_list_locked.csv and car_comparison.parquet before a real run, and
  treats an import as --simulated (so a helper script can never read real CARs).
  Size check first (random N(0, 0.05) CARs, 200 seeds, headline vs all unplanned, mm): reject at 5% = wcb 0.050
  (difference) / 0.055 (pooled); firm-clustered t 0.075 / 0.080. Script: session scratchpad h5_size.py.
  Real (CAR[-1,+1], conduct minus comparison, p_wcb; logs/h5_results.csv):
    headline (19 conduct) vs all unplanned (683): diff -0.43 pp (0.62), pooled -0.36 pp (0.68); ff3 -0.47 (0.58) / -0.31 (0.72)
    headline vs forced only (229): diff -0.31 pp (0.73), pooled -0.52 pp (0.56)
    CEO only (17): -0.49 to -0.71 pp, p 0.45-0.63 in all eight specs
    all roles (40): -0.18 to +0.06 pp, p 0.79-0.99
  H5 not supported: conduct-driven departures move the price no differently from ordinary unplanned or forced CEO
  exits. Point estimates are slightly negative (about -0.3 to -0.7 pp) with SEs of about 0.8-0.9 pp, so differences
  smaller than roughly 1.7 pp in absolute value cannot be ruled out.

### 2026-12-18: Step 4.7 Phase 4 report (s58; user: "build report")
  s58 reran s53 (H2, H3, H6), s54 (H4) and s57 (H5) on the sealed CARs; h2_h6_results.csv, h4_results.csv and
  h5_results.csv are byte-identical to the 2026-12-15/17 runs (copies of the earlier files in the session scratchpad).
  logs/phase4_results.csv sha256 21bf83973c85aba8dc37c9147806d6c0d5e764fc0188bdfadea88b3ffa7a8bae (533 rows, part column)
  logs/phase4_results.txt sha256 40a35f849f0d3257f137d516c23ed10bb2e056f452d2b6f2628de749f4a0d1da
  Phase 4 in one line each: H2 severity about -1.4 pp (p_wcb 0.055), media share fragile; H3 attention adds little;
  H6 null; H4 no reversal; H5 conduct exits no different from ordinary CEO exits (about -0.4 pp, p 0.62).

### 2026-12-18: Phase 5 approved (user: "approve all")
  PHASE5_PLAN.md approved with all four recommended decisions (CODEBOOK §14): working paper in Markdown -> Word;
  freeze at 2025-12-31; Holm across six headline tests, labelled post-results; matplotlib for figures.

### 2026-12-18: Step 5.1 tables and figures (s59)
  matplotlib 3.11.2 added to .venv with uv (no pip in the venv); requirements.txt updated.
  New src/s59_tables.py: reads result files, locked lists, codes and the sealed CAR/AR files (all hash-checked against
  CODEBOOK §14); writes paper/tables/T1-T8 (.md, .csv) and paper/figures/F1, F2 (data in F1_data, F2_data).
  Counts reconcile: conduct 179 screened, 143 included, 11 pending (2026), 2 rule-6 drops, 130 with CARs, 113 first
  reports, 33 headline; comparison 782, 687 included, 686 linked, 683 with CARs (229 forced).
  Plan change: F1 covers days [-1, +20], not [-10, +20]: the sealed ARs hold the event window from day -1 only
  (estimation window ends at -30). F1 drops truncated_20 events (§9), as T3 does: headline n 29, CAAR at +20 -1.17%
  from day -1, consistent with T3 CAR[0, +20] -1.26%. With the 4 truncated events kept the path ended near -2.6%.
  Holm (decision 3; family and combination rule in the s59 docstring, fixed before the adjusted values were computed,
  all inputs already known): H1 0.169 -> 0.847; H2 0.055 -> 0.331; H3 0.410 -> 1; H4 0.588 -> 1; H5 0.616 -> 1;
  H6 1 -> 1. Nothing is significant after adjustment. T8.csv sha256 a5487eb966ddde21a545d1d2c587ce3abfd224dbd1ec836685485c5e60ca456a.
  Fix to PHASE4_RESULTS.md: the H1 table showed BMP p only; KP (the reported test) added beside it
  (headline 0.17, core clean-or-not 0.02, core all roles 0.004, all first reports 0.005). No conclusion changes.
  E019 shows as "missing"/"Not yet coded" in T2 and F2 until coder 1 codes it.

### 2026-12-18: Step 5.2 draft started (data and method) and step 5.3 checker (user: "start draft")
  paper/draft.md: sections 3 (Data) and 4 (Method) written, about 3,700 words with placeholders; other sections empty.
  References: only Kolari-Pynnonen 2010, Parrino 1997 and SEC Release 33-8400 are verified (codebook); the rest [VERIFY].
  New src/s60_check_draft.py: recomputes each draft number from its source file and requires the exact text;
  49 checks pass. It caught three draft errors, all fixed before the pass: coder 2 stability kappa range is 0.77-0.94
  (0.765 for the rare second type; 0.945 rounds to 0.94), and the simulated size figures come from the 2026-12-15
  rerun of logs/s53_validation.csv (clustered t 5.9-17.6%, 18.6-25.1% for media share; bootstrap 4.2-7.6%, 6.3-8.6%),
  not the earlier run's 7-13% / 21% / 4-6.5% / 10% that CODEBOOK §14 2026-12-15 quotes.
  Not checked by script: counts restated from the codebook (57 primary events, 16 of 57 df, 1,000 placebo samples,
  9,999 draws). Open [VERIFY]: 4 included events with no discovery-route flag; whether 'out_user' exclusions (9) are
  all scope rulings; Gentry code labels; reference details.

### 2026-12-18: Step 5.2 results and robustness drafted (user: "write results")
  paper/draft.md sections 5 (Results, with Figures 1-2) and 6 (Robustness) written; about 5,300 words in all.
  s60_check_draft.py extended to sections 5-6: 109 checks pass (every mean, coefficient, p-value, n and range quoted
  in sections 3-6 is recomputed from h1_results.csv, phase4_results.csv, T8, F1_data and the locked lists).
  Interpretive claims not checkable by script: the rise after 2015 is partly due to the news route starting then;
  the severity gradient comes from not-clean events (supported by the clean-only coefficients, not tested directly).

### 2026-12-18: Step 5.2 limits drafted (user: "write limits")
  paper/draft.md section 7 (Limits) written: power, concentration, post-results decisions (17 severity estimates, 1
  pre-set), discovery coverage (16 pre-2015 first reports, none from the news route), coding, dates and other news,
  comparison sample, prominence measures, scope. About 6,200 words in all.
  Stated as not run: the codebook §8 checks dropping time_known = 0 (26 first reports) and macro_day0 = 1 (2); the
  checker asserts no such sample exists in h1_results.csv.
  s60_check_draft.py: 126 checks pass (adds the firm-clustered 95% interval for H1, recomputed with its own t quantile,
  and the simulated power 19.9% / 24.2%).

### 2026-12-18: References verified (user: "verify references")
  Every reference in paper/draft.md checked against a publisher record or bibliographic index (RePEc, EconBiz,
  Springer, JSTOR listing) by web search; DOIs added where found. All 12 method/data entries confirmed as cited
  (Cowan 1992 pages 343-358 per Springer; one secondary list gives 353-371). Jenter & Lewellen = RFS 34(2) 2021.
  10 related papers found and confirmed for sections 1-2 (marked * until cited): Borelli-Kjaer, Schack & Nielsson
  2021 JCF (#MeToo, ~-1.5% over days 0,+1, ~200 incidents); Cline, Walkling & Yore 2018 JFE (325 indiscretions);
  Lins, Roth, Servaes & Tamayo 2024 JAR; Davidson, Dey & Smith 2015 JFE; Johnson et al. 1985 JAE and Nguyen & Nielsen
  2014 Mgmt Sci (sudden deaths); Warner, Watts & Wruck 1988 JFE; Huson, Malatesta & Parrino 2004 JFE; Hayward,
  Rindova & Pollock 2004 SMJ. Findings quoted above are from abstracts/summaries, not full texts: check before citing
  specific numbers.
  Gentry code labels confirmed from data/raw/gentry/CEO Dismissal Database Documentation 26Nov25.docx (1 death,
  2 illness, 3 dismissed for job performance, 4 legal violations or concerns, 5 retired, 6 new opportunity).
  The 4 included events with no discovery-route flag are the Tesla acts split by hand from TSLA_2025_Musk_backlash
  on 2026-11-13 (route HAND); the 9 out_user exclusions are borderline cases the user ruled not valid 2026-11-16.
  Draft text updated for both; s60 asserts both.

### 2026-12-18: Introduction and background drafted (user: "write intro")
  paper/draft.md sections 1 (Introduction) and 2 (Background and hypotheses: related work, channels, H1-H6 as in
  CODEBOOK §12) written; about 7,900 words in all. All 10 related papers are now cited; their findings are stated
  qualitatively only (from abstracts and summaries, not full texts).
  s60_check_draft.py: 134 checks pass (adds the intro's sample sizes, H1, broad-sample range, H2, H5 interval, Holm).
  Open: abstract; Word export (step 5.4); E019 coder 1.

### 2026-12-18: Abstract and Word export (step 5.4; user: "finish draft")
  Abstract written; s60_check_draft.py now 139 checks, all pass. paper/draft.md sha256 3f04227bc6198741a768845f42f3d8aee228054161103785efcd738e5673e811.
  Export: the docx skill's npm package was not installed and LibreOffice/pdftoppm are absent, so the export uses
  python-docx 1.2.0 (added to .venv with uv and to requirements.txt). New src/s61_export_docx.py writes
  paper/draft.docx: US Letter, 1-inch margins, Times New Roman 11; body from draft.md; appendix (landscape) with
  tables T1-T8 and T4b from paper/tables. Self-check reads the file back: 45 headings, 2 figures, 9 tables, about
  8,200 words outside tables. Visual check: Quick Look thumbnail of page 1 only; later pages (figures, landscape
  tables) not rendered.

### 2026-12-18: Codebook §8 checks run (user: "run both")
  s50_h1_unseal.py --extra: H1 CAR[-1,+1], mm and ff3, dropping time_known = 0 (26 first reports), macro_day0 = 1
  (2), and both, for the headline and the three broader H1 samples. Output logs/h1_extra_results.csv (sha256 1ae10942...);
  logs/h1_results.csv unchanged (6551d9f9...). Headline mm: -0.58% (n 24, KP p 0.231) / -0.66% (n 32, p 0.152) /
  -0.62% (n 23, p 0.208). All broader samples stay negative with KP p < 0.03; all first reports without unknown time
  -1.75% (n 87, p < 0.001). No conclusion changes.
  New paper Table 3b (s59), text in draft §4.6, §6, §7; s60 now 143 checks, all pass; T8 hash unchanged; Word re-exported.

### 2026-12-18: Proofread of the full draft (user: "proofread first")
  Wording only; no result changed. Number diff before/after: removed the duplicate "Of the 687, 683 have returns"
  (still in §3.8); added "D4" and "1.2" (upper end of the H5 interval, +1.18). Fixes: abstract no longer mixes "I" with
  "the author"; never-run Wikipedia route named D4 (was "fifth route", but D5 is recall); "next session" -> "next
  trading day"; robustness list in §4.3 restructured; "pp" defined at first use in §5; H5 interval stated as
  asymmetric (-2.0 / +1.2), not "about 2 pp in either direction"; Figure 1 text now says it shows headline first
  reports, not conduct exits (band claim re-checked on F1_data: inside the ordinary-exit bands on all 22 days);
  British spelling made consistent (onwards, towards). s60 strings updated to match; 143 checks pass; Word re-exported.

### 2026-12-18: Phase 6 approved; step 6.0 rules written (user: "approve all")
  PHASE6_PLAN.md approved with all four recommended decisions (logged in CODEBOOK §14, v0.5).
  CODEBOOK §1.3 rewritten as the full personal-shock spec: types and boundaries (health-reasons exits count;
  COVID only if hospitalised; shocks tied to own conduct go to the conduct sample); stages FIRST_DISCLOSURE /
  UPDATE / EXIT; §7-§8 rules apply unchanged; routes P1 Gentry (34 seeds), P2 8-K rescan of the 34,450 stored Item 5.02
  texts (keyword list fixed), P3 Wikidata deaths in office [VERIFY coverage], P4 news not run (BigQuery $27.38 of $30),
  P5 recall; coding at screening plus blind coder-2 check; gone_day0; overlap rules with the comparison list.
  New §12.1: S1 (shock CAR < 0), S2 (conduct headline vs shock headline, wild-cluster bootstrap), S3 (gone_day0);
  Holm across S1-S3 fixed in advance; fallback to clean-or-not if headline n < 15; pre-set robustness list;
  placebo and S2 power simulation before unsealing. Not yet hashed: waiting for user approval of the text.
  Nothing collected, no network calls, no returns.

### 2026-12-18: Phase 6 locked; step 6.1 discovery first pass (user: "lock and start")
  CODEBOOK §1.3 sha256 9e90090a..., §12.1 sha256 4ac3f191... recorded in §14 (first hash attempt was taken before the two
  heading edits and was replaced; the check now passes). src/p_lock_check.py asserts both; every P script imports it.
  s62_p_discovery.py: P1 34 Gentry seeds (20 illness, 14 death). P2 rescan of 34,450 stored Item 5.02 texts (no network,
  29 s): 368 filings with a sentence holding a locked term + a leader-role word and no contract wording. Hand review:
  134 kept (101 first disclosures, 18 updates, 15 exits; 67 CEO, 10 chair, 4 founder in role, 9 director, 33 executive,
  11 unit head), 10 dropped as after 2025-12-31, the rest contract/bio/business wording or former or minor officers.
  Names marked [name to check] where the snippet did not give them. FAMILY hints (9) are leaves "for family reasons":
  they qualify only if sources show a tragedy (§1.3 boundary).
  s63_p3_wikidata.py: death dates for 792 roster people; 68 kept (8 role at death, 60 founders). Coverage weak (see §14).
  P5 recall: 18 cases (Dimon x2, Buffett, Blankfein, Benmosche, Sorenson 2019, Jobs 2009/2011, Thompson 2024 shooting, ...).
  Merged p_candidates_raw.csv: 254 rows, ~176 people. Next: 6.2 screening (dedupe into stories, first-disclosure dates,
  two sources, S&P 500 membership, roles), then the coder-2 check and the list lock.

### 2026-12-18: P2 fixes after code review (user: "fix 1-4")
  Review found: role word required in the same sentence (missed Jacobs Martin 2014, Loews Tisch 2005); contract filter
  dropped real events (AutoNation Miller 2020); 94 weak-term hits recorded as read but never read; review and merge lived
  only in one-off commands keyed by row order. Fixes: s62 STRONG terms (name a personal event) hit whenever the filing
  names a role anywhere, no contract filter; WEAK terms keep the old rule. Ids = P8_<accession>. Decisions moved to
  data/interim/p2_decisions.csv (hand input, by accession). New src/s64_p_candidates.py applies them (stops on any hit
  without a decision or still UNREAD) and builds p2_8k_review.csv + p_candidates_raw.csv.
  Rerun: 702 hits; 428 newly read (334 new + 94 unread); 83 new keeps (mostly directors; core: Clorox Johnston heart
  attack 2006-03, M&T Wilmers death 2017-12, Jacobs Martin 2014-11, AutoNation Miller 2020-04 leave + exit, Loews Tisch,
  Tellabs Pullen death 2012, GM Akerson wife's cancer 2013 [FAMILY boundary for user], SolarEdge Sella 2019).
  Kept 217: 77 CEO, 11 chair, 5 founder in role, 62 director, 49 executive, 13 unit head. Merged 337 rows.
  End-to-end rerun (s62 then s64) reproduces p_candidates_raw.csv byte for byte. The earlier note's "134 kept" is superseded.
  Not fixed (review item 5): Wikidata year-only death dates show as 1 January.

### 2026-12-18: Step 6.2 screening, first pass (core stories)
  s65_p_screen.py -> data/interim/p_screen_firstpass.csv (CIK, day0 per s40 rule copy, text_date hint, in_period, role).
  Missing CIKs filled from tickers, 10 by hand (HAND_CIK; CRSP company names in s65a match all 10).
  s65a_p_crsp_member.py (.venv-wrds) -> data/raw/wrds/p_member.csv: CIK -> comp.company GVKEY -> ccmxpf_lnkhist PERMNO on
  day 0 -> dsp500list_v2. 331/337 linked; 249 members. Fallback list disagreed on 6 rows (ticker changes), CRSP wins.
  CRSP: Las Vegas Sands not a member on 2019-03-01, so the Adelson story fails rule 2 if its first disclosure was 2019.
  Hand screen of all 74 core-related stories -> data/interim/p_screen_decisions.csv (cand_id keyed, 133 rows):
  keep 48, verify 41, same_event 29, drop 9, ask 6. Drops: former leaders who died long after leaving (Philip Morris x2,
  KCS x2), Citrix Templeton (family reasons, no tragedy), Lilly 2016 planned retirement, two later mentions.
  Open: source checks for the 36 'verify' first disclosures (dates from memory or 8-K lag), two-source rule for all,
  extended-leader stories (~117, mostly directors), rulings R1-R4, coder 2 packets, lock.

### 2026-12-18: Phase 6 rulings R1-R4 (user: "Accept all as recommended")
  R1 new story after return to full duty; R2 family diagnosis not FAMILY (Akerson dropped); R3 Gorsky dropped;
  R4 Blake Nordstrom core (ceo). p_screen_decisions.csv now has no 'ask' rows. In play: 66 first disclosures, 62 core;
  28 keep, 38 verify.

### 2026-12-18: Step 6.2 source check of the 43 'verify' rows
  Web search (headlines/metadata, company releases) + local EDGAR index acceptance times + one CRSP query
  (LVS in dsp500list_v2 from 2019-10-03). All 43 resolved; decisions file gained date_basis, source_1, source_2 and
  hand rows PH01-PH05 (earlier first disclosures found; Murdoch second firm). No 'verify' rows left.
  Dropped: LVS Adelson (rule 2), Loews Tisch (rule 3), Altria Willard (COVID boundary), Travelers PW029.
  In play: 65 first disclosures, 60 core. 27 still need a second source (two-source rule, §7.6).
  Note: PH rows are not in p_candidates_raw.csv (route PH = found during the source check); the lock script must add them.

### 2026-12-18: Step 6.2 second sources (§7.6)
  27 first disclosures lacked source_2; 26 resolved by web search (headlines/metadata). Left single-source: IPG Gapontsev.
  New hand row PH06 (Accenture colon cancer 2016-07-06); ACN Jan 2019 row -> EXIT. Day 0 moved: H&P 2012-01-10, Gannett 2009-06-15.
  Open: Signet June 2017 possible earlier signal [VERIFY].

### 2026-12-18: Step 6.2 extended-leader screen (first pass)
  117 rows -> decisions PS75+ (keep 49, verify 56, drop 12, same_event 1) + PH07, PH08.
  Brotman (Costco) and Horton (D.R. Horton) were chairmen at death -> core (P3 tagged all founders extended; others checked by memory only).
  Rulings E1-E3 proposed, not yet confirmed. 55 verify rows need a date/source check before lock.

### 2026-12-18: rulings E1-E3 accepted by user; decision notes marked.

### 2026-12-18: extended source check + §7.6 audit (step 6.2)
  56 extended verify rows settled (keep/drop, day0_hand, date_basis, two sources). New PH09 (Allstate Ferguson), PH10 (Lockheed Evans 2019-09-16).
  §7.6 audit: 41 kept first disclosures had no source_2 -> 19 sourced, 22 dropped (rule 5), incl. core IPG Gapontsev.
  Core fixes: United s2 CBS Chicago 2015-10-16; Atmos s2 RTTNews 2019-08-07; WM Reum -> chair (core).
  Now: 124 FD keeps (62 core: ILLNESS 34, MEDLEAVE 14, DEATH 14; 62 extended). 0 verify left. Backups in scratchpad (bak3, bak4).
  Soft [VERIFY] flags (one source's exact date) on 23 kept FD rows: Hess 493419, ADI 006281-13, PG03, PR13, Gen 849399-25, PR07, 344635,
  Estee Lauder, FirstEnergy, Constellation Ferguson, Comerica Fisher, McDonald's Stone, Honeywell Paz, PW051, PW066, PW068, PW005,
  Invesco, PPL Symons, Truist, PW041, PW002, PH09.

### 2026-12-18: coder 2 blind check (s66_p_coder2.py)
  coder 1 file sha256 before reading coder 2: 8bb68176b97345c5c9f4111ef0b9be6cfe86d790a2ca63ed011fc6ee418d4556
  123 packets (headlines from source URLs/titles, Gentry text, 8-K Item 5.02 sentences; overrides in coding/p_coder2/headline_overrides.csv).
  claude -p Sonnet 5.5, one call each, 0 invalid. Probe: CLI adds account e-mail + env lines, no project content.
  Type agreement 0.933, kappa 0.895 (4 UNCLEAR excluded); gone_day0 agreement 0.959, kappa 0.909; conduct flags 0.
  14 disagreements -> coding/p_coder2/settlement_proposal.csv (3 coder-2 wins, 8 coder-1 holds, 3 user rulings: Jobs 2009, death by violence x2).
  Also: ITW PH03 dropped (rule 5; Daily Herald link resolves to an unrelated 2012 article) -> ITW story drops; core 61.
  Lock dry run (s67_p_lock.py, CRSP membership on final day 0 via s65a --input): all checks pass; draft file deleted until settlement.

### 2026-12-19: settlement accepted, list locked (s67_p_lock.py)
  User: "Accept and lock". Applied: Constellation Brands exit 0; Intel, Union Pacific -> ILLNESS; PR01 (Jobs Jan 5 letter) drop;
  Jobs Jan 14 leave -> FIRST_DISCLOSURE, day0 2009-01-15, s2 techcrunch 2009/01/14. Backup: scratchpad p_screen_decisions.bak5.csv.
  CRSP membership on final day 0 (p_member_lock.csv): 158/158 members. Lock checks all pass.
  data/shock_list_locked.csv: 158 rows, 123 FD (core 61, ext 62), sha256 f1ec5d7b1c87fcb54ac6931d87f2624d38897fed7317f228250ea997f7e6096d
  p_screen_decisions.csv at lock: 5a5db4a0bf1f7e98566e6bdd69fd18b235111b7640608921fb9e164a263176ff

### 2026-12-19: Phase 6 steps 6.3-6.5 (prices, flags, placebo, CARs, unseal, write-up)
  s47 --shock: 108 PERMNOs. s68_p_flags: core FD clean 47 / flagged 14; 34 FD 8-Ks hand-checked (HAND, s68).
  s48 --placebo --shock: means ~0, -2% injection recovered. s49 --validate 1000 --shock: KP size 0.046, power 0.992.
  s48 --real --shock: 156/158 CARs (rule 6: Constellation Energy Ferguson director, PW068 Weissmann);
    car_shock b71db3b5fb505a96cfab0894fdb1757c5ac16533671583808c7e20300c7ef940, ar_shock 987b5e8c60b1d04e2d83bf5174dc450c6fbdb3950bc1f1a655288e4207e306cd
  s69 (run once): S1 -0.54% p=0.250 | S2 -0.08pp p=0.898 | S3 +0.66pp p=0.442 | Holm .751/.898/.884
  Draft: s59 (T9), s60 166 checks pass, s61 docx re-exported. Not rendered to PDF (no LibreOffice here).

## 2026-12-19 — accidental re-download (GitHub preparation)
- While moving the EDGAR contact email out of the code, importing `s23_leader_roster.py` (no main guard) re-ran it. It re-downloaded `data/raw/wikidata/leaders_batch_000.json` from live Wikidata (sha256 f5595ab3402d…, 27,772 bytes → 82ca20ee3682…, 29,255 bytes) and failed on the next batch, before writing `data/interim/leader_roster.csv`. The roster and all later outputs are unchanged and were built from the original batch; that original is not recoverable here (no backup mounted).
