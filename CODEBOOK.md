# Codebook — Leader Personal Conduct and S&P 500 Stock Prices

**Version:** 0.5 (draft; §1.3 and §12.1 added 2026-12-18)
**Status:** for review. Nothing in this document has been applied to data yet.
**Rule:** this file is frozen before any abnormal returns are computed. Later changes are logged in §14 with a date and reason.

Items marked **[VERIFY]** are not yet confirmed from a source. Items marked **[DECISION]** are waiting on a choice.

---

## 0. Main aim

**Measure how news about the personal conduct of a CEO or founder of an S&P 500 firm affects the firm's stock price, and how much of that effect is attention/emotion rather than fundamentals.**

Everything else in this codebook serves that aim. Ordinary CEO departures are collected only as a comparison group.

---

## 1. Samples and scope

| Sample | Role | Content |
|---|---|---|
| **Conduct sample (C)** | Primary | Personal-conduct events involving the leader of an S&P 500 firm, whether or not the leader leaves |
| **Comparison sample (T)** | Benchmark | Ordinary CEO departures at S&P 500 firms, 2005–2023, from the Gentry database (codes 1, 2, 3, 5, 6) |
| **Personal-shock sample (P)** | Contrast (Phase 6, since 2026-12-18) | Health, death, violence and family events of a leader, with no blame attached (§1.3). Tests S1–S3 (§12.1). |

### 1.1 Conduct types in scope (`conduct_type`)

| Code | Type | Includes |
|---|---|---|
| `REL` | Undisclosed relationship | Relationship with an employee, contractor or subordinate in breach of company policy |
| `AFFAIR` | Affair / private relationship | Extramarital or private relationship becoming public, no policy breach reported |
| `HARASS` | Harassment / abuse | Sexual harassment, assault, bullying, workplace abuse allegations against the leader personally |
| `POLICY` | Other policy violation | Expense abuse, misuse of company assets for personal benefit, lying to the board about personal matters |
| `CRIME` | Crime / arrest | Arrest, criminal charge or criminal investigation of the leader for personal (non-business) conduct, e.g. DUI, assault |
| `SUBST` | Substance use | Reported drug or alcohol abuse, incl. publicly visible use |
| `VIRAL` | Viral embarrassing incident | The leader's own personal behaviour (a video, photo, remark, interview moment, or meme) that spreads widely and is mocked or criticised |

**Unspecified conduct:** when the firm or credible reports say the leader left or was investigated over personal conduct or a violation of company policy, but the conduct itself is never disclosed (e.g. "investigation related to corporate policies", not related to financial reporting), the event is included with `conduct_type = POLICY`, `conduct_unspecified = 1`, `severity = 2` and `credibility` from the sources. A departure whose reason is simply not given does **not** qualify; there must be an explicit statement or credible report that conduct or a policy breach was the issue.

