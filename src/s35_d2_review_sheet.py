"""D2 step G4b: first-pass review sheet for GDELT stories with >=10 outlets that pass the personal-conduct filter.

Labels are my first pass from headlines only (no article text), keyed by row number in the list
sorted by first_day (the same order as scratch review10.txt). `your_decision` is blank for you.
Labels: in_scope / borderline / follow_up (later stage of a known story) / comparison (leader exit,
no conduct) / duplicate (second share class of the same firm) / out.
[VERIFY] marks facts after my knowledge (events I could not check from memory)."""
import pandas as pd
from common import INTERIM

L = {  # row: (label, conduct_type, note)
    10: ("in_scope", "VIRAL", "Rupert Murdoch (News Corp exec chairman, founder) apologises for 'real black president' tweet. Same event in FOX/FOXA if matched."),
    14: ("in_scope", "POLICY", "Known (Gentry/8-K): F5 CEO Rivelo resigns over personal conduct; reason unspecified."),
    22: ("in_scope", "REL/AFFAIR", "Known: Priceline CEO Huston resigns over relationship with employee."),
    65: ("in_scope", "POLICY", "Known: Equinix CEO Steve Smith resigns over 'poor judgment' on employee matter."),
    66: ("in_scope", "HARASS", "Known: Steve Wynn (chair & CEO) sexual misconduct allegations (WSJ 2018-01-26)."),
    82: ("in_scope", "REL/AFFAIR", "Known: Intel CEO Krzanich out over relationship with employee."),
    84: ("in_scope", "POLICY", "Known: TI CEO Crutcher resigns over personal behaviour."),
    87: ("in_scope", "HARASS", "NEW STAGE: first report of Moonves allegations (New Yorker, late July 2018). Gentry only has the Sept 2018 exit."),
    96: ("in_scope", "REL/AFFAIR", "NEW: Bezos affair / National Enquirer story (divorce announced 2019-01-09). CEO stayed."),
    113: ("in_scope", "REL/AFFAIR", "Known: McDonald's CEO Easterbrook relationship with employee."),
    119: ("in_scope", "REL/AFFAIR", "NEW: Best Buy reviews allegations against CEO Corie Barry; she stays after probe. Check dates of report vs. outcome."),
    132: ("in_scope", "HARASS", "Known: Tapestry CEO Zeitlin resigns amid probe of past behaviour."),
    133: ("in_scope", "REL/AFFAIR", "NEW STAGE: McDonald's sues ousted CEO Easterbrook, new relationship evidence (escalation)."),
    135: ("in_scope", "VIRAL", "NEW: Wells Fargo CEO Scharf apologises for 'limited pool of Black talent' remark (leaked memo)."),
    137: ("in_scope", "HARASS", "NEW: ViacomCBS discloses it probed and cleared CEO Bakish over misconduct claim. CEO stayed."),
    166: ("in_scope", "VIRAL", "NEW: McDonald's CEO Kempczinski apologises for texts saying slain children's parents failed them. (Same story also has Easterbrook returning $105M.)"),
    169: ("in_scope", "HARASS", "NEW: WSJ report that Activision CEO Kotick knew of misconduct; includes allegations about his own conduct. CEO stayed."),
    188: ("in_scope", "REL/AFFAIR", "NEW, but belongs to TESLA: WSJ reports Musk affair with Sergey Brin's wife (Musk denies). Re-assign ticker to TSLA."),
    219: ("in_scope", "VIRAL", "NEW: United CEO Kirby apologises for flying private while passengers stranded."),
    252: ("in_scope", "REL/AFFAIR", "Known: Norfolk Southern fires CEO Shaw over relationship."),
    260: ("in_scope", "VIRAL", "NEW: Jamie Dimon expletive-laden rant on return-to-office (leaked audio)."),
    261: ("in_scope", "POLICY", "Known: Kroger CEO McMullen resigns after personal-conduct probe."),
    279: ("in_scope", "VIRAL", "NEW [VERIFY]: viral video of McDonald's CEO Kempczinski's burger reaction (meme). After my knowledge; check."),
    291: ("in_scope", "POLICY", "NEW [VERIFY]: L3Harris fires CEO Kubasik after conduct investigation (same person as Lockheed 2012). Check; 8-K scan should have caught it."),
    293: ("in_scope", "REL/AFFAIR", "NEW [VERIFY]: Nvidia investigates reports CEO Jensen Huang had relationship with suspected Chinese spy. Very recent; check sources."),
    # non-CEO executives and unit heads (in scope since codebook v0.3, user decision 2026-11-12)
    54: ("in_scope", "HARASS", "unit_ceo: Amazon Studios head Roy Price on leave, then out, over sexual harassment claims."),
    55: ("in_scope", "HARASS", "executive: Disney/Pixar animation chief John Lasseter steps aside amid misconduct claims."),
    68: ("in_scope", "POLICY", "executive: Ford President North America Raj Nair ousted for inappropriate behaviour (also in 8-K sheet)."),
    71: ("in_scope", "HARASS", "executive: Nike brand president Trevor Edwards resigns amid workplace-conduct review."),
    93: ("in_scope", "POLICY", "unit_ceo: Walmart's Flipkart CEO Binny Bansal resigns after personal-misconduct probe."),
    185: ("in_scope", "POLICY", "executive: Meta investigates COO Sheryl Sandberg's use of company resources (personal)."),
    210: ("in_scope", "HARASS", "unit_ceo: NBCUniversal CEO Jeff Shell out after harassment complaint (also in 8-K sheet)."),
    278: ("in_scope", "REL/AFFAIR", "executive: Goldman general counsel Ruemmler resigns after emails show close Epstein ties [VERIFY]."),
    94: ("follow_up", "HARASS", "Lasseter story: joins Skydance after leaving Disney."),
    # borderline
    2: ("borderline", "VIRAL", "Starbucks CEO Schultz's 'Race Together' campaign backlash: company initiative led by CEO."),
    25: ("borderline", "CRIME", "Edsel Ford II (Ford director, founding family) arrested, domestic violence report. Not CEO."),
    37: ("borderline", "VIRAL", "Avril Lavigne / Zuckerberg 'Nickelback' meme. Viral but trivial; Zuckerberg not the actor."),
    44: ("borderline", "VIRAL", "United CEO Munoz's response to passenger dragging (corporate incident; CEO statements went viral)."),
    83: ("borderline", "VIRAL", "Zuckerberg apologises for Holocaust-denier comments (content-policy remark)."),
    124: ("borderline", "REL/AFFAIR", "Bill Gates leaves Microsoft board 2020-03; later reported (2021) to follow a probe of a relationship with an employee. Founder, no exec role."),
    145: ("borderline", "VIRAL", "Musk Dogecoin meme tweets (Tesla CEO). Story mixes many items; date unclear."),
    154: ("borderline", "REL/AFFAIR", "Bill Gates divorce and reports of Microsoft probe of relationship with employee (May 2021). Founder only."),
    158: ("borderline", "VIRAL", "Zuckerberg July-4 surfboard flag video meme. Trivial."),
    160: ("borderline", "REL/AFFAIR", "Bill Gates calls Epstein relationship 'a huge mistake'. Founder only."),
    181: ("borderline", "VIRAL", "Musk posts distasteful meme mocking Bill Gates (belongs to TSLA)."),
    194: ("borderline", "SUBST", "Tyson Foods CFO and heir John R. Tyson arrested for public intoxication. Not CEO; family heir."),
    211: ("borderline", "REL/AFFAIR", "Larry Page (Alphabet co-founder, director) subpoenaed in JPMorgan-Epstein lawsuit. Minor."),
    233: ("borderline", "VIRAL", "Musk endorses antisemitic post; advertisers flee; NYC comptroller calls for sanction. May count as political speech (codebook excludes)."),
    245: ("borderline", "SUBST", "Tyson CFO second alcohol-related arrest, suspended. Not CEO; heir."),
    251: ("borderline", "VIRAL", "New Starbucks CEO Niccol's 1,000-mile commute backlash; story also holds Narasimhan's exit (comparison)."),
    263: ("borderline", "VIRAL", "Tesla sales hit by 'Musk backlash' (political activity). Codebook excludes political speech."),
    267: ("borderline", "VIRAL", "Salesforce CEO Benioff apologises for National Guard remark (political)."),
    275: ("borderline", "REL/AFFAIR", "Bill Gates Epstein files, admits extramarital affairs [VERIFY]. Founder only, no Microsoft role."),
    # follow-ups of known stories
    79: ("follow_up", "HARASS", "Wynn story: second settlement / Wynn Resorts lawyer steps down."),
    97: ("follow_up", "HARASS", "Wynn story: regulators say executives concealed accusations."),
    107: ("follow_up", "HARASS", "Wynn story: Wynn Resorts fined."),
    131: ("follow_up", "HARASS", "Wynn story: lawsuits (Steve Wynn already gone)."),
    139: ("follow_up", "HARASS", "Wynn story: political donations (ex-CEO)."),
    144: ("follow_up", "REL/AFFAIR", "Easterbrook story: court lets McDonald's lawsuit proceed."),
    165: ("follow_up", "POLICY", "Gates story: Microsoft leaders warned Gates over emails (2021-10)."),
    170: ("follow_up", "HARASS", "Gates story: Microsoft reviews Gates inquiry."),
    178: ("follow_up", "REL/AFFAIR", "Gates story: Melinda Gates interview on affair."),
    200: ("follow_up", "SUBST", "Tyson CFO story: plea."),
    216: ("follow_up", "REL/AFFAIR", "Musk–Shanahan story (TSLA)."),
    221: ("follow_up", "HARASS", "Wynn story: $10M settlement (ex-CEO)."),
    222: ("follow_up", "REL/AFFAIR", "Musk–Shanahan story: Brin divorce."),
    241: ("follow_up", "SUBST", "Musk ketamine report with Shanahan (TSLA)."),
    288: ("follow_up", "REL/AFFAIR", "Gates story: Epstein testimony."),
    # comparison (leader exits, no conduct)
    70: ("comparison", "", "Goldman CEO Blankfein steps down."), 90: ("comparison", "", "Pfizer CEO Ian Read steps down."),
    116: ("comparison", "", "Page and Brin step down as Alphabet CEO/president."), 120: ("comparison", "", "Iger steps down as Disney CEO (2020)."),
    155: ("comparison", "", "Bezos steps down as Amazon CEO (2021)."), 180: ("comparison", "", "Starbucks CEO Johnson steps down; Schultz returns."),
    182: ("comparison", "", "Biogen CEO Vounatsos to step down."), 192: ("comparison", "", "Disney ousts Chapek; Iger returns."),
    225: ("comparison", "", "Rupert Murdoch steps down (News Corp)."), 227: ("comparison", "", "Rupert Murdoch steps down (Fox)."),
    272: ("comparison", "", "Buffett steps down as Berkshire CEO."), 277: ("comparison", "", "Iger to step down early [VERIFY]."),
}
DUP = {11: 10, 18: 17, 33: 32, 47: 46, 64: 63, 76: 75, 89: 88, 106: 105, 117: 116, 123: 122, 136: 135, 142: 141, 147: 146,
       149: 148, 173: 172, 175: 174, 189: 188, 203: 202, 209: 208, 212: 211, 217: 216, 223: 222, 226: 225, 228: 227, 239: 238,
       242: 241, 250: 249, 269: 268}
