# Does Leader Conduct News Move Stock Prices? Not in Clean Cases.

An event study of S&P 500 firms, 2005–2025: how stock prices react to news about the private conduct of a firm's leader.
**[Read the paper (PDF, 36 pp.)](paper/paper.pdf)** · [Word copy](paper/draft.docx) · [Code](src/) · [Pre-registration and codebook](CODEBOOK.md)

**Bottom line:** in the 33 cleanest of 113 hand-collected first reports of leader conduct, the mean three-day abnormal return is −0.62% (p = 0.169), too small to tell apart from zero. Broader samples fall by about 1.0% to 1.6%, but those samples add events that share their days with earnings or other firm news.

<img src="paper/figures/F1_caar_path.png" width="640" alt="Cumulative abnormal returns from day −1 to day +20 for 29 headline conduct first reports, 229 forced CEO exits and 454 voluntary unplanned CEO exits; all three paths drift to between −0.8% and −1.2% by day +20, inside the conduct group's 95% band.">

*Cumulative abnormal return after conduct news, compared with ordinary CEO exits (Figure 2 of the paper).*

## Key findings

- **No reliable reaction in clean events:** −0.62% over three days in 33 events with core leaders, conduct unrelated to the business and no other firm news within two trading days. A fall of about 2% would almost always have been detected.
- **Losing the leader is priced like any unplanned exit:** a CEO's exit over conduct differs from 683 ordinary unplanned CEO exits by −0.43 percentage points (95% interval about −2.0 to +1.2).
- **Blame adds little over sudden news:** 47 blameless disclosures of a leader's illness, medical leave or death return −0.54%, close to the −0.62% of clean conduct news (difference −0.08 points, p = 0.898). No headline test survives a Holm adjustment for multiple testing.

## Why it matters

Conduct scandals dominate business news, and boards, investors and governance analysts often assume they destroy value. The results suggest that for large firms the clean price effect is modest at most, and that the large falls reported in broad samples mostly reflect other news arriving at the same time.

## What I did

- **Built the sample by hand** through four independent routes (a CEO-dismissal database, a GDELT news search, a keyword scan of 8-K filings, and recall), dated each event to the first credible public report and confirmed it with a second source.
- **Coded the conduct blind:** two coders worked from packets that hide the firm, leader and date; the second coder was a language model, and agreement and recognition were measured before adjudication.
- **Fixed the hypotheses and tests before seeing any return.** Returns were computed and kept sealed until the event lists and codes were locked (dated record: [CODEBOOK.md](CODEBOOK.md) §14).
- **Separated contaminated events instead of dropping them**, by flagging earnings and other firm news within two trading days, and FOMC decisions, so the paper can show where the broad effect comes from.
- **Added two benchmarks:** 683 ordinary unplanned CEO departures and a separately pre-registered sample of blameless personal shocks.
- **Built a checked write-up:** every number in the paper is recomputed from the result files by [`s60_check_draft.py`](src/s60_check_draft.py) (173 checks).

## Data

| Source | Used for | In this repository? |
|---|---|---|
| Hand-collected event lists (conduct, personal shocks) | The samples | Yes: [`data/event_list_locked.csv`](data/event_list_locked.csv), [`data/shock_list_locked.csv`](data/shock_list_locked.csv), with source URLs |
| Blind-coding packets, both coders' codes, agreement | Conduct type and severity | Yes: [`coding/`](coding/) |
| Gentry et al. CEO Dismissal Database (Zenodo) | Discovery route, comparison sample | No, public download (`s21`) |
| SEC EDGAR 8-K filings | Discovery route, contamination flags | No, public download (`s24`, `s25`) |
| GDELT 2.0 via Google BigQuery | Discovery route, media attention | No, needs a Google Cloud project (billed) |
| Wikidata, Wikipedia pageviews, Federal Reserve FOMC calendars | Leader roster, attention, macro dates | No, public download |
| CRSP daily returns, Fama–French factors, ExecuComp (WRDS) | Returns, leader age | **No: licensed and not redistributed.** Any per-event returns derived from them are also excluded |

Details and how to obtain each input: [`data/README.md`](data/README.md).