**Boundary of `VIRAL`:** it must be about the leader's personal behaviour. Viral content about the firm's products, earnings or strategy is out of scope. **Since v0.3, political or offensive posts, remarks and feuds by the leader are in scope** (e.g. Musk endorsing an antisemitic post, 2023) and get `political = 1`, so they can be separated in robustness checks. **Trivial memes are in scope too** (e.g. Zuckerberg's surfboard video): they are coded `severity = 1`.

### 1.2 Out of scope

- Business misconduct (accounting fraud, product safety, data breaches, antitrust).
- Legal or regulatory action about the leader's **business** conduct (e.g. securities-law charges about company statements).
- The leader's personal finances (share sales, pledging, divorce affecting control).
- Health and death in the conduct sample. They belong to the personal-shock sample (§1.3). Health and death departures also stay in the locked comparison sample (Gentry codes 1 and 2).

### 1.3 Personal shocks (Phase 6; written 2026-12-18 before any collection, locked the same day: hash in §14)

Events that happen **to** the leader rather than events of the leader's own conduct. They are widely covered and carry sympathy or shock rather than blame, so they are the contrast to the conduct sample: similar leaders and attention, no misconduct. Price reactions here mix sympathy with key-person and succession risk, so the comparison with conduct events must be read with that in mind. Phase 6 approved by the user 2026-12-18 (PHASE6_PLAN.md, all four recommended decisions).

| Code | Type | Includes |
|---|---|---|
| `ILLNESS` | Serious illness disclosed | A named diagnosis that is life-threatening or needs treatment that takes the leader away from work (e.g. cancer, heart disease, stroke) |
| `MEDLEAVE` | Medical leave or hospitalisation | Medical leave, surgery or hospitalisation with no diagnosis disclosed, or before one is |
| `DEATH` | Death in office | Death of a serving leader, from any cause |
| `VIOLENCE` | Violence against the leader | Attack, shooting, kidnapping or a credible threat against the leader personally |
| `FAMILY` | Family tragedy | Sudden death or serious harm to the leader's spouse, partner or child |

**Boundaries.**
- A departure "for health reasons" counts as `ILLNESS` (with `exit_same_day = 1`) even without a named diagnosis. "Personal reasons" or "family reasons" alone does not qualify.
- COVID-19 counts only with hospitalisation. A positive test or mild case is out.
- A shock tied to the leader's own conduct (e.g. an overdose after reported drug use, an arrest-related injury) belongs to the conduct sample, not here.
- Violence against the leader's firm or staff in general, or against a unit head only, follows the leader-role rules of §2 (a unit head is an extended leader).

**Leaders, period and universe:** as §2 and §3. Core leaders form the headline sample; extended leaders enter only the pooled robustness runs. The period is 2005-01-03 to 2025-12-31, the same freeze as the conduct sample.

**Stages** (`stage`, one `story_id` per shock story):

| `stage` | Meaning |
|---|---|
| `FIRST_DISCLOSURE` | First credible public report of the shock. A sudden death is a first disclosure of type `DEATH`. |
| `UPDATE` | New diagnosis, worsening, recovery or return to work |
| `EXIT` | The leader leaves the role because of the shock, or dies after an earlier disclosure |

Only `FIRST_DISCLOSURE` events enter S1–S3. Other stages are descriptive.

**Dating, inclusion and flags:** §7 and §8 apply unchanged: the date rules, `time_known`, the two-source rule, rules 1–6, the contamination flags 4a–4c (a conduct-sample event of the same firm within ±2 trading days counts as another sample event), and `macro_day0`. The clean sample is defined as in §8.

**Discovery routes** (`disc_p_*` flags as 0/1, all routes recorded):

| Route | Source | Finds |
|---|---|---|
| **P1 Gentry** | Gentry codes 1 (death) and 2 (illness): 34 S&P 500 CEO exits since 2005, each traced back to its first disclosure | Deaths and illness exits |
| **P2 8-K rescan** | Keyword scan of the stored Item 5.02 texts (`data/raw/edgar/text_5_02`, 2005–2025). Terms fixed now: "passed away", "died", "death", "medical leave", "leave of absence", "health reasons", "health issue", "medical condition", "diagnosed", "cancer", "illness", "surgery", "hospitalized", "hospitalised", "heart attack", "stroke", "treatment". Hits reviewed by hand. | Exits, leaves and deaths disclosed in an 8-K |
| **P3 Wikidata** | People whose date of death falls while they hold a CEO, chair or founder role at an S&P 500 firm **[VERIFY coverage]** | Deaths in office |
| **P4 News** | Not run (decision 2: BigQuery cap) | — |
| **P5 Recall** | Cases named from memory; flagged as for D5 | Famous cases |

Known gap: illnesses, leaves, violence and family events where the leader stays and no Item 5.02 filing is made are found only by recall. This is reported as a limit.

**Coding** (decision 4). The variables are factual, so there is no severity scale and no full packet round:
- At screening, Claude records `shock_type`, `stage`, `exit_same_day` (the leader's exit or death is part of the same disclosure) and `leader_role` from the sources.
- Coder 2 (`claude-sonnet-5-5`, as in §10.3) codes `shock_type` and `exit_same_day` once from a blinded headline packet (the §10.1 packet builder).
- The user settles every disagreement. κ is reported.
- `gone_day0` = 1 if `shock_type = DEATH` or `exit_same_day = 1`.
- `leader_outcome` (departed, stayed or open, as in §5) is recorded after the fact and never used for dating or coding.
- `founder_ceo` and `ln_mktcap` are built as for the conduct sample.

**Overlap with the other samples.**
- The 34 Gentry death and illness exits stay in the locked comparison list. H5 is unchanged. A shock event dated on the same announcement gets `in_comparison = 1`.
- No event can be in both the conduct and the shock samples.

**Files:**
- `data/event_log_shock.csv`
- `data/shock_list_locked.csv` (hash in §14 before any return)
- `data/sealed/car_shock.parquet`

---

## 2. Unit of observation

**One observation = one firm × one event date.**

- **Leader:** the person whose conduct is reported, recorded in `leader_role`:
  - **Core leaders:** `ceo`, `chair` (incl. executive chair), `founder_in_role` (a founder who is CEO, chair or a director at the time). The primary regression uses core leaders only.
  - **Extended leaders (since v0.3):** `founder_no_role` (a founder with no Microsoft-style formal role at the time, e.g. Bill Gates 2020–2026), `director` (a board member, e.g. Edsel Ford II), `family_heir` (a founding-family member in a senior role, e.g. Tyson Foods' CFO John R. Tyson), `executive` (another named senior officer: CFO, COO, president, CEO-designate, general counsel, chief commercial officer, e.g. Eli Lilly CFO 2021), `unit_ceo` (CEO or head of a major subsidiary or division, e.g. NBCUniversal 2023). They are kept in the conduct sample and analysed in pooled models with a `leader_role` term and in robustness checks.
- **Stories and stages:** one conduct story usually produces several dated events. All share a `story_id`. Each event gets a `stage`:

| `stage` | Meaning |
|---|---|
| `FIRST_REPORT` | First credible public report of the conduct |
| `ESCALATION` | New allegations, new evidence, or new victims reported |
| `INVESTIGATION` | Board or outside investigation announced |
| `LEGAL` | Lawsuit filed, arrest, charge, settlement |
| `OUTCOME_DEPART` | Leader leaves, is fired, or gives up the role |
| `OUTCOME_STAY` | Board backs the leader, investigation closes, charges dropped |

- `FIRST_REPORT` events are the main test events. Later stages are analysed separately.
- If a story touches two S&P 500 firms on the same day, that is two firm-events with one `story_id` (`natural_experiment = 1`).
- **Comparison sample:** each departure announcement is one event.

---

## 3. Universe and period

- **Period:** event date on or after **2005-01-03**. Item 5.02 took effect on 2004-08-23 (SEC Release 33-8400, verified), so 8-K coverage is complete from 2005.
- **Firm:** S&P 500 member on the event date.
  - Primary source: CRSP `dsp500list` (WRDS).
  - Fallback: `fja05680/sp500` constituent history (GitHub), with every match checked by hand.
- **Security:** common stock; for dual-class firms, the most liquid class (`security_note`).
- **Data depth by era:** news tone and Wikipedia pageviews exist only from 2015 (GDELT) and 2015-07 (pageviews). Pre-2015 events stay in the return analysis but are excluded from attention analyses (§12).

---

## 4. Event discovery

Every candidate records **all** routes that found it (`disc_gentry`, `disc_news`, `disc_8k`, `disc_wiki`, `disc_recall` as 0/1). This lets each result be checked for dependence on how events were found.

| Route | Source | Period | Finds |
|---|---|---|---|
| **D1 Gentry** | Gentry et al. database, code 4 (dismissed for legal/behavioural/policy reasons) | 2005–2023 | Conduct that ended in dismissal. Each case is traced back to its first report. |
| **D2 News search** | Leader names × conduct terms in GDELT (2015+), NYT Archive API and Guardian Open Platform (all years). Headlines, dates and metadata only. | All | Conduct where the leader stayed; fizzled investigations; lawsuits |
| **D3 8-K wording** | 8-K Item 5.02 filings mentioning e.g. "violation of company policy", "code of conduct", "relationship", "personal conduct" | All, mainly 2024+ | Conduct dismissals Gentry does not cover |
| **D4 Attention spikes** | Daily Wikipedia pageviews of each leader's article; days with views ≥ 5 SD above the trailing 90-day mean are reviewed for a conduct cause | 2015-07+ | Viral incidents and memes; stories with little press |
| **D5 Recall** | Candidates named from memory (e.g. the list in the project brief) | All | Famous cases. Any case found **only** by D5 is flagged; it signals a gap in D1–D4. |

**Leader roster** (needed for D2 and D4): CEO names by firm and date from ExecuComp (WRDS); fallback Gentry names plus Wikidata (CEO and founder properties with dates) **[VERIFY coverage]**.

**Selection-on-attention warning:** D4 finds events *because* attention spiked. Any test of whether attention explains returns (H3) is run with and without D4-only events.

---

## 5. Coding variables (conduct sample)

| Variable | Values | Definition |
|---|---|---|
| `conduct_type` | §1.1 codes | Primary type; `conduct_type_2` if a second applies |
| `conduct_unspecified` | 0/1 | 1 if the conduct was never publicly described (§1.1); type then set to `POLICY` |
| `severity` | 1–4 | Highest formal status reported **as of this event**: 1 = embarrassing only, no rule broken; 2 = company-policy violation; 3 = civil allegation or lawsuit; 4 = criminal allegation, arrest or charge |
| `stage` | §2 | |
| `credibility` | `named` / `documented` / `anonymous` | Named sources, documents/video, or anonymous sources only |
| `firm_response` | `deny` / `acknowledge` / `investigate` / `none` | Firm's response as of the event date |
| `leader_outcome` | `departed` / `stayed` / `open` | Final outcome of the story, recorded after the fact; **never** used to code or date the first report |
| `days_to_outcome` | int | Trading days from `FIRST_REPORT` to `OUTCOME_*` |
| `repeat_conduct` | 0/1 | Leader had an earlier conduct story in the sample |
| `founder_ceo` | 0/1 | Leader is a founder or co-founder |
| `ceo_chair` | 0/1 | Leader also chairs the board |
| `ceo_media_share` | z-score | Share of firm news articles in days [−365, −30] that name the leader; standardized within source and year |
| `ceo_tenure_yrs`, `ceo_age` | float | At event date |
| `ln_mktcap` | float | Log market cap on day −30 |

**Comparison sample variables:** `event_type`, `dep_reason` (Gentry code kept as given), `forced` (Parrino rule below), `planned`, `successor_named`, `successor_origin`, `founder_ceo`, `ceo_media_share`, `ln_mktcap`.

**Forced vs voluntary (comparison sample)** follows Parrino (1997, *JFE* 46: 165–197) as described in Jenter & Lewellen's appendix (verified):
1. Forced if the press reports the CEO was forced out, fired, ousted, or left over policy differences or pressure.
2. Otherwise, if CEO age < 60: forced if the stated reason is not death, poor health or another position, or if a retirement was not announced at least 6 months ahead.
3. A step-2 case goes back to voluntary if the press convincingly explains the exit by personal or business reasons unrelated to the firm.

Limitation: the rule almost never codes a CEO aged 60+ as forced. Robustness uses the Gentry dismissal dummy (codes 3–4).

**Planned:** departure announced ≥ 6 months before it takes effect, or under a previously disclosed succession plan.

---

## 6. Tier

| Tier | Rule | Example |
|---|---|---|
| **Core** | Conduct is personal; no business news in the same report or within ±2 trading days | CEO arrested for DUI |
| **Adjacent** | Personal conduct entangled with the business: the conduct is part of a wider firm problem, or the firm itself faces claims for it | CEO harassment allegations alongside lawsuits against the firm over workplace culture |
| **Excluded** | Story is mainly business misconduct (§1.2) | Accounting fraud with the CEO named |

Core and adjacent are analysed separately, never pooled.

**Since 2026-12-11 (clarification):** tier is decided by entanglement only. "No business news … within ±2 trading days" in the core rule is superseded by the v0.4 flags: business news within ±2 sets rules 4a–4c and removes the event from the clean sample, not from the core tier. Adjacent = the firm faces claims over the conduct, the conduct is part of a wider firm crisis, or it is about the firm's own business, policy or products. Headline H1 sample = core tier ∩ clean.

---

## 7. Event date rules

1. **Event date = first credible public report** of that stage.
   - Credible = a named mainstream outlet, a regulator or court record, a company statement, or original documentation (video, filing). An anonymous social media post alone is not credible until mainstream coverage picks it up.
2. **Timing:** report after 16:00 ET → next trading day; weekend or holiday → next trading day; before 09:30 ET or during trading → same day.
3. **`VIRAL` events:** date = the earlier of (a) first mainstream coverage of the incident, or (b) the pageview spike day. If attention builds over more than 2 trading days with no clear peak, the event fails rule 3 in §8.
4. **Unknown time of day:** `time_known = 0`; reported in [−1, +1] only for the speed analysis.
5. **`info_type`:** `leak_media` / `company_announcement` / `self_disclosure` / `regulator_court` / `social_media`.
6. **Two-source rule:** `source_1` and `source_2` independently confirm the date and nature.
7. **Resolution status (`resolution`):** `resolved` at announcement / `open`.

---

## 8. Inclusion and exclusion

| # | Rule | Operational test | If it fails |
|---|---|---|---|
| 1 | In sample period | Event date ≥ 2005-01-03 | Drop |
| 2 | S&P 500 member on event date | §3 | Drop |
| 3 | Clear event date | §7 resolves to one trading day | Drop |
| 4a | No own earnings within ±2 trading days | 8-K Item 2.02 date, or Compustat `rdq` | Flag `earn_pm2 = 1`; keep; not in clean sample |
| 4b | No other material firm news within ±2 | 8-K Items 1.01, 2.01, 4.02 (`firmnews_pm2`); Items 7.01/8.01 checked by hand for business news (`firmnews_check`); another sample event of the same firm within ±2 (`near_same_firm_pm2`) | Flag; keep; not in clean sample (log reason) |
| 4c | Not in a named crisis period | 2008-09-15 to 2009-03-31; 2020-02-24 to 2020-04-30 | Flag `crisis = 1`; keep; not in clean sample |
| 4d | Scheduled macro release on day 0 | FOMC decision, CPI or Employment Situation on day 0 | Flag `macro_day0 = 1`; keep; in clean sample; excluded in robustness |
| 5 | Two independent sources | §7.6 | Drop |
| 6 | Price data | ≥ 120 valid returns in estimation window, complete returns [−1, +20] | Drop |

**Samples (since v0.4).** Rules 1–3, 5 and 6 still drop events. Rules 4a–4c flag events instead of dropping them.
- **Clean sample (headline results):** events with no 4a, 4b or 4c flag. A `firmnews_check` filing counts as a flag only if the hand check finds business news.
- **All-events sample (main robustness check):** every event that passes rules 1–3, 5 and 6, flags included. Every results table reports both samples side by side.
- **Further robustness:** drop `macro_day0 = 1`; drop `time_known = 0` (as in §7.4).

Rule 4d uses a day-0 flag because FOMC, CPI and jobs releases cover about 30 days a year; a ±2-day exclusion would drop more than half of all trading days, and the market model already removes market-wide moves.

Known gap in 4b: firm news released only as a press release (e.g. Tesla's quarterly delivery figures) has no 8-K, so the EDGAR test misses it. It is checked by hand for firms with several events.

**How the flags are computed (step 2.7, `src/s41_contamination_flags.py`, since 2026-11-13).**
- Every 8-K is dated with the §7.2 rule from its EDGAR acceptance time (UTC → ET); windows count XNYS trading days.
- The event's own 8-K (events dated from an 8-K) is never counted as other news.
- 4b, 8-Ks: Items 1.01, 2.01 or 4.02 without Item 5.02 count as business news unless a hand check says otherwise (e.g. an employee stock plan filed under 1.01). Items 7.01/8.01, and 1.01/2.01/4.02 filed together with 5.02, count only after a hand check. Hand-check rule: **business news** = new information on operations, earnings or guidance, sales, capital actions other than routine straight debt, legal or accounting problems, M&A, investor days; **not** = the same conduct story, or routine administration (bylaws, annual-meeting dates, regular dividends, board appointments, LIBOR notices, daily buyback reports, credit-facility renewals).
- 4b, other sources: news without an 8-K (10-K/10-Q, press-release-only items) is recorded by hand. Firms with 4 or more in-scope events get this check before their events can enter the clean sample.
- 4d: `macro_day0` combines the sources switched on in `MACRO_ON` (s41). **Currently on: scheduled FOMC decisions only** (last day of each meeting, from federalreserve.gov). Off: unscheduled FOMC meetings, calls and notation votes (still recorded in `fomc_other_day0`), CPI and Employment Situation. CPI/jobs stay off until a date source is chosen (bls.gov blocks automated access; FRED API or BLS pages saved by hand); switching a source on without its dates stops the script. Limitation while off: CPI and jobs-report days are not flagged.
- `clean` is left empty while a hand check is pending or the ±2 window runs past the latest filings fetched.

---

## 9. Overlapping events

- **Events of the same firm within 20 trading days** (stages of one case, or separate cases such as Musk's 2025 acts): both kept; the earlier event is used for [−1, +1] and [0, +5] only (`truncated_20 = 1`). Within ±2 trading days, both also get `near_same_firm_pm2 = 1` (rule 4b).
- **Repeat firms and leaders:** all events kept; standard errors clustered by firm. Robustness: (1) 3 earliest events per firm; (2) leave-one-firm-out.
- **Estimation window:** each other sample event of the same firm has its own [−1, +20] window dropped from [−250, −30] (120-day minimum still applies; range fixed 2026-11-25).

---

## 10. Blind coding

Conduct news is negative by construction, so **severity** (§5), not valence, is the key judgement. `OUTCOME_STAY` stages are coded `relieving`; all other stages `adverse`.

**Procedure:**
1. **Packet** per event: up to six headlines of the coverage on day 0 (and up to 3 days before), plus the conduct sentences of the firm's 8-K where one was filed (since v0.4: headlines only, no article paragraphs, because article text is not used under the project's terms-of-service rule). Built by `src/s42_packets.py`.
   - Firm, ticker, brand, leader and other identifying names and dates replaced with `[COMPANY]`, `[LEADER]`, `[PERSON]`, `[OTHER COMPANY]`, `[DATE]`.
   - Any headline or sentence about stock price or market reaction removed; off-topic headlines from the same news story dropped.
   - Packets are shuffled (fixed seed) so their order does not reveal dates; `coding/packet_key.csv` links packets to events and is never shown to coder 2.
2. **Coder 1 (you)** codes `conduct_type`, `severity` and `credibility` for every conduct event, before seeing any returns.
3. **Coder 2** codes the same packets independently: Claude (`claude-sonnet-5-5`, pinned) via Claude Code headless mode under the user's own login, no API key (`src/s43_coder2.py`, prompt `coding/coder2_prompt_v1.md`). Each call runs in an empty folder with no tools, settings, MCP servers or saved session, and a fixed system prompt. Each packet is coded twice in separate calls (stability check). Answers are sealed in `coding/coder2/` until coder 1's coding is locked. Backup if recognition is high: a local open-weights model (Ollama).
4. **Recognition check:** coder 2 is also asked to guess the company. If it often guesses correctly, the packet is not blind (it may recall the price move), and this is reported.
5. **Agreement:** Cohen's κ (quadratic-weighted κ for severity), coder 1 vs coder 2 run 1; run 2 gives coder 2's stability (`src/s44_agreement.py`). Disagreements adjudicated by coder 1, reason logged, both original codes kept.
6. **Locking:** coded columns are frozen (file hash in §14) before any CAR is computed.

**Adjudication rules** (added 2026-11-25, after κ and before any CAR; they settle readings of §1.1 and §5 on which the two coders split, and apply to every packet, not only to disagreements):
- **A1 `credibility`:** the strongest source shown for the conduct claim; `documented` > `named` > `anonymous`.
  - `documented`: a company filing excerpt; a lawsuit or court document; emails, memos, photos or video; or the leader's own public words that are the conduct or admit it (remark, post, interview, apology, admission). A denial by the leader is not documentation.
  - `named`: the firm says it; a public firm action with a stated reason (fires, ousts, demotes, sues); an official action (arrest, charge); a named accuser or critic (`[PERSON]` counts as named).
  - `anonymous`: only unattributed reports ("report", "source", "said to", "reportedly"), unnamed accusers, or no source shown. An outlet's name alone does not make a source named.
- **A2 `firm_response`:** only the firm's statements or actions (company, board, spokesperson, another executive speaking for it). The leader's own statements, denials, apologies, leave or resignation are not a firm response. An outcome beats a process: `acknowledge` (the firm confirms the conduct, reports a finding, fires, ousts, demotes or forces out the leader over it, or publicly rebukes it) or `deny` (the firm disputes it, or says its probe did not support it) beats `investigate` (reviewing, no outcome shown). A bare departure the firm does not link to conduct is `none`.
- **A3 `conduct_type_2`:** only for a second, distinct act, or a type the packet reports separately (e.g. hiding relationships from the board = `POLICY` next to `REL`). Not for a re-description of the same act (a relationship with a subordinate is `REL`, not also `AFFAIR`) or a consequence of it (being fired over a remark raises severity; it is not a second `POLICY` type).
- **A4 main type when two apply:** the type the firm states as the cause; otherwise the more severe.
- **A5 `severity` counts allegations at each level:** an accuser's allegation of sexual harassment, misconduct or abuse is 3 (civil allegation) without a filed suit; 4 only if the packet reports a criminal allegation, police, arrest or charge; an open firm investigation of the leader's conduct is 2; nothing formal is 1, however much criticism.
- **A6:** §1.1 applies as written: `conduct_unspecified = 1` means `POLICY` and severity 2; conduct described in the packet, even briefly, means 0.

Adjudication by Claude (Opus 5.5) at coder 1's request, applying A1–A6; rows the rules do not settle are marked `judgement` for coder 1's review (`src/s45_adjudicate.py`). Claude is the same model family as coder 2, so the share of rows settled each way is reported.

**Tone scoring** of news text (for H3): Loughran–McDonald dictionary, with FinBERT as robustness. Both run locally, no API key needed.

---

## 11. Abnormal returns and tests (built in Phase 3)

- **Models:** market model on the CRSP value-weighted index (primary); Fama–French 3-factor (robustness).
- **Estimation window:** [−250, −30] trading days, minimum 120 valid returns.
- **CAR windows:** [−1, +1], [0, +5], [0, +20]; derived [+2, +20] for reversal.
- **Tests:**
  - Patell (1976)
  - BMP (Boehmer, Musumeci & Poulsen 1991) for event-induced variance
  - Kolari & Pynnönen (2010, *RFS* 23(11): 3996–4025) adjusted BMP for events clustered on dates (verified; R `EventStudy` implementation to be checked against the paper)
  - Corrado rank test or sign test as a non-parametric check.
- **As built (`src/s49_tests.py`, 2026-12-11):** Patell; BMP; Kolari–Pynnönen in the paper's form (`kp`, the reported test) with a window-overlap variant beside it (`kp_win`: each pair's residual correlation weighted by the share of the CAR window the two events share on the calendar); multi-day Corrado rank (Campbell & Wasley 1993 form); Cowan (1992) generalized sign. All two-sided. Validated on 1,000 placebo samples at 33 and 130 events (`logs/s49_placebo_validation.*`).

---

## 12. Hypotheses (fixed before seeing returns)

| ID | Hypothesis | Test |
|---|---|---|
| H1 | **Conduct news moves price:** core-tier `FIRST_REPORT` events by core leaders (§2) have negative mean CAR[−1, +1]. | Mean CAR; BMP and Kolari–Pynnönen tests |
| H2 | **Severity:** CAR is more negative at higher severity. | Severity coefficient in the regression below |
| H3 | **Attention:** abnormal attention (news volume and Wikipedia pageviews, z-scored against the firm's own baseline) explains \|CAR\| beyond severity and firm characteristics. 2015+ only; run with and without D4-only events. | Incremental R² and attention coefficient |
| H4 | **Reversal:** when the leader stays, CAR[+2, +20] partly reverses the day [−1, +1] move (a sign of emotional overreaction); when the leader departs, it does not. | Mean CAR[+2, +20] by `leader_outcome` (descriptive, since outcome is known only later) |
| H5 | **Conduct vs ordinary exits:** conduct-driven departures (`OUTCOME_DEPART`) have a different CAR from unplanned, non-conduct departures in the comparison sample, after controls. | Difference in means and regression with a conduct dummy on the pooled departure events |
| H6 | **Leader centrality:** effects are larger for founders and leaders with high `ceo_media_share`. | Interaction terms (exploratory) |

**Primary regression** (conduct sample, core tier, `FIRST_REPORT` only, SEs clustered by firm):

```
CAR[-1,+1] = a + b1*severity + b2*founder_ceo + b3*ceo_media_share
                + b4*ln_mktcap + year FE + e
```

H3 adds the attention z-scores. All other variables enter only in exploratory models.

**Headline H1 sample (since 2026-12-11):** `include = yes`, `FIRST_REPORT`, core tier, core leader, clean (`h1_headline = 1` in the locked list). All-events, all-roles and adjacent-tier versions are reported beside it.

**Robustness for all hypotheses:** re-run excluding `conduct_unspecified = 1` events; re-run excluding `political = 1` events; re-run excluding `exit_same_day = 1` first reports (conduct and the leader's exit announced together, so CEO-change news is mixed in; H1 and the primary regression); re-run adding extended leaders (`founder_no_role`, `director`, `family_heir`, `executive`, `unit_ceo`) with `leader_role` dummies. A CEO-vs-other-executive comparison (does it matter that it is the CEO?) is reported as an exploratory test.

**Not testable in this design:** the negative-vs-positive asymmetry question from the original brief, because personal conduct has no positive counterpart. `OUTCOME_STAY` stages are reported descriptively as the closest relief events.

### 12.1 Personal-shock hypotheses (written 2026-12-18 before any shock event was collected, locked the same day: hash in §14)

**Headline shock sample:** `FIRST_DISCLOSURE`, core leader, clean, all five types. **Fallback, fixed now:** if the headline sample has fewer than 15 events with returns, the clean-or-not version (core leaders) becomes the reported sample for S1–S3, and this is stated.

| ID | Hypothesis | Test |
|---|---|---|
| S1 | **Shock news moves price:** headline shock first disclosures have a negative mean CAR[−1, +1]. | Mean CAR; Kolari–Pynnönen (reported), with BMP and the other §11 tests beside it |
| S2 | **Blame vs no blame (main contrast):** the mean CAR[−1, +1] of the H1 headline conduct sample (as locked) differs from that of the headline shock sample. | OLS of CAR on a conduct dummy over the pooled events. Reported p: wild-cluster restricted bootstrap by firm (Webb weights, 9,999 draws); CR1 t(G−1) beside it |
| S3 | **Losing the leader:** within headline shock first disclosures, the CAR is more negative when the leader is gone at disclosure (`gone_day0 = 1`) than when the leader stays. | OLS of CAR on `gone_day0`; same inference as S2 |

All tests are two-sided at the 5% level. A Holm adjustment across S1–S3 is fixed now and reported as the family result. H1–H6 and their Holm family are not changed.

**Pre-set robustness:**
- three-factor returns;
- clean or not;
- without `FAMILY` and `VIOLENCE`;
- CEO only;
- without `time_known = 0`;
- without `macro_day0 = 1`;
- at most three events per firm;
- adding extended leaders.

For S2, the conduct side follows the same change in each version: clean or not, three-factor returns, and so on.

**Before unsealing:** placebo checks on the shock firms, as in Phase 3, and a simulated power figure for S2 at the real sample sizes, both reported whatever they show.

**Exploratory only:** `UPDATE` and `EXIT` stages; types separately; S2 against the comparison sample's death and illness exits.

---

## 13. Event log columns

Files (Phase 2): `data/event_log_conduct.csv`, `data/event_log_comparison.csv`, `data/exclusions.csv`.

**Common columns:**
`event_id`, `story_id`, `permno`, `ticker`, `cik`, `gvkey`, `firm_name`, `person_name`, `leader_role`, `event_date`, `report_datetime_et`, `time_known`, `info_type`, `tier`, `resolution`, `founder_ceo`, `ceo_chair`, `ceo_tenure_yrs`, `ceo_age`, `ceo_media_share`, `ln_mktcap`, `natural_experiment`, `earnings_within2`, `other_news_within2`, `crisis_period`, `macro_day0`, `truncated_20`, `include`, `exclude_reason`, `source_1`, `source_2`, `filing_url`, `notes`

**Conduct sample adds:**
`conduct_type`, `conduct_type_2`, `conduct_unspecified`, `political`, `stage`, `exit_same_day`, `severity`, `credibility`, `firm_response`, `leader_outcome`, `days_to_outcome`, `repeat_conduct`, `direction` (`adverse` / `relieving`), `disc_gentry`, `disc_news`, `disc_8k`, `disc_wiki`, `disc_recall`, `coder1_*`, `coder2_*`, `final_*`, `adjudication_note`

**Comparison sample adds:**
`event_type`, `dep_reason_gentry`, `forced`, `forced_source`, `planned`, `successor_named`, `successor_origin`

---

## 14. Change log

| Date | Version | Change | Reason |
|---|---|---|---|
| 2026-11-11 | 0.1 | First draft, CEO-transition sample | — |
| 2026-11-11 | 0.1 | Macro rule: day-0 flag instead of ±2 exclusion | ±2 would drop over half of trading days |
| 2026-11-11 | 0.1 | Crisis periods fixed | Approved |
| 2026-11-11 | 0.1 | `ceo_centrality` = founder status + pre-event media share | Computable without WRDS |
| 2026-11-11 | 0.1 | Verified Item 5.02 date, Gentry database, Parrino rule, Kolari–Pynnönen | Source checks |
| 2026-11-11 | **0.2** | **Refocused on personal conduct.** Conduct sample is primary; CEO departures become the comparison sample. Narrow conduct scope plus viral incidents/memes. Severity replaces valence as the key coded variable. Story stages added. Discovery routes D1–D5 added, incl. Wikipedia attention spikes. Hypotheses rewritten. | User restated main aim: personal conduct of CEOs/founders and its stock-price impact |
| 2026-11-11 | 0.2 | Undisclosed-conduct exits (policy investigation, conduct never described) included as `POLICY` with `conduct_unspecified = 1`; robustness drops them | Raised by Jabil 2024 case; approved by user |
| 2026-11-12 | **0.3** | Scope widened: (1) founders with no current role, (2) political or offensive posts by leaders (`political = 1`), (3) directors and founding-family heirs in senior roles, (4) trivial memes (`severity = 1`). `leader_role` split into core and extended leaders; primary regression stays on core leaders. | User ruled all four borderline groups from the GDELT review valid |
| 2026-11-12 | 0.3 | Extended leaders also include other senior executives (`executive`) and subsidiary/division heads (`unit_ceo`) | User decision; brings back CFO/COO/unit-CEO cases the 8-K review had marked out |
| 2026-11-13 | **0.4** | §8 rules 4a–4c flag events instead of dropping them. Clean sample (no 4a–4c flag) gives the headline results; the all-events sample is the main robustness check, reported side by side. §9 overlap rule extended from stages to any two events of the same firm. Version line corrected (it still read 0.2). | User decision: keep contaminated events, flag them, run with and without; clean sample as headline. Made before any returns were computed. |
| 2026-11-13 | 0.4 | Personal-shock sample (P) added as deferred (§1.3): illness, medical leave, death in office, violence against the leader, family tragedy. Not collected or analysed yet; the analysis keeps one independent variable (conduct news). §1.2 health line updated. | User decision: add the category now, collect later |
| 2026-11-13 | 0.4 | §8: how flags 4a–4d are computed (8-K dating, own 8-K excluded, hand-check rule for business news, non-8-K news, scheduled FOMC only, CPI/jobs pending). | Operational detail for step 2.7; no change to the rules. |
| 2026-11-15 | 0.4 | 4d sources are on/off switches; FOMC on, CPI/jobs off for now. | User decision: flag FOMC as is, add CPI/jobs later. |
| 2026-11-20 | 0.4 | §10 packets are headlines (+ 8-K conduct sentences), not headline + first paragraph. | Terms-of-service rule: headlines and metadata only. User approved the packet plan. |
| 2026-11-20 | 0.4 | §10 coder 2 = Claude Sonnet 5.5 via `claude -p`, two coding runs + separate recognition call, sealed until lock. | User approved the coder-2 plan. |
| 2026-11-25 | 0.4 | **§10 step 6 lock, coder 1:** `coding/coding_sheet_coder1_coded.csv`, 145 packets, sha256 `91ac0abb3dad9636fc4f213ece5fb68c0644f1e3f85685fc139de963e80bbbc0` (file set read-only). Coder 1 confirms coding from the packets only, without seeing coder 2's answers or `packet_key.csv`. Coder 2's sealed results at lock: `coding/coder2/raw/` (435 files), sha256 of the sorted per-file sha256 list `c82fb7e036b4f6407c741480f3006432203cc4954c76b6cdfcb1043ae1228c49`. No CARs computed. | Coder 1 coding complete and validated (all values valid, packet text unchanged). |
| 2026-11-25 | 0.4 | §10 adjudication rules A1–A6 added; 116 disagreements resolved by `src/s45_adjudicate.py` (110 to coder 1's code, 6 to coder 2's, 8 marked judgement); `coding/coded_final.csv` written. No CARs computed. | User asked Claude to draft the rules and resolve the disagreements. Rules written after seeing the disagreements: reported as such. |
| 2026-11-25 | 0.4 | **§10 step 6 lock, final codes:** `coding/coded_final.csv`, 145 packets, sha256 `c84ee52a856afac2086fc6196cd7091fa7d28f4619ae1835f7b8223bda47cc9b` (file and `coding/agreement/adjudication.csv` set read-only). Coder 1 accepted rules A1–A6 as written, including A2 and A5; the 8 `judgement` rows were not reviewed one by one. No CARs computed. | User decision. |
| 2026-11-25 | 0.4 | Phase 3 plan approved ([PHASE3_PLAN.md](PHASE3_PLAN.md)): (1) real-event returns sealed until the event list is locked; pipeline tested on placebo dates first; (2) events with day 0 after CRSP's end (2025-12-31; 11 events in 2026) fail §8 rule 6 for now as `price_data_pending`, added at CRSP's next annual update; no non-CRSP price source; (3) §9 estimation-window cleaning range = each other same-firm event's [−1, +20]; (4) if CRSP's value-weighted index is not available in the CIZ tables through 2025, the S&P 500 composite return from CRSP is the market index (recorded here if used). | User approved the plan as drafted. No returns computed. |
| 2026-11-25 | 0.4 | §7.6 operational window: `source_2` must be dated within [day0−3, day0+1] (next-day coverage confirms a report whose time of day is unknown); events with a single outlet for days fail §8 rule 5 (E016, E035, E156 dropped). | User decisions in step 3.0a; no returns seen. |
| 2026-11-26 | 0.4 | §8 rule 4b, non-8-K news for firms with ≥4 events: counts only 8-K-type categories (§8 hand-check rule), from the firm's own releases **and** company news on major wires (Reuters, Bloomberg, WSJ, CNBC, AP); large product recalls count as regulatory news. Applied to 41 events: 20 flagged, 21 clean (`s41` OTHER_NEWS / PR_NONE). | User decisions in step 3.0c; no returns seen. |
| 2026-12-11 | 0.4 | **Step 3.0 stage check.** Later-stage events dated as first reports are restaged and keep their locked codes; the earlier first report is not added (as Wexner E086): E052 → `OUTCOME_STAY` (suits dropped), E154 and E164 → `ESCALATION`, E168 → `OUTCOME_DEPART`. Gates 2020: E092 → `OUTCOME_DEPART` (board exit before any public report), E103 (WSJ 2021-05-16) → `FIRST_REPORT`. E121 → `LEGAL` (lawsuit filed). New `exit_same_day` (0/1, first reports only): first report and the leader's exit announced together; a leave or suspension is 0. 35 of 122 in-scope first reports; H1 also run without them. | User decisions in the stage check, made before any returns were computed |
| 2026-12-11 | 0.4 | §6 tier coded (first pass by Claude, accepted by user; s40 `TIER_ADJACENT`): entanglement only, business news ±2 stays in the clean flag. 34 of 142 kept in-scope events adjacent (36 listed; E035 is dropped and E019 waits on the GM membership check). Viral items about the firm's own products/campaigns (E038, E064, E162, E170) kept as adjacent rather than dropped under the §1.1 VIRAL boundary. Core first reports: 90 (58 clean). | User decisions, before any returns were computed |
| 2026-12-11 | 0.4 | Pre-lock fixes: E004 → `ESCALATION` (published investigation findings, as E030); E136 day 0 → 2023-08-11 (§7.4: first report Bloomberg 08-11, time unknown); E165 `exit_same_day = 1`. §9 overlap flags (`near_same_firm_pm2`, `truncated_20`) now count sample events only: events failing §8 rule 5 are ignored (E155 no longer truncated). 13 open report times kept on the calendar day (§7.4). H1 restricted to core leaders, as §2 implies. | User decisions, before any returns were computed |
| 2026-12-11 | 0.4 | **Event list locked:** `data/event_list_locked.csv` (`src/s46a_lock_events.py`), sha256 `f9ee1ad0e3c002ec0e7b6e4fd0ad31cfaa3342e025b867c700c0fb76cb3dc68e`. 179 rows: 142 included, 1 pending (GM E019, membership settled by CRSP in step 3.1), 36 excluded with reason. 119 included first reports, 90 core tier; headline H1 sample 34 (33 before 2026, the end of CRSP data). Any later change to inclusion, day 0, stage or tier needs a new row here with its reason and a new hash. | Step 3.0 finished; no returns computed or looked at |
| 2026-12-11 | 0.4 | **Step 3.1, CRSP link** (`src/s46_crsp_link.py`, `crsp.stocknames_v2`, common stock only): all 143 included/pending events get one PERMNO on day 0 (old tickers WLP, WFMI, YHOO, GOOG, FB, PCLN; TAP and CBS class B; News Corp E040 pinned to class A NWSA, PERMNO 13963). S&P 500 membership re-checked with `crsp.dsp500list_v2`: all 132 events before 2026 are members, no disagreement with the earlier list; 11 events in 2026 pending (CRSP ends 2025-12-31). Old GM E019 (PERMNO 12079) was a member on 2008-11-19, so `include` pending → yes. **New lock hash:** `data/event_list_locked.csv` sha256 `e36deb0e4a1013914937289ac0849f82d98581d9153cdc7b5012e006923b37d7` (143 included, 36 excluded). | Planned step 3.1 (GM settled by CRSP, as stated at the lock); no returns pulled |
| 2026-12-11 | 0.4 | **Step 3.2, prices** (`src/s47_crsp_pull.py`): market index for §11 is the CIZ CRSP value-weighted index (`crsp.inddlyseriesdata` INDNO 1000200, total return), identical to the old `crsp.dsi` vwretd (max gap 8e-6, 2004–2024) and available through 2025; the S&P 500 fallback was not needed. 132 events with CRSP data (11 in 2026 have none yet); all pass coverage: day 0 a trading day, ≥ 221 valid estimation returns, no missing return or delisting in [−1, +20]. | Planned step 3.2; only counts inspected, no event returns |
| 2026-12-11 | 0.4 | **Step 3.3, abnormal returns** (`src/s48_abnormal_returns.py`): market model and FF3 by OLS, estimation window [−250, −30] with other same-firm sample events' [−1, +20] removed (§9); CAR variance includes estimation error. Placebo first (20 × 132 random non-event dates, same firms, seeded): −2% day-0 injection recovered exactly; mean placebo CARs near 0; standardized CAR sd 1.04–1.05. Real run: 130 events with CARs, 13 truncated_20; **§8 rule 6 drops E125 and E126** (Tesla 2022, 115 valid estimation returns after §9 cleaning; neither in the headline sample, which stays 33); 11 events `price_data_pending`. Both in `data/exclusions.csv`. Sealed files: `data/sealed/car_events.parquet` sha256 `0161e70ce74ac3fe33ac726721f7e006c795cbfe791661538f83836434b74d37`, `ar_events.parquet` `b851560bc7d7dbe1ca41f2adde6550d4af0a57bf01bccf3d8d56c891641815c3`. Stock pull widened to 2003–2025 for the same 67 PERMNOs so placebo dates have data. | Planned step 3.3; real-event CARs written, not printed or looked at |
| 2026-12-11 | 0.4 | **Step 3.4, tests validated on placebo only** (1,000 samples each at 33 = headline and 130 = all events; same firms, random non-event dates). Size at 5% (H1 window CAR[−1, +1], market model, 33 events): Patell 5.6%, BMP 4.7%, KP 4.2%, rank 4.9%, sign 6.0%. Power for a −2% day-0 effect at 33 events, CAR[−1, +1]: 95–99% across tests. Known biases: Patell over-rejects slightly for [0, +5] (7–8%); KP in the paper's form is conservative when event dates are spread out (1–2% at 130 events), so `kp_win` is reported beside it; the cumulative rank test is conservative for windows of 6+ days (2–4% at 33 events). User decisions: KP paper's form is the reported test; Corrado cumulative rank kept; Kolari–Pynnönen (2011) GRANK tried and dropped (over-rejected 6.5–8.5%). | Placebo only; real-event tests not run |
| 2026-12-11 | 0.4 | **Step 3.5, H1 unsealed** (11:10, `src/s50_h1_unseal.py`; sealed hashes verified before reading; refit CARs equal the sealed ones). Headline sample (33 events, 27 firms), market model, CAR[−1, +1]: mean −0.62%, median −0.50%, 61% negative; BMP t −1.51 (p 0.140), KP t −1.41 (p 0.169), two-sided; firm-clustered 95% interval −1.54% to +0.30%. **H1 not supported in the headline sample at 5%.** Broader first-report samples are negative and significant: core tier incl. not-clean −1.57% (n 55, BMP p 0.002, KP p 0.019); core tier all roles clean −1.03% (n 57, p 0.002 / 0.004); all first reports −1.21% (n 113, p < 0.001 / 0.005). FF3 similar. Full results `logs/h1_results.csv`, `.txt`. No sample, window or test changed after unsealing. | Pre-registered H1 test, run once after both locks |
| 2026-12-11 | 0.4 | **Phase 4 plan approved** ([PHASE4_PLAN.md](PHASE4_PLAN.md)), all four recommended decisions, after H1 was unsealed: (1) primary regression keeps the §12 sample (core tier, core leaders, `FIRST_REPORT`, clean and not clean; 57 events to 2025) but replaces year FE with period dummies 2005–14 / 2015–19 / 2020–25; the year-FE and clean-only (33) versions are reported beside it; (2) `ceo_media_share` and news volume from GDELT on BigQuery only if a dry run fits the budget left, otherwise a Wikipedia pageview ratio (leader ÷ firm article, [−365, −30]) as a labelled proxy and pageviews alone for H3; models with media share run from 2015-07 (49 events), a model without it on all years; (3) H5 conduct departures = `OUTCOME_DEPART` plus `exit_same_day` CEO first reports; (4) firm-clustered t with G−1 df reported, wild-cluster bootstrap (Webb, 9,999) beside it. Variable definitions fixed in the plan before any variable is built; variable files carry no CARs. | User decision. Made after H1 returns were seen (the H2–H6 regressions use the same events): reported as such. |
| 2026-12-11 | 0.4 | **Step 4.0–4.1 first pass.** GM E019 coding packet P146 built by hand (two headlines dated 2008-11-19, UPI and ABC News; no firm, leader or date in the text), kept apart from the locked files in `coding/e019/`; coder 2 run sealed (`s43_coder2.py --packets/--raw`, 3 calls); coder 1 sheet waits for the user. Leader variables (`src/s51a_execucomp_pull.py`, `src/s51_leader_vars.py` → `data/interim/leader_vars.csv`, no CAR columns): ExecuComp matched by firm (CCM link) and surname; `founder_ceo` = founder role, Wikidata founder (full name) or ExecuComp title, with 5 hand overrides; `leader_outcome` operational rule: departed = `OUTCOME_DEPART` or `exit_same_day` in the story, else a story-linked exit; stayed = still in the role 365 days after the first report; open = under 365 days of follow-up by 2025-12-31. First pass: 125 stories, 54 stayed / 48 departed / 11 open / 12 for the user to decide; 49 stories with a founder leader. Hand check pending (`data/interim/leader_vars_check.csv`). | Plan steps 4.0–4.1. The 365-day horizon is new detail (the codebook gives none); set after returns were seen, mechanical. |
| 2026-12-11 | 0.4 | **Step 4.2 media share.** `src/s52_gdelt_media.py`: one BigQuery scan of GDELT GKG (V2Organizations, V2Persons, 2014-07-01..2025-12-31; 191 GiB, $1.17) aggregated to (day, firm, leaders named, articles) → `data/interim/gdelt_firm_daily.parquet` (also the H3 news-volume source). A firm article = a GDELT organisation equal to a firm alias (s32 normalisation); it names the leader when a GDELT person matches the leader's name pattern. `ceo_media_share` = leader articles / firm articles over calendar days [−365, −30], z-scored within period (2015-19, 2020-25) → `data/interim/media_share.csv`; 119 of 124 events from 2015-07 (5 unnamed placeholder leaders are NaN). Alias fixes: 'news' dropped for NWS; News Corp, 21st Century Fox, Limited Brands added; GDELT drops digits and some leading words from org names, so 'eli lilly', 'armour inc', 't inc', 'ao smith', 'networks inc' (F5), Harris names (LHX), 'century fox' added and those 7 firms re-counted over [day0−370, day0+5] only (98 GiB, $0.60). Shortcuts: 't inc' and 'networks inc' may catch other names; the Tyson pattern also matches John H. Tyson. BigQuery spend now $27.38 of $30. | Plan step 4.2, decision 2. Alias fixes made after the first pull's counts were seen (no returns involved). |
| 2026-12-11 | 0.4 | **Step 4.3 attention.** `src/s52b_attention.py` (s52 was taken) → `data/interim/attention.csv`, events 2015-02-18..2025-12-31 (114). Abnormal attention = (mean on trading days [−1, +1] − baseline mean) / baseline SD, baseline trading days [−250, −30]; needs ≥ 120 baseline days in the source's coverage. `news_z` from GDELT firm counts (s52; missing days = 0); `wiki_z_firm`, `wiki_z_leader` from English Wikipedia user pageviews (Wikimedia REST API, from 2015-07-01; User-Agent without personal details), each article's views = own title + all redirects (keeps views from before page moves, e.g. Facebook, Inc. → Meta Platforms). Titles: firms from Wikidata by CIK, leaders by name lookup, both checked by hand; GOOGL uses the Google article; 20 leaders have no article of their own (NaN). Values: news 113, firm pageviews 110, leader pageviews 86 of 114. Leader z is very skewed (median 2.6, max 761: low-profile leaders with near-zero baseline views). D4 never ran, so §12's "without D4-only events" does not apply. | Plan step 4.3. Definitions as in the plan; no returns used. |
| 2026-12-15 | 0.4 | **Step 4.4 method changes (user approved).** (1) H3 attention enters as z-scores of log(1 + daily views / articles) (`*_log` in `attention.csv`); the raw z of the plan is reported beside. (2) The wild-cluster restricted bootstrap p (Webb, 9,999) becomes the reported test; the firm-clustered t(G−1) sits beside (reverses decision 4's order). (3) A without-TSLA run is added for the primary and all-years H2 models, and `ceo_media_share` p-values are flagged as fragile. | Simulated-CAR check on the real designs (`src/s53a_validate.py`, `logs/s53_validation.csv`), before any regression on real CARs: raw leader z reached 761 (near-zero baseline views); clustered t rejected a true null 7–13% of the time (21% for media share), the bootstrap 4–6.5% (10% for media share); TSLA has 13 of 47 events from 2015-07 and drives the media-share slope. Decided after H1 returns were seen, before any H2–H6 result. |
| 2026-12-15 | 0.4 | **Step 4.5 H4 layout.** `src/s54_h4_reversal.py` → `logs/h4_results.csv`: FIRST_REPORT events without `truncated_20`, by `leader_outcome`: n, firms, mean CAR[−1, +1], mean and median CAR[+2, +20], share with opposite sign, clustered t of mean CAR[+2, +20], departures inside [+2, +20]. H4 contrast: stayed minus departed CAR[+2, +20] (OLS on a stayed dummy, bootstrap p first as in step 4.4). Samples: primary (core tier, core leaders) and all first reports, each also without `exit_same_day`; mm and FF3. Checked on simulated CARs only. | Plan step 4.5 gives only "mean CAR[+2, +20] by outcome"; the contrast test and splits are added detail, set before any H4 result and before the outcome hand check. |
| 2026-12-15 | 0.4 | **Step 4.6 comparison first pass.** `src/s55a_execucomp_comparison.py` (ExecuComp by Gentry's `co_per_rol`, 775 of 775 found) and `src/s55_comparison_firstpass.py` → `data/interim/comparison_firstpass.csv`. Announcement date: Gentry's `date_departure_announced` (476), else the first Gentry-linked 8-K with Item 5.02 within [left office − 730, +30] days (225), else the left-office date with `date_check` (81). `planned` = announced ≥ 183 days before leaving office. `forced`: Parrino first pass (Gentry code 3 = step 1; forced-out wording in other codes flagged; step 2 by ExecuComp age; step 3 by hand). Conduct overlap: same firm, surname in a conduct leader, conduct day 0 within [announcement − 365, exit + 30] → dropped (Nooyi 2018). First pass keeps 650 of 782 (2005–2023, unplanned, no overlap): retirements 412, dismissals 187, other position 19, illness 19, death 13; forced 294. 211 rows for the hand check (`data/interim/comparison_check.csv`). | Plan step 4.6. Dating via linked 8-Ks and the overlap window are added detail; no returns computed. Retirements are mostly announced < 6 months ahead (median 80 days), so most fall in `planned = 0`: definition question for the user. |
| 2026-12-15 | 0.4 | **H5 comparison group (user decision).** Headline: the plan's rule, all unplanned (announced < 6 months before leaving office) non-conduct departures, `forced` as a control in the pooled regression. Reported beside: the forced-only group (Parrino `forced = 1`). | User chose the pre-registered definition over narrowing to forced and sudden exits; retirements announced < 6 months ahead stay in (412 of 650 in the first pass). Decided before any comparison return exists. |
| 2026-12-15 | 0.4 | **H5 pipeline built (simulated data only).** `s56a_lock_comparison.py` applies the hand check (refuses to lock while any check row lacks `hand_note`); day 0 = announcement date, next CRSP session if not a trading day or if dated by an 8-K accepted at or after 16:00 ET; event ids `C` + Gentry id. `s56b_comparison_link.py`: PERMNO via the CRSP–Compustat link on day 0 (Gentry gvkey). `s47 --comparison`, `s48 --comparison`: same price and CAR code; comparison estimation windows also skip the firm's conduct-event windows. `s57_h5.py`: conduct side = decision 3 (`OUTCOME_DEPART` + `exit_same_day` CEO first reports), CEO-only and all roles beside; comparison all unplanned, forced-only beside; difference in means and pooled regression (conduct, `founder_ceo`, `ln_mktcap`, `forced`, year dummies; conduct events count as forced) on CAR[−1, +1], bootstrap p first. Comparison `founder_ceo` = ExecuComp title contains "founder" (first pass). `s58_phase4_report.py` runs s53, s54, s57 into `logs/phase4_results.*`. | Plan steps 4.6–4.7. Draft list (unreviewed) used only for the link, price pull, placebo CARs and simulated runs; no comparison event CARs computed. |
| 2026-12-15 | 0.4 | **Step 4.1 hand check done (user decisions).** `founder_ceo`: Schultz 0 (bought Starbucks, did not found it), Murdoch 1 (founded News Corp; NWS is its spin-off). `leader_outcome`: Wagoner stayed (task-force exit, not the jet), Gates/Epstein 2019 stayed, Drummond departed, Wexner departed, Sandberg departed; new value `out_of_h4` for stories with no role to leave (Nicholas, Gates 2021 and 2023, Chip Wilson 2024), exits before the first report (SYK MacMillan, Gates 2020) and unknown later status (Louis-Victor). The 11 general-knowledge outcomes were checked by web search (sources in `s51_leader_vars.py`); all held. Result: 125 stories, 56 stayed, 51 departed, 11 open, 7 out of H4; 48 stories with a founder leader. | User answered the open items 2026-12-15, before any H2–H6 result. |
| 2026-12-15 | 0.4 | **H2, H3, H6, H4 run on real CARs** (`s53`, `s54`; logs/h2_h6_results.csv, logs/h4_results.csv), after the step 4.1 hand check. No spec change after seeing results. | User go-ahead 2026-12-15. |
| 2026-12-16 | 0.4 | **Comparison hand check: Claude's first pass** (`s55b_comparison_dates.py`, `s55c_comparison_suggest.py` → `data/interim/comparison_check_suggested.csv`). 81 rows had only the left-office date because Gentry lacks their CIK: CIK from Compustat (`data/raw/wrds/comparison_cik.csv`), Item 5.02 8-Ks searched for the CEO's name. Step 3 suggestion: a step-2 forced exit is voluntary when the CEO takes another position in the firm (chair / executive chair / vice chair, from ExecuComp titles or Gentry notes), a job elsewhere, or leaves for personal or health reasons; adviser, consultant or board-only roles do not count. Suggested exclusions: exits under a pending takeover of the firm, interim CEOs ending a stint, one data error. Nothing applied: hand_* columns still empty. | Awaiting user decisions. |
| 2026-12-16 | 0.4 | **Parrino step 3 reading (user decision):** a step-2 forced exit is voluntary when the CEO moves to chair, executive chair or vice chair of the same firm; adviser, consultant or board-only roles do not count. | User chose "chair = voluntary" 2026-12-16, before any H5 result. |
| 2026-12-16 | 0.4 | **Comparison exclusions (user decision):** 9 check rows dropped by a new `hand_exclude` column read by s56a: pending or closed takeover ×4 (stock pinned to the deal price or no returns after), interim/returning CEO ×4, data error ×1 (Nordstrom: co-president, not a CEO exit). exclude_reason = "hand: <reason>". | User chose "drop all 9" 2026-12-16, before any H5 result. |
| 2026-12-16 | 0.4 | **Comparison hand check complete:** all 211 check rows have hand_* values and a hand_note (12 decided one by one: 9 exclusions, Hein and Wiehoff forced, Xerox day 0 2018-05-02; 199 from the s55c suggestions, incl. Actavis day 0 2014-05-15 and 4 inferred dates). Draft list: 687 kept (232 forced, 455 voluntary). | User accepted 2026-12-16, before any H5 result. |
| 2026-12-16 | 0.4 | **Comparison list locked, CARs sealed:** comparison_list_locked.csv sha256 `1c237e6e399ac51ffc175573b1c8c252a9f3d00638bbc58ab51cae714c952e3d` (687 kept). car_comparison.parquet `8d7a11bcae5945647f318b7c94ac0e69085680c5505fe99cc93c2b626f6c7962`, ar_comparison.parquet `9a66d6d9486b237ed5d71692b3412df0fe0d58a58a249fbcac8c5c7fba9631f2` (682 with CARs; 2 no CRSP link, 3 rule 6). | s56a/s56b/s47/s48 run 2026-12-16; no CAR printed. |
| 2026-12-17 | 0.4 | **Comparison CARs re-sealed (supersedes the row above):** hand CRSP link for SLM/Andrews C09532 → PERMNO 66325 (GVKEY link starts only 2014). car_comparison.parquet `eaff37033fd3defd86724b691cdbc3f7e975cdbbff3b8e069e7aae51e7e6e464`, ar_comparison.parquet `7fc3f100b68e84ae88b74a5a819a84e96d49164bf3a8b34844c16c0e5e42f00b` (683 with CARs; 1 no returns: Keurig Green Mountain/Kelley, delisted at JAB takeover before day 0; 3 rule 6). List hash unchanged. | User chose "fix and re-seal" before any H5 result; no CAR printed. |
| 2026-12-18 | 0.4 | **Phase 4 report (step 4.7):** logs/phase4_results.csv sha256 `21bf83973c85aba8dc37c9147806d6c0d5e764fc0188bdfadea88b3ffa7a8bae`, phase4_results.txt `40a35f849f0d3257f137d516c23ed10bb2e056f452d2b6f2628de749f4a0d1da`. H5 run 2026-12-17 after a size check (wcb reject 5.0–5.5% at 5% on random CARs). | s58 reran all result scripts; outputs identical to the earlier runs. |
| 2026-12-18 | 0.4 | **Phase 5 plan approved** ([PHASE5_PLAN.md](PHASE5_PLAN.md)), all four recommended decisions: (1) journal-style working paper, about 8,000–10,000 words, Markdown master exported to Word; (2) sample frozen at 2025-12-31, 2026 events a later labelled update; (3) Holm-adjusted p-values across six headline tests (one per hypothesis), unadjusted beside them; (4) matplotlib added for figures. No new tests beyond (3); extra analysis labelled exploratory. | User decision. (3) chosen after all results were seen: reported as such. |
| 2026-12-18 | 0.4 | **Phase 5 tables (step 5.1, s59):** Holm across six headline tests (one per hypothesis; H3 and H6 combined by Bonferroni within the hypothesis): smallest adjusted p 0.331 (H2 severity), so nothing is significant after adjustment. paper/tables/T8.csv sha256 `a5487eb966ddde21a545d1d2c587ce3abfd224dbd1ec836685485c5e60ca456a`. Figure 1 covers days [−1, +20] (sealed ARs start at day −1), not the planned [−10, +20]. | Holm added after all results were seen (Phase 5 decision 3): reported as such. |
| 2026-12-18 | 0.4 | **§8 further robustness run (user: "run both"):** H1 CAR[−1, +1] without time_known = 0, without macro_day0 = 1, and without either, for the headline and three broader samples (`s50_h1_unseal.py --extra`; logs/h1_extra_results.csv sha256 `1ae10942941f9f20918a74b6e5bd8696dabe62ee1a5ba43d0dfccb0493570d33`; paper Table 3b). Headline stays not significant (−0.58% / −0.66% / −0.62%, KP p 0.152–0.231); every broader sample stays negative and significant. h1_results.csv unchanged. | Listed in §8 before any return was computed but run after all results were known: reported as such. |
| 2026-12-18 | 0.5 | **Phase 6 approved** (PHASE6_PLAN.md, all four recommended decisions): (1) results go in this paper as a new section with their own pre-set tests; (2) no news route, because BigQuery spend is $27.38 of the $30 cap, so the gap is reported as a limit; (3) all five shock types, with FAMILY and VIOLENCE also dropped in robustness; (4) Claude codes type and exit at screening, coder 2 checks blind from headlines, and the user settles disagreements. | User: "Yes, approve all" |
| 2026-12-18 | 0.5 | **§1.3 personal-shock rules and §12.1 hypotheses S1–S3 written** before any shock event was collected: scope boundaries, stages, discovery routes P1–P5 (P2 keyword list fixed), coding, headline sample with a fallback if n < 15, Holm across S1–S3, pre-set robustness. Waiting for user approval; then the two sections are hashed here and collection starts. | Plan step 6.0 |
| 2026-12-18 | 0.5 | **§1.3 and §12.1 locked** on user approval, before any shock event was collected. sha256 of the text from the `### 1.3` heading up to the `---` before §2: `9e90090afd0d95fe3c5a20123e25a01048ecb5437ef982801a32f7875aa7c02e`; from the `### 12.1` heading up to the blank line before the `---` before §13: `4ac3f1917262ac84824847c26f3fb39f73607b78341445d4f91b038fe7cc9a12`. Collection (step 6.1) starts. | User: "Yes, lock and start" |
| 2026-12-18 | 0.5 | **Step 6.1 discovery, first pass** (no returns): P1 34 Gentry seeds (`data/interim/p1_gentry_seeds.csv`); P2 rescan of 34,450 stored Item 5.02 texts with the locked term list, 368 filings with a hit sentence, 134 kept on hand review (`p2_8k_review.csv`, reason recorded for each row dropped, 2026 filings dropped for the period); P3 Wikidata death dates for the 792 roster people (`p3_wikidata_deaths.csv`): 8 with a CEO or chair role at death, 60 founder deaths; P5 18 recall cases (`p5_recall.csv`). Merged: 254 rows, about 176 people (`p_candidates_raw.csv`); 25 of 33 seed people also found by another route. **[VERIFY coverage] for P3 answered: weak.** Few roles carry end dates, and at least two role-at-death matches are wrong (Philip Morris CEOs of the 1980s), so P3 adds founders mainly. The P3 query uses a generic User-Agent; the older s23 roster script's User-Agent held an e-mail address and was not reused. | Plan step 6.1 |
| 2026-12-18 | 0.5 | **Step 6.1 P2 corrected after code review** (no returns). (1) A role word now counts anywhere in the filing, not only in the hit sentence; (2) the contract-wording filter now applies only to weak terms (death, cancer, illness, surgery, stroke, treatment), not to terms that name a personal event. The term list is unchanged. (3) 94 earlier hits had been dropped by a text filter without being read, although the review file recorded them as read; all have now been read. (4) Decisions are kept by accession number in `data/interim/p2_decisions.csv` (hand input), and `src/s64_p_candidates.py` rebuilds the review and the merged list from it; P2 ids are now `P8_<accession>`. Result: 702 hits, all read, 217 kept (was 134), among them core events missed before (Clorox heart attack March 2006, M&T Wilmers death 2017, Jacobs Martin 2014, AutoNation Miller 2020, Loews Tisch 2005). Merged list: 337 rows. A rerun from scratch reproduces the files exactly. | Code review findings 1–4 (user: "fix 1–4") |
| 2026-12-18 | 0.5 | **Step 6.2 first pass** (no returns). `src/s65_p_screen.py` gives every candidate a CIK, a §7.2 day 0 (8-K acceptance time for P2; day only otherwise), the earliest date written in the 8-K (a hint for an earlier press release) and core/extended role. S&P 500 membership on day 0 now comes from CRSP `dsp500list_v2` (`src/s65a_p_crsp_member.py`, codebook §3 primary source), because the fallback list misses firms whose ticker changed (e.g. Jacobs 2014); all 34 Gentry seeds pass. 249 of 337 rows are in period and in the index (183 stories). Core stories screened by hand in `data/interim/p_screen_decisions.csv` (one row per candidate: story, stage, type, role, exit_same_day, decision): 68 first-disclosure stories still in play (63 core leaders); 36 need a source check before their date stands; 6 wait for user rulings R1–R4 (story split after a return to work; GM Akerson and J&J Gorsky family cases; Nordstrom co-president role). Extended-leader stories (mostly directors) not yet screened. | Plan step 6.2 (user: "start screening") |
| 2026-12-18 | 0.5 | **Phase 6 screening rulings R1–R4** (user accepted all recommendations; applied in `data/interim/p_screen_decisions.csv`, no returns). **R1:** a new shock story starts when the leader had returned to full duty before the new disclosure (Jobs Jan 2011, Gannett Dubow Sep 2011, Hudson City Hermance Sep 2014 are new stories; Jobs's Jan 5 2009 letter is the first disclosure of the 2009 story and the Jan 14 leave an update). **R2:** a serious diagnosis of a family member is not "sudden death or serious harm" (GM Akerson 2013 dropped). **R3:** "family health reasons" with no tragedy stated do not qualify (J&J Gorsky 2021 dropped). **R4:** Nordstrom co-president Blake Nordstrom is a core leader (`ceo`), as Gentry lists him. Result: 66 first-disclosure stories in play, 62 core; 38 still need a source check. | User ruling 2026-12-18 ("Accept all as recommended") |
| 2026-12-18 | 0.5 | **Step 6.2 source check** of the 43 rows marked verify (no returns): headlines, company releases and EDGAR metadata only. Every row now has a decision, a date basis and two sources. Dating convention used (§7.1–7.4 applied): a release dated before the 8-K gives day 0 (time unknown → that day); a release on the 8-K's own date with no known time uses the 8-K acceptance time. Changes: earlier first disclosures found and added as hand rows `PH01`–`PH04` (Mosaic cancer 2014-03-20, Hasbro cancer treatment 2020-08-21, ITW treatment 2011-11-11, Travelers neuromuscular condition 2014-11-14), so the later leaves and exits become updates or exits; `PH05` adds 21st Century Fox as the second firm-event of the Murdoch story. Dates moved: Clorox to 2006-03-02, Progress Energy to 2007-10-08 (stroke disclosed the day before the death; now ILLNESS), United to 2015-10-16 (first press report), Marriott to 2019-05-03, Nordstrom to 2018-12-11. Dropped: Las Vegas Sands Adelson (first disclosure Feb 2019; LVS joined the S&P 500 on 2019-10-03 per CRSP: rule 2), Loews Tisch (brain cancer public before his death; first disclosure cannot be dated: rule 3), Altria Willard (COVID-19 without hospitalisation). Melvin Simon and Macon Brock were chairmen emeritus at death → `founder_no_role` (extended). In play: 65 first disclosures, 60 core leaders (ILLNESS 34, MEDLEAVE 15, DEATH 14, VIOLENCE 2). Still open: a second source for 27 first disclosures dated from an 8-K alone or not yet sourced. | Plan step 6.2 (user: "check sources") |
| 2026-12-18 | 0.5 | **Step 6.2 second sources** (§7.6) for the 27 first disclosures that had one source (headlines, company releases, EDGAR metadata only). 26 now have two independent sources. IPG Photonics Gapontsev (leave Oct 18 2021) has only its 8-K: kept for now, flagged, fails §7.6 unless a second source turns up. Changes found on the way: Accenture's colon cancer was first disclosed Jul 6 2016 (new hand row `PH06`; CRSP member from 2011-07-06), so the Jan 2019 step-down becomes the EXIT; Helmerich & Payne moves to 2012-01-10 (death reported during trading that day); Gannett 2009 leave moves to 2009-06-15 (release the day before the 8-K). Signet Light: a June 2017 cancelled investor meeting may have signalled the illness earlier [VERIFY]. Totals unchanged: 65 first disclosures, 60 core. | Plan step 6.2 (user: "second sources") |
| 2026-12-18 | 0.5 | **Step 6.2 extended-leader screen, first pass** (no returns): the 117 remaining in-period S&P 500 rows (80 8-K hits, 37 Wikidata founder deaths) screened from the 8-K text on disk plus a few web checks; rows `PS75`+ in `data/interim/p_screen_decisions.csv`, hand rows `PH07` (Unum CFO leave 2006-06-16) and `PH08` (Paul Allen cancer recurrence 2018-10-01). Two founder deaths are **core**: Costco's Jeff Brotman and D.R. Horton's Donald Horton were chairmen when they died (2017-08-01, 2024-05-17), so core first disclosures rise to 62. Dropped 12: four family-health cases (R3), Kosturko (reason never stated), Grove (illness public since 2001), McClendon (death the day after his indictment), and four officers below the executive level (PG&E utility CFO, Humana chief accounting officer, BB&T controller, Ball division COO). Proposed rulings for the user: **E1** executive = parent-company C-suite incl. CTO and CHRO, not accounting officers or non-head division staff; **E2** McClendon out under the conduct boundary; **E3** founders of a predecessor firm (Waters, MetPath/Quest) count as founders. Extended first disclosures in play: 97, plus the two new core ones (99 rows: 44 settled, 55 marked verify, mostly death dates from Wikidata or 8-Ks filed days after the death). | Plan step 6.2 (user: "screen extended") |
| 2026-12-18 | 0.5 | **Phase 6 rulings E1–E3** (user accepted as proposed; no returns seen). **E1:** `executive` (§2 extended leaders) means a parent-company C-suite officer, including the CTO and the chief human resources officer; accounting officers (chief accounting officer, controller), subsidiary officers below the subsidiary head and division staff below the division head are out. **E2:** a death or injury that follows directly from the leader's own legal trouble (McClendon, crash the day after his indictment) is out under the §1.3 conduct boundary. **E3:** the founder of a predecessor firm whose business and name the listed company continues (Waters Associates, MetPath/Quest) counts as a founder. | User: "Accept E1–E3" |
| 2026-12-18 | 0.5 | **Step 6.2 extended source check and §7.6 audit** (no returns; headlines, company releases and EDGAR metadata only). All 56 extended verify rows settled. Founder deaths dated to the first public report (weekend or after-hours reports → next trading day); Waters moves to 2021-05-19 (Wikidata death date wrong). Dropped under rule 3 (first public report not datable, or illness public before the death): Porter, P. Brown, Hock, Gifford, G. Gartner, K. Murray, H. Irving, d'Arbeloff, CenturyLink Nichols, Cintas Carter, Parker Ortino, Carnival McNulty, Stryker Grossman, WM Cafferty, McDonald's Bell and Equifax Betty (both EXIT). New hand rows: `PH09` (Allstate, Rhonda Ferguson, executive; same story as her Constellation Energy director row) and `PH10` (Lockheed Martin Aeronautics head Evans, first leave 2019-09-16; the Nov 2020 leave becomes an UPDATE). PPL Dudkin 2023-01-05 becomes a first disclosure (no earlier report of the leave). **§7.6 audit of every kept first disclosure:** 41 had no second source (40 extended rows plus IPG Photonics); searched one by one. 19 found an independent dated report; 22 have only the 8-K, the company release or filing digests and are dropped under §8 rule 5, including the core IPG Gapontsev leave (so that story drops). Core second sources replaced where dated outside [day0−3, day0+1]: United (CBS Chicago 2015-10-16), Atmos (RTTNews 2019-08-07). Waste Management's W. Robert Reum was non-executive chairman → `chair` (core). Result: 124 first disclosures kept, 62 core (ILLNESS 34, MEDLEAVE 14, DEATH 14) and 62 extended; none left to verify. 23 kept rows carry a soft [VERIFY] on the exact date of one source (listed in the run notes); none changes day 0 by more than one trading day. | Plan step 6.2 (user: "get closer to finishing") |
| 2026-12-19 | 0.5 | **Step 6.2 coder 2 check and lock** (no returns). ITW Speer (`PH03`, core) dropped under §8 rule 5: its Daily Herald link opens an unrelated 2012 article and no other independent in-window report was found, so the ITW story drops (core first disclosures 61). Coder 2 (`src/s66_p_coder2.py`, prompt `coding/p_coder2_prompt_v1.md`, `claude -p` Sonnet 5.5, one isolated call per packet; packets of headlines, Gentry text and 8-K Item 5.02 sentences only) coded all 123 first disclosures blind; coder 1 file sha256 before reading coder 2: `8bb68176…4556`. Type agreement 0.933, Cohen's κ 0.895 (4 UNCLEAR excluded); `gone_day0` agreement 0.959, κ 0.909; no conduct flags. 14 disagreements settled (`coding/p_coder2/settlement.csv`): coder 2 accepted for Constellation Brands Fernandez (leave, `exit_same_day` 0), Intel Maloney and Union Pacific Young (ILLNESS: stroke and pancreatic cancer are named diagnoses); coder 1 kept for 8 rows where the packet lacked the facts or a health departure was read as a leave; **user rulings:** (a) Jobs's 2009-01-05 hormone-imbalance letter is not a §1.3 shock, so the 2009-01-14 medical leave (day 0 2009-01-15, after close) is the first disclosure of that story; (b) a leader killed by violence is coded VIOLENCE, with `gone_day0` = 1 recording the death (Thompson, LePatner). **Locked:** `data/shock_list_locked.csv` by `src/s67_p_lock.py` (S&P 500 membership on the final day 0 from CRSP via `s65a_p_crsp_member.py --input`; all 158 kept rows members; all checks pass: role and type lists, two sources for every first disclosure, day 0 a trading day in 2005-01-03…2025-12-31, one first disclosure per story and firm). 158 rows: 123 first disclosures (core 61: ILLNESS 33, MEDLEAVE 14, DEATH 14; `gone_day0` = 1 for 28 core), 13 updates, 22 exits; 26 rows carry `soft_verify` = 1 (23 first disclosures). **sha256 `f1ec5d7b1c87fcb54ac6931d87f2624d38897fed7317f228250ea997f7e6096d`**; hand file `p_screen_decisions.csv` at lock: `5a5db4a0bf1f7e98566e6bdd69fd18b235111b7640608921fb9e164a263176ff`. | User: "Accept and lock" (2026-12-19), before any return was computed |
| 2026-12-19 | 0.5 | **Process decisions to finish Phase 6** (before any shock return was computed): (1) steps 6.3 and 6.4 run back to back: S1–S3 are unsealed once, right after the placebo check and the S2 power figure, and reported whatever those show; (2) contamination hand checks (§8 rule 4b) are decided by Claude under the Phase 3 rule without stopping, every call logged, and the list goes to the user with the draft; (3) E019 (GM 2008, adjacent tier) stays uncoded and is reported as such in a footnote; H1–H6 do not change. | User answers 2026-12-19 ("lets get the whole project completed") |
| 2026-12-19 | 0.5 | **Steps 6.3–6.5 done.** §1.3 and §12.1 hashes re-checked (`src/p_lock_check.py`). (6.3) CRSP prices for the 108 shock PERMNOs (`s47 --shock`). Contamination flags (`src/s68_p_flags.py`, s41 rules; Progress Energy 8-K index fetched from EDGAR submissions): 34 first-disclosure 8-Ks hand-checked by Claude under the s41 rule (11 business news, 23 own story or routine; all in `HAND` with notes); UPDATE/EXIT rows had no pending checks left that matter (exploratory runs are clean or not). Core first disclosures: 47 clean, 14 flagged (firm news 6, earnings 5, crisis 2, same-firm event 1). Noted: Progress Energy's McGehee died on day +1 of his stroke disclosure, inside CAR[−1, +1] (same story, not a flag). Placebo (`s48 --placebo --shock`; `s49 --validate 1000 --shock`): KP size 4.6%, power 99.2% at −2% (headline size 47). Sealed CARs (`s48 --real --shock`): 156 of 158 with returns (two extended rows dropped by §8 rule 6); `car_shock.parquet` sha256 `b71db3b5…f940`, `ar_shock.parquet` `987b5e8c…06cd`. (6.4) `src/s69_p_unseal.py`, run once: S2 power (simulated, real sizes) 32% / 72.5% / 98.3% at 1 / 2 / 3 pp, size 5.8%. **S1** headline (47 events, 45 firms) mean CAR[−1, +1] −0.54%, KP p = 0.250; **S2** conduct − shock −0.08 pp, wcb p = 0.898; **S3** gone − stay +0.66 pp, wcb p = 0.442 (opposite sign); Holm 0.751 / 0.898 / 0.884. None supported. Robustness: S1 significant clean-or-not (p = 0.020) and without time_known = 0 (p = 0.010); S2 and S3 significant only when adding extended leaders (p = 0.020, 0.024). Results `logs/s_results.csv` (sha256 `2f6d0036…e1b2`), `s_power.csv`, `s_exploratory.csv`. (6.5) Draft: §2.3 S1–S3, §3.9 sample, §4.7 method, §5.9 results, §6 and §7 paragraphs, abstract and introduction; Table 9 (`s59`); 166 draft checks pass (`s60`); Word re-exported (`s61`). E019 reported as uncoded. | User: "lets get the whole project completed"; decisions logged above |

---

## 15. Open items before freezing

1. ~~Second coder route~~ Decided 2026-11-20: Claude via `claude -p` (§10 step 3).
2. **[VERIFY]** Wikidata coverage of S&P 500 CEO and founder names with dates (leader roster fallback).
3. GDELT access: BigQuery (user has Google Cloud credits). **[VERIFY]** partitioned GKG table name and per-query cost before first use.
4. Spike threshold for D4 (5 SD vs trailing 90 days) — to be checked on a few known events before use, without looking at returns.
