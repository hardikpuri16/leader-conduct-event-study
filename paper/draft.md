---
title: Leader Conduct News and the Stock Prices of Large Firms
author: Hardik Puri
date: December 2026
thanks: Every number in the text is recomputed from the project's result files and checked against this document by a script (src/s60_check_draft.py). Return data come from CRSP through WRDS under license and are not redistributed. The second coder of conduct events and personal shocks was a large language model (Claude Sonnet 5.5), as described in Section 3.3. Claude, an AI assistant made by Anthropic, also helped write the code and edit the text. All errors are mine.
keywords: event study; executive misconduct; scandal; CEO turnover; key-person risk; corporate governance
jel: G14, G34, M14
---

## Abstract

Do stock prices fall when news breaks about the private conduct of a firm's leader? I hand-collect 113 first reports of conduct by leaders of S&P 500 firms from 2005 to 2025, code them blind, and fix the hypotheses and tests before computing any return. In the 33 cleanest events, the mean three-day abnormal return is −0.62% and statistically indistinguishable from zero. Broader samples fall by about 1.0% to 1.6%, but they add events that share their days with other firm news. Severity predicts larger falls only outside clean events, attention does not explain the reaction, and prices do not recover when the leader stays. A CEO's exit over conduct is priced like the 683 ordinary unplanned CEO exits, and clean conduct news like blameless news of a leader's illness, medical leave or death (−0.54%). No headline test survives an adjustment for multiple testing.

## 1. Introduction

News about the private conduct of a company's leader travels fast. A chief executive's affair with an employee, an arrest, an allegation of harassment or a widely mocked post can dominate business news for days. These events have nothing to do with the firm's products or accounts. Whether shareholders should care about them, and whether they do, is less obvious than the attention they receive suggests.

There are good reasons to expect a fall in the stock price. The news can reveal poor judgment or dishonesty that investors expect to carry over into running the firm, or weak oversight by the board. It raises the chance that the leader leaves in a rushed succession, and it can bring lawsuits, settlements and damage to a brand of which the leader is the public face. A burst of attention and emotion could also push the price down for a while, even if little of value has changed. At the same time, there are reasons to expect no effect at all. A large firm's value rests on its assets, its people and its markets, not on one person's private life; most conduct news is mild; and investors who expect a successor to be at least as able as the leader have little reason to sell. Which of these forces dominates is an empirical question.

This paper measures how the stock prices of S&P 500 firms react to news about the personal conduct of their leaders, and whether the reaction looks like a response to information or to attention. I build the sample by hand. Events from 2005 to 2025 were collected through four independent routes (a database of CEO dismissals, a news search, the text of 8-K filings and recall). Each event was dated to the first credible public report and confirmed by a second source, and each was coded for the type and severity of the conduct by two coders working from packets that hide the firm, the leader and the date. The final sample has 113 first reports of conduct with returns. A comparison sample of 683 ordinary, unplanned CEO departures serves as a benchmark for the cost of losing a leader. The hypotheses, the headline sample and the main tests were written down before any return was computed, and the returns were kept sealed until the event lists and the codes were locked.

I find no reliable price reaction in the cases where the measurement is cleanest. In the 33 events that are cleanest by design (core leaders, conduct unrelated to the business and no other firm news within two trading days), the mean three-day abnormal return is −0.62%, with p = 0.169. A fall of about 2% would almost always have been detected in a sample of this size, so the data rule out a large average effect in clean cases but not a modest one. Broader samples show significant falls of about 1.0% to 1.6%. The events they add, however, are ones where earnings or other firm news fall in the same days, where the leader is not a CEO, a chair or a founder who still holds a role, or where the firm itself is drawn into the story. The broad falls therefore cannot be read as the price of conduct news alone.

The cross-section points the same way. More severe conduct is followed by larger falls, about 1.46 percentage points per step on a four-level scale. This is only borderline significant (p = 0.055), and the gradient disappears in clean events, so it too appears to come from events that coincide with other firm news. Abnormal news volume and Wikipedia pageviews around the event add little to explaining the size of the reaction, which speaks against a pure attention story. Nor do prices recover in the following weeks when the leader keeps the job, as they would if investors first overreacted; if anything, they drift lower.

The paper then asks whether losing the leader is what investors price. When a CEO leaves over conduct, the market reacts much as it does to any other unplanned CEO exit: the difference is −0.43 percentage points, with a 95% interval of about −2.0 to +1.2 points. After a Holm adjustment across the six headline tests, none is significant.

A second sample addresses a question the conduct results leave open: do markets react to the conduct itself, or to any sudden news about a leader? News that happens to a leader, such as an illness, medical leave or death, brings attention and key-person risk but no blame. I fixed three hypotheses for such shocks before collecting any of their events. In 47 clean first disclosures by core leaders, the mean three-day abnormal return is −0.54% (p = 0.250), close to the −0.62% of clean conduct events; the difference is −0.08 percentage points (p = 0.898). The reaction is no worse when the leader is gone on the day of the news. In their clean form, neither kind of news moves the prices of large firms by much.

The paper contributes to three literatures. First, it adds to work on leaders' personal conduct and firm value. Cline, Walkling and Yore (2018) find that executives' personal indiscretions lower firm value, especially when the CEO is involved, and Borelli-Kjaer, Schack and Nielsson (2021) find a negative average reaction to sexual-harassment scandals in the #MeToo era that is related to public sentiment rather than to direct penalties. Lins et al. (2024) show that the #MeToo movement led investors to reprice firms according to their culture, and Davidson, Dey and Smith (2015) link executives' behavior outside work to financial reporting risk. Unlike these studies, I separate events that share their window with other firm news from those that do not, rather than dropping or ignoring them, and show that much of the broad negative effect comes from the former. The sample is also collected through several routes and coded blind, so that the results can be checked for dependence on how events were found and how they were judged.

Second, the paper relates conduct news to the value of a leader. Johnson et al. (1985) find little average price effect of sudden executive deaths but a wide spread of reactions, and Nguyen and Nielsen (2014) use such deaths to measure an executive's contribution to firm value. I bring this logic to conduct news with a separately pre-registered sample of illness, medical-leave and death disclosures about the same kind of leaders. This benchmark without blame shows whether investors react to what the conduct reveals or simply to sudden news about the leader.

