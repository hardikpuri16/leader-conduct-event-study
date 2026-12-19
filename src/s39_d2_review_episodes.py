"""D2 step G4d: first-pass review of the episodes split out of long GDELT stories (s38).

Same rules as s35/s36 (codebook v0.3). Headlines only. Each kept episode is linked to a case in s37
(case_id, link_kind). Musk items before 2020-12-21 are out: Tesla was not yet in the S&P 500, and Twitter
(where many were matched) was not his firm."""
import pandas as pd
from common import INTERIM

P, S, F = "primary", "stage", "follow_up"
L = {  # episode_id: (first_pass, case_id, link_kind, note)
    "FB_2016-02-11e": ("in_scope", "META_2016_Andreessen", P, "director: board member Marc Andreessen's pro-colonialism tweet on India; Zuckerberg disavows."),
    "FB_2017-01-27e": ("in_scope", "META_2017_Zuckerberg_Hawaii", P, "Zuckerberg drops Hawaii land lawsuits after backlash (personal estate)."),
    "WFC_2017-11-17e": ("in_scope", "WFC_2017_lending_head", P, "executive: Wells Fargo fires head of consumer lending for misconduct [VERIFY personal or business]."),
    "DIS_2017-11-22e": ("in_scope", "DIS_2017_Lasseter", P, "Lasseter takes leave amid misconduct claims: the actual first report (story start 2017-11-02 was chaining)."),
    "DIS_2018-06-09e": ("in_scope", "DIS_2017_Lasseter", S, "OUTCOME_DEPART: Lasseter to leave Disney."),
    "DIS_2018-06-21e": ("follow_up", "DIS_2017_Lasseter", F, "Successors named."),
    "WYNN_2018-01-26e": ("follow_up", "WYNN_2018_Wynn", F, "Same as the existing Wynn story; peak 2018-02-07 (resignation as CEO 2018-02-06)."),
    "WYNN_2018-02-21e": ("follow_up", "WYNN_2018_Wynn", F, "New accusations after he left as CEO."),
    "WYNN_2018-03-07e": ("follow_up", "WYNN_2018_Wynn", F, "Manicurist suit; Oregon suit."),
    "WYNN_2018-03-19e": ("follow_up", "WYNN_2018_Wynn", F, "Settlements reported."),
    "WYNN_2018-04-27e": ("follow_up", "WYNN_2018_Wynn", F, "Wynn defamation suit."),
    "WYNN_2018-05-15e": ("follow_up", "WYNN_2018_Wynn", F, "Firm probe interviews."),
    "WYNN_2019-04-01e": ("follow_up", "WYNN_2018_Wynn", F, "Regulators: executives concealed accusations."),
    "TWTR_2018-06-11e": ("in_scope", "TWTR_2018_Dorsey_ChickfilA", P, "political=1: Dorsey apologises for eating at Chick-fil-A in Pride month; backlash from both sides."),
    "FB_2018-07-19e": ("follow_up", "META_2018_Holocaust_remark", F, "Apology for Holocaust comments."),
    "GOOGL_2018-10-25e": ("borderline", "GOOGL_2018_NYT_payouts", P, "NYT on Google protecting executives accused of misconduct (Rubin, former; DeVaul, current X director). Firm's handling: adjacent at most. Your call."),
    "GOOGL_2018-10-31e": ("follow_up", "GOOGL_2018_NYT_payouts", F, "DeVaul quits; Pichai backs walkout."),
    "GOOGL_2018-11-08e": ("follow_up", "GOOGL_2018_NYT_payouts", F, "New harassment policy."),
    "TWTR_2018-11-20e": ("in_scope", "TWTR_2018_Dorsey_placard", P, "political=1: Dorsey 'smash Brahminical patriarchy' placard backlash in India."),
    "TWTR_2018-12-10e": ("in_scope", "TWTR_2018_Dorsey_Myanmar", P, "Dorsey Myanmar meditation tweets criticised (was recall-only)."),
    "AMZN_2019-01-10e": ("follow_up", "AMZN_2019_Bezos_affair", F, "Same as existing story."),
    "AMZN_2019-02-08e": ("in_scope", "AMZN_2019_Bezos_affair", S, "ESCALATION: Bezos accuses National Enquirer of extortion (Medium post, 2019-02-07 evening)."),
    "AMZN_2019-03-15e": ("follow_up", "AMZN_2019_Bezos_affair", F, "De Blasio links affair to HQ2 exit."),
    "FB_2020-07-20e": ("in_scope", "META_2020_sunscreen_meme", P, "meme, severity 1: Zuckerberg surfing in heavy sunscreen mocked."),
    "TWTR_2021-02-04e": ("follow_up", "TSLA_2021_Dogecoin_meme", F, "Another Dogecoin meme."),
    "TWTR_2021-05-05e": ("in_scope", "TSLA_2021_Musk_SNL", P, "meme/VIRAL, severity 1: backlash to Musk hosting SNL (May 2021)."),
    "MSFT_2021-05-17e": ("in_scope", "MSFT_2020_Gates_relationship", S, "ESCALATION: WSJ reports board probe of Gates's relationship with an employee (2021-05-16)."),
    "TWTR_2021-06-04e": ("follow_up", "TSLA_2021_Dogecoin_meme", F, "Bitcoin 'breakup' meme."),
    "FB_2021-10-27e": ("in_scope", "META_2021_household_staff", P, "Zuckerberg and Chan sued by former household staff over harassment and discrimination. Note: Meta rename 2021-10-28 (other firm news)."),
    "TSLA_2022-02-17e": ("in_scope", "TSLA_2022_Trudeau_meme", P, "political=1: Musk posts then deletes meme comparing Trudeau to Hitler; same days as SEC fight (other news)."),
    "TWTR_2022-02-17e": ("duplicate", "TSLA_2022_Trudeau_meme", F, "Same as TSLA episode."),
    "DIS_2022-03-10e": ("borderline", "DIS_2022_Chapek_DontSayGay", P, "CEO Chapek apologises for silence on Florida bill; company political stance. Your call (like Starbucks Race Together)."),
    "DIS_2022-03-16e": ("follow_up", "DIS_2022_Chapek_DontSayGay", F, ""),
    "TSLA_2022-05-20e": ("in_scope", "TSLA_2022_SpaceX_harassment", P, "Musk denies SpaceX flight-attendant claim (report 2022-05-19); Tesla shares fell (was recall-only)."),
    "TWTR_2022-05-11e": ("duplicate", "TSLA_2022_SpaceX_harassment", F, "Same story under TWTR."),
    "TSLA_2022-07-25e": ("follow_up", "TSLA_2022_Musk_Brin_affair", F, "Musk denial."),
    "TWTR_2022-07-25e": ("duplicate", "TSLA_2022_Musk_Brin_affair", F, "Same story under TWTR."),
    "TWTR_2022-09-28e": ("in_scope", "TSLA_2022_Ukraine_plan", P, "political=1: backlash to Musk's Russia-Ukraine 'peace plan' poll (2022-10-03). Episode also holds Twitter-deal news."),
    "TWTR_2022-10-18e": ("in_scope", "TSLA_2022_Musketeers_meme", P, "political=1, meme: Musk posts then deletes Musk/Trump/Ye 'three musketeers' meme."),
    "TSLA_2023-11-14e": ("follow_up", "TSLA_2023_Musk_antisemitic", F, "Same story."),
    "TSLA_2025-02-26e": ("follow_up", "TSLA_2025_salute", F, "Backlash; Tesla manager fired after criticising the salute."),
    "TSLA_2025-03-05e": ("follow_up", "TSLA_2025_Musk_backlash", F, "Arson and protests."),
    "TSLA_2025-03-10e": ("follow_up", "TSLA_2025_Musk_backlash", F, "Protests and vandalism."),
    "TSLA_2025-03-31e": ("follow_up", "TSLA_2025_Musk_backlash", F, "Q1 deliveries (earnings-type news)."),
    "TSLA_2025-04-09e": ("follow_up", "TSLA_2025_Musk_backlash", F, ""),
    "TSLA_2025-05-27e": ("follow_up", "TSLA_2025_Musk_backlash", F, "Europe sales."),
    "TSLA_2025-06-05e": ("in_scope", "TSLA_2025_Trump_feud", P, "Public Musk-Trump feud; Tesla fell ~14% (was recall-only)."),
    "TSLA_2025-07-02e": ("follow_up", "TSLA_2025_Musk_backlash", F, "Q2 deliveries."),
    "MSFT_2026-02-25e": ("in_scope", "MSFT_2019_Gates_Epstein", S, "ESCALATION/self-disclosure: Gates apologises to Foundation staff, admits affairs [VERIFY]."),
    "MCD_2026-03-02e": ("follow_up", "MCD_2026_Kempczinski_burger", F, "Same story."),
    "MCD_2026-04-10e": ("follow_up", "MCD_2026_Kempczinski_burger", F, "Fresh backlash after WSJ interview [VERIFY]."),
}
NOT_MEMBER = "Out: Musk item before Tesla joined the S&P 500 (2020-12-21); Twitter was not his firm."
OUT_MUSK = {"TWTR_2018-07-18e", "TWTR_2018-07-28e", "TWTR_2018-08-08e", "TWTR_2018-08-27e", "TWTR_2018-09-06e",
            "TWTR_2018-12-27e", "TWTR_2019-06-24e", "TWTR_2019-12-04e", "TWTR_2020-04-29e", "TWTR_2020-05-11e",
            "TWTR_2020-05-18e", "TWTR_2020-12-18e"}
