"""D2 step G3b: group firm-matched GDELT conduct articles into candidate stories (local, no cost).

Strong article = title has a conduct word AND the title names a leader role (CEO, founder, chair...)
or a known leader of that firm. A story is a run of strong-article days for one firm with gaps of
at most 14 days. For each story: first day, article and outlet counts, tone, top people, sample titles,
and whether Gentry (D1) or the 8-K scan (D3) already has a case for that firm within 30 days."""
import html, re
import pandas as pd
import db_dtypes  # noqa: F401  (needed to read BigQuery date columns)
from common import INTERIM

GAP = 14
LEADER_WORDS = re.compile(r"(?i)\b(ceo|chief executive|founder|co-founder|chairman|chairwoman|chair|boss|executive chair|president)\b")

d = pd.read_parquet(INTERIM/"gdelt_conduct_firm_matches.parquet")
d["day"] = pd.to_datetime(d.day)
d["title"] = d.title.fillna("").map(html.unescape).str.strip()
# GDELT has no page titles before ~2019-09. Use the URL slug as a stand-in title there
# (e.g. ".../intel-ceo-brian-krzanich-resigns-relationship-123.html" -> "intel ceo brian krzanich resigns relationship").
from s29_gdelt_filter_test import TITLE_WORDS


def slug(u):
    path = re.sub(r"^https?://[^/]+", "", str(u)).split("?")[0]
    path = re.sub(r"\.(s?html?|php|aspx?|cms)$", "", path)
    words = [w for w in re.split(r"[/\-_.+]+", path) if w and not re.fullmatch(r"[0-9a-f]{6,}|\d+|amp|index|news|story|article", w, re.I)]
    return " ".join(words)


no_title = d.title == ""
d["title_from_url"] = no_title
d.loc[no_title, "title"] = d.loc[no_title, "url"].map(slug)
d.loc[no_title, "title_conduct"] = d.loc[no_title, "title"].str.contains(TITLE_WORDS[4:], case=False, regex=True)

# leader names per firm (Wikidata roster + Gentry departing CEOs), last names for matching in titles
al = pd.read_csv(INTERIM/"firm_aliases_2015plus.csv")
ros = pd.read_csv(INTERIM/"leader_roster.csv")
gen = pd.concat([pd.read_csv(INTERIM/f) for f in ["gentry_conduct_seeds.csv", "gentry_comparison.csv", "gentry_review.csv"]])
names = pd.concat([ros[["cik", "person_name"]], gen[["cik", "exec_fullname"]].rename(columns={"exec_fullname": "person_name"})]).dropna()
names["cik"] = names.cik.astype(int)
t2c = al.dropna(subset=["cik"]).drop_duplicates("ticker").set_index("ticker").cik.astype(int)
last = (names.assign(last=names.person_name.str.replace(r",.*|\b(jr|sr|ii|iii|iv|ph\.?d|m\.?b\.?a)\.?\b", "", regex=True, flags=re.I)
                     .str.strip().str.split().str[-1].str.lower())
        .groupby("cik")["last"].apply(lambda s: {x for x in s if len(x) > 2}))
d["cik"] = d.ticker.map(t2c)


aliases = al.groupby("ticker").alias.apply(set)
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("&", " and ").replace("'s", "").replace("’s", "")))


def title_flags(r):
    """(title names this firm, title names one of its known leaders, title has a leader-role word)."""
    nt = f" {norm(r.title)} "
    firm = any(f" {a} " in nt for a in aliases.get(r.ticker, ()))
    ln = last.get(r.cik, set()) if pd.notna(r.cik) else set()
    person = any(f" {x} " in nt for x in ln)
    return firm, person, bool(LEADER_WORDS.search(r.title))


# Strong article: conduct word in the title, the title names THIS firm or its known leader,
# and the title points at a leader (role word or leader's name). Generic "a CEO resigned" news is dropped.
d["title_firm"] = d["title_person"] = d["title_role"] = False
sub = d.title_conduct & (d.title != "")
flags = d[sub].apply(title_flags, axis=1, result_type="expand")
d.loc[sub, ["title_firm", "title_person", "title_role"]] = flags.values
d["title_leader"] = d.title_role | d.title_person
d["strong"] = d.title_conduct & (d.title_firm | d.title_person) & d.title_leader
d["title_key"] = d.title.str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str[:90]

stories, story_articles = [], []
for tk, g in d[d.strong].sort_values("day").groupby("ticker"):
    days = g.day.drop_duplicates().sort_values()
    sid = (days.diff().dt.days > GAP).cumsum()
    for _, dd in days.groupby(sid):
        lo, hi = dd.min(), dd.max()
        s = g[(g.day >= lo) & (g.day <= hi)]
        allw = d[(d.ticker == tk) & (d.day >= lo) & (d.day <= hi)]
        ppl = s.persons.dropna().str.split(";").explode().str.rsplit(",", n=1).str[0].value_counts().head(4)
        sid_ = f"{tk}_{lo.date()}"
        story_articles.append(s.assign(story_id=sid_)[["story_id", "ticker", "day", "gdelt_datetime", "url", "outlet",
                                                         "tone", "title", "title_from_url", "conduct_themes"]])
        stories.append({"story_id": sid_, "ticker": tk, "cik": s.cik.iloc[0], "first_day": lo.date(), "last_day": hi.date(),
                        "n_strong_articles": s.url.nunique(), "n_strong_outlets": s.outlet.nunique(),
                        "n_all_matched": allw.url.nunique(), "mean_tone": round(s.tone.mean(), 2),
                        "top_people": "; ".join(ppl.index), "first_url": s.sort_values("gdelt_datetime").url.iloc[0],
                        "first_seen_utc": str(s.gdelt_datetime.min()),
                        "sample_titles": " | ".join(s.drop_duplicates("title_key").sort_values("gdelt_datetime").title.head(5))})
st = pd.DataFrame(stories)
pd.concat(story_articles).to_parquet(INTERIM/"d2_gdelt_story_articles.parquet")

# already known? Gentry code-4 seeds (any year) and D3 hits, same CIK within 30 days
known = []
seeds = pd.read_csv(INTERIM/"gentry_conduct_seeds.csv").dropna(subset=["cik"])
seeds = seeds.assign(cik=seeds.cik.astype(int), ref=pd.to_datetime(seeds.ref_date))
d3 = pd.concat([pd.read_csv(INTERIM/f) for f in ["d3_review_2005_2023.csv", "d3_review_2024plus.csv"]])
d3 = d3[d3.first_pass.isin(["in_scope", "in_scope?", "borderline", "gentry_code4"])].assign(ref=lambda x: pd.to_datetime(x.filingDate))
for _, r in st.iterrows():
    fd = pd.Timestamp(r.first_day)
    k = []
    if pd.notna(r.cik):
        if ((seeds.cik == r.cik) & ((seeds.ref - fd).dt.days.abs() <= 30)).any():
            k.append("gentry4")
        if ((d3.cik == r.cik) & ((d3.ref - fd).dt.days.abs() <= 30)).any():
            k.append("d3")
    known.append(";".join(k))
st["already_known"] = known
st = st.sort_values(["n_strong_outlets", "n_strong_articles"], ascending=False)
st.to_csv(INTERIM/"d2_gdelt_stories.csv", index=False)
print(f"articles: {d.url.nunique():,}; strong: {d[d.strong].url.nunique():,}; stories: {len(st):,} "
      f"(>=3 outlets: {(st.n_strong_outlets >= 3).sum()}, >=10 outlets: {(st.n_strong_outlets >= 10).sum()}); "
      f"already known: {(st.already_known != '').sum()}")