Third, the paper connects conduct to the literature on CEO turnover. Warner, Watts and Wruck (1988) find small average price changes around management changes, Huson, Malatesta and Parrino (2004) document how performance evolves around successions, and Parrino (1997) and Jenter and Lewellen (2021) show how to separate forced from voluntary departures. Comparing conduct-driven exits with ordinary unplanned exits separates the cost of losing a leader from the content of the news. Finally, the paper keeps a dated record of every design decision relative to the results; several choices were made after the first results were seen, and the paper reports which.

The rest of the paper is organized as follows. Section 2 sets out the channels and the hypotheses. Sections 3 and 4 describe the data and the method. Section 5 reports the results, Section 6 the robustness checks and the main limitations, and Section 7 concludes.

## 2. Channels and Hypotheses

A leader's private conduct can matter to shareholders through four channels. The first is information about the leader: conduct can reveal poor judgment or dishonesty that investors expect to carry over into running the firm, or point to weak oversight by the board. The second is key-person risk: the news raises the chance that the leader leaves, possibly in a rushed succession. The third is direct costs, such as lawsuits, settlements, lost customers or damage to the brand, which should be larger when the leader is the public face of the firm. The fourth is attention and emotion: conduct news can draw a burst of attention that moves the price beyond what the first three channels justify, and any such move should later be corrected. The first three channels imply a lasting fall that grows with the seriousness of the conduct. The fourth implies a fall that rises with attention and partly reverses. Hayward, Rindova and Pollock (2004) argue that the press tends to credit a firm's results to its CEO, building a celebrity that can shape how investors read news about the leader, which motivates the attention and media-prominence measures below.

I fixed six hypotheses in the codebook before any return was computed. *H1 (conduct news moves prices):* first reports of conduct by core leaders, in the core tier, have a negative mean CAR[−1, +1]; the headline sample adds the clean condition. *H2 (severity):* the CAR is more negative when the conduct is more severe, after controlling for founder status, media share, firm size and time. *H3 (attention):* abnormal attention around the event, measured by news volume and Wikipedia pageviews against the firm's own baseline, explains the size of the price move, |CAR[−1, +1]|, beyond severity and firm characteristics. *H4 (reversal):* when the leader stays, CAR[+2, +20] partly reverses the initial move; when the leader leaves, it does not. Because the outcome is known only later, this test is descriptive. *H5 (conduct versus ordinary exits):* departures driven by conduct have a different CAR from unplanned departures for other reasons, after controls. *H6 (leader centrality, exploratory):* the effect of severity is larger for founders and for leaders with a high share of the firm's news coverage.

A second set of hypotheses, about personal shocks, was written on 18 December 2026, before any shock event was collected (Section 3.7). *S1:* first disclosures of a personal shock (illness, medical leave, death, violence against the leader or a family tragedy) by core leaders, in clean events, have a negative mean CAR[−1, +1]. *S2 (blame versus no blame):* the mean CAR[−1, +1] of the headline conduct sample differs from that of the headline shock sample. *S3 (losing the leader):* within headline shocks, the CAR is more negative when the leader is gone on the day of the news, through a death or a departure announced with the news, than when the leader stays. A Holm adjustment across S1 to S3 was fixed at the same time.

The original brief also asked whether bad news moves prices more than good news. This cannot be tested here: personal conduct has no positive counterpart, and outcomes in the leader's favor are too few to analyze.

## 3. Data

This section defines an event, describes how events were found, screened, dated and coded, and builds the leader and firm variables, the comparison sample of ordinary CEO departures and the personal-shock sample. Table 1 traces the conduct and comparison samples from the screened lists to the events with returns, and Table 2 describes the first reports.

### 3.1 Events

An event is the first credible public report, or a later development, of personal conduct by a leader of a firm that is in the S&P 500 on the event date. Personal conduct covers seven types: an undisclosed relationship with an employee or subordinate, an affair or other private relationship, harassment or abuse, another breach of company policy for personal benefit, crime or arrest for non-business conduct, substance use, and a viral embarrassing incident (a video, photo, remark or post by the leader that spreads widely and draws mockery or criticism). Political or offensive posts count as viral incidents and are flagged so that they can be set aside. Business misconduct, such as accounting fraud, product safety, data breaches or securities-law charges about company statements, is out of scope, as are the leader's personal finances and health.

A leader is a CEO, a chair or a founder who still holds a role; I call these the core leaders. Founders without a formal role, directors, members of a founding family, other named senior executives and heads of major subsidiaries form a wider group of extended leaders, used only in pooled robustness models. One conduct story usually produces several dated events, each with a stage: first report, escalation, investigation, legal step, departure of the leader, or an outcome in the leader's favor. The tests use first reports. Later stages enter only the comparison with ordinary CEO exits (H5) and the descriptive tables.

The sample period starts on 3 January 2005, the first full year after the SEC's rule requiring Item 5.02 8-K disclosure of officer departures took effect (Securities and Exchange Commission, 2004). It ends on 31 December 2025, the last day of CRSP data at the time of writing. Eleven events dated in 2026 wait for CRSP's next annual update and are left out of every test.

### 3.2 Finding, screening and dating events

Events were found through four routes, and every candidate records each route that found it. The first route (D1) starts from CEO departures coded as dismissals for legal violations or for behavioral and policy concerns in the CEO dismissal data of Gentry et al. (2021) and traces each back to the first public report of the conduct. The second (D2) crosses leader names with conduct terms in the GDELT Global Knowledge Graph from 2015 onwards, using only headlines, dates and metadata.[^gdelt] The third (D3) searches Item 5.02 filings for wording such as "violation of company policy", "code of conduct" or "relationship"; it mainly covers 2024 and 2025, which the dismissal data do not reach. The fourth (D5) adds well-known cases named from memory, and a case found only this way is flagged because it points to a gap in the systematic routes.[^d4]

[^gdelt]: Two other news archives were considered and not used, because their terms of use rule out this kind of analysis or could not be confirmed.

[^d4]: A further planned route (D4), spikes in the leader's Wikipedia pageviews, was never run. The test of H3 therefore needs no version without spike-found events.

The four routes produced 161 candidate cases. Of the 143 events finally included, D2 found 107, D5 39, D3 31 and D1 19; an event can be found by several routes. Fourteen were found only by recall. Four have no route flag.[^tesla]

[^tesla]: They are Tesla events (three first reports and one escalation) created by hand when a broad 2025 case about reactions to Elon Musk's public conduct was split into its dated acts, so no discovery route applies.