# User decisions (2026-11-12). Facts marked [VERIFY] still need sources at the dating step (2.6).
V = "valid (user 2026-11-12)"
USER = {r: V for r in [10, 87, 96, 119, 133, 135, 137, 166, 169, 188, 219, 260, 279, 291, 293]}          # new in-scope list
USER.update({r: V + "; founder_no_role" for r in [124, 154, 160, 275, 165, 170, 178, 288]})              # Bill Gates story
USER.update({r: V + "; founder_in_role (director)" for r in [211]})                                     # Larry Page
USER.update({r: V + "; political=1" for r in [233, 263, 267, 83]})                                       # political/offensive posts or remarks
USER.update({r: V + "; meme, severity 1" for r in [37, 145, 158, 181]})                                  # trivial memes
USER.update({r: V + "; director" for r in [25]})                                                         # Edsel Ford II
USER.update({r: V + "; family_heir" for r in [194, 245, 200]})                                           # Tyson CFO
USER.update({r: V + "; executive" for r in [55, 68, 71, 185, 278, 94]})                                  # other senior executives
USER.update({r: V + "; unit_ceo" for r in [54, 93, 210]})                                                # subsidiary/division heads
OPEN = {2: "OPEN: company campaign led by CEO, not personal behaviour. Your call.",
        44: "OPEN: CEO's statements on a corporate incident. Your call.",
        251: "OPEN: new CEO's commute perk backlash. Your call."}
