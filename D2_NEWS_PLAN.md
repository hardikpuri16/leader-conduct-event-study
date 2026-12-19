# Route D2 (news) plan

**Status:** draft for your approval. Nothing is built yet.
**Goal:** find personal-conduct stories about S&P 500 CEOs and founders that 8-Ks and Gentry miss. These are mainly cases where the CEO stayed in the job (affairs, arrests, harassment claims, investigations that went nowhere) and viral or embarrassing moments.
**Rules:** [CODEBOOK.md](CODEBOOK.md) v0.2. Every source must allow this use under its own terms.

---

## 1. What each source allows (checked 2026-11-11)

| Source | Years | Can we use it? | Why |
|---|---|---|---|
| **GDELT GKG 2.0 on BigQuery** | Feb 2015 → now | **Yes. Main source.** | The GDELT About page allows any academic use free of charge, as long as GDELT is credited with a link. Data: article URL, date, outlet, tone, people, organisations, themes, page title. No article text. |
| **Guardian Open Platform** | 1999 → now | **Dropped (your decision, 2026-11-12).** | I read the terms in full. Three clauses rule out this use: 4(b) caps a key at 500 requests a day; 5 says no content may be kept longer than 24 hours; 6(g), added Jan 2024, bans text and data analysis "to generate any patterns, trends or correlations" and any automated program. Possible fix: ask licensing@theguardian.com for an academic exception (I can draft the email). |
| **NYT developer APIs** | 1851 → now | **On hold. You need to read the terms.** | I could not open developer.nytimes.com because my tools are blocked from that site. The general NYT terms forbid caching or archiving content. Library guides list the API as a text-mining source, but that is second-hand. You accepted the API terms when you registered, so please check two things on developer.nytimes.com/terms: whether results may be stored, and whether analysis is restricted. Rate limits reported elsewhere conflict (500 a day vs 4,000 a day). |
| **Media Cloud** (MIT/UMass, free research account) | 2014 or 2020 → now [VERIFY] | Possible later | Research-oriented, terms dated May 2023. The start year is unclear from public posts. |
| **Wikipedia** (CC BY-SA) | all | **Yes**, for 2005–2014 | The CEO's article and its edit history usually record conduct episodes with dates and citations. |
| **Your library databases** (Factiva, ProQuest, Nexis Uni) | all | Yes, by hand only | For checking and dating candidates in step 2.6, not bulk download. |

**What this means:** GDELT covers 2015 onward properly. For **2005–2014**, discovery relies on Gentry, 8-Ks, Wikipedia and the recall list, and NYT only if its terms allow. That part will miss more cases. The paper should state this.

---

## 2. GDELT build (2015 → now)

**G1. Pick the theme codes (cost: a few cents).**
GKG tags each article with theme codes. I'll pull the full theme list (GDELT publishes a lookup, last updated Nov 2021) and run one query on a single day to see the codes actually in use. Then I propose a conduct theme list for you to approve, for example themes for sexual harassment, scandal, arrest, drunkenness and affairs. Exact codes are [VERIFY] until I see the data.

**G1 result (2026-11-12, cost $0.07).** GDELT has no theme code for affairs or relationships, so those can only be found through words in the page title. Draft filter, tested on 8 days with known cases ([s29_gdelt_filter_test.py](src/s29_gdelt_filter_test.py)):
- **leader signal:** role themes `TAX_FNCACT_CEO`, `_CHIEF_EXECUTIVE`, `_CHIEF_EXECUTIVE_OFFICER`, `_FOUNDER(S)`, `_CHAIRMAN`, `_CHAIRMAN_OF_THE_BOARD`; **and**
- **conduct signal:** one of these themes: `HARASSMENT`, `SCANDAL`, `ARREST`, `WB_2089_ETHICS_AND_CODES_OF_CONDUCT`, `GENDER_VIOLENCE`, `WB_2441_DOMESTIC_VIOLENCE`, `WB_2443_RAPE_AND_SEXUAL_VIOLENCE`, `RAPE`, `TAX_DISEASE_SUBSTANCE_ABUSE`, `TAX_DISEASE_ALCOHOLISM`, `TAX_DISEASE_ALCOHOLIC_INTOXICATION`, `CRIME_ILLEGAL_DRUGS`, `DISCRIMINATION_RACE_RACIST/RACISM`; **or** a title word: affair, relationship, harass, misconduct, inappropriate, arrest, DUI, drunk, apology, scandal, viral, meme, backlash, slur, racist, sexist, accused, allegation, investigation, resign, ousted, steps down, fired, leave of absence, outburst, rant, video, lawsuit.
- Articles caught on the event day: McDonald's 1,380, Wynn 563, TI 412, Norfolk Southern 170, CBS 57, Cboe 6.
- Volume: about 6,500 articles a day pass, roughly 26 million over 2015–2026. That's noisy (crime news with a CEO mentioned), but the next step narrows it to S&P 500 firms.