Each candidate was screened against the scope rules and dated. The event date is the first credible public report of that stage: a named mainstream outlet, a regulator or court record, a company statement, or original documentation. A report after 16:00 ET, or on a weekend or holiday, moves to the next trading day. A second, independent source must confirm the date and the nature of the report, within three days before to one day after day 0. Three events fail this rule and are dropped.

The locked event list has 179 screened events. Of these, 143 are included, from 125 stories at 70 firms. Of the 36 excluded, 27 were ruled out of scope at screening (18 by the scope rules, 9 borderline cases by my own decision), 4 involve firms that were not in the S&P 500 on the event date, 3 fail the two-source rule, and 2 were split or withdrawn. S&P 500 membership was checked against CRSP's constituent list, and every included event before 2026 is a member on day 0. Of the 143 included events, 120 are first reports, 11 escalations, 7 departures of the leader, 2 investigations, 2 legal steps and 1 outcome in the leader's favor. Each event is matched to one CRSP security: the common stock, or the most liquid class for dual-class firms.

Two further labels separate clean tests from noisy ones. An event is in the core tier when the conduct is personal and not tied up with the firm's business, and in the adjacent tier when the firm itself faces claims over the conduct, the conduct is part of a wider firm crisis, or it concerns the firm's own products or policies. Core and adjacent events are never pooled; of the 143 included events, 108 are core and 35 adjacent. Other news in the same days would mix with the conduct news, so each event is flagged, not dropped, if within two trading days the firm released earnings, filed an 8-K with other material news, or had another sample event, or if the date falls in the 2008–09 financial crisis or the first months of COVID-19.[^flags] An event with none of these flags is clean. The headline sample for H1 is fixed in advance as first reports by core leaders, in the core tier, that are clean. It contains 33 events at 27 firms. Table 1 traces the full sample, and Table 2 describes the 113 first reports with returns.

[^flags]: Material 8-K news means Items 1.01, 2.01 or 4.02, or Items 7.01 and 8.01 when a hand check found business news. For firms with four or more events, news released without an 8-K was also checked by hand. A scheduled FOMC decision on day 0 is flagged separately and does not affect the clean label.

{{T1}}

{{T2}}

### 3.3 Coding the conduct

Each event was coded for conduct type, severity, credibility of the source and the firm's response from a packet that hides its identity. A packet holds up to six headlines from day 0 and the three days before, plus the conduct sentences of the firm's 8-K where one was filed. Firm, leader, brand and other names and all dates are replaced with placeholders, any headline about the stock price is removed, and the packets are shuffled so that their order reveals nothing.

Severity is the highest formal status of the conduct reported as of that event, on a four-level scale: (1) embarrassing only, with no rule broken; (2) a breach of company policy; (3) a civil allegation or lawsuit; and (4) a criminal allegation, arrest or charge. When the firm says that a leader left over conduct or a policy breach but never says what it was, the event is coded as a policy breach of severity 2 and flagged as unspecified.