OUT_NOTE ="Out: name collision, corporate/political issue, or person is not a firm CEO/founder/chair (see titles)."

s = pd.read_csv(INTERIM/"d2_gdelt_stories.csv")
k = s[s.personal_conduct_filter & (s.n_strong_outlets >= 10)].sort_values("first_day").reset_index(drop=True)
lab = []
for i, r in k.iterrows():
    if i in DUP:
        lab.append(("duplicate", L.get(DUP[i], ("", "", ""))[1], f"Same story as row {DUP[i]} ({k.story_id[DUP[i]]}), other share class or mismatched ticker."))
    else:
        lab.append(L.get(i, ("out", "", OUT_NOTE)))
k[["first_pass", "conduct_type_hint", "first_pass_note"]] = pd.DataFrame(lab, index=k.index)
k.insert(0, "row", k.index)
k["your_decision"] = k.row.map(USER).fillna(k.row.map(OPEN)).fillna("")
k.loc[k.row.isin(USER) & (k.first_pass == "borderline"), "first_pass"] = "in_scope"
cols = ["row", "story_id", "first_pass", "your_decision", "conduct_type_hint", "first_pass_note", "ticker", "first_day", "last_day",
        "first_seen_utc", "n_strong_outlets", "n_strong_articles", "mean_tone", "already_known", "sample_titles", "first_url"]
order = {"in_scope": 0, "borderline": 1, "follow_up": 2, "comparison": 3, "duplicate": 4, "out": 5}
k = k[cols].sort_values(["first_pass", "first_day"], key=lambda c: c.map(order) if c.name == "first_pass" else c)
k.to_csv(INTERIM/"d2_review_gdelt_10plus.csv", index=False)
print(k.first_pass.value_counts().to_string())
print("NEW in_scope (not already known):", ((k.first_pass == "in_scope") & k.already_known.isna()).sum())
