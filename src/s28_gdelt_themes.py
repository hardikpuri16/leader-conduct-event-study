"""D2 step G1: which GKG theme codes exist, and which look like personal conduct.

Counts every theme on a handful of days that had known CEO conduct news (cheap: ~0.4 GiB per day),
saves the full histogram, and prints the themes whose names match conduct words."""
import re
import pandas as pd
from bq import run
from common import INTERIM

DAYS = ["2018-01-26", "2018-06-21", "2018-07-18", "2018-09-10", "2019-01-10",
        "2019-11-04", "2023-09-19", "2024-09-12"]
parts = " OR ".join(f"_PARTITIONTIME = TIMESTAMP('{d}')" for d in DAYS)
sql = f"""
SELECT SPLIT(t, ',')[OFFSET(0)] AS theme, COUNT(DISTINCT DocumentIdentifier) AS n_docs
FROM `gdelt-bq.gdeltv2.gkg_partitioned`, UNNEST(SPLIT(V2Themes, ';')) AS t
WHERE ({parts}) AND t != ''
GROUP BY theme ORDER BY n_docs DESC"""
df = run(sql, "G1 theme histogram, 8 sample days", cap_gib=10)
df.to_csv(INTERIM/"gdelt_theme_histogram_sample.csv", index=False)

WORDS = r"HARASS|SEX|AFFAIR|ADULTER|SCANDAL|ARREST|DUI|DRUNK|ALCOHOL|DRUG|ASSAULT|ABUSE|MISCONDUCT|RESIGN|FIRED|DISMISS|" \
        r"INVESTIGAT|ALLEG|APOLOG|ETHIC|FRAUD|CORRUPT|BRIBE|DOMESTIC|RAPE|MOLEST|RACIS|SLUR|INSULT|EMBARRASS|VIRAL|MEME|" \
        r"PROSTITUT|INFIDEL|AFFAIRS|LEAVE|OUSTER|CEO|EXECUTIVE|LEADER"
hit = df[df.theme.str.contains(WORDS, regex=True)]
pd.set_option("display.max_rows", 400)
print(f"{len(df):,} distinct themes on these days; {len(hit)} match conduct words:")
print(hit.to_string(index=False))