I coded all 145 packets as coder 1, before any return was computed. A large language model (Claude Sonnet 5.5, run with no tools, no memory and a fixed prompt) coded the same packets independently as coder 2, twice, in separate calls, and its answers stayed sealed until my codes were locked. Agreement between the two coders (Cohen's κ) was 0.90 for conduct type, 0.81 for severity (0.91 quadratic-weighted), 0.68 for firm response and 0.54 for credibility. Coder 2's two runs agreed with each other at κ between 0.77 and 0.94. In a separate call, coder 2 was asked to guess the firm; it named the firm or the leader for 55% of packets. Agreement was about the same on packets it recognized and those it did not (κ for conduct type 0.87 vs 0.92), but recognition means that the packets were not fully blind to a model that may recall the outcome.

Disagreements were settled by six written rules that fix readings of the codebook where the coders split. Of the 116 disagreements, 110 ended at coder 1's code and 6 at coder 2's. Eight of the 110 were not settled by the rules; they were marked for judgment and left at coder 1's code, which I accepted without reviewing them one by one. Two caveats follow: the rules were written after the disagreements were seen, and they were drafted by a model of the same family as coder 2. The final codes were locked, with a file hash, before any return was computed. One event (General Motors, November 2008, in the adjacent tier) was added to the list after the lock and has not been coded; it is in no primary test.

### 3.4 Leader and firm variables

These variables were built after the H1 results were known (Section 4.5). Each was fixed by a written definition before it was built, and the files that hold them contain no returns.

Founder CEO is one when the leader founded or co-founded the firm, from the leader's role, Wikidata or the ExecuComp title, with five hand corrections. Media share is the share of news articles naming the firm in calendar days −365 to −30 that also name the leader, computed from one scan of the GDELT Global Knowledge Graph from July 2014 to December 2025. Because GDELT's coverage starts in 2015, the measure exists only for events from July 2015; it is standardized within two periods (2015–19 and 2020–25), and 119 of 124 events from July 2015 have a value. Firm size is the log of market capitalization on day −30, from CRSP.

Abnormal attention, used for H3, comes from two sources: daily GDELT article counts naming the firm, and English Wikipedia pageviews of the firm's and the leader's articles, available from 1 July 2015. For each source, abnormal attention is the mean over days −1 to +1 less the mean over trading days −250 to −30, divided by the standard deviation over those days, with at least 120 baseline days required. Because pageviews of little-known leaders start near zero, the raw z-scores are very skewed (up to 761). The reported version therefore computes the same z-score on log(1 + views) or log(1 + articles), and the raw version is reported beside it.

The leader's outcome is recorded after the fact and is never used for coding or dating. It is departed if the story includes the leader's exit, stayed if the leader is still in the role 365 days after the first report, and open with less than a year of follow-up by the end of 2025. Stories in which the leader had no role to leave, or left before the first report, are kept out of H4. Of the 125 stories, 56 stayed, 51 departed, 11 are open and 7 are kept out of H4.

### 3.5 Comparison sample of ordinary CEO departures

H5 compares conduct-driven departures with ordinary ones. The comparison sample starts from the 782 departures of S&P 500 CEOs in 2005–2023 in the dismissal data of Gentry et al. (2021) with departure codes 1, 2, 3, 5 and 6, that is, death, illness, dismissal for job performance, retirement and departure for a new opportunity. Day 0 is Gentry et al.'s announcement date where available, otherwise the first Item 5.02 8-K naming the CEO, otherwise a date found by hand; an 8-K accepted at or after 16:00 ET moves to the next trading day.

A departure is planned, and excluded, when it was announced at least six months before the CEO left office. Forced departures follow Parrino (1997) as described by Jenter and Lewellen (2021): a departure is forced if it is reported as forced or, for a CEO under 60, if it is not explained by death, illness or another position and was not announced six months ahead. A departure classed as forced under the second rule reverts to voluntary when the CEO moves to chair, executive chair or vice chair of the same firm. Every case the rules could not settle (211 rows) was checked by hand. This removed 4 exits under a pending takeover, 4 interim or returning CEOs and 1 data error.

The locked list keeps 687 departures at 428 firms: 232 forced and 455 voluntary. The rest were dropped as planned or of unknown timing (70), outside 2005–2023 (15), excluded by the hand check (9) or already in the conduct sample (1).

### 3.6 Returns

Daily returns come from CRSP, and the market index is the CRSP value-weighted index with dividends. Fama and French (1993) three-factor returns are used for robustness. Two of the 132 included events dated before 2026 have fewer than the required 120 valid returns in the estimation window and are dropped, which leaves 130 events with returns, 113 of them first reports. For comparison events, 683 of the 687 have returns.

### 3.7 Personal-shock sample

The shock sample follows the conduct sample's rules for events, dating, the two-source rule and S&P 500 membership; only the kind of news differs. An event is the first public disclosure of a leader's serious illness, medical leave or death, an attack on the leader, or a family tragedy. A shock tied to the leader's own conduct belongs to the conduct sample. Candidates came from four routes: the 34 S&P 500 CEO exits for death or illness in the dismissal data, each traced back to its first disclosure; a keyword rescan of the 34,450 Item 5.02 8-K filings already collected; Wikidata death dates of the leaders and founders on the roster; and recall. There was no news search, because the news budget was spent.

The 337 candidates were screened by hand, and borderline cases went to rulings recorded in the codebook. Every kept first disclosure has a second, independent source dated from three trading days before day 0 to one day after; a company release and its own 8-K count as one source, and so do filing digests. A second coder (a language model working from headlines and filing excerpts only) checked the type and whether the leader was gone on day 0. Agreement was κ = 0.895 on type and κ = 0.909 on whether the leader was gone, and the 14 disagreements were settled before the list was locked.

The locked list has 158 rows: 123 first disclosures, 13 updates and 22 exits. Of the first disclosures, 61 are by core leaders (illness 33, medical leave 14, death 14) and 62 by extended leaders, who enter only one robustness check. No core first disclosure is a violence or family event. Contamination flags follow Section 3.2. The headline shock sample has 47 clean first disclosures at 45 firms (illness 25, medical leave 10, death 12; 37 CEOs and 10 chairs), from 2006 to 2025. In 21 of them the leader is gone on day 0. Two extended-leader events lack enough returns and are dropped, which leaves 156 events with returns.

## 4. Method

This section describes how abnormal returns are measured and tested, the cross-sectional regressions, the tests of drift and of conduct-driven exits, and when each design decision was made relative to the results.

### 4.1 Abnormal returns

Abnormal returns come from a market model estimated by OLS over trading days −250 to −30, with at least 120 valid returns. Any other sample event of the same firm has its own window (days −1 to +20) removed from the estimation window. The Fama–French three-factor model is the robustness version. Cumulative abnormal returns (CARs) are measured over four windows: [−1, +1], the main window; [0, +5]; [0, +20]; and [+2, +20], which measures drift after the initial reaction (H4). The variance of each CAR includes the estimation error of the model. If another event of the same firm falls within 20 trading days, the earlier event is used only for the short windows and is left out of [0, +20] and [+2, +20].

### 4.2 Tests of the mean

H1 is tested on the mean CAR[−1, +1] of the headline sample. I report six two-sided tests: the standardized test of Patell (1976); the test of Boehmer, Musumeci and Poulsen (1991, BMP), which allows the event to raise the variance; the adjustment of BMP by Kolari and Pynnönen (2010, KP) for cross-correlation when events cluster in time; the rank test of Corrado (1989) in its multi-day form (Campbell and Wasley, 1993); the generalized sign test of Cowan (1992); and a firm-clustered t-test. The KP test was chosen in advance as the reported test.

The tests were checked on 1,000 placebo samples of random non-event dates for the same firms before any real return was seen. With 33 events and the market model, the rejection rate at the 5% level was 5.6% for Patell, 4.7% for BMP, 4.2% for KP, 4.9% for the rank test and 6.0% for the sign test. A −2% day-0 effect was detected 95–99% of the time.

### 4.3 Cross-sectional regressions

H2 asks whether more severe conduct brings a larger fall. The primary regression, fixed in the codebook before any return was seen, is

$$ \mathit{CAR}_i[-1,+1] = \alpha + \beta_1\,\mathit{Severity}_i + \beta_2\,\mathit{Founder}_i + \beta_3\,\mathit{MediaShare}_i + \beta_4\,\ln \mathit{MV}_i + \gamma_{p(i)} + \varepsilon_i $$

where Severity runs from 1 to 4, Founder is the founder-CEO indicator, MediaShare is the standardized media share, ln MV is log market capitalization on day −30, and γ are effects for the periods 2005–14, 2015–19 and 2020–25. The sample is core-tier first reports by core leaders, clean or not. That sample has 57 events to 2025, 55 of them with returns. Media share exists only from July 2015, so the primary model runs on the 47 events from then on. A model without media share uses all years (55 events).

Beside the primary model I report three variations: year fixed effects in place of period effects; clean events only; and robustness runs that drop one group at a time, use three-factor CARs, or add extended leaders with role dummies. The groups dropped are unspecified conduct, political posts, events where the conduct and the leader's exit were announced together, and Tesla, which has 13 of the 47 events from July 2015. H3 regresses the absolute CAR[−1, +1] on the H2 terms plus the attention measures, from 2015 on, and tests the attention coefficients and the gain in R² over the same model without them. H6, labeled exploratory in advance, adds the interactions of severity with founder CEO and with media share to the H2 model.

There are only 24 firm clusters in the primary model, and some firms have many events. The reported p-value is therefore a wild-cluster restricted bootstrap with the null imposed, the six-point weights of Webb (2023) and 9,999 draws, clustered by firm. The firm-clustered t with G − 1 degrees of freedom is reported beside it. Before any real regression was run, both were checked on 1,000 sets of simulated returns with no true effect, in the real H2, H3 and H6 designs. At the 5% level, the clustered t rejected 5.9–17.6% of the time for every slope except media share, and 18.6–25.1% for media share; the bootstrap rejected 4.2–7.6% of the time, and 6.3–8.6% for media share. I therefore treat media-share p-values as unreliable.

### 4.4 Drift and conduct-driven departures

H4 asks whether the price partly recovers after the first report when the leader stays, and does not when the leader departs. For first reports with a full 20-day window, I report by leader outcome the mean CAR[−1, +1], the mean and median CAR[+2, +20], and the share of events whose later move has the opposite sign. The contrast is the difference in mean CAR[+2, +20] between stayed and departed, estimated by OLS on a stayed dummy with the same bootstrap.

For H5, the conduct side is every included departure stage plus every first report in which the conduct and the CEO's exit were announced together: 19 events with returns. Two variations are reported, CEO only (17) and all roles (40). The comparison side is all 683 unplanned ordinary departures, with the 229 forced departures alone as a second comparison. I compare CAR[−1, +1] with a difference in means and with a pooled regression on a conduct dummy that controls for founder CEO, firm size, a forced dummy (conduct exits count as forced) and year dummies. On simulated returns with no true effect, the bootstrap rejected 5.0–5.5% of the time at the 5% level.

### 4.5 Timing of design decisions and multiple testing

The design was written down before any data were examined, and every later change was logged with its date and reason. The changes fall into three groups. Before any return was computed, the coding packets, the codes, the adjudication rules, the event list and the comparison list were locked with file hashes; returns were then computed and sealed, the pipeline was tested on placebo dates, and H1 was unsealed once, with its sample, window and test fixed.

After H1 was seen but before any H2 to H6 result, six choices were made, and the H2 to H6 regressions use the same events. Three period effects replace year fixed effects in the primary regression, because year effects would use up about 16 of 57 degrees of freedom; media share is measured from GDELT; the conduct side of H5 is defined as in Section 4.4; the bootstrap is the reported test; attention enters in logs; and a model without Tesla is added.

After all results were seen, I added a Holm (1979) adjustment across the six headline tests, one per hypothesis (Section 5.6). For H3 and H6, which each test more than one coefficient, the smallest p-value times the number of coefficients serves as that hypothesis's p. The unadjusted p-values remain the pre-set tests. Two H1 checks that the codebook listed in advance, dropping events with an unknown report time and events with an FOMC decision on day 0, were also run only at this stage (Appendix Table A1).

The personal-shock tests use the models, windows and estimation rules of Section 4.1; their estimation windows also skip the firm's conduct-event windows. S1 is tested with the KP test, as H1. S2 regresses CAR[−1, +1] on a conduct dummy over the pooled headline conduct events, as locked, and the headline shock events. S3 regresses it on an indicator for a leader gone on day 0 within the headline shocks. Both use the wild-cluster restricted bootstrap by firm, and the robustness versions were fixed with the hypotheses; for S2 the conduct side follows each change. The shock list was locked with a file hash before any shock return was computed, and placebo checks on the shock firms came first. At the headline size of 47 events, the KP test rejected 4.6% of the time with no effect and 99.2% of the time with a −2% day-0 effect. A simulation of S2 at the real sample sizes gives a power of 32% for a true difference of 1 pp, 73% for 2 pp and 98% for 3 pp. Two process choices were made before the shock returns were seen: S1 to S3 were unsealed straight after these checks, and the contamination hand checks were decided under the rule of Section 3.2 without a separate review.

## 5. Results

### 5.1 The sample

Conduct news about S&P 500 leaders has become much more common in the sample since 2015 (Figure 1). Only 16 of the 113 first reports with returns fall in 2005–14, against 42 in 2015–19 and 55 in 2020–25. Part of this rise is likely due to how events were found, because the news route searches GDELT only from 2015 onwards. Viral incidents are the largest group (45), followed by policy breaches (31) and relationships (18). Most events are mild: 50 have severity 1 and 42 severity 2, while only 14 reach a civil allegation and 6 a criminal one (Table 2). The headline sample is milder still. Of its 33 events, 31 are severity 1 or 2. The leader is coded as the CEO in 28 and as a founder holding a role in 4.

![Figure 1: First Reports of Conduct per Year, by Conduct Group](figures/F2_events_per_year.png)

Note: The figure counts the 113 first reports of conduct with abnormal returns by calendar year of day 0 and conduct group. Relationship combines undisclosed relationships with affairs; Crime or substance combines crime or arrest with substance use. The one first report that has not been coded is shown in grey. The news route (GDELT) covers 2015 onwards only. Data: paper/tables/F2_data.csv.

### 5.2 Does conduct news move prices?

Table 3 reports mean CARs for first reports. In the headline sample, the mean CAR[−1, +1] is −0.62% and the median −0.50%, with 61% of events negative. The pre-set Kolari–Pynnönen test gives p = 0.169 (BMP p = 0.140), so H1 is not supported in the headline sample at the 5% level. The three-factor version gives a mean of −0.55% (p = 0.267). Over longer windows the headline mean is −1.28% for [0, +5] and −1.26% for [0, +20], neither significant (p = 0.147 and 0.672).

{{T3}}

The broader samples tell a different story, and each is negative and significant. Core-tier first reports by core leaders, clean or not, fall by 1.57% (n = 55, KP p = 0.019); core-tier first reports by any leader, clean only, by 1.03% (n = 57, p = 0.004); and all first reports by 1.21% (n = 113, p = 0.005). Adjacent-tier events, where the firm itself is drawn in, have the largest mean, −2.40% (n = 14, p = 0.129), but it rests on few events and a median of only −0.12%.

The gap between the headline sample and the clean-or-not sample matters for interpretation. The events dropped from the headline sample share their days with earnings or other firm news, and they carry a larger mean, so the −1.57% of the broader sample cannot be read as the effect of conduct news alone. Within the headline sample, the result also rests on a small group of events. Dropping the nine events where the conduct was never described takes the mean to −0.16% (p = 0.638). Leaving out one firm at a time moves the mean between −0.78% and −0.37%, and the KP p-value between 0.065 and 0.290.

Figure 2 follows the cumulative abnormal return of the headline first reports over days −1 to +20 and compares it with ordinary unplanned CEO exits. The paths of forced and voluntary exits stay inside the 95% band of the conduct events throughout. At day +20 the conduct events stand at −1.17%, against −0.81% for forced and −0.87% for voluntary exits.

![Figure 2: Cumulative Abnormal Returns after Conduct News and Ordinary CEO Exits](figures/F1_caar_path.png)

Note: Mean cumulative abnormal return (market model, percent) from day −1 to day +20 for headline conduct first reports (n = 29, after dropping events whose window holds a later event of the same firm) and for ordinary unplanned CEO exits, forced (n = 229) and voluntary (n = 454). The shaded band is the 95% interval of the conduct events (±1.96 cross-sectional standard errors, not clustered by firm). Values at day +20 are printed at the end of each line. Data: paper/tables/F1_data.csv.

### 5.3 What explains the size of the reaction?

Table 4 reports the cross-sectional regressions. In the primary model (47 events from July 2015), each step up the four-level severity scale lowers CAR[−1, +1] by 1.46 percentage points (pp; bootstrap p = 0.055). The point estimate is similar with year fixed effects (−1.41, p = 0.105) and with three-factor CARs (−1.19, p = 0.071), and smaller over all years without media share (−0.85, p = 0.146). Two features weaken this result. First, it does not hold on clean events. On clean events alone the coefficient almost vanishes (−0.42, p = 0.753, n = 26; all years −0.05, p = 0.932, n = 33), so the severity gradient comes from the events that share their window with other firm news. Second, the severity scale is thin at the top: only 20 first reports reach severity 3 or 4. H2 is therefore weakly supported at best. The sign is as expected and stable across specifications, but significance is borderline and the effect is absent where the measurement is cleanest.

{{T4}}

Two controls stand out. Larger firms fall more: the coefficient on log market value is −0.93 pp per log unit of market value (p = 0.007), and it is significant in most versions. Media share has a significant coefficient in the primary model (−0.89 pp per standard deviation, p = 0.046), but the bootstrap is known to over-reject for this variable (Section 4.3), and the estimate falls to −0.52 (p = 0.432) once Tesla's 13 events are dropped; I do not treat it as a finding. Founder CEOs show no difference (+0.87, p = 0.346).

If attention drives the reaction, larger abnormal attention should go with larger price moves. Panel A of Table 5 shows that it does not. With all three attention measures (37 events at 14 firms, from 2015), none is significant: abnormal news volume has a coefficient of +0.31 pp per unit of log z (p = 0.137), and the p-values for firm pageviews (p = 0.375) and leader pageviews (p = 0.579) are larger still. Together they add 0.028 to R². Without leader pageviews (45 events) they add 0.011, and with raw rather than log z-scores 0.025. H3 is not supported: attention adds little to what severity and firm traits already explain.

{{T5}}

H6, labeled exploratory in advance, asks whether severity matters more for founders and for leaders whom the press covers heavily. Neither interaction is significant (Table 5, Panel B): the interaction with founder CEO is −0.77 pp (p = 0.543) and the interaction with media share +0.02 pp (p = 0.977). H6 is not supported.

### 5.4 Does the price recover when the leader stays?

H4 predicts that the price partly recovers over days +2 to +20 when the leader stays, and does not when the leader leaves. Table 6 shows the opposite pattern in the primary sample. When the leader stayed (27 events), CAR[+2, +20] averaged −4.45% (median −2.53%); when the leader departed (16 events), it averaged −0.87% (median +0.23%). The difference, stayed minus departed, is −3.58 pp (p = 0.588). It is not significant, and it has the wrong sign for a reversal. Over all first reports the pattern is the same and weaker (−1.96 pp, p = 0.622), and only about half of the stayed events move back in the opposite direction (52%). H4 is not supported. There is no sign that markets overreact to conduct news and then correct when the leader survives; if anything, prices keep drifting down for leaders who stay, although the estimates are too noisy to say so with confidence.

{{T6}}

### 5.5 Is losing the leader what investors price?

H5 compares the 19 events in which a CEO left over conduct, or in which the conduct and the exit were announced together, with the 683 ordinary unplanned exits (Table 7). The mean CAR[−1, +1] of conduct departures is 0.43 pp below that of ordinary ones (p = 0.616). Controlling for founder status, size, forced exit and year, the gap is −0.36 pp (p = 0.676). Against forced exits alone it is −0.31 pp (p = 0.725). Across all 24 specifications (three conduct groups, two comparison groups, two return models and two estimators) the difference lies between −0.71 and +0.06 pp, and no p-value is below 0.45. With a standard error of 0.82 pp, a 95% interval for the headline difference runs from about −2.04 to +1.18 pp. H5 is not supported: the market treats a CEO's exit over conduct much like any other unplanned exit, and a gap of more than about 2 pp below, or 1.2 pp above, ordinary exits is unlikely.

{{T7}}

### 5.6 Adjusting for multiple tests

Six headline tests are run, one per hypothesis. After a Holm adjustment (Table 8), the smallest adjusted p-value is 0.331 (H2), so no hypothesis is supported at the 5% level once the number of tests is taken into account. Because this adjustment was chosen after the results were known, the unadjusted values remain the pre-set tests.

{{T8}}

### 5.7 Blame or sudden news?

The personal shocks separate the content of conduct news from the fact of sudden news about a leader (Table 9). The 47 headline shocks have a mean CAR[−1, +1] of −0.54% (median −0.57%; 66% negative). The KP test gives p = 0.250 (BMP 0.239). The rank test (p = 0.100) and the generalized sign test (p = 0.027) lean more negative, but the pre-set test does not reject, and S1 is not supported. The headline conduct events average −0.62%, the headline shocks −0.54%. The difference is −0.08 pp (p = 0.898), with a 95% interval of about −1.25 to +1.09 pp, so S2 is not supported: in clean cases, conduct news and blameless shocks move prices by about the same small amount. When the leader is gone on day 0 (21 events), the mean is −0.17%; when the leader stays (26), it is −0.84%. The difference, +0.66 pp (p = 0.442), has the opposite sign to S3. After the Holm adjustment fixed in advance, the adjusted p-values are 0.751, 0.898 and 0.884.

{{T9}}

Splits that were not pre-set suggest where the small negative mean comes from. By type, illness (−0.91%, n = 25, p = 0.027) and medical leave (−1.30%, n = 10, p = 0.037) are negative, while deaths are not (+0.86%, n = 12, p = 0.217); neither negative split would survive a Bonferroni adjustment for the three types. Later updates and exits of the same stories show no reaction (−0.57%, n = 10; −0.17%, n = 19). Against the comparison sample's 33 death and illness exits, the conduct headline events differ by +0.33 pp (p = 0.575).

## 6. Robustness and Limitations

### 6.1 Robustness

The codebook fixed four robustness checks for the headline H1 sample, and none changes the conclusion (Table 3). Three-factor returns give a mean of −0.55% (p = 0.267). Dropping events where conduct and exit were announced together gives −0.56% (p = 0.346), and dropping political posts gives −0.48% (p = 0.161). Limiting each firm to at most three events leaves the sample unchanged, since no firm has more than three headline events. The broader samples stay significant with three-factor returns (core tier, core leaders, clean or not −1.70%, p = 0.017; all first reports −1.32%, p = 0.004).

Two further checks were listed in the codebook before any return was computed but run only after all other results were known (Appendix Table A1). After dropping first reports whose time of day is unknown, the headline mean is −0.58% (n = 24, p = 0.231). After dropping events with an FOMC decision on day 0, the headline mean is −0.66% (n = 32, p = 0.152). Dropping both gives −0.62% (n = 23, p = 0.208). Every broader sample stays negative and significant in all three versions, and the fall over all first reports grows to −1.75% (n = 87, p < 0.001) once events with an unknown report time are dropped, so reports dated to the wrong day do not explain the broad results.

Appendix Table A2 lists the severity coefficient in twelve robustness models. All twelve are negative, from −0.62 to −1.39 pp. From July 2015, dropping unspecified conduct, political posts, exits announced with the conduct, or Tesla, or using three-factor returns, gives −1.19 to −1.39 pp (p 0.071–0.187). Over all years without media share the same checks give −0.62 to −1.11 pp (p 0.101–0.286). Adding extended leaders with role dummies gives −1.01 pp (p = 0.032) from July 2015 and −0.66 pp (p = 0.056) over all years; this is the only robustness model in which severity is significant at 5%, and it adds leaders outside the pre-set sample.

The H3 result holds without leader pageviews and with raw z-scores (Table 5). The H4 contrast stays insignificant in every version (Table 6 and Appendix Table A3): it is −2.83 pp (p = 0.564) with three-factor returns, −0.40 pp (p = 0.974) without exits announced with the conduct, and −4.99 pp (p = 0.322) over all first reports without those exits. The H5 result is the same in all 24 specifications (Section 5.5).

Table 9 lists the eight pre-set versions of the shock tests. S1 becomes significant in two of them: clean or not (−0.94%, n = 61, p = 0.020) and without unknown report times (−0.97%, n = 30, p = 0.010); CEOs only give −0.92% (p = 0.061). S2 stays within ±0.63 pp and insignificant in every version but one. Adding extended leaders, conduct events fall 0.97 pp more than shocks (p = 0.020), because shocks to directors and other non-core leaders average about zero (−0.07%). S3 is significant only in that same version, again with the opposite sign (+0.92 pp, p = 0.024). No core first disclosure is a family or violence event, and no firm has more than three, so two versions equal the primary.

### 6.2 Limitations

Four limitations matter most for reading the results; Appendix B gives the full list. First, the samples are small. The headline sample has 33 events at 27 firms, and the primary regression 47 events at 24 firms. The firm-clustered 95% interval for the headline mean runs from −1.54% to +0.30%, so the data rule out a large average fall in clean, core cases but not a modest one. For H2, simulated with the real design, a true effect of −1.5 pp per severity level would be detected by the bootstrap only 19.9% of the time in the primary model, and 24.2% over all years, so the borderline severity result and the nulls for H3 and H6 are weak evidence either way. Second, a few firms carry much weight: Tesla supplies 13 of the 47 events in the primary regression and drives the media-share coefficient, and with 24 clusters even the bootstrap is only approximately right.

Third, several choices for H2 to H6 were made after the H1 returns had been seen (Section 4.5), and the Holm adjustment was added after all results were known. The H2 tables report 17 estimates of the severity coefficient, and only the primary one is the pre-set test; a reader should treat the other 16 as a check on stability, not as further chances to find an effect. Fourth, the second coder is a language model that recognized the firm or leader in 55% of packets, and its codes may draw on memory of the outcome, although agreement was similar for recognized and unrecognized packets.

## 7. Conclusion

This paper asks whether news about the private conduct of a large firm's leader moves the firm's stock price. In a hand-collected, blind-coded and pre-registered sample of S&P 500 leaders, the answer for clean cases is that it does not move it by much. Clean first reports of conduct fall by about 0.6% over three days, an amount that is neither statistically distinguishable from zero nor from the reaction to blameless news of a leader's illness, medical leave or death. The larger falls in broader samples come with other firm news in the same days, and the severity gradient lives in the same events. A CEO's exit over conduct is priced like any other unplanned exit.

More broadly, the results suggest that the moral content of conduct news adds little to what investors in large firms already price. Where conduct news is costly, it tends to arrive with other news about the firm. The evidence is consistent with the earlier finding that executive indiscretions are costly on average, but it locates much of that cost in events where conduct news is mixed with other information. Future work could extend the sample to smaller firms, where a leader's conduct may matter more, and to outcomes such as lawsuits and settlements that unfold over longer horizons than an event window.

## References

Boehmer, E., Musumeci, J. and Poulsen, A. B. (1991). Event-study methodology under conditions of event-induced variance. *Journal of Financial Economics* 30(2): 253–272.

Borelli-Kjaer, M., Schack, L. M. and Nielsson, U. (2021). #MeToo: Sexual harassment and company value. *Journal of Corporate Finance* 67: 101875.

Campbell, C. J. and Wasley, C. E. (1993). Measuring security price performance using daily NASDAQ returns. *Journal of Financial Economics* 33(1): 73–92.

Cline, B. N., Walkling, R. A. and Yore, A. S. (2018). The consequences of managerial indiscretions: Sex, lies, and firm value. *Journal of Financial Economics* 127(2): 389–415.

Corrado, C. J. (1989). A nonparametric test for abnormal security-price performance in event studies. *Journal of Financial Economics* 23(2): 385–395.

Cowan, A. R. (1992). Nonparametric event study tests. *Review of Quantitative Finance and Accounting* 2(4): 343–358.

Davidson, R., Dey, A. and Smith, A. (2015). Executives' "off-the-job" behavior, corporate culture, and financial reporting risk. *Journal of Financial Economics* 117(1): 5–28.

Fama, E. F. and French, K. R. (1993). Common risk factors in the returns on stocks and bonds. *Journal of Financial Economics* 33(1): 3–56.

Gentry, R. J., Harrison, J. S., Quigley, T. J. and Boivie, S. (2021). A database of CEO turnover and dismissal in S&P 1500 firms, 2000–2018. *Strategic Management Journal* 42(5): 968–991. Data: CEO Dismissal Database, version of 26 November 2025.

Hayward, M. L. A., Rindova, V. P. and Pollock, T. G. (2004). Believing one's own press: The causes and consequences of CEO celebrity. *Strategic Management Journal* 25(7): 637–653.

Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2): 65–70.