**G2. Main query (one dry run first, then one run).**
- Table `gdelt-bq.gdeltv2.gkg_partitioned`, filtered by `_PARTITIONTIME` so only the needed days are read.
- Only these columns: date, outlet, URL, tone, people, organisations, themes, and the page title from `Extras`.
- An article is kept if (a) it has a conduct theme or a conduct word in its title, **and** (b) it names an S&P 500 company that was in the index on that date, or a known CEO/founder of one.
- The result is written to a small table in your own project, so later steps don't scan GDELT again.
- **Cost control:** the dry run reports bytes scanned before anything runs. Every query has a `maximum_bytes_billed` cap. If the dry run is above the cap, I stop and ask you. Price: $6.25 per TiB after the free 1 TiB a month, from your $300 credits. The GKG table was reported at about 3.6 TB years ago and is larger now; reading only these columns should be a fraction of that, but the dry run is the real number.

**G3. Group articles into candidate stories (local, no cost).**
Company × person × 14-day window. For each candidate: first article date, number of articles, number of distinct outlets, average tone, sample titles and URLs. Candidates already known from Gentry or the 8-K scan are marked.

**G4. First pass by me, then you decide.**
Same as the 8-K review sheets: I read titles and metadata only (no paywalled text) and propose in scope, borderline, comparison or out, with notes. You fill in `your_decision`.

**Side benefit:** the same table gives daily article counts per company and per CEO. That is the `ceo_media_share` variable the codebook needs for `ceo_centrality`, so it won't need a separate build.

---

## 3. 2005–2014 build

**W1. Wikipedia scan.** For each S&P 500 CEO or founder with an English Wikipedia article, scan the current text and the edit history for conduct words: affair, harassment, arrest, DUI, lawsuit, scandal, apology and so on. Keep the sentence, the date the claim was added, and the cited source. The roster gap (CEOs known for 215 of 718 companies) limits this until ExecuComp arrives through WRDS.
**W2. NYT,** only if you confirm its terms allow it.
**W3.** Merge with Gentry, 8-K and recall-list candidates, then the same first-pass review as G4.

---

## 4. What you need to do first

1. **Install the Google Cloud CLI** (official installer: https://cloud.google.com/sdk/docs/install), then log in once with your own account:
   ```
   gcloud auth application-default login
   ```
   I can't do the login for you, and no service-account key files are needed.
2. **Create `.env`** from `.env.example` and set `GCP_PROJECT_ID`. Add `NYT_API_KEY` only if the NYT terms check is fine.
3. **Confirm the budget alert** ($25 steps) is set in the Cloud console.
4. **NYT terms:** read developer.nytimes.com/terms and tell me what it says about storing results and analysis.
5. I'll add `google-cloud-bigquery` and `db-dtypes` to `requirements.txt`.

## 5. Decisions needed

1. **GDELT spend cap for D2.** Measured by dry run on 2026-11-12, which is free:
   - one day, needed columns: 0.7 GiB (≈ $0);
   - full Feb 2015 → now, needed columns: **2.81 TiB, ≈ $17.60** at $6.25/TiB, or ≈ $11.30 after the free 1 TiB;
   - the same without page titles: 2.29 TiB, ≈ $14.30.

   Proposal: theme checks on single days (≈ $0), then **one** full scan with all needed columns, writing a small filtered table to your project. Hard cap 3 TiB on that query and $25 in total for D2 (raised to **$30** on 2026-11-12 for the 2015–2019 supplement scan). Anything above that, I stop and ask.
2. ~~Guardian~~: dropped. Its key is not used anywhere.
3. **2005–2014:** approve the Wikipedia scan (W1) as the main route for those years.