## Approach

For each event I compare the stock's return with what a market model, estimated over trading days −250 to −30, would predict, and average the difference across events over days −1 to +1. The reported test, chosen in advance, is the Kolari–Pynnönen version of the Boehmer–Musumeci–Poulsen test, which allows for events that cluster in time; it was checked on 1,000 placebo samples before any real return was seen. Cross-sectional regressions relate the size of the reaction to severity, attention and leader characteristics, with wild-cluster bootstrap p-values clustered by firm.

## Results

| Test | Estimate | p-value |
|---|---|---|
| Clean conduct events (n = 33), three-day abnormal return | −0.62% | 0.169 |
| Severity, per step on a four-level scale (47 core events from July 2015) | 1.46 pp larger fall | 0.055 |
| Conduct exits minus ordinary unplanned CEO exits | −0.43 pp | 95% CI about −2.0 to +1.2 |
| Clean personal shocks (n = 47) | −0.54% | 0.250 |
| Clean conduct minus clean shocks | −0.08 pp | 0.898 |

Full tables: Sections 5 and 6 and Appendix A of the [paper](paper/paper.pdf); table files in [`paper/tables/`](paper/tables/).

## What could be wrong (and what I checked)

- **Small samples:** 33 clean events at 27 firms. A −2% effect would be detected 95–99% of the time, but the 95% interval for the clean mean (−1.54% to +0.30%) does not rule out a modest fall. The severity test had only about 20% power against −1.5 pp per step.
- **Other news in the window:** the main threat. Every event is flagged for earnings and other firm news within two trading days, and the clean and broader samples are reported side by side.
- **A few firms carry much weight:** Tesla supplies 13 of the 47 events in the primary regression, and with 24 firm clusters even the bootstrap is only approximately right.
- **Choices made after seeing results:** six choices for the secondary hypotheses were made after the main result was seen, and the multiple-testing adjustment was added at the end; the paper lists them (Sections 4.5 and 6.2).
- **A language model as second coder:** it recognized the firm or leader in 55% of packets, but agreement was similar for recognized and unrecognized packets.

Full list: [paper Section 6 and Appendix B](paper/paper.pdf).

## Reproduce

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 -m venv .venv-wrds && .venv-wrds/bin/pip install -r requirements-wrds.txt   # WRDS steps only
cp .env.example .env   # then fill in your own keys and EDGAR contact
```

- **From this repository alone** you can rebuild the paper (needs a TeX installation with `pdflatex`): `cd src && ../.venv/bin/python s70_build_tex.py && ../.venv/bin/python s61_export_docx.py`.
- **The full pipeline** runs the scripts in `src/` in number order. Each script's first line names its step in the plan files. Phase 2 (`s21`–`s45`) collects and codes events; Phase 3 (`s46`–`s50`) computes returns and the main test; Phase 4 (`s51`–`s58`) runs the cross-section and the comparison sample; Phase 6 (`s62`–`s69`) builds the personal-shock sample; Phase 5 (`s59`–`s61`, `s70`) builds the tables, checks the numbers and builds the paper. It needs WRDS access (CRSP, ExecuComp) and a Google Cloud project for GDELT.

## Repository map

```
CODEBOOK.md            definitions, rules, hypotheses and the dated change log (pre-registration)
PHASE*_PLAN.md         plan for each phase, written before it ran; PHASE4_RESULTS.md, D2_NEWS_PLAN.md
src/                   pipeline scripts, numbered in run order (s21 … s70), plus shared helpers
data/                  locked event lists and exclusion lists (licensed and intermediate data not included)
coding/                coding guide, blind packets, both coders' answers, agreement and adjudication
logs/                  result files and run notes for every step
paper/                 draft.md (source), paper.pdf, paper.tex, draft.docx, tables/, figures/
```

## AI use

The second coder of conduct events and personal shocks was a large language model (Claude Sonnet 5.5), as described in Section 3.3 of the paper. Claude, an AI assistant made by Anthropic, also helped write the code and edit the text.

---

Hardik Puri · Code: [MIT licence](LICENSE) · Paper, figures and hand-collected data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
