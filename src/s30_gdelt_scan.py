"""D2 step G2: one full scan of GDELT GKG 2.0 (2015-02-18 → today) with the approved conduct filter.

Writes the passing articles to <project>.leader_event_study.gdelt_conduct_stage (US location,
same as GDELT). Later steps query that small table instead of GDELT.
Filter (approved 2026-11-12): a CEO/founder/chair role theme AND (a conduct theme OR a conduct word in the title)."""
from google.cloud import bigquery
from bq import run, client, PROJECT
from s29_gdelt_filter_test import CONDUCT_THEMES, ROLE_THEMES, TITLE_WORDS, theme_rx

DATASET = f"{PROJECT}.leader_event_study"
DEST = f"{DATASET}.gdelt_conduct_stage"


def ensure_dataset():
    ds = bigquery.Dataset(DATASET)
    ds.location = "US"
    client.create_dataset(ds, exists_ok=True)


sql = f"""
WITH a AS (
  SELECT DATE AS gdelt_datetime,                       -- YYYYMMDDHHMMSS, UTC (time GDELT saw the article)
         DATE(_PARTITIONTIME) AS day,
         DocumentIdentifier AS url, SourceCommonName AS outlet,
         SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone,
         V2Organizations AS orgs, V2Persons AS persons,
         REGEXP_EXTRACT(Extras, r'<PAGE_TITLE>(.*?)</PAGE_TITLE>') AS title,
         ARRAY_TO_STRING(ARRAY(SELECT DISTINCT x FROM UNNEST(
             REGEXP_EXTRACT_ALL(V2Themes, r'(?:^|;)({"|".join(CONDUCT_THEMES)}),')) AS x), ';') AS conduct_themes,
         ARRAY_TO_STRING(ARRAY(SELECT DISTINCT x FROM UNNEST(
             REGEXP_EXTRACT_ALL(V2Themes, r'(?:^|;)({"|".join(ROLE_THEMES)}),')) AS x), ';') AS role_themes
  FROM `gdelt-bq.gdeltv2.gkg_partitioned`
  WHERE _PARTITIONTIME >= TIMESTAMP('2015-02-18'))
SELECT *, REGEXP_CONTAINS(IFNULL(title, ''), r'{TITLE_WORDS}') AS title_conduct
FROM a
WHERE role_themes != '' AND (conduct_themes != '' OR REGEXP_CONTAINS(IFNULL(title, ''), r'{TITLE_WORDS}'))"""

if __name__ == "__main__":
    ensure_dataset()
    run(sql, "G2 full GKG scan 2015-02-18 to now", cap_gib=3072, destination=DEST)
    t = client.get_table(DEST)
    print(f"{DEST}: {t.num_rows:,} rows, {t.num_bytes/2**30:,.2f} GiB stored")
