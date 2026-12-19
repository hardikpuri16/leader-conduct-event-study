# Phase 5 Plan: Write-up

**Status:** approved 2026-12-18 as drafted (all four recommended decisions; CODEBOOK §14). Step 5.0: E019 waits on coder 1. Step 5.1: done 2026-12-18 (`src/s59_tables.py`; Holm in T8; F1 covers days [−1, +20] because the sealed ARs start at day −1). Step 5.2: full draft 2026-12-18; references verified. Step 5.3: `src/s60_check_draft.py`, 139 checks pass. Step 5.4: `paper/draft.docx` via `src/s61_export_docx.py` (python-docx). Open: E019 coder 1.
**Inputs, all on disk:** result files (`logs/h1_results.*`, `logs/phase4_results.*`); locked lists (`data/event_list_locked.csv`, `data/comparison_list_locked.csv`); sealed CARs and daily ARs (`data/sealed/`, ARs run from day −250 to +20); [CODEBOOK.md](CODEBOOK.md) §14 decision log; [PHASE4_RESULTS.md](PHASE4_RESULTS.md).

---

## Ground rules

- **No new tests after seeing the results**, apart from anything you approve in decision 3. Any extra analysis goes in a section labelled "exploratory".
- **Every number in the draft comes from a result file**, through a script, never typed by hand. A checker script compares the draft against the files before each version goes to you.
- **Every decision made after the returns were seen is reported as such.** These are already listed in §14: the period dummies in place of year fixed effects, the adjudication rules, the media-share proxy and the hand exclusions in the comparison sample.
- **References:** only papers already cited in the CODEBOOK, or ones I confirm from the publisher's or author's page. Anything else stays marked [VERIFY] until you check it.

---

## Steps

### 5.0 Close the open items
- **E019, coder 1:** one packet (P146, GM 2008, the Big Three private jets). You code it in `coding/e019/coding_sheet_coder1_e019.csv`. I then adjudicate it under rules A1–A6, update `coded_final.csv` and rerun s58.
  - E019 is in the adjacent tier, so it is not in the primary regression. Only the pooled checks can move, and I report any change.
- **2026 events:** see decision 2.

### 5.1 Tables and figures (`src/s59_tables.py`)
This script reads only the result files and locked lists, and writes to `paper/tables/` (as `.md` and `.csv`) and `paper/figures/`.
- **T1:** sample funnel, from candidates to the locked list to events with CARs (conduct and comparison samples).
- **T2:** event descriptives by tier, conduct type, period and outcome.
- **T3:** H1 CAARs and the five tests, for the headline, core, clean and all samples.
- **T4:** H2 primary regression, with the period-FE, year-FE and clean-only versions side by side.
- **T5:** H3 and H6.
- **T6:** H4 reversal.
- **T7:** H5 conduct exits against ordinary exits.
- **F1:** CAAR path over days [−10, +20]: conduct first reports against forced and voluntary ordinary exits, with 95% bands.
- **F2:** events per year, by conduct type.
- **Figures need matplotlib**, which `.venv` does not have (decision 4).

### 5.2 Draft (`paper/draft.md`)
Introduction; background and hypotheses; data and sample construction; method; results H1–H6; robustness; limits; appendix (codebook summary, decision log, list of events).

### 5.3 Number check (`src/s60_check_draft.py`)
Every figure in the draft must match its source file. This is the PHASE4_RESULTS check extended to the whole draft, and it must pass before a version goes to you.

### 5.4 Export
Markdown is the master copy. pandoc is not installed. Word or PDF output depends on decision 1.

---

## Decisions needed from you

1. **Audience and format.** Is this for a course, a thesis chapter or a journal-style working paper? Is there a length limit or deadline?
   - *Recommended:* a journal-style working paper of about 8,000–10,000 words, written in Markdown, exported to Word through the docx skill (no pandoc needed).
2. **Sample freeze.** Eleven 2026 events wait for CRSP's next annual update ([VERIFY] usually early in the year).
   - *Recommended:* freeze at 2025-12-31 and write up now. The 2026 events become a later, separately labelled update.
3. **Multiple testing.** About 20 related H2 tests are run with no correction.
   - *Recommended:* add Holm-adjusted p-values across the six headline tests (one per hypothesis), labelled as added after the results were seen. Report the unadjusted values beside them.
   - Alternative: no correction, with the issue covered in the limits section only.
4. **Figures.**
   - *Recommended:* install matplotlib into `.venv` and add it to `requirements.txt`.
   - Alternative: tables only.

## What I need from you, in order
1. Approve or change this plan and the four decisions.
2. Code E019 (one packet).
3. Read the draft when it is ready, section by section.