Huson, M. R., Malatesta, P. H. and Parrino, R. (2004). Managerial succession and firm performance. *Journal of Financial Economics* 74(2): 237–275.

Jenter, D. and Lewellen, K. (2021). Performance-induced CEO turnover. *Review of Financial Studies* 34(2): 569–617.

Johnson, W. B., Magee, R. P., Nagarajan, N. J. and Newman, H. A. (1985). An analysis of the stock price reaction to sudden executive deaths: Implications for the managerial labor market. *Journal of Accounting and Economics* 7(1–3): 151–174.

Kolari, J. W. and Pynnönen, S. (2010). Event study testing with cross-sectional correlation of abnormal returns. *Review of Financial Studies* 23(11): 3996–4025.

Lins, K. V., Roth, L., Servaes, H. and Tamayo, A. (2024). Sexism, culture, and firm value: Evidence from the Harvey Weinstein scandal and the #MeToo movement. *Journal of Accounting Research* 62(5): 1989–2035.

Nguyen, B. D. and Nielsen, K. M. (2014). What death can tell: Are executives paid for their contributions to firm value? *Management Science* 60(12): 2994–3010.

Parrino, R. (1997). CEO turnover and outside succession: A cross-sectional analysis. *Journal of Financial Economics* 46(2): 165–197.

