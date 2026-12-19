# Phase 4 Plan: Cross-sectional tests (H2–H6)

**Status:** approved 2026-12-11 as drafted (all four recommended decisions; CODEBOOK §14). Step 4.0: E019 packet and coder 2 done, coder 1 pending. Steps 4.1–4.5: done (hand check 2026-12-15; H2, H3, H6 and H4 run on real CARs 2026-12-15). Step 4.6: done (comparison hand check 2026-12-16; list locked, 687 kept; CARs sealed 2026-12-17, 683 with CARs; H5 run 2026-12-17). Step 4.7: done 2026-12-18 (`logs/phase4_results.txt` / `.csv`; s58 reruns reproduce the H2–H6, H4 and H5 files exactly). Open: E019 coder 1; 2026 events when CRSP updates.
**Rules followed:** [CODEBOOK.md](CODEBOOK.md) v0.4, mainly §5 (variables) and §12 (hypotheses, primary regression, robustness).
**Inputs already in place:** sealed and unsealed CARs (`data/sealed/`), locked event list, blind codes (`coding/coded_final.csv`: severity, conduct type, credibility, firm response), `ln_mktcap` (`data/raw/wrds/event_mktcap.csv`).

---

## The honest problem: returns are no longer hidden

H1 is unsealed, and the H2–H6 regressions use the same events, so every Phase 4 variable is built after the CARs are known. To keep that from shaping results:

- **Definitions are fixed in this plan before any variable is built.** Any later change is logged in CODEBOOK §14 with the reason, and the pre-change version is reported too.
- **Variables come from mechanical rules or public facts** (ExecuComp, Wikipedia pageviews, dated news), not judgment calls.
- **Variable files carry no CAR columns.** The merge with CARs happens only in the regression script.

---

## What each hypothesis needs, and what exists

| Hypothesis | Needs | Status |
|---|---|---|
| H2 severity | `severity`, `founder_ceo`, `ceo_media_share`, `ln_mktcap`, year | severity and ln_mktcap done; founder_ceo and media share missing |
| H3 attention | abnormal news volume and Wikipedia pageviews, 2015+ | missing. Route D4 (Wikipedia spikes) was never run, so "without D4-only events" does not apply |
| H4 reversal | `leader_outcome` for each first report | missing (7 `OUTCOME_DEPART` and 35 `exit_same_day` first reports give part of it) |
| H5 vs ordinary exits | comparison-sample CARs (old step 3.6) | Gentry list filtered to S&P 500 (782 departures, codes 1, 2, 3, 5, 6); planned/forced filters and prices missing |
| H6 centrality | `founder_ceo`, `ceo_media_share` | as H2 |

**Sample sizes (events to 2025-12-31):** primary regression sample (core tier, core leaders, `FIRST_REPORT`) = 57 events, 33 of them clean; 49 from July 2015 on. All first reports = 115.

---

## Steps

### 4.0 Finish coding
- Code GM E019 (adjacent tier, so not in the primary regression) through the §10 route: coder 1 first pass, coder 2 (`claude -p`), adjudication.

### 4.1 Leader variables (`src/s51_leader_vars.py`, ExecuComp in `.venv-wrds`)
- ExecuComp access checked 2026-12-11: `comp_execucomp.anncomp`, 1992–2026.
- **`founder_ceo`:** 1 if `leader_role = founder_in_role`, or the Wikidata roster lists the leader as a founder. Hand-check list for you.
- **`ceo_chair`, `ceo_age`, `ceo_tenure_yrs`:** from ExecuComp for the fiscal year before day 0. Exploratory only, per §12.
- **`repeat_conduct`:** from the event list (the same leader has an earlier `story_id`).
- **`leader_outcome`, `days_to_outcome`:** first pass from the event list (`OUTCOME_*` stages, `exit_same_day`), then ExecuComp and Gentry departure dates, then a dated public source for the rest. One source per row; you check it. "Open" if no outcome by 2025-12-31.

### 4.2 `ceo_media_share` (§5: share of firm news articles in days [−365, −30] that name the leader)
- BigQuery has about $4.40 left of the $30 cap. A full-year GKG scan per event likely costs more [VERIFY: dry runs are free, so check this first].
- See decision 2.

