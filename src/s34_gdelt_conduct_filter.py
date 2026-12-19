"""D2 step G4a: keep stories that look like PERSONAL conduct of a leader, drop corporate scandals.

For each story, count headlines (or URL stand-ins before 2019-09) that use personal-conduct words
(codebook §1 types) and headlines that use corporate-scandal words. A story is kept for first-pass
review if at least 2 headlines (or 1, when the story has ≤3 headlines) use personal-conduct words and
personal words outnumber corporate words. The hinted conduct type is the most frequent type."""
import re
import pandas as pd
import db_dtypes  # noqa: F401
from common import INTERIM

TYPES = {
    "REL/AFFAIR": r"affair|relationship|romantic|consensual|extramarital|mistress|girlfriend|boyfriend|fraterniz\w*|dating|divorc\w*|"
                  r"sexting|lover|liaison|infidel\w*",
    "HARASS": r"harass\w*|sexual(?:ly)? (?:misconduct|assault\w*|abuse)|grop\w*|metoo|me too|inappropriate (?:behavio\w*|conduct|comments?|touching)|"
              r"hostile work|unwanted advances|sexual",
    "CRIME": r"arrest\w*|indict\w*|charged with|dui|dwi|drunk driving|driving under|domestic (?:violence|abuse|assault)|"
             r"jail\w*|mugshot|plead\w* guilty|convicted|police|assault\w*|battery",
    "SUBST": r"drunk\w*|alcohol\w*|intoxicat\w*|cocaine|drugs?|marijuana|weed|rehab|overdose|ketamine|substance",
    "POLICY": r"code of conduct|violat\w* (?:company )?polic\w*|personal conduct|misconduct|personal behavio\w*|"
              r"poor judgment|lapse in judgment|inappropriate|undisclosed",
    "VIRAL": r"viral|meme\w*|backlash|rant\w*|outburst|tirade|slur\w*|racist|racism|sexist|homophob\w*|offensive|gaffe|"
             r"mock\w*|insult\w*|under fire|outrage|apolog\w*|tweet\w*|video|leaked (?:email|memo|audio|video)|remarks?|comments?",
}
TYPE_RX = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in TYPES.items()}
CORPORATE = re.compile(r"\b(fined|fine|penalt\w*|settle\w*|recall\w*|crash\w*|regulator\w*|faa|sec charges|antitrust|data breach|"
                       r"layoffs?|lay off|job cuts|fake accounts|emissions|earnings|profit|shares fall|stock falls|tariff\w*|"
                       r"bribery|kickback|price fixing|accounting|restat\w*|class action|shareholder lawsuit|product|plant|"
                       r"union|strike|workers|employees sue|discrimination lawsuit|ftc|doj|department of justice|merger|acquisition|"
                       r"bankruptcy|guidance|outage|cyberattack|hack\w*|safety|737|boeing max|opioid\w*)\b", re.I)


def tag(art):
    """Add per-headline type, personal and corporate flags."""
    art["text"] = art.title.fillna("")
    for k, rx in TYPE_RX.items():
        art[k] = art.text.str.contains(rx)
    art["corporate"] = art.text.str.contains(CORPORATE)
    art["personal_strict"] = art[[k for k in TYPES if k != "VIRAL"]].any(axis=1) | (art.VIRAL & ~art.corporate)
    return art


if __name__ == "__main__":
    art = pd.read_parquet(INTERIM/"d2_gdelt_story_articles.parquet")
    st = pd.read_csv(INTERIM/"d2_gdelt_stories.csv")

    art["text"] = art.title.fillna("")
    for k, rx in TYPE_RX.items():
        art[k] = art.text.str.contains(rx)
    art["personal"] = art[list(TYPES)].any(axis=1)
    # VIRAL words alone ("video", "comments", "apologizes") are weak: count them only if no corporate word is present
    art["corporate"] = art.text.str.contains(CORPORATE)
    art["personal_strict"] = art[[k for k in TYPES if k != "VIRAL"]].any(axis=1) | (art.VIRAL & ~art.corporate)

    agg = art.drop_duplicates(["story_id", "text"]).groupby("story_id").agg(
        n_headlines=("text", "size"), n_personal=("personal_strict", "sum"), n_corporate=("corporate", "sum"),
        **{f"n_{k}": (k, "sum") for k in TYPES})
    agg["type_hint"] = agg[[f"n_{k}" for k in TYPES]].idxmax(axis=1).str[2:]
    agg.loc[agg.n_personal == 0, "type_hint"] = ""
    st = st.merge(agg.reset_index(), on="story_id", how="left")
    need = st.n_headlines.le(3).map({True: 1, False: 2})
    st["personal_conduct_filter"] = (st.n_personal >= need) & (st.n_personal > st.n_corporate)
    st.to_csv(INTERIM/"d2_gdelt_stories.csv", index=False)

    k = st[st.personal_conduct_filter]
    print(f"stories: {len(st):,}; pass personal-conduct filter: {len(k):,} "
          f"(≥3 outlets: {(k.n_strong_outlets >= 3).sum()}, ≥10 outlets: {(k.n_strong_outlets >= 10).sum()})")
    print("type hints among kept:", k.type_hint.value_counts().to_dict())
