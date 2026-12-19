"""Step 2.8d: adjudication (codebook §10 step 5, rules A1-A6) and the final coded file.

1. Fills `final` and `reason` in coding/agreement/adjudication.csv from DECISIONS (one entry per disagreement row).
   reason starts with the rule (A1-A6, or §1.1) or `judgement` (not settled by a rule: for coder 1 to review).
2. Applies the two mechanical rules to every packet, including rows where the coders agreed: a packet with a company
   filing excerpt has credibility `documented` (A1); `conduct_unspecified = 1` means POLICY and severity 2 (A6).
   Changes are listed in coding/agreement/consistency_changes.csv.
3. Writes coding/coded_final.csv (coder 1's codes with 1 and 2 applied). Original codes of both coders stay in
   the locked coder-1 sheet, coding/coder2/raw/ and adjudication.csv.
"""
import hashlib
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CODING = ROOT/"coding"
ADJ = CODING/"agreement"/"adjudication.csv"
SHEET = CODING/"coding_sheet_coder1_coded.csv"
assert hashlib.sha256(SHEET.read_bytes()).hexdigest() == "91ac0abb3dad9636fc4f213ece5fb68c0644f1e3f85685fc139de963e80bbbc0"
FIELDS = ["conduct_type", "conduct_type_2", "conduct_unspecified", "severity", "credibility", "firm_response"]

FILING = "A1: company filing excerpt in packet"
OWN = "A1: leader's own public words are the conduct or admit it"
LAWSUIT = "A1: lawsuit reported"
UNATTR = "A1: only unattributed reports / unnamed accuser"
FIRM_ACT = "A2: firm forced out / fired / acted over the conduct (outcome beats investigate)"
NOT_FIRM = "A2: only the leader's own statement or departure, no firm response shown"
SAME_ACT = "A3: same act re-described or a consequence of it, not a second type"
ALLEG3 = "A5: accuser's allegation of sexual misconduct/harassment = civil allegation"
NOTHING = "A5: nothing formal reported"
UNSPEC2 = "A6: conduct_unspecified = 1 means severity 2"

