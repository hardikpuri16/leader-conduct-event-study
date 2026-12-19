# Phase 6 Plan: Personal-shock sample (P)

**Status:** approved 2026-12-18 with all four recommended decisions (CODEBOOK §14). Step 6.0: §1.3 and §12.1 locked 2026-12-18 (hashes in §14; `src/p_lock_check.py`). Step 6.1: done 2026-12-18 and corrected after review (337 candidate rows; `src/s62`–`s64`, `data/interim/p_candidates_raw.csv`). Step 6.2: first pass started 2026-12-18 (`src/s65_p_screen.py`, `s65a_p_crsp_member.py`; hand decisions in `data/interim/p_screen_decisions.csv`): core stories screened, rulings R1–R4 applied, source check done (65 first disclosures, 60 core); second sources done; extended stories screened (rulings E1–E3 accepted) and source-checked; §7.6 window audit done; coder 2 check done (κ 0.895 type, 0.909 gone_day0; 14 disagreements settled). **Step 6.2 done 2026-12-19: list locked** (`data/shock_list_locked.csv`, 158 rows, 123 first disclosures: 61 core, 62 extended; sha256 in CODEBOOK §14). **Steps 6.3–6.5 done 2026-12-19:** prices, flags, placebo and sealed CARs (`s47/s48 --shock`, `s68`); S1–S3 unsealed once (`s69`): none supported (S1 −0.54%, p = 0.250; S2 −0.08 pp, p = 0.898; S3 +0.66 pp, p = 0.442); draft sections, Table 9 and Word export updated. **Phase 6 complete.**

**Why:** the paper's limits section says the study "cannot say whether markets react to the conduct itself or to any sudden news about a leader." News that happens *to* a leader (illness, medical leave, death, an attack, a family tragedy) brings similar attention and key-person risk but no blame. Comparing the two answers that open question.

**What already exists and can be reused:**
- **Seeds:** the Gentry data give 34 S&P 500 CEO exits since 2005 for death (code 1: 14) or illness (code 2: 20). All 34 are in the locked comparison list. Gentry's date can be the exit, not the first disclosure, so each needs re-dating.
- **8-K text:** 34,450 Item 5.02 filings from 2005 to 2025 are already stored as text (`data/raw/edgar/text_5_02`). They can be rescanned offline for death, illness and medical-leave wording with no new SEC requests.
- **Pipeline:**
  - S&P 500 membership checks;
  - contamination flags (earnings, 8-K items, FOMC days);
  - the CRSP pull (new firms only, through WRDS);
  - the sealed CAR step (s48) and the test functions (s49).
- **Coder 2:** the `claude -p` route used before, under your Pro plan.

---

## Ground rules (same as Phases 2–4)

- **Hypotheses, samples and tests are written into the codebook and locked before any candidate is collected.** Everything decided later is logged with its date and reported as such.
- **Lock the event list before any return is computed.** Returns stay sealed until the list and codes are locked; the tests are unsealed once.
- **The conduct results do not change.** H1–H6, the comparison sample and the Holm family stay exactly as reported. The P sample gets its own small family of tests.
- **Headlines and metadata only;** no paywalled text. Official APIs, terms of use and rate limits as before.

---

## Steps

### 6.0 Write the rules into the codebook (before any collection)
- Event definition, the five types (§1.3), stages (first disclosure, update, exit or death), the dating rule and the two-source rule, copied from the conduct sample.
- **Headline sample** (mirrors H1): first disclosures, core leaders, clean.
- **Pre-set hypotheses**, kept few because the sample will be small:
  - **S1:** first disclosures of a personal shock have a negative mean CAR[−1, +1].
  - **S2 (the main contrast):** the mean CAR[−1, +1] of headline conduct events differs from that of headline shock events. This is a two-sample test, firm-clustered, with the wild-cluster bootstrap as in H5.
  - **S3:** within shocks, the CAR is more negative when the leader leaves or dies than when the leader stays.
- Holm across S1–S3, set in advance this time.
- **Lock:** the section is hashed in §14.

### 6.1 Find events
- **P1, Gentry seeds:** the 34 death and illness exits, each traced back to the first public disclosure.
- **P2, 8-K rescan:** keyword scan of the stored Item 5.02 texts, for example "passed away", "medical leave", "diagnosed", "health reasons" and "leave of absence".
- **P3, Wikidata:** S&P 500 CEOs and founders whose date of death falls while they held the position (deaths in office) [VERIFY coverage].
- **P4, news:** see decision 2.
- **P5, recall:** flagged, as before.

Every candidate records each route that found it.

### 6.2 Screen, date and lock the list
- Scope check, first-disclosure date, two-source rule and S&P 500 membership on day 0, as in Phase 2.
- **Borderline cases go to you,** as the 2026-11-16 rulings did.
- **Coding** (decision 4).
- **Lock:** list hash in §14.

### 6.3 Returns (sealed)
- Pull CRSP data for new PERMNOs.
- Set the contamination flags.
- Compute CARs with the unchanged s48 settings; placebo-check the pipeline on the new firms.
- Results stay sealed.

### 6.4 Unseal S1–S3 once
- One script, like s50, reports S1–S3 and the Holm result.
- Pre-set robustness: three-factor returns; without FAMILY and VIOLENCE; CEO only.

### 6.5 Write-up
- A new results section; the introduction, abstract and limits updated.
- New tables, s60 checks extended, Word re-exported.

---

## Decisions for you

1. **Where the results go.**
   - *Recommended:* in this paper, as a new section with its own pre-set tests. It answers the paper's own open question.
   - *Alternative:* a separate follow-up paper, leaving the current draft as it is.
2. **News search (P4).** BigQuery spend is $27.38 of the $30 cap, so a GDELT scan like D2 is not affordable within the cap.
   - *Recommended:* no news route. Rely on P1–P3 and P5, and report the gap as a limit. Deaths and exits are covered well; illnesses where the leader stays and family events are covered worse.
   - *Alternative:* raise the cap by an amount you choose, after a dry-run cost estimate.
3. **Scope of types.**
   - *Recommended:* all five types in the sample. FAMILY and VIOLENCE are probably rare, so they are reported but also dropped in a robustness run.
   - *Alternative:* only ILLNESS, MEDLEAVE and DEATH.
4. **Coding.** Shock events need no severity scale. The type and whether the leader stays are mostly factual.
   - *Recommended:* Claude assigns type and outcome at screening and coder 2 checks them blind from the headlines; you settle disagreements.
   - *Alternative:* full blind two-coder packets as in Phase 3, which is slower but the same standard as the conduct sample.

**Expected size and power [estimate, not checked]:** perhaps 40–80 first disclosures in total, fewer in the clean headline sample. S2 will have low power for differences under about 2 percentage points, and the paper should say so before the results are known.

**Your work in this phase:** approve this plan and the §6.0 rules; rule on borderline cases; settle coding disagreements (decision 4). E019 can be coded at any point.
