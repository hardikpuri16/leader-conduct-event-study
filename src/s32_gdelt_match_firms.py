"""D2 step G3a: match staged GDELT conduct articles to S&P 500 firms (in BigQuery, on the small stage table).

An article matches a firm when, on a day the firm was in the S&P 500,
  (org)   one of the article's GDELT organisations, normalised, equals a firm alias; or
  (title) a non-generic firm alias appears as a whole phrase in the normalised page title.
The firm-alias table is uploaded to your project (load jobs are free). Result is downloaded to
data/interim/gdelt_conduct_firm_matches.parquet."""
import pandas as pd
from google.cloud import bigquery
from bq import run, client
from common import INTERIM
from s30_gdelt_scan import DATASET, DEST as STAGE

ALIASES = f"{DATASET}.firm_aliases"
al = pd.read_csv(INTERIM/"firm_aliases_2015plus.csv", dtype={"cik": "Int64"})
al["start_date"] = pd.to_datetime(al.start_date).dt.date
al["end_date"] = pd.to_datetime(al.end_date).dt.date
client.load_table_from_dataframe(al[["ticker", "cik", "name", "start_date", "end_date", "alias", "generic"]], ALIASES,
                                 job_config=bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")).result()

NORM = lambda col: (f"TRIM(REGEXP_REPLACE(REGEXP_REPLACE(REPLACE(REPLACE(LOWER({col}), '&', ' and '), \"'s\", ''), "
                    f"r'[^a-z0-9 ]', ' '), r' +', ' '))")
# Same legal-suffix stripping as s31 (so GDELT's 'priceline group' matches alias 'priceline').
SUFFIX_SQL = r"\b(inc|incorporated|corp|corporation|co|company|companies|ltd|limited|plc|llc|lp|nv|n v|sa|ag|se|holdings?|group|the|class [a-c]|cl [a-c]|com|new|de)\b"
SHORT = lambda col: f"TRIM(REGEXP_REPLACE(REGEXP_REPLACE({NORM(col)}, r'{SUFFIX_SQL}', ' '), r' +', ' '))"
# Before ~2019-09 GDELT has no page titles: use the URL path as the text for name matching.
URL_TEXT = "REGEXP_REPLACE(REGEXP_REPLACE(url, r'^https?://[^/]+', ''), r'[-_/.+?=&]', ' ')"
sql = f"""
WITH s AS (
  SELECT FARM_FINGERPRINT(CONCAT(url, '|', CAST(gdelt_datetime AS STRING))) AS art_id, *,
         {NORM(f"COALESCE(NULLIF(title, ''), {URL_TEXT})")} AS ntitle
  FROM (SELECT gdelt_datetime, day, url, outlet, tone, orgs, persons, title, conduct_themes, role_themes, title_conduct FROM `{STAGE}`
        UNION ALL SELECT gdelt_datetime, day, url, outlet, tone, orgs, persons, title, conduct_themes, role_themes, title_conduct FROM `{DATASET}.gdelt_conduct_stage_supp`)),
org AS (
  SELECT DISTINCT s.art_id, a.ticker, 'org' AS match_type
  FROM s, UNNEST(SPLIT(s.orgs, ';')) AS o
  JOIN `{ALIASES}` a ON a.alias IN ({NORM("SPLIT(o, ',')[SAFE_OFFSET(0)]")}, {SHORT("SPLIT(o, ',')[SAFE_OFFSET(0)]")})
                     AND s.day BETWEEN a.start_date AND a.end_date),
words AS (SELECT art_id, day, SPLIT(ntitle, ' ') AS w FROM s WHERE ntitle IS NOT NULL AND ntitle != ''),
grams AS (
  SELECT art_id, day, ARRAY_TO_STRING(ARRAY(SELECT w[OFFSET(k)] FROM UNNEST(GENERATE_ARRAY(i, i + n - 1)) AS k), ' ') AS g
  FROM words, UNNEST(GENERATE_ARRAY(0, ARRAY_LENGTH(w) - 1)) AS i, UNNEST([1, 2, 3, 4]) AS n
  WHERE i + n <= ARRAY_LENGTH(w)),
ttl AS (
  SELECT DISTINCT g.art_id, a.ticker, 'title' AS match_type
  FROM grams g JOIN `{ALIASES}` a ON g.g = a.alias AND NOT a.generic AND g.day BETWEEN a.start_date AND a.end_date),
m AS (
  SELECT art_id, ticker, STRING_AGG(DISTINCT match_type ORDER BY match_type) AS match_type
  FROM (SELECT * FROM org UNION ALL SELECT * FROM ttl) GROUP BY art_id, ticker)
SELECT m.ticker, m.match_type, s.day, s.gdelt_datetime, s.url, s.outlet, s.tone, s.title, s.persons,
       s.conduct_themes, s.role_themes, s.title_conduct
FROM m JOIN (SELECT * FROM s QUALIFY ROW_NUMBER() OVER (PARTITION BY art_id) = 1) s USING (art_id)"""

if __name__ == "__main__":
    keep = f"{DATASET}.gdelt_conduct_firm_matches"
    run(sql, "G3a match (suffix-stripped orgs, URL text pre-2019)", cap_gib=200, destination=keep)
    df = client.list_rows(keep).to_dataframe(create_bqstorage_client=True)  # fast read API
    df.to_parquet(INTERIM/"gdelt_conduct_firm_matches.parquet")
    print(f"{len(df):,} article-firm matches; {df.ticker.nunique()} firms; {df.url.nunique():,} distinct articles")
    print(df.match_type.value_counts().to_string())