### 4.3 Attention for H3 (`src/s52_attention.py`, 2015+)
- **Wikipedia pageviews:** daily views of the leader's and firm's articles from the Wikimedia REST API. Data starts 2015-07-01. Free, under the API's terms, with a descriptive User-Agent that contains no personal details. Abnormal attention = mean views on [−1, +1] as a z-score against the firm's own [−250, −30] trading-day baseline.
- **News volume:** the same z-score built from daily article counts naming the firm. Source depends on decision 2.

### 4.4 Regressions (`src/s53_cross_section.py`)
- OLS written with numpy (statsmodels and scipy are not installed), as in s49/s50.
- Firm-clustered standard errors with t(G−1). About 30 clusters, so add a wild-cluster bootstrap check (decision 4).
- **H2:** the §12 primary regression.
- **H3:** the primary regression plus the attention z-scores on |CAR| (incremental R², attention coefficient).
- **H6:** `severity × founder_ceo` and `severity × ceo_media_share`, labelled exploratory.
- **Robustness (§12):** without `conduct_unspecified`, without `political`, without `exit_same_day`, and extended leaders with `leader_role` dummies. Also FF3 CARs beside the market-model CARs.

### 4.5 H4 reversal (descriptive)
- Mean CAR[+2, +20] by `leader_outcome`, next to CAR[−1, +1] for the same events.
- `truncated_20` events are left out, as in H1.

### 4.6 Comparison sample and H5 (old step 3.6)
- **Filters on the Gentry S&P 500 list:**
  - *planned:* announced ≥ 6 months before the CEO left office (Gentry dates);
  - *forced:* Parrino rule, with age from ExecuComp and step 1 from the Gentry notes text, the first pass hand-checked.
  - Drop any departure that is also in the conduct sample.
- **Seal again:** lock the comparison list (hash in §14) before computing its CARs, then run the same s46–s48 pipeline. Only its PERMNOs are pulled, with the same estimation-window rules.
- **H5:** conduct-driven CEO departures vs unplanned non-conduct departures. Report the difference in means, then a pooled regression with a conduct dummy and controls (`founder_ceo`, `ln_mktcap`, `forced`, year).

### 4.7 Report
- `logs/phase4_results.*`, CODEBOOK §14 rows, run notes.

---

## Decisions needed from you

1. **Primary-regression sample and fixed effects.** §12 says core tier, `FIRST_REPORT`, core leaders, year FE. That is 57 events over 17 years, so year FE use up about 16 of 57 degrees of freedom.
   - *Recommended:* keep the pre-registered sample (clean and not clean, n 57) and replace year FE with three period dummies (2005–14, 2015–19, 2020–25). Report the year-FE version and the clean-only version (n 33) beside it. Log the change in §14.
2. **Source for `ceo_media_share` and news volume.**
   - (a) GDELT on BigQuery, if a dry run fits the ~$4.40 left.
   - (b) GDELT DOC 2.0 API, free, coverage from 2017 only [VERIFY].
   - (c) Wikipedia pageview ratio (leader article ÷ firm article over [−365, −30]) as a labelled proxy, from July 2015.
   - *Recommended:* dry-run (a) first. If it doesn't fit, use (c) for `ceo_media_share` and pageviews alone for H3 attention, logged as a definition change.
   - Either way, events before July 2015 (8 of 57) have no measure. *Recommended:* run the full model from July 2015 on (n 49) and a model without media share on all years.
3. **Which conduct departures count for H5.** `OUTCOME_DEPART` alone has 7 events, which is too few.
   - *Recommended:* add `exit_same_day` first reports where the leader is the CEO, since conduct and exit were announced together. That gives about 35–40 events.
4. **Few-cluster inference.**
   - *Recommended:* clustered t with G−1 df as the reported test, plus a wild-cluster bootstrap (Webb weights, 9,999 draws) beside it.

## What I need from you, in order
1. Approve or change this plan and the four decisions.
2. Check the `founder_ceo` and `leader_outcome` first passes when they are ready (step 4.1). That is most of the manual work.
3. Hand-check the forced/voluntary first pass for the comparison sample (step 4.6).
