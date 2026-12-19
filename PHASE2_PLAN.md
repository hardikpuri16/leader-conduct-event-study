# Phase 2 Plan — Event Collection

**Status:** draft for approval. Nothing here is built yet.
**Rules followed:** [CODEBOOK.md](CODEBOOK.md) v0.2.
**Main aim:** personal conduct of S&P 500 CEOs/founders → stock price. The comparison sample is secondary.

---

## Fixed settings

- **EDGAR User-Agent:** name and email from `.env` (`EDGAR_USER_AGENT`) (sent only to sec.gov). Rate ≤ 10 requests/second.
- **No paywalled article text.** News sources give headlines, dates, URLs and metadata only. 8-Ks and press releases are public.

---

## Steps

### 2.1 Gentry load (both samples)
- Download Gentry v. 2025-11-26 from Zenodo (CC BY 4.0); record the file hash.
- Keep events from 2005-01-03 on; drop code 9.
- **Code 4 → conduct seeds (D1).** Each is traced back to its first report in step 2.6.
- **Codes 1, 2, 3, 5, 6 → comparison sample.** Codes 7 and 8 are set aside for review.

### 2.2 S&P 500 membership filter
- CRSP once WRDS is active; until then `fja05680/sp500` by ticker and date, every match checked by hand.

### 2.3 Leader roster
- For each S&P 500 firm and date: CEO name, plus founder or chair if they are the public face.
- Source: ExecuComp once WRDS is active; until then Gentry names + Wikidata. Gaps are filled by hand.
- Each leader is linked to their English Wikipedia article title (for D4).

### 2.4 EDGAR pull
- Filing index for every CIK that was an S&P 500 member since 2005.
- Kept: Item 5.02 (D3 discovery and dating), Item 2.02 (earnings exclusion), Items 1.01/2.01/4.02 (other-news flags).

### 2.5 Discovery
| Route | What is built |
|---|---|
| **D2 News** | See [D2_NEWS_PLAN.md](D2_NEWS_PLAN.md). Guardian dropped (its terms ban this use); NYT only if its terms allow. Original idea: query GDELT (2015+) and NYT for name × conduct terms (affair, relationship, harassment, misconduct, assault, arrest, DUI, lawsuit, investigation, drunk, video, viral, apology, …). Store headline, date, outlet, URL. |
| **D3 8-K wording** | Keyword scan of 5.02 filings and their press releases for conduct wording. |
| **D4 Wikipedia spikes** | Daily pageviews (Wikimedia REST API, from 2015-07) for each leader article; list days ≥ 5 SD above the trailing 90-day mean. Threshold first checked on a handful of known events. |
| **D5 Recall** | The candidate list from the project brief, run through the same checks. |

Candidates from all routes are merged into one list with `disc_*` flags.

### 2.6 Screening and dating (manual, with my help)
For each candidate story:
1. Is it personal conduct in scope (§1.1)? Which tier (§6)?
2. Split into stages (§2) and date each stage per §7, with two sources.
3. Apply exclusion rules (§8). Every drop goes to `data/exclusions.csv` with its reason.

I can do the first pass on each story (reading headlines and 8-Ks and proposing type, stage and dates). You confirm or correct each one. This step is where most of the work is.

### 2.7 Contamination flags
- Earnings ±2 and other firm news ±2: from step 2.4.
- Macro day 0: FOMC dates (Federal Reserve site), CPI and Employment Situation dates (BLS archives).
- Crisis periods: fixed in the codebook.

### 2.8 Blind coding (§10)
Anonymised packets → you code → coder 2 codes → κ → adjudication → lock.

### 2.9 Output
`data/event_log_conduct.csv`, `data/event_log_comparison.csv`, `data/exclusions.csv`.

---

## Expected size (rough, unverified)

- **Conduct sample:** likely tens to low hundreds of stories over 2005–2026. Each can have several stages. The count will be measured, not assumed.
- **Comparison sample:** several hundred departures, already coded by Gentry.

---

## Open-source tools to reuse (found 2026-11-11; licences and accuracy still to check)

| Need | Candidate | Note |
|---|---|---|
| S&P 500 point-in-time membership | `fja05680/sp500`; `arielNacamulli/pitindex` (from 2005-01-03); `OjasPhadake/snp500` (changes with provenance) | Cross-check two against each other until CRSP is available. Avoid repos that redistribute CRSP data (licence problem). |
| EDGAR filings and 8-K items | `dgunning/edgartools` (MIT) | Known bug with "Item - 5.02" headings (issue #1773, reported fixed); test on real filings. |
| Event-study tests (Patell, BMP) | Python port of Stata `eventstudy2` in `kennethkhoocy/applied-micro-skills` | Use to validate our own code, not as a black box. Kolari–Pynnönen: R `EventStudy` package. |
| Wikipedia pageviews | `mwviews` (Wikimedia, MIT) | Last updated 2022; the REST API is simple enough to call directly if needed. |
| Fama–French factors | `pandas-datareader` (`famafrench` source) | Fallback: download CSVs from Ken French's site. |
| Tone (LM + FinBERT) | `pysentiment2` (older stemmed LM list); `ProsusAI/finbert` on Hugging Face | Prefer the current LM Master Dictionary from Notre Dame SRAF (check terms). |
| CEO personal-conduct event data | **None found** | The conduct sample has to be built; no public dataset exists. |

---

## Project layout

```
Leader Event Study/
  CODEBOOK.md
  PHASE2_PLAN.md
  data/raw/        downloads, never edited
  data/interim/    filtered and merged tables
  data/            final event logs + exclusions
  src/             Python scripts, one per step
  coding/          packets, coder-2 setup, your coding sheet
  logs/            download dates, file hashes, run notes
```

Python with pandas and requests.

---

## Decisions needed before building

1. **Second coder** (no LLM API key; 16 GB RAM available). Options:
   - **(a) Claude via Claude Code's headless mode (`claude -p`)**, using your existing Claude login, no API key. A script sends each packet as a fresh call with a fixed, versioned prompt and pinned model ID, run from an empty folder so no project files or memory leak in. Each packet is coded twice to check stability. *Recommended.*
   - (b) Local open-weights model via Ollama (an 8B-class model fits in 16 GB). Fully reproducible, less accurate, less likely to recognise events. Backup if (a) fails the recognition check.
   - (c) A classmate.
2. **News sources:**
   - **GDELT on BigQuery: available** (Google Cloud with $300 credits). GKG 2.0 article-level data with tone covers 2015-02 onward. Cost control: every query is dry-run first to show bytes scanned; only the partitioned GKG table and needed columns are queried; a maximum-bytes-billed cap is set on every query. You should also set a budget alert in the Cloud console.
   - **NYT Archive API and Guardian Open Platform:** still needed for 2005–2014. Free keys you register yourself.
3. **Build order:** start with 2.1–2.4 (Gentry, membership, leader roster, EDGAR pull), then stop and review counts with you before discovery.
