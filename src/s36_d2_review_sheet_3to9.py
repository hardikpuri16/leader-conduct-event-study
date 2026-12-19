"""D2 step G4c: first-pass review sheet for GDELT stories with 3–9 outlets that pass the personal-conduct filter.

Same labels and rules as s35 (codebook v0.3: extended leaders, political remarks, trivial memes in scope).
Rows are positions in the list sorted by first_day (scratch review3to9.txt). Headlines only, no article text.
Positive viral moments (praise, admiration) are out: VIRAL needs the leader to be mocked or criticised (codebook §1.1)."""
import pandas as pd
from common import INTERIM

L = {
    26: ("in_scope", "VIRAL", "unit_ceo; RE-ASSIGN to IPG: Campbell Ewald (Interpublic agency) CEO fired over staff racist-email controversy [VERIFY ownership]."),
    35: ("in_scope", "VIRAL", "founder_in_role (director): Bill Gates outrage over remark that Thai residents steal electricity (2016)."),
    37: ("in_scope", "HARASS", "unit_ceo; RE-ASSIGN to FOXA (21st Century Fox): Fox News chief Roger Ailes resigns over harassment claims."),
    54: ("in_scope", "VIRAL", "political=1: Jamie Dimon anti-Washington rant on earnings call (2017)."),
    60: ("in_scope", "VIRAL", "Dimon calls bitcoin 'a fraud', backlash and market-abuse complaint (2017)."),
    73: ("in_scope", "VIRAL", "PepsiCo CEO Nooyi mocked for 'lady chips' idea (2018)."),
    86: ("in_scope", "VIRAL", "unit_ceo: leaked audio of Whole Foods CEO Mackey on clashes with Amazon (2018)."),
    89: ("in_scope", "CRIME", "founder_no_role: Broadcom co-founder Henry Nicholas arrested on drug charges (2018). He founded Broadcom Corp, now part of AVGO [VERIFY link]."),
    99: ("in_scope", "HARASS", "Known: Lam CEO Anstice leaves amid misconduct probe."),
    119: ("in_scope", "REL/AFFAIR", "founder_in_role (director): reports that Bill Gates met Epstein repeatedly despite denials (2019)."),
    159: ("in_scope", "VIRAL", "founder_no_role, political=1: Gates backlash over 'rich countries should eat synthetic beef' (2021)."),
    180: ("in_scope", "VIRAL", "Netflix co-CEO Sarandos's defence of Chappelle special draws backlash (2021)."),
    183: ("in_scope", "VIRAL", "Dimon apologises for joke that JPMorgan will outlast China's Communist Party (2021)."),
    187: ("in_scope", "VIRAL", "executive: Estée Lauder ousts senior executive John Demsey over racist meme post (2022)."),
    188: ("in_scope", "POLICY", "executive: Ralph Lauren EVP Howard Smith resigns after conduct probe (also in 8-K sheet)."),
    190: ("in_scope", "POLICY", "executive: WSJ says Meta COO Sandberg pressured Daily Mail to drop stories about then-boyfriend Kotick (2022)."),
    198: ("in_scope", "POLICY", "Keurig Dr Pepper CEO Dokmecioglu resigns over code-of-conduct violations (2022). Gentry code 4."),
    216: ("in_scope", "VIRAL", "Activision CEO Kotick: 'we did not have a systemic issue with harassment' remark draws backlash (2023)."),
    221: ("in_scope", "HARASS", "founder_no_role: report that women were asked inappropriate questions when hired at Gates's private office (2023)."),
    222: ("in_scope", "CRIME", "executive: Ford executive Franck Louis-Victor arrested on assault and arson charges (2023) [VERIFY seniority]."),
    224: ("in_scope", "POLICY", "Goldman board discusses backlash over CEO Solomon's conduct (DJ side job, staff treatment) (2023)."),
    225: ("in_scope", "VIRAL", "meme: Musk–Zuckerberg cage-fight saga (2023). Counts for META; also TSLA."),
    229: ("in_scope", "REL/AFFAIR", "Known: Cboe CEO Tilly resigns over undisclosed relationships."),
    237: ("in_scope", "VIRAL", "political=1: backlash over leaked IBM CEO Krishna remarks on diversity hiring (2023)."),
    240: ("in_scope", "VIRAL", "founder_no_role, political=1: Lululemon founder Chip Wilson attacks company's diversity efforts (2024)."),
    268: ("in_scope", "VIRAL", "political=1: Bezos (exec chair) backlash over dinner with Trump amid Amazon strike (2024)."),
    292: ("in_scope", "VIRAL", "AT&T CEO Stankey's 'don't look to your left or right' memo goes viral (2025)."),
    293: ("in_scope", "POLICY", "executive: Tyson Foods executive ousted over code-of-conduct violation (2025) [VERIFY who]."),
    303: ("in_scope", "VIRAL", "executive: Campbell's executive fired after leaked rant calling products food for 'poor people' (2025) [VERIFY]."),
    312: ("in_scope", "VIRAL", "political=1: Salesforce staff demand Benioff cut ICE ties after his joke sparks backlash (2026) [VERIFY]."),
    320: ("in_scope", "VIRAL", "Dimon says his viral AI comment was 'inartful' (2026) [VERIFY]."),
    332: ("in_scope", "VIRAL", "political=1: Musk 'jihadis' remarks about Tesla shooting (2026) [VERIFY]."),
    317: ("borderline", "CRIME", "Supermicro co-founder arrested over alleged $2.5bn GPU smuggling (2026) [VERIFY]. Criminal, but about company business."),
    39: ("follow_up", "HARASS", "Ailes/Fox harassment story."), 95: ("follow_up", "HARASS", "Wynn story (ex-CEO lawsuits)."),
    98: ("follow_up", "HARASS", "Wynn story."), 157: ("follow_up", "REL/AFFAIR", "Bezos/Sanchez story."),
    205: ("follow_up", "REL/AFFAIR", "Easterbrook story: severance lawsuit dismissed."), 264: ("follow_up", "SUBST", "Tyson heir DUI plea."),
    305: ("follow_up", "VIRAL", "AT&T memo story: Stankey says he made a mistake."),
    321: ("comparison", "", "RE-ASSIGN to AAPL: Tim Cook steps down as Apple CEO (2026) [VERIFY]."),
}
POSITIVE = {103, 177, 194, 244, 246, 297, 316}
DUP_PAIRS = {"GOOGL": "GOOG", "NWSA": "NWS", "FOXA": "FOX"}
USER_NOTE = "Out: name collision, corporate/political issue of the firm, former leader, or not a firm leader (see titles)."