Patell, J. M. (1976). Corporate forecasts of earnings per share and stock price behavior: Empirical tests. *Journal of Accounting Research* 14(2): 246–276.

Securities and Exchange Commission (2004). Additional Form 8-K disclosure requirements and acceleration of filing date. Release No. 33-8400.

Warner, J. B., Watts, R. L. and Wruck, K. H. (1988). Stock prices and top management changes. *Journal of Financial Economics* 20: 461–492.

Webb, M. D. (2023). Reworking wild bootstrap-based inference for clustered errors. *Canadian Journal of Economics* 56(3): 839–858.

## Appendix A. Further Robustness

Table A1 reports the two H1 checks that the codebook listed before any return was computed but that were run only after all other results were known. Table A2 reports the severity coefficient of Table 4 in each of the twelve robustness specifications, and Table A3 repeats Table 6 with three-factor returns.

{{T3b}}

{{T4b}}

{{T6b}}

## Appendix B. Limitations in Detail

Small samples and low power. Beyond the points in Section 6.2, the placebo checks show that a −2% effect would almost always have been detected in the headline sample, so the null there is informative about large effects only. With 47 headline shocks, S2 has a power of about 32% for a 1 pp difference, so the data rule out a large gap between conduct news and blameless shocks, not a small one.

Concentration in a few firms. Leaving out one firm at a time moves the headline H1 mean between −0.78% and −0.37%. Standard errors are clustered by firm, but with 24 clusters even the bootstrap is only approximately right, and it over-rejected for media share in simulation.

