# Phase 4 results: what moves the price when a leader's personal conduct makes news

Leader Events and S&P 500 Stock Prices · results as of 2026-12-18 · source files `logs/phase4_results.csv` / `.txt`
(sha256 in CODEBOOK §14), `logs/h1_results.txt` (Phase 3).

All returns are cumulative abnormal returns (CAR) from a market model on the CRSP value-weighted index; Fama-French
3-factor results are run beside every test. "pp" = percentage points. Unless stated, p is the wild-cluster bootstrap p
(firm clusters, Webb weights, 9,999 draws), the reported test since 2026-12-15 (CODEBOOK §14).

## In short

- **The first report of a leader's conduct lowers the price on average, by about 1–1.6% over three days** in the broad
  samples. The strict headline sample (clean events only) shows a smaller drop that is not significant (H1, Phase 3).
- **More serious conduct means a bigger drop:** about −1.4 pp per step on the 4-level severity scale (p 0.055). The
  size is steady across checks; significance is borderline (H2).
- **How central the leader is to the firm's news coverage looks important at first but does not survive checks;**
  it rests on Tesla (H2).
- **Unusual attention adds almost nothing,** and founders and media-central leaders get no extra penalty for
  severity (H3, H6).
- **No overreaction:** prices do not bounce back over the following month when the leader stays (H4).
- **Conduct exits look like ordinary CEO exits:** a CEO leaving over personal conduct moves the price no differently
  from an unplanned or forced CEO exit for other reasons (H5).

## H1: does conduct news move the price? (Phase 3, for context)

| Sample (CAR[−1, +1]) | Events | Firms | Mean | p (KP, reported) | p (BMP) |
|---|---|---|---|---|---|
| Headline: core tier, core leaders, clean | 33 | 27 | −0.62% | 0.17 | 0.14 |
| Core tier, core leaders, clean or not | 55 | 31 | −1.57% | 0.02 | 0.002 |
| Core tier, all roles, clean | 57 | 44 | −1.03% | 0.004 | 0.002 |
| All first reports | 113 | 65 | −1.21% | 0.005 | < 0.001 |

The pre-set headline test is not significant. The drop is significant once events with other news on the same days
are kept, or once other leader roles are added. Dropping the events where the conduct is never disclosed takes the
headline mean to −0.16%.

## H2: is the drop larger for more serious conduct?

Primary model: 47 core first reports from July 2015 on (24 firms), CAR[−1, +1] on severity, founder CEO, the leader's
share of the firm's news coverage (`ceo_media_share`, z-score), log market cap and a period dummy. R² 0.35.

| Term | Effect on CAR[−1, +1] | p |
|---|---|---|
| Severity (per level, 1–4) | −1.46 pp | 0.055 |
| Media share (per SD) | −0.89 pp | 0.046 |
| Log market cap | −0.93 pp | 0.007 |
| Founder CEO | +0.87 pp | 0.35 |

**Severity holds its size across checks,** but each check alone is not significant at 5%:

| Check | Severity | p |
|---|---|---|
| Year dummies instead of period | −1.41 pp | 0.105 |
| Fama-French 3 | −1.19 pp | 0.071 |
| Without Tesla | −1.29 pp | 0.095 |
| Without political posts | −1.39 pp | 0.121 |
| Without undisclosed conduct | −1.26 pp | 0.120 |
| Without exits announced the same day | −1.30 pp | 0.187 |
| Adding extended leaders (71 events) | −1.01 pp | 0.032 |
| All years, no media share (55 events) | −0.85 pp | 0.146 |
| Clean events only (26) | −0.42 pp | 0.75 |

**Media share is fragile.** It falls to −0.52 pp (p 0.43) without Tesla (13 of the 47 events), −0.81 pp (p 0.41)
with year dummies and −0.57 pp (p 0.14) with Fama-French 3. It was flagged as fragile before the real run
(CODEBOOK §14, 2026-12-15).

**Larger firms fall more** (about −0.9 pp per log unit of market cap), in most specifications.

