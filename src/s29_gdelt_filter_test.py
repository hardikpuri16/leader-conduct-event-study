"""D2 step G1 check: does the proposed conduct filter catch known cases, and how big is the output?

Runs the draft filter on the 8 sample days only (~0.7 GiB per day) and reports, for each known
case, how many articles mention the company and pass the filter. Draft filter:
  conduct signal = a conduct theme OR a conduct word in the page title
  AND leader signal = a CEO/founder/chair role theme"""
from bq import run
from common import INTERIM

DAYS = ["2018-01-26", "2018-06-21", "2018-07-18", "2018-09-10", "2019-01-10",
        "2019-11-04", "2023-09-19", "2024-09-12"]
CONDUCT_THEMES = ["HARASSMENT", "SCANDAL", "ARREST", "WB_2089_ETHICS_AND_CODES_OF_CONDUCT", "GENDER_VIOLENCE",
                  "WB_2441_DOMESTIC_VIOLENCE", "WB_2443_RAPE_AND_SEXUAL_VIOLENCE", "RAPE", "TAX_DISEASE_SUBSTANCE_ABUSE",
                  "TAX_DISEASE_ALCOHOLISM", "TAX_DISEASE_ALCOHOLIC_INTOXICATION", "CRIME_ILLEGAL_DRUGS",
                  "DISCRIMINATION_RACE_RACIST", "DISCRIMINATION_RACE_RACISM"]
ROLE_THEMES = ["TAX_FNCACT_CEO", "TAX_FNCACT_CHIEF_EXECUTIVE", "TAX_FNCACT_CHIEF_EXECUTIVE_OFFICER",
               "TAX_FNCACT_FOUNDER", "TAX_FNCACT_FOUNDERS", "TAX_FNCACT_CHAIRMAN", "TAX_FNCACT_CHAIRMAN_OF_THE_BOARD"]
TITLE_WORDS = (r"(?i)\b(affair|relationship|harass\w*|misconduct|inappropriate|arrest\w*|dui|drunk\w*|intoxicat\w*|"
               r"apolog\w*|scandal|viral|meme|backlash|slur|racist|sexist|accus\w*|allegation\w*|investigat\w*|"
               r"resign\w*|ousted|steps? down|stepping down|fired|leave of absence|outburst|rant|video|lawsuit)\b")
CASES = {"wynn": "Wynn", "intel": "Intel", "texas instruments": "TI", "cbs": "CBS", "amazon": "Amazon/Bezos",
         "mcdonald": "McDonald's", "cboe": "Cboe", "norfolk southern": "Norfolk Southern"}


def theme_rx(themes):
    return r"(?:^|;)(?:" + "|".join(themes) + r"),"


if __name__ == "__main__":
    parts = " OR ".join(f"_PARTITIONTIME = TIMESTAMP('{d}')" for d in DAYS)
    sql = f"""
    WITH a AS (
      SELECT DATE(_PARTITIONTIME) AS day, DocumentIdentifier AS url, SourceCommonName AS outlet,
             LOWER(V2Organizations) AS orgs, V2Persons AS persons,
             REGEXP_EXTRACT(Extras, r'<PAGE_TITLE>(.*?)</PAGE_TITLE>') AS title,
             REGEXP_CONTAINS(V2Themes, r'{theme_rx(CONDUCT_THEMES)}') AS th_conduct,
             REGEXP_CONTAINS(V2Themes, r'{theme_rx(ROLE_THEMES)}') AS th_role
      FROM `gdelt-bq.gdeltv2.gkg_partitioned` WHERE {parts})
    SELECT *, REGEXP_CONTAINS(IFNULL(title, ''), r'{TITLE_WORDS}') AS title_conduct
    FROM a
    WHERE th_role AND (th_conduct OR REGEXP_CONTAINS(IFNULL(title, ''), r'{TITLE_WORDS}'))"""
    df = run(sql, "G1 filter test, 8 sample days", cap_gib=10)
    df.to_parquet(INTERIM/"gdelt_filter_test_sample.parquet")
    print(f"articles passing filter on 8 days: {len(df):,}  (~{len(df)/8:,.0f}/day)")
    print("passing by: conduct theme only", (df.th_conduct & ~df.title_conduct).sum(),
          "| title word only", (~df.th_conduct & df.title_conduct).sum(), "| both", (df.th_conduct & df.title_conduct).sum())
    for key, name in CASES.items():
        hit = df[df.orgs.fillna("").str.contains(key, regex=False)]
        by_day = hit.groupby("day").size().to_dict()
        print(f"\n{name}: {len(hit)} articles {by_day}")
        for t in hit.title.dropna().drop_duplicates().head(4):
            print("   -", t[:130])