Decisions made after results were known. The H1 test was run once on a sample, window and test fixed in advance. The choices made for H2 to H6 after the H1 returns had been seen were the period effects in place of year effects, the bootstrap as the reported test, the log attention measures, the run without Tesla and the conduct side of H5.

How events were found. The news route covers only 2015 onwards, and two large news archives were left unused because of their terms of use. The 16 first reports before 2015 were found through the dismissal data, 8-K filings and recall. This tilts the early sample towards conduct that ended in a dismissal or a filing, and towards cases well enough known to be remembered. Fourteen included events were found only by recall. The planned search of Wikipedia pageview spikes was never run, so viral incidents with little press coverage may be missing.

Coding. Agreement on credibility was only moderate (κ = 0.54). The rules that settled disagreements were written after the disagreements were seen, by a model of the same family as coder 2. One adjacent-tier event (General Motors, 2008) has not been coded and is outside every headline test. Severity is coded as of each event from headlines only, so it measures what the market could read that day, not what was later established.

Event dates and other news. In 26 of the 113 first reports (9 of the 33 headline events), the time of day of the first report is unknown. The event is then kept on its calendar day, and a report after the close would place the reaction on day +1, which the [−1, +1] window still covers. Dropping these events, or events with an FOMC decision on day 0 (2 first reports, 1 in the headline sample), changes no conclusion (Section 6.1). CPI and employment-report days are not flagged, because no reliable date source was available in automated form. Firm news released without an 8-K was checked by hand only for firms with four or more events.

The comparison sample. The Parrino rule judges a departure by the CEO's age only when the CEO is under 60. Most comparison CEOs are 60 or older (426 of 687), and these are coded forced only when the dismissal data code a dismissal or the press says the CEO was pushed out (71 of them). The forced group is therefore probably too small and the voluntary group mixed. Four announcement dates were inferred to the day rather than read from a dated filing. Exits under a takeover were removed when the hand check found them, but others may remain. The comparison sample ends in 2023, while the conduct sample runs to 2025.

Measures of prominence. Media share counts GDELT articles in which the firm and the leader are both recognized by name matching. It depends on how GDELT parses organizations and people, and it measures press prominence, not the leader's importance to the firm. Leader pageviews are missing for leaders without their own Wikipedia article, which cuts the full H3 model to 37 events at 14 firms.

Scope. The sample covers large US firms only. Eleven events from 2026 wait for the next CRSP update. The personal-shock sample has no news route, so illnesses that leave the leader in place and family events are probably under-found; it has no core family or violence event at all.
