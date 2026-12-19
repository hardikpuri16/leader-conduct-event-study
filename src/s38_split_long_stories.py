"""D2 step G3b: split very long GDELT stories into episodes (approved 2026-11-12).

Problem: for leaders in the news almost daily (Musk, Zuckerberg, Dorsey), the 14-day chaining of s33 never
breaks, so one "story" runs for months and hides separate incidents.
Rule: for stories spanning > 60 days, an active day has >= 5 distinct outlets with strong articles; active days
with gaps of <= 3 days form one episode. Each episode gets the same personal-conduct filter as s34.
Local data only (no BigQuery cost). Output: data/interim/d2_episodes_long_stories.csv."""
import pandas as pd
import db_dtypes  # noqa: F401
from common import INTERIM
from s34_gdelt_conduct_filter import tag

SPAN, MIN_OUT, GAP = 60, 5, 3

st = pd.read_csv(INTERIM/"d2_gdelt_stories.csv", parse_dates=["first_day", "last_day"])
long_ids = st.loc[(st.last_day - st.first_day).dt.days > SPAN, "story_id"]
a = pd.read_parquet(INTERIM/"d2_gdelt_story_articles.parquet")
a = tag(a[a.story_id.isin(long_ids)].copy())
a["day"] = pd.to_datetime(a.day)

cases = pd.read_csv(INTERIM/"candidates_merged.csv", parse_dates=["first_date"])
src = pd.read_csv(INTERIM/"candidate_sources.csv", parse_dates=["date"])
TK = {"FB": "META", "GOOG": "GOOGL"}

rows = []
for sid, g in a.groupby("story_id"):
    daily = g.groupby("day").outlet.nunique()
    act = daily[daily >= MIN_OUT].index.sort_values()
    if len(act) == 0:
        continue
    ep = (pd.Series(act).diff().dt.days > GAP).cumsum()
    for _, days in pd.Series(act).groupby(ep.values):
        lo, hi = days.min(), days.max()
        e = g[(g.day >= lo) & (g.day <= hi)]
        heads = e.drop_duplicates("text")
        n_pers, n_corp = int(heads.personal_strict.sum()), int(heads.corporate.sum())
        top = (e.groupby("text").outlet.nunique().sort_values(ascending=False).head(8).index)
        tk = g.ticker.iloc[0]
        # already a case for this firm within -10/+20 days of the episode start?
        near = src[(src.date >= lo - pd.Timedelta(days=10)) & (src.date <= hi + pd.Timedelta(days=20))]
        near = near[near.case_id.str.split("_").str[0].isin([tk, TK.get(tk, tk)])]
        rows.append(dict(
            episode_id=f"{tk}_{lo.date()}e", parent_story=sid, ticker=tk, first_day=lo.date(), last_day=hi.date(),
            peak_day=daily.loc[lo:hi].idxmax().date(), n_outlets=e.outlet.nunique(), n_articles=len(e),
            first_seen_utc=e.gdelt_datetime.min(), n_headlines=len(heads), n_personal=n_pers, n_corporate=n_corp,
            type_hint=heads[[k for k in ["REL/AFFAIR", "HARASS", "CRIME", "SUBST", "POLICY", "VIRAL"]]].sum().idxmax() if n_pers else "",
            personal_conduct_filter=(n_pers >= (1 if len(heads) <= 3 else 2)) and n_pers > n_corp,
            near_existing_case=";".join(sorted(set(near.case_id))), top_titles=" | ".join(t[:150] for t in top),
            first_url=e.sort_values("gdelt_datetime").url.iloc[0]))
ep = pd.DataFrame(rows).sort_values(["first_day", "ticker"])
ep.to_csv(INTERIM/"d2_episodes_long_stories.csv", index=False)
print("long stories:", len(long_ids), "| episodes:", len(ep), "| pass filter:", ep.personal_conduct_filter.sum(),
      "| pass and not near an existing case:", (ep.personal_conduct_filter & (ep.near_existing_case == "")).sum())
print(ep[ep.personal_conduct_filter].ticker.value_counts().head(15).to_dict())
