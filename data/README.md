# Data

## In this repository

| File | What it is |
|---|---|
| `event_list_locked.csv` | The locked conduct event list: one row per event and stage, with day 0, tier, contamination flags and two source URLs. Hand-collected from public news and filings. |
| `shock_list_locked.csv` | The locked personal-shock list (illness, medical leave, death), with sources. CRSP PERMNOs are included as identifiers only. |
| `exclusions*.csv` | Events dropped from each list, with the rule that dropped them. |

The coding packets, both coders' answers and the adjudication are in [`../coding/`](../coding/). Result files for every test are in [`../logs/`](../logs/).

## Not in this repository

| Input | Why not | How to get it |
|---|---|---|
| CRSP daily returns and Fama–French factors | Licensed through WRDS; redistribution is not allowed | WRDS subscription; `src/s47_crsp_pull.py` (run in `.venv-wrds`) |
| Abnormal returns per event (`data/sealed/`) | Computed from CRSP at the event level | Rebuilt by `src/s48_abnormal_returns.py` from the CRSP pull |
| ExecuComp (leader age, roles) and the comparison list that carries it (`comparison_list_locked.csv`) | Licensed through WRDS | `src/s51a_execucomp_pull.py`, `src/s55a_execucomp_comparison.py`, then `src/s56a_lock_comparison.py` |
| Gentry et al. CEO Dismissal Database | Public, but large; downloaded by script | `src/s21_gentry_download.py` (Zenodo record 23328926, version 26Nov25) |
| SEC EDGAR filings and company lists | Public, large | `src/s24_edgar_8k_index.py`, `src/s25_d3_8k_scan.py`; set `EDGAR_USER_AGENT` in `.env` |
| GDELT 2.0 news data | Queried in Google BigQuery (billed) | `src/s28`–`s34`, `s52`; set `GCP_PROJECT_ID` in `.env` |
| Wikidata, Wikipedia pageviews, S&P 500 membership lists, FOMC calendars | Public; downloaded by script | `src/s22_membership_download.py`, `s23`, `s41a`, `s52b`, `s63` |
| Intermediate files (`data/interim/`) | Rebuilt by the pipeline; some contain licensed fields | Run the scripts in number order (see the top-level README) |