## H3: does unusual attention explain the size of the move?

The size of the move, |CAR[−1, +1]|, on the H2 terms plus abnormal news volume (GDELT) and Wikipedia pageviews for the
firm and the leader, from 2015 on.

| Model | Events | Firms | Added R² | Attention terms, p |
|---|---|---|---|---|
| All attention (log z) | 37 | 14 | 0.028 | news 0.14, firm views 0.37, leader views 0.58 |
| Without leader pageviews | 45 | 22 | 0.011 | news 0.23, firm views 0.96 |
| Raw z (plan version) | 37 | 14 | 0.025 | news 0.063, firm views 0.82, leader views 0.70 |

Attention adds 1–3% of explained variance and no term reaches p < 0.05.

## H6: are founders and media-central leaders punished more? (exploratory)

Neither interaction matters: severity × founder −0.77 pp (p 0.54), severity × media share +0.02 pp (p 0.98).

## H4: does the price bounce back when the leader stays?

Overreaction would show as a positive CAR[+2, +20] after the first-report drop when the leader keeps the job, and
none when the leader departs.

| Sample | Leader stayed: mean CAR[+2, +20] | Departed | Stayed minus departed | p |
|---|---|---|---|---|
| Primary (27 stayed, 16 departed) | −4.45% | −0.87% | −3.58 pp | 0.59 |
| All first reports (47, 44) | −2.09% | −0.13% | −1.96 pp | 0.62 |

No reversal: after a leader stays, prices drift lower rather than recover, and the gap is not significant. Most
"departed" cases are exits announced together with the conduct; without them only 2 (primary) and 9 (all first
reports) remain, too few to read.

## H5: do conduct exits differ from ordinary CEO exits?

Conduct side: the 19 departures of decision 3 (outcome-stage departures plus CEO first reports with the exit the same
day). Comparison: 683 unplanned, non-conduct CEO departures in S&P 500 firms, 2005–2023 (Gentry et al. data; forced
by the Parrino rule, with moves to chair counted as voluntary), of which 229 forced.

| Conduct side vs comparison | Difference in means | p | With controls | p |
|---|---|---|---|---|
| Headline (19) vs all unplanned | −0.43 pp | 0.62 | −0.36 pp | 0.68 |
| Headline vs forced only | −0.31 pp | 0.73 | −0.52 pp | 0.56 |
| CEO only (17), any comparison | −0.49 to −0.71 pp | 0.45–0.63 | | |
| All roles (40), any comparison | −0.18 to +0.06 pp | 0.79–0.99 | | |

Controls: founder CEO, log market cap, forced, year dummies. Fama-French 3 gives the same picture. The standard errors
are about 0.8–0.9 pp, so the data rule out large differences but not ones under about 1.7 pp either way. A check on
random returns showed the test rejects a true null 5.0–5.5% of the time at the 5% level.

## Limits to keep in mind

- **Small samples.** The H2 model has 47 events from 24 firms, and Tesla supplies 13 of them. H3 has 14–22 firms;
  H4's departed groups without same-day exits have 2–9 events.
- **Many specifications.** Severity's p of 0.055 is one of about 20 related tests; no multiple-testing correction is
  applied.
- **Sequence of decisions.** The Phase 4 design choices (period dummies, media share window, H5 conduct group,
  bootstrap as the reported test) were made after the H1 returns were seen but before any H2–H6 result; CODEBOOK §14
  records each one.
- **Comparison sample.** Announcement dates for 81 exits came from 8-Ks and news searches; 4 are inferred to within a
  day, and one (Medtronic/Collins) sits 176 days ahead, just under the 6-month "planned" line. Takeover exits were
  dropped where the hand check found them; one more (Keurig Green Mountain) surfaced only at the price stage, so a few
  others may remain.
- **Media share** comes from GDELT organisation and person tags with hand-built firm aliases; a few aliases may catch
  other names (CODEBOOK §14, step 4.2).
- **Open items:** event E019's coder 1 sheet (adjacent-tier checks only); 2026 events once CRSP updates.
