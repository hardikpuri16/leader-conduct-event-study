# Phase 3 Plan: Prices and Abnormal Returns

**Status:** approved 2026-11-25 as drafted (all four recommended decisions). Step 3.0 done; event list locked 2026-12-11 (`data/event_list_locked.csv`, hash in CODEBOOK §14). Step 3.1 done 2026-12-11 (all events linked; new lock hash in §14). Step 3.2 done 2026-12-11 (prices, index, factors pulled; all checks pass). Step 3.3 done 2026-12-11 (placebo checks pass; real-event CARs written sealed to `data/sealed/`, not looked at). Step 3.4 done 2026-12-11 (tests validated on 1,000 placebo samples; results in `logs/s49_placebo_validation.*`). Step 3.5 done 2026-12-11 (H1 unsealed; results in `logs/h1_results.*`, summary in CODEBOOK §14). Phase 3 complete except 3.6 (Phase 4).
**Rules followed:** [CODEBOOK.md](CODEBOOK.md) v0.4, mainly §8 rule 6, §9 and §11. Hypotheses (§12) are already fixed.
**Coding is locked** (`coding/coded_final.csv`, §14). No returns have been computed or looked at.

---

## Fixed settings

- **WRDS** runs in its own environment, `.venv-wrds`, because `wrds` pins pandas below 2.3. The login is in `~/.pgpass`, username `hardikpuri`.
- **Storage:** raw pulls go to `data/raw/wrds/` as parquet. They are for this research only and are never shared or committed. All analysis runs in the main `.venv`.
- **Pull size:** only the firms and dates the events need (about 100 PERMNOs). No full-table downloads.
- **CRSP coverage** (checked 2026-11-25): daily stock file, new CIZ format `crsp.dsf_v2`, to 2025-12-31; Fama-French daily factors to 2026-09-30.

---

## The key ordering rule: lock the sample before anyone sees returns

The codes are locked, but some **inclusion and dating** decisions are still open. If we saw returns first, they could sway those decisions. So:

1. Finish the open sample checks (step 3.0) and lock the event list (hash in §14).
2. Build and test the return pipeline on **placebo dates** only (random dates, same firms). Real-event CARs are written to a sealed file and not printed.
3. Unseal real-event results only after both locks.

---

## Steps

### 3.0 Finish the sample checks (you, with my first pass)
These decide which events are in, and on which day:

| Item | Decides | Count |
|---|---|---|
| §7.6 two-source check | §8 rule 5 (drop) | all 145 events; I propose `source_1`/`source_2` from what we already have, you confirm |
| Press-release check for business news | `clean` flag (headline sample) | 42 events |
| Missing report times | §7.2 day-0 shift, `time_known` | 13 events |
| Wexner and Drummond date flags | day 0 | 2 events |
| GM membership | §8 rule 2 | 1 event; settled by CRSP in 3.1 |
| Stage coding | which events count as `FIRST_REPORT`, core tier | check the existing `stage_hint` |

Then the event list gets **locked**: file hash in §14.

### 3.1 Link events to CRSP (`src/s46_crsp_link.py`, WRDS env)
- Match each event's ticker to a CRSP PERMNO valid on day 0 (`crsp.stocknames`, name date ranges), then check that the CRSP company name matches the firm name we already have.
- Known tricky cases, checked by hand: renamed or reused tickers (AABA/YHOO, LB/BBWI, FB/META, CBS/PARA), old GM vs new GM, dual share classes (GOOGL/GOOG, FOXA/FOX, NWSA): use the class the case is about.
- **S&P 500 membership on day 0** re-checked against CRSP's S&P 500 constituent list, replacing the earlier GitHub list. Any disagreement goes to you.

### 3.2 Pull prices (`src/s47_crsp_pull.py`, WRDS env)
- **Daily returns** for each linked PERMNO, from 400 calendar days before day 0 to 40 after: total return, price, shares outstanding, volume (`crsp.dsf_v2`). CIZ returns already include delisting returns [VERIFY when pulled].
- **Market index:** CRSP value-weighted index return (§11), daily, 2004–2025. CIZ index: `crsp.inddlyseriesdata`, INDNO 1000200 (checked 2026-12-11: equals old `dsi` vwretd to 1e-5 over 2004–2024, runs to 2025-12-31). Fallback: the S&P 500 composite return from CRSP.
- **Fama-French 3 factors** plus the risk-free rate, daily (`ff.factors_daily`).
- **`ln_mktcap`** on day −30, from price × shares.
- **Self-check:** every event has day 0 among CRSP trading days; no duplicate PERMNO-dates.

### 3.3 Abnormal returns (`src/s48_abnormal_returns.py`)
- **Estimation window** [−250, −30] trading days, at least 120 valid returns (§8 rule 6, otherwise drop). Remove each other same-firm sample event's own [−1, +20] window from it (§9).
- **Market model** (primary) and **FF3** (robustness), fitted by OLS.
- **ARs** over [−1, +20]. **CARs** over [−1, +1], [0, +5], [0, +20] and [+2, +20]. Each CAR has its own variance, for the tests.
- **§9 truncation:** if another same-firm event falls within 20 trading days after, the earlier event keeps only [−1, +1] and [0, +5] (`truncated_20 = 1`).
- **§8 rule 6:** events missing any return in [−1, +20] are dropped and logged in `data/exclusions.csv`.

### 3.4 Tests (`src/s49_tests.py`)
- Patell, BMP, Kolari–Pynnönen adjusted BMP, and Corrado rank and sign tests (§11), written in Python straight from the papers' formulas.
- **Validation before any real event:** 1,000 placebo samples (random non-event dates, same firms, same sample size). Each test should reject at about 5% under the null, and should detect a −2% CAR inserted on purpose. Results go to `logs/`.
- An R `EventStudy` cross-check is optional, only if you want it, because it needs R installed.

### 3.5 Unseal and report H1
After both locks: mean CARs and the tests for core-tier `FIRST_REPORT` events, clean sample and all events side by side (§8). The regressions for H2–H6 need more variables (`ceo_media_share`, attention) and come in Phase 4.

### 3.6 Comparison sample (H5)
The same pipeline, run on the Gentry departure events. It's a separate step because that sample's own filters (unplanned, Parrino forced/voluntary) are not finished. Phase 4.

---

## Decisions needed from you

1. **Seal real-event returns until the sample is locked** (step 3.0, then placebo-only testing). *Recommended: yes.* It's the only way to say the sample wasn't shaped by results.
2. **The 11 events in 2026** fall after CRSP's end (2025-12-31).
   - (a) *Recommended:* they fail §8 rule 6 for now. They're logged as `price_data_pending` and added when CRSP's next annual update arrives (expected early 2027 [VERIFY]).
   - (b) Use a non-CRSP price source as a labelled robustness check. But each source's terms of service must allow it, and most free sources don't.
3. **Estimation-window cleaning:** remove each other same-firm event's [−1, +20] from the estimation window (§9 says "days around" without a range). *Recommended: [−1, +20]*, matching the CAR window.
4. **Market index fallback:** if CRSP's value-weighted index isn't available in the CIZ tables for 2025, use the S&P 500 composite. *Recommended: yes*, recorded in §14 if used.

## What I need from you, in order
1. Approve or change this plan and the four decisions.
2. Work through the step 3.0 checks with me. That's most of the remaining manual work.