D = {  # (packet_id, field): (final, reason)
    ("P002", "severity"): ("3", ALLEG3), ("P002", "credibility"): ("anonymous", UNATTR + " (claim; probe via 'source')"),
    ("P003", "conduct_type_2"): ("NONE", "A3: the leader's own words about the same relationship, not a viral incident"),
    ("P004", "credibility"): ("anonymous", UNATTR + "; the leader's denial is not documentation"),
    ("P006", "severity"): ("1", NOTHING + " (spending reported, no rule breach stated)"),
    ("P012", "credibility"): ("documented", FILING),
    ("P013", "credibility"): ("anonymous", UNATTR + "; the leader's denial is not documentation"),
    ("P015", "credibility"): ("documented", FILING), ("P015", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P017", "credibility"): ("documented", OWN),
    ("P019", "conduct_type_2"): ("NONE", SAME_ACT),
    ("P020", "conduct_type"): ("VIRAL", "§1.1: criticised personal behaviour that spread; no asset misuse stated"),
    ("P020", "credibility"): ("documented", OWN + " (apology)"),
    ("P021", "credibility"): ("documented", OWN),
    ("P023", "severity"): ("3", ALLEG3), ("P023", "credibility"): ("anonymous", UNATTR),
    ("P024", "severity"): ("2", "A5: open board investigation of the leader's conduct"),
    ("P024", "credibility"): ("documented", OWN + " (affair admission)"),
    ("P025", "credibility"): ("documented", FILING),
    ("P027", "conduct_type"): ("POLICY", "judgement: business ties the leader misrepresented; no employee relationship, so not REL"),
    ("P027", "severity"): ("1", NOTHING + " (the firm's review targets [PERSON], not the leader)"),
    ("P029", "firm_response"): ("none", NOT_FIRM),
    ("P030", "conduct_type"): ("VIRAL", "judgement: the leader's public appearance drew wide backlash; the conduct is described"),
    ("P030", "conduct_unspecified"): ("0", "A6: conduct described (the hosting gig)"),
    ("P030", "credibility"): ("named", "A1: named critics' posts ([PERSON])"),
    ("P032", "conduct_type"): ("VIRAL", "judgement: the leader's own statements amid outrage; the passenger removal itself is not his conduct"),
    ("P032", "severity"): ("1", NOTHING + " against the leader (authorities' probe is of the incident)"),
    ("P032", "credibility"): ("documented", OWN + " (apologies)"),
    ("P035", "conduct_type_2"): ("NONE", "A3: the boyfriend was not an employee, so REL does not apply"),
    ("P035", "credibility"): ("anonymous", UNATTR + " (investigation reported, not attributed to the firm)"),
    ("P041", "credibility"): ("documented", FILING), ("P041", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P043", "conduct_type"): ("POLICY", "A6: accusations never described"),
    ("P043", "conduct_unspecified"): ("1", "A6: accusations never described"),
    ("P044", "conduct_type"): ("AFFAIR", "judgement: ties to [PERSON] coded AFFAIR as in the other packets about the same ties"),
    ("P045", "firm_response"): ("none", NOT_FIRM),
    ("P046", "credibility"): ("documented", FILING),
    ("P046", "firm_response"): ("acknowledge", FIRM_ACT + " (board asked for resignation)"),
    ("P047", "credibility"): ("documented", FILING), ("P047", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P048", "severity"): ("2", UNSPEC2), ("P048", "firm_response"): ("none", NOT_FIRM),
    ("P050", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P051", "conduct_unspecified"): ("0", "judgement: the packet names a land lawsuit; garbled but described"),
    ("P051", "credibility"): ("documented", LAWSUIT),
    ("P052", "credibility"): ("documented", LAWSUIT),
    ("P053", "credibility"): ("documented", FILING), ("P053", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P054", "credibility"): ("documented", LAWSUIT),
    ("P055", "credibility"): ("documented", FILING), ("P055", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P056", "conduct_type_2"): ("NONE", SAME_ACT + " (relationship with subordinates = REL)"),
    ("P057", "conduct_type_2"): ("NONE", SAME_ACT),
    ("P059", "conduct_type_2"): ("NONE", SAME_ACT + " (relationship with a direct report = REL)"),
    ("P060", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P065", "credibility"): ("named", "A1: official action (arrest)"),
    ("P066", "conduct_type_2"): ("NONE", SAME_ACT + " (affair with an employee = REL)"),
    ("P067", "credibility"): ("documented", FILING),
    ("P068", "conduct_type_2"): ("NONE", "§1.1: HARASS needs allegations against the leader personally (contractors acted)"),
    ("P068", "severity"): ("1", NOTHING),
    ("P072", "credibility"): ("named", "A1: official action (arrest)"),
    ("P078", "firm_response"): ("acknowledge", "A2: the firm's CEO publicly rebuked the remark"),
    ("P079", "conduct_type"): ("AFFAIR", "judgement: ties to [PERSON] coded AFFAIR as in the other packets about the same ties"),
    ("P079", "conduct_unspecified"): ("0", "judgement: the ties are the conduct and are described"),
    ("P079", "severity"): ("3", "judgement: subpoenaed in a civil lawsuit over the ties; no policy breach, so not 2"),
    ("P081", "severity"): ("1", NOTHING),
    ("P082", "conduct_type_2"): ("NONE", SAME_ACT + " (the bullying accusation describes the same public jab)"),
    ("P082", "credibility"): ("documented", OWN),
    ("P084", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P085", "conduct_type"): ("POLICY", "§1.1: VIRAL needs the leader's own behaviour; the memo was by staff"),
    ("P087", "credibility"): ("anonymous", UNATTR),
    ("P087", "firm_response"): ("acknowledge", FIRM_ACT + " (pushed out)"),
    ("P088", "firm_response"): ("none", NOT_FIRM),
    ("P089", "severity"): ("2", UNSPEC2), ("P089", "firm_response"): ("none", NOT_FIRM),
    ("P090", "severity"): ("3", ALLEG3), ("P090", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P092", "credibility"): ("named", "A1: the firm says it is reviewing"),
    ("P093", "conduct_type"): ("HARASS", "A4: the firm states harassment as the cause"),
    ("P093", "conduct_type_2"): ("REL", "A4: relationship with an employee also reported"),
    ("P093", "severity"): ("3", ALLEG3), ("P093", "credibility"): ("documented", FILING),
    ("P100", "conduct_type"): ("POLICY", "§1.1: HARASS needs allegations against the leader personally (other staff fired)"),
    ("P101", "conduct_type"): ("AFFAIR", "§1.1: no policy breach reported, so not REL"),
    ("P101", "credibility"): ("anonymous", UNATTR + " (outlet named, source not)"),
    ("P103", "conduct_type_2"): ("POLICY", "A3: hiding the relationships from the board is a separate POLICY act"),
    ("P103", "credibility"): ("documented", LAWSUIT),
    ("P106", "credibility"): ("documented", FILING), ("P107", "credibility"): ("documented", FILING),
    ("P108", "conduct_type_2"): ("NONE", SAME_ACT + " (the rant itself)"),
    ("P112", "conduct_type_2"): ("NONE", SAME_ACT),
    ("P120", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P122", "severity"): ("3", ALLEG3 + " (made, though not supported)"),
    ("P122", "firm_response"): ("deny", "A2: the firm says its probe did not support the allegation"),
    ("P124", "credibility"): ("documented", OWN),
    ("P125", "credibility"): ("documented", OWN + " (his defence of the campaign)"),
    ("P125", "firm_response"): ("none", NOT_FIRM),
    ("P126", "severity"): ("2", UNSPEC2), ("P126", "credibility"): ("documented", FILING),
    ("P126", "firm_response"): ("none", "A2: the filing gives no reason, so no link to conduct"),
    ("P128", "firm_response"): ("acknowledge", FIRM_ACT + " (demotion, pay cut)"),
    ("P129", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P130", "credibility"): ("documented", FILING),
    ("P131", "conduct_type_2"): ("NONE", SAME_ACT),
    ("P133", "severity"): ("3", ALLEG3), ("P133", "credibility"): ("documented", OWN + " (memo citing missteps)"),
    ("P133", "firm_response"): ("none", NOT_FIRM + " (leave announced in his own memo)"),
    ("P134", "conduct_type_2"): ("NONE", SAME_ACT + " (photos leaked by others, not his post)"),
    ("P134", "credibility"): ("documented", OWN + " (his announcement)"),
    ("P135", "severity"): ("3", ALLEG3),
    ("P135", "firm_response"): ("none", "A2: the firm's statement announced the resignation without addressing the allegations"),
    ("P136", "credibility"): ("named", "A1: public firm action with a stated reason (ousted over violation)"),
    ("P136", "firm_response"): ("acknowledge", FIRM_ACT),
    ("P141", "credibility"): ("anonymous", UNATTR + " (the leader's words are not shown)"),
    ("P143", "firm_response"): ("none", NOT_FIRM + " (apology to foundation staff)"),
    ("P145", "credibility"): ("documented", OWN + " (his public accusation)"),
}

adj = pd.read_csv(ADJ, dtype=str)
assert adj[["final", "reason"]].isna().all().all(), "adjudication.csv already has decisions: not overwriting"
keys = list(zip(adj.packet_id, adj.field))
assert set(keys) == set(D), f"missing {set(keys) - set(D)} | extra {set(D) - set(keys)}"
adj["final"] = [D[k][0] for k in keys]
adj["reason"] = [D[k][1] for k in keys]
adj.to_csv(ADJ, index=False)

# final codes: coder 1, adjudicated rows replaced, then the mechanical rules on every packet
c1 = pd.read_csv(SHEET, dtype=str)
fin = c1[["packet_id", "text"] + FIELDS].copy().set_index("packet_id")
for f in FIELDS:
    v = fin[f].fillna("").str.strip().str.replace(r"\.0$", "", regex=True)
    fin[f] = v.str.upper().replace({"": "NONE"}) if f.startswith("conduct_type") else v.str.lower()
for r in adj.itertuples():
    fin.at[r.packet_id, r.field] = r.final
changes = []
for p, r in fin.iterrows():
    fix = {}
    if "Company filing excerpt:" in r.text and r.credibility != "documented":
        fix["credibility"] = ("documented", FILING)
    if r.conduct_unspecified == "1" and r.conduct_type != "POLICY":
        fix["conduct_type"] = ("POLICY", "A6: conduct_unspecified = 1 means POLICY")
    if r.conduct_unspecified == "1" and r.severity != "2":
        fix["severity"] = ("2", UNSPEC2)
    for f, (v, why) in fix.items():
        changes.append(dict(packet_id=p, field=f, before=r[f], after=v, reason=why))
        fin.at[p, f] = v
pd.DataFrame(changes, columns=["packet_id", "field", "before", "after", "reason"]).to_csv(
    CODING/"agreement"/"consistency_changes.csv", index=False)
fin["adjudicated"] = [";".join(adj.field[adj.packet_id == p]) for p in fin.index]
fin.drop(columns="text").replace({"NONE": ""}).to_csv(CODING/"coded_final.csv")

# self-checks: every value valid, A6 holds everywhere
T = {"REL", "AFFAIR", "HARASS", "POLICY", "CRIME", "SUBST", "VIRAL"}
assert fin.conduct_type.isin(T).all() and fin.conduct_type_2.isin(T | {"NONE"}).all()
assert (fin.conduct_type != fin.conduct_type_2).all() and fin.severity.isin(list("1234")).all()
assert fin.credibility.isin(["named", "documented", "anonymous"]).all()
assert fin.firm_response.isin(["deny", "acknowledge", "investigate", "none"]).all()
assert ((fin.conduct_unspecified == "0") | ((fin.conduct_type == "POLICY") & (fin.severity == "2"))).all()

won = adj.assign(c1=adj.final == adj.coder1, c2=adj.final == adj.coder2_run1)
print(f"adjudicated rows: {len(adj)} | final = coder 1: {won.c1.sum()} | final = coder 2: {won.c2.sum()} | "
      f"neither: {(~won.c1 & ~won.c2).sum()} | judgement rows: {adj.reason.str.startswith('judgement').sum()}")
print(won.groupby("field")[["c1", "c2"]].sum().astype(int).to_string())
print(f"consistency changes on other rows: {len(changes)}")
print(pd.DataFrame(changes).to_string(index=False) if changes else "")