COMPARISON = {"TWTR_2021-11-29e": "Dorsey steps down as Twitter CEO.", "WFC_2016-09-10e": "Stumpf resigns (corporate scandal)."}

e = pd.read_csv(INTERIM/"d2_episodes_long_stories.csv")
e = e[e.personal_conduct_filter].copy()
unknown = set(L) - set(e.episode_id)
assert not unknown, unknown


def lab(eid):
    if eid in L:
        return L[eid]
    if eid in OUT_MUSK:
        return ("out", "", "", NOT_MEMBER)
    if eid in COMPARISON:
        return ("comparison", "", "", COMPARISON[eid])
    if eid.startswith("GOOG_"):
        return ("duplicate", "", "", "Same as GOOGL episode (other share class).")
    return ("out", "", "", "Out: corporate issue, name collision, not the leader's conduct, or positive (see titles).")


e[["first_pass", "case_id", "link_kind", "first_pass_note"]] = pd.DataFrame([lab(x) for x in e.episode_id], index=e.index)
e["your_decision"] = ""
cols = ["episode_id", "first_pass", "your_decision", "case_id", "link_kind", "first_pass_note", "ticker", "first_day",
        "peak_day", "last_day", "first_seen_utc", "n_outlets", "type_hint", "parent_story", "top_titles", "first_url"]
order = {"in_scope": 0, "borderline": 1, "follow_up": 2, "duplicate": 3, "comparison": 4, "out": 5}
e = e[cols].sort_values(["first_pass", "first_day"], key=lambda c: c.map(order) if c.name == "first_pass" else c)
e.to_csv(INTERIM/"d2_review_gdelt_episodes.csv", index=False)
print(e.first_pass.value_counts().to_string())
