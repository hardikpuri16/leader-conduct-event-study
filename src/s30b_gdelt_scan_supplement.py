"""D2 step G2b: supplement scan for 2015-02-18 → 2019-10-01, when GDELT had no page titles.

The main scan (s30) could only keep pre-2019-10 articles that carried a GDELT conduct theme, because
the title test had no titles to test. Affair/relationship stories often carry no conduct theme.
Here we keep articles from that period with a leader-role theme, NO conduct theme (those are
already staged), and a conduct word in the URL. Same columns as the main stage table;
title/persons are NULL (persons not scanned to save cost). Dry run: 1,173.9 GiB ≈ $7.17.
Approved 2026-11-12 with the D2 cap raised to $30."""
from bq import run, client
from s29_gdelt_filter_test import CONDUCT_THEMES, ROLE_THEMES, TITLE_WORDS, theme_rx
from s30_gdelt_scan import DATASET, ensure_dataset

DEST = f"{DATASET}.gdelt_conduct_stage_supp"
sql = f"""
SELECT DATE AS gdelt_datetime, DATE(_PARTITIONTIME) AS day, DocumentIdentifier AS url, SourceCommonName AS outlet,
       SAFE_CAST(SPLIT(V2Tone, ',')[SAFE_OFFSET(0)] AS FLOAT64) AS tone,
       V2Organizations AS orgs, CAST(NULL AS STRING) AS persons, CAST(NULL AS STRING) AS title,
       '' AS conduct_themes,
       ARRAY_TO_STRING(ARRAY(SELECT DISTINCT x FROM UNNEST(
           REGEXP_EXTRACT_ALL(V2Themes, r'(?:^|;)({"|".join(ROLE_THEMES)}),')) AS x), ';') AS role_themes,
       FALSE AS title_conduct
FROM `gdelt-bq.gdeltv2.gkg_partitioned`
WHERE _PARTITIONTIME BETWEEN TIMESTAMP('2015-02-18') AND TIMESTAMP('2019-10-01')
  AND REGEXP_CONTAINS(V2Themes, r'{theme_rx(ROLE_THEMES)}')
  AND NOT REGEXP_CONTAINS(V2Themes, r'{theme_rx(CONDUCT_THEMES)}')
  AND REGEXP_CONTAINS(REGEXP_REPLACE(DocumentIdentifier, r'[-_/.]', ' '), r'{TITLE_WORDS}')"""

if __name__ == "__main__":
    ensure_dataset()
    run(sql, "G2b supplement scan 2015-02-18 to 2019-10-01 (URL words)", cap_gib=1300, destination=DEST)
    t = client.get_table(DEST)
    print(f"{DEST}: {t.num_rows:,} rows, {t.num_bytes/2**30:,.2f} GiB stored")