s = pd.read_csv(INTERIM/"d2_gdelt_stories.csv")
k = s[s.personal_conduct_filter & s.n_strong_outlets.between(3, 9)].sort_values("first_day").reset_index(drop=True)
keys = set(zip(k.ticker, k.first_day))
lab = []
for i, r in k.iterrows():
    twin = DUP_PAIRS.get(r.ticker)
    if twin and (twin, r.first_day) in keys:
        lab.append(("duplicate", "", f"Same story as {twin}_{r.first_day} (other share class)."))
    elif i in L:
        lab.append(L[i])
    elif i in POSITIVE:
        lab.append(("out", "VIRAL", "Positive viral moment (praise, not mockery): out under the VIRAL rule."))
    else:
        lab.append(("out", "", USER_NOTE))
k[["first_pass", "conduct_type_hint", "first_pass_note"]] = pd.DataFrame(lab, index=k.index)
k.insert(0, "row", k.index)
k["your_decision"] = ""
cols = ["row", "story_id", "first_pass", "your_decision", "conduct_type_hint", "first_pass_note", "ticker", "first_day", "last_day",
        "first_seen_utc", "n_strong_outlets", "n_strong_articles", "mean_tone", "already_known", "sample_titles", "first_url"]
order = {"in_scope": 0, "borderline": 1, "follow_up": 2, "comparison": 3, "duplicate": 4, "out": 5}
k = k[cols].sort_values(["first_pass", "first_day"], key=lambda c: c.map(order) if c.name == "first_pass" else c)
k.to_csv(INTERIM/"d2_review_gdelt_3to9.csv", index=False)
print(k.first_pass.value_counts().to_string())
print("in_scope not already known:", ((k.first_pass == "in_scope") & k.already_known.isna()).sum())
