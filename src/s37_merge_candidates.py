"""Step 2.5 end / 2.6 input: merge all discovery routes into one candidate list (one row per case).

Routes: D1 Gentry code-4 seeds (S&P members), D2 GDELT review sheets (>=10 and 3-9 outlets),
D3 8-K review sheets (2005-2023 and 2024+), D5 recall list (from memory, every row [VERIFY]).
D4 (Wikipedia spikes) is not built yet.

Each source row that is not 'out', 'duplicate' or 'comparison' is linked BY HAND to a case in SRC
(dates alone would merge different incidents at the same firm, e.g. the separate Gates or Dimon stories).
link kinds: primary (first report found by that route), stage (a later stage of the same case to be dated),
follow_up (later coverage, kept for context, not dated as a stage unless 2.6 decides so).
The script fails if any such source row is left unlinked.

Outputs: data/interim/candidates_merged.csv (one row per case), data/interim/candidate_sources.csv (long),
data/interim/d2_extra_comparison.csv (ordinary departures seen in GDELT, to check against Gentry)."""
import pandas as pd
from common import INTERIM

# --- cases ------------------------------------------------------------------------------------------
# case_id: (ticker at event date, also_tickers, leader, leader_role, type_hint, political, note)
C = {
    # D1 / D3 known CEO cases
    "BA_2005_Stonecipher": ("BA", "", "Harry Stonecipher", "ceo", "REL/AFFAIR", 0, ""),
    "WMT_2005_Coughlin": ("WMT", "", "Tom Coughlin", "executive", "POLICY", 0, "Vice chairman; gift-card and expense misuse, later criminal."),
    "PVH_2006_Russo": ("PVH", "", "Russo (principal accounting officer)", "executive", "POLICY", 0, "Check it was personal, not accounting."),
    "ELV_2007_Colby": ("ELV", "", "Colby (CFO & vice chairman)", "executive", "POLICY", 0, "WellPoint at the time."),
    "HPQ_2010_Hurd": ("HPQ", "", "Mark Hurd", "ceo", "POLICY", 0, "Harassment claim; expense-report violation."),
    "BBY_2012_Dunn": ("BBY", "", "Brian Dunn", "ceo", "REL/AFFAIR", 0, "First report Apr 2012; findings May 2012."),
    "AIG_2012_ILFC": ("AIG", "", "ILFC CEO", "unit_ceo", "REL/AFFAIR", 0, ""),
    "LMT_2012_Kubasik": ("LMT", "LHX", "Christopher Kubasik", "executive", "REL/AFFAIR", 0, "CEO-designate. Same person as LHX 2026."),
    "FFIV_2015_Rivelo": ("FFIV", "", "Manuel Rivelo", "ceo", "POLICY", 0, "conduct_unspecified=1."),
    "BKNG_2016_Huston": ("BKNG", "", "Darren Huston", "ceo", "REL/AFFAIR", 0, "Priceline at the time."),
    "TAP_2016_Restrepo": ("TAP", "", "Restrepo (CFO)", "executive", "POLICY", 0, "conduct_unspecified=1."),
    "SIG_2017_Morgan": ("SIG", "", "Bryan Morgan (COO)", "executive", "POLICY", 0, "Policy violations unrelated to financial matters."),
    "EQIX_2018_Smith": ("EQIX", "", "Stephen Smith", "ceo", "POLICY", 0, "'Poor judgment with respect to an employee matter'."),
    "F_2018_Nair": ("F", "", "Raj Nair", "executive", "HARASS", 0, "President North America; inappropriate behaviour."),
    "LRCX_2018_Anstice": ("LRCX", "", "Martin Anstice", "ceo", "HARASS", 0, "Workplace misconduct allegations."),
    "VRTX_2019_Smith": ("VRTX", "", "Ian Smith (COO)", "executive", "POLICY", 0, "Personal behaviour, unspecified."),
    "MCD_2019_Easterbrook": ("MCD", "", "Steve Easterbrook", "ceo", "REL/AFFAIR", 0, "Stage 2: Jul 2020 lawsuit with new evidence."),
    "AOS_2020_China": ("AOS", "", "President, A. O. Smith China", "unit_ceo", "POLICY", 0, ""),
    "LLY_2021_Smiley": ("LLY", "", "Josh Smiley (CFO)", "executive", "REL/AFFAIR", 0, ""),
    "ARES_2021_McFerran": ("ARES", "", "Michael McFerran (COO/CFO)", "executive", "REL/AFFAIR", 0, ""),
    "RL_2022_Smith": ("RL", "", "Howard Smith (CCO)", "executive", "POLICY", 0, ""),
    "ZTS_2023_David": ("ZTS", "", "Glenn David (EVP)", "executive", "REL/AFFAIR", 0, ""),
    "CMCSA_2023_Shell": ("CMCSA", "", "Jeff Shell (NBCU CEO)", "unit_ceo", "HARASS", 0, ""),
    "CBOE_2023_Tilly": ("CBOE", "", "Edward Tilly", "ceo", "REL/AFFAIR", 0, ""),
    "ARNC_2017_Kleinfeld": ("ARNC", "", "Klaus Kleinfeld", "ceo", "POLICY", 0, "OPEN: letter to Elliott, conduct in a business dispute."),
    "INTC_2018_Krzanich": ("INTC", "", "Brian Krzanich", "ceo", "REL/AFFAIR", 0, ""),
    "WYNN_2018_Wynn": ("WYNN", "", "Steve Wynn", "ceo", "HARASS", 0, "Chair & CEO."),
    "TXN_2018_Crutcher": ("TXN", "", "Brian Crutcher", "ceo", "POLICY", 0, "Personal behaviour."),
    "TPR_2020_Zeitlin": ("TPR", "", "Jide Zeitlin", "ceo", "HARASS", 0, "Probe of past behaviour."),
    "KDP_2022_Dokmecioglu": ("KDP", "", "Ozan Dokmecioglu", "ceo", "POLICY", 0, ""),
    "JBL_2024_Wilson": ("JBL", "", "Kenny Wilson", "ceo", "POLICY", 0, "conduct_unspecified=1; leave then exit."),
    "NSC_2024_Shaw": ("NSC", "", "Alan Shaw", "ceo", "REL/AFFAIR", 0, "Relationship with chief legal officer."),
    "KR_2025_McMullen": ("KR", "", "Rodney McMullen", "ceo", "POLICY", 0, "Type to be set from news."),
    "PRGO_2026_CEO": ("PRGO", "", "Perrigo CEO", "ceo", "POLICY", 0, "Personal conduct inconsistent with Code of Conduct [VERIFY]."),
    "LHX_2026_Kubasik": ("LHX", "LMT", "Christopher Kubasik", "ceo", "POLICY", 0, "conduct_unspecified=1 unless news says more [VERIFY]."),
    # D1 seeds not yet screened (first-pass hints are from memory and marked [VERIFY])
    "BMY_2006_Dolan": ("BMY", "", "Peter Dolan", "ceo", "", 0, "Likely corporate (Plavix deal) [VERIFY]."),
    "UAL_2015_Smisek": ("UAL", "", "Jeff Smisek", "ceo", "", 0, "Likely corporate (Port Authority probe) [VERIFY]."),
    "ADP_2011_Butler": ("ADP", "", "Gary Butler", "ceo", "", 0, ""),
    "DXC_2007_Honeycutt": ("DXC", "", "Van Honeycutt", "ceo", "", 0, "CSC at the time."),
    "KBH_2006_Karatz": ("KBH", "", "Bruce Karatz", "ceo", "", 0, "Likely corporate (options backdating) [VERIFY]."),
    "KLAC_2005_Schroeder": ("KLAC", "", "Kenneth Schroeder", "ceo", "", 0, "Likely corporate (options backdating) [VERIFY]."),
    "MWW_2006_McKelvey": ("MWW", "", "Andrew McKelvey", "ceo", "", 0, "Likely corporate (options backdating) [VERIFY]."),
    "MEE_2010_Blankenship": ("MEE", "", "Don Blankenship", "ceo", "", 0, "Likely corporate (mine disaster) [VERIFY]."),
    "SYK_2012_MacMillan": ("SYK", "", "Stephen MacMillan", "ceo", "", 0, "Later reports of a relationship with an ex-employee [VERIFY]."),
    "VRSN_2007_Sclavos": ("VRSN", "", "Stratton Sclavos", "ceo", "", 0, "Likely corporate (options backdating) [VERIFY]."),
    "ODP_2010_Odland": ("ODP", "", "Steve Odland", "ceo", "", 0, ""),
    "CHK_2013_McClendon": ("CHK", "", "Aubrey McClendon", "ceo", "", 0, "Personal loans / well stakes (Reuters, Apr 2012) [VERIFY]."),
    "FE_2020_Jones": ("FE", "", "Charles Jones", "ceo", "", 0, "Likely corporate (Ohio bribery case) [VERIFY]."),
    "ALXN_2016_Hallal": ("ALXN", "", "David Hallal", "ceo", "", 0, ""),
    "JNPR_2014_Kheradpir": ("JNPR", "", "Shaygan Kheradpir", "ceo", "", 0, "Conduct in a customer negotiation [VERIFY]."),
    "FE_2022_Strah": ("FE", "", "Steven Strah", "ceo", "", 0, ""),
    "XRAY_2022_Casey": ("XRAY", "", "Donald Casey", "ceo", "", 0, ""),
    "AIG_2005_Greenberg": ("AIG", "", "Maurice Greenberg", "ceo", "", 0, "Likely corporate (accounting) [VERIFY]."),
    "UNH_2006_McGuire": ("UNH", "", "William McGuire", "ceo", "", 0, "Likely corporate (options backdating) [VERIFY]."),
    "JNS_2009_Black": ("JNS", "", "Gary Black", "ceo", "", 0, ""),
    "UNH_2025_Witty": ("UNH", "", "Andrew Witty", "ceo", "", 0, ""),
    # D2 (GDELT) cases
    "NWS_2015_Murdoch_tweet": ("NWS", "NWSA;FOXA;FOX", "Rupert Murdoch", "chair", "VIRAL", 1, "Founder & exec chair of both News Corp and 21st Century Fox."),
    "F_2016_EdselFord": ("F", "", "Edsel Ford II", "director", "CRIME", 0, "family_heir; domestic-violence arrest."),
    "META_2016_Lavigne_meme": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 0, "meme, severity 1."),
    "AMZN_2017_RoyPrice": ("AMZN", "", "Roy Price (Amazon Studios)", "unit_ceo", "HARASS", 0, ""),
    "DIS_2017_Lasseter": ("DIS", "", "John Lasseter", "executive", "HARASS", 0, ""),
    "NKE_2018_Edwards": ("NKE", "", "Trevor Edwards", "executive", "HARASS", 0, ""),
    "META_2018_Holocaust_remark": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 1, ""),
    "CBS_2018_Moonves": ("CBS", "", "Les Moonves", "ceo", "HARASS", 0, "First report Jul 2018 (New Yorker); exit Sep 2018."),
    "WMT_2018_Bansal": ("WMT", "", "Binny Bansal (Flipkart)", "unit_ceo", "POLICY", 0, ""),
    "AMZN_2019_Bezos_affair": ("AMZN", "", "Jeff Bezos", "ceo", "REL/AFFAIR", 0, "CEO stayed."),
    "BBY_2020_Barry": ("BBY", "", "Corie Barry", "ceo", "REL/AFFAIR", 0, "CEO stayed after probe."),
    "MSFT_2020_Gates_relationship": ("MSFT", "", "Bill Gates", "founder_in_role", "REL/AFFAIR", 0, "Board exit Mar 2020; probe reported May 2021."),
    "WFC_2020_Scharf": ("WFC", "", "Charlie Scharf", "ceo", "VIRAL", 0, ""),
    "VIAC_2020_Bakish": ("VIAC", "", "Bob Bakish", "ceo", "HARASS", 0, "Probed and cleared."),
    "TSLA_2021_Dogecoin_meme": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 0, "meme, severity 1. Dated to the 'people's crypto' tweets (2021-02-04); 2022 racketeering suit as escalation (user, 2026-11-13)."),
    "META_2021_surfboard_meme": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 0, "meme, severity 1."),
    "MCD_2021_Kempczinski_texts": ("MCD", "", "Chris Kempczinski", "ceo", "VIRAL", 0, ""),
    "ATVI_2021_Kotick": ("ATVI", "", "Bobby Kotick", "ceo", "HARASS", 0, "CEO stayed."),
    "TSLA_2022_Musk_Gates_meme": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 0, "Found under MSFT."),
    "META_2022_Sandberg": ("META", "", "Sheryl Sandberg", "executive", "POLICY", 0, "Daily Mail pressure (Apr) then resources probe (Jun)."),
    "TSLA_2022_Musk_Brin_affair": ("TSLA", "GOOGL", "Elon Musk", "ceo", "REL/AFFAIR", 0, "Found under GOOG; Musk denies."),
    "TSN_2022_JohnTyson": ("TSN", "", "John R. Tyson (CFO)", "executive", "SUBST", 0, "family_heir."),
    "GOOGL_2023_Page_subpoena": ("GOOGL", "", "Larry Page", "director", "REL/AFFAIR", 0, "Co-founder; Epstein lawsuit subpoena. Minor."),
    "UAL_2023_Kirby_jet": ("UAL", "", "Scott Kirby", "ceo", "VIRAL", 0, ""),
    "TSLA_2023_Musk_antisemitic": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, ""),
    "TSN_2024_JohnTyson_2": ("TSN", "", "John R. Tyson (CFO)", "executive", "SUBST", 0, "Second arrest; family_heir."),
    "JPM_2025_Dimon_RTO": ("JPM", "", "Jamie Dimon", "ceo", "VIRAL", 0, ""),
    "TSLA_2025_Musk_backlash": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "Diffuse; may need to be dated to a specific act."),
    # Acts split out of TSLA_2025_Musk_backlash (user decision 2026-11-13; dated from public sources in s40)
    "TSLA_2024_AfD_post": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "'Only the AfD can save Germany' post; X chat with Weidel later."),
    "TSLA_2025_past_guilt": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "'Too much focus on past guilt': video to AfD rally in Halle."),
    "TSLA_2025_chainsaw": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "Waves 'chainsaw for bureaucracy' at CPAC; widely mocked."),
    "TSLA_2025_empathy": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "Tells Rogan empathy is 'the fundamental weakness of Western civilization'."),
    "CRM_2025_Benioff_Guard": ("CRM", "", "Marc Benioff", "ceo", "VIRAL", 1, ""),
    "GS_2026_Ruemmler": ("GS", "", "Kathryn Ruemmler (GC)", "executive", "REL/AFFAIR", 0, "Epstein emails [VERIFY]."),
    "MCD_2026_Kempczinski_burger": ("MCD", "", "Chris Kempczinski", "ceo", "VIRAL", 0, "meme, severity 1 [VERIFY]."),
    "NVDA_2026_Huang": ("NVDA", "", "Jensen Huang", "ceo", "REL/AFFAIR", 0, "[VERIFY]."),
    "SBUX_2015_RaceTogether": ("SBUX", "", "Howard Schultz", "ceo", "VIRAL", 0, "OPEN: company campaign led by CEO."),
    "UAL_2017_Munoz": ("UAL", "", "Oscar Munoz", "ceo", "VIRAL", 0, "OPEN: CEO statements on a corporate incident."),
    "SBUX_2024_Niccol": ("SBUX", "", "Brian Niccol", "ceo", "VIRAL", 0, "OPEN: commute perk backlash."),
    "IPG_2016_CampbellEwald": ("IPG", "", "Campbell Ewald CEO", "unit_ceo", "VIRAL", 0, "Found under CPB [VERIFY ownership]."),
    "MSFT_2016_Gates_Thailand": ("MSFT", "", "Bill Gates", "founder_in_role", "VIRAL", 0, ""),
    "FOXA_2016_Ailes": ("FOXA", "FOX", "Roger Ailes (Fox News)", "unit_ceo", "HARASS", 0, "Found under NWS."),
    "JPM_2017_Dimon_DC": ("JPM", "", "Jamie Dimon", "ceo", "VIRAL", 1, ""),
    "JPM_2017_Dimon_bitcoin": ("JPM", "", "Jamie Dimon", "ceo", "VIRAL", 0, ""),
    "PEP_2018_Nooyi": ("PEP", "", "Indra Nooyi", "ceo", "VIRAL", 0, ""),
    "AMZN_2018_Mackey_audio": ("AMZN", "", "John Mackey (Whole Foods)", "unit_ceo", "VIRAL", 0, ""),
    "AVGO_2018_Nicholas": ("AVGO", "", "Henry Nicholas", "founder_no_role", "CRIME", 0, "Founded Broadcom Corp, not today's AVGO entity: link weak [VERIFY]."),
    "MSFT_2019_Gates_Epstein": ("MSFT", "", "Bill Gates", "founder_in_role", "REL/AFFAIR", 0, "Stages: 2019-09 reports, 2021-08 'huge mistake', 2026-01 files [VERIFY]."),
    "MSFT_2021_Gates_beef": ("MSFT", "", "Bill Gates", "founder_no_role", "VIRAL", 1, ""),
    "NFLX_2021_Sarandos": ("NFLX", "", "Ted Sarandos", "ceo", "VIRAL", 0, "Co-CEO."),
    "JPM_2021_Dimon_China": ("JPM", "", "Jamie Dimon", "ceo", "VIRAL", 0, ""),
    "EL_2022_Demsey": ("EL", "", "John Demsey", "executive", "VIRAL", 0, ""),
    "ATVI_2023_Kotick_remark": ("ATVI", "", "Bobby Kotick", "ceo", "VIRAL", 0, ""),
    "MSFT_2023_Gates_hiring": ("MSFT", "", "Bill Gates", "founder_no_role", "HARASS", 0, "About his private office."),
    "F_2023_LouisVictor": ("F", "", "Franck Louis-Victor", "executive", "CRIME", 0, "[VERIFY seniority]."),
    "GS_2023_Solomon": ("GS", "", "David Solomon", "ceo", "POLICY", 0, ""),
    "META_2023_cagefight_meme": ("META", "TSLA", "Zuckerberg / Musk", "ceo", "VIRAL", 0, "meme, severity 1."),
    "IBM_2023_Krishna": ("IBM", "", "Arvind Krishna", "ceo", "VIRAL", 1, ""),
    "LULU_2024_Wilson": ("LULU", "", "Chip Wilson", "founder_no_role", "VIRAL", 1, ""),
    "AMZN_2024_Bezos_Trump": ("AMZN", "", "Jeff Bezos", "chair", "VIRAL", 1, ""),
    "T_2025_Stankey_memo": ("T", "", "John Stankey", "ceo", "VIRAL", 0, ""),
    "TSN_2025_exec": ("TSN", "", "Tyson Foods executive", "executive", "POLICY", 0, "[VERIFY who]."),
    "CPB_2025_exec_rant": ("CPB", "", "Campbell's executive", "executive", "VIRAL", 0, "[VERIFY]."),
    "CRM_2026_Benioff_ICE": ("CRM", "", "Marc Benioff", "ceo", "VIRAL", 1, "[VERIFY]."),
    "JPM_2026_Dimon_AI": ("JPM", "", "Jamie Dimon", "ceo", "VIRAL", 0, "[VERIFY]."),
    "TSLA_2026_Musk_jihadis": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "[VERIFY]."),
    "SMCI_2026_cofounder": ("SMCI", "", "Supermicro co-founder", "founder_in_role", "CRIME", 0, "OPEN: criminal but about company business [VERIFY]."),
    # D2 episodes split out of long stories (s38/s39)
    "META_2016_Andreessen": ("META", "", "Marc Andreessen", "director", "VIRAL", 1, "Board member; pro-colonialism tweet on India."),
    "META_2017_Zuckerberg_Hawaii": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 0, "Hawaii land lawsuits against local owners."),
    "WFC_2017_lending_head": ("WFC", "", "Head of consumer lending", "executive", "POLICY", 0, "Fired for misconduct [VERIFY personal or business]."),
    "GOOGL_2018_NYT_payouts": ("GOOGL", "", "Andy Rubin / Rich DeVaul", "executive", "HARASS", 0, "OPEN: firm's handling of executive misconduct; Rubin was former."),
    "TWTR_2018_Dorsey_ChickfilA": ("TWTR", "", "Jack Dorsey", "ceo", "VIRAL", 1, ""),
    "TWTR_2018_Dorsey_placard": ("TWTR", "", "Jack Dorsey", "ceo", "VIRAL", 1, ""),
    "META_2020_sunscreen_meme": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 0, "meme, severity 1."),
    "TSLA_2021_Musk_SNL": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 0, "meme, severity 1."),
    "META_2021_household_staff": ("META", "", "Mark Zuckerberg", "ceo", "HARASS", 0, "Suit by former household staff; Meta rename next day."),
    "TSLA_2022_Trudeau_meme": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, ""),
    "DIS_2022_Chapek_DontSayGay": ("DIS", "", "Bob Chapek", "ceo", "VIRAL", 1, "OPEN: company political stance."),
    "TSLA_2022_Ukraine_plan": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, ""),
    "TSLA_2022_Musketeers_meme": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "meme."),
    # D5 recall list (from memory; every fact [VERIFY]; dates approximate)
    "WFM_2007_Mackey_sockpuppet": ("WFM", "", "John Mackey", "ceo", "VIRAL", 0, "Anonymous Yahoo-board posts revealed."),
    "WFM_2009_Mackey_oped": ("WFM", "", "John Mackey", "ceo", "VIRAL", 1, "Health-care op-ed, boycott calls."),
    "CFC_2008_Mozilo_email": ("CFC", "", "Angelo Mozilo", "ceo", "VIRAL", 0, "'Disgusting' email about a borrower."),
    "GM_2008_Wagoner_jet": ("GM", "F", "Rick Wagoner", "ceo", "VIRAL", 0, "Private jets to bailout hearing; also Ford (Mulally). Old GM is a different ticker."),
    "BRCM_2008_Nicholas": ("BRCM", "", "Henry Nicholas", "founder_no_role", "CRIME", 0, "Indicted (drugs and backdating) [VERIFY role]."),
    "BAC_2009_Thain": ("BAC", "", "John Thain", "executive", "POLICY", 0, "Office renovation and bonuses; fired."),
    "HPQ_2006_Dunn_pretexting": ("HPQ", "", "Patricia Dunn", "chair", "POLICY", 0, "OPEN: leak probe of directors; governance conduct."),
    "MYL_2008_Bresch_degree": ("MYL", "", "Heather Bresch", "executive", "POLICY", 0, "COO; MBA degree records issue."),
    "BRK_2011_Sokol": ("BRK.B", "", "David Sokol", "executive", "POLICY", 0, "Lubrizol share purchase before pitching deal."),
    "AABA_2012_Thompson": ("AABA", "", "Scott Thompson", "ceo", "POLICY", 0, "Yahoo CEO; false degree on resume."),
    "GOOGL_2013_Brin_affair": ("GOOGL", "", "Sergey Brin", "founder_in_role", "REL/AFFAIR", 0, "Affair with an employee reported."),
    "ANF_2013_Jeffries_remark": ("ANF", "", "Mike Jeffries", "ceo", "VIRAL", 0, "'Cool kids' remark resurfaced."),
    "UAA_2017_Plank_Trump": ("UAA", "UA", "Kevin Plank", "ceo", "VIRAL", 1, "Called Trump 'a real asset'."),
    "NFLX_2018_Friedland": ("NFLX", "", "Jonathan Friedland (comms chief)", "executive", "VIRAL", 0, "Fired for a slur."),
    "EFX_2018_Ying": ("EFX", "", "Jun Ying (unit CIO)", "executive", "CRIME", 0, "OPEN: insider trading on breach news, about company information."),
    "TWTR_2018_Dorsey_Myanmar": ("TWTR", "", "Jack Dorsey", "ceo", "VIRAL", 0, "Meditation-trip tweets."),
    "LB_2019_Wexner_Epstein": ("LB", "", "Les Wexner", "ceo", "REL/AFFAIR", 0, "Epstein ties reported."),
    "GOOGL_2019_Drummond": ("GOOGL", "", "David Drummond (CLO)", "executive", "REL/AFFAIR", 0, "Relationship with subordinate reported."),
    "TSLA_2022_SpaceX_harassment": ("TSLA", "", "Elon Musk", "ceo", "HARASS", 0, "Report of SpaceX settlement over Musk's conduct."),
    "TSLA_2022_Zilis_twins": ("TSLA", "", "Elon Musk", "ceo", "REL/AFFAIR", 0, "Twins with Neuralink executive reported."),
    "TSLA_2024_drug_use": ("TSLA", "", "Elon Musk", "ceo", "SUBST", 0, "WSJ report on drug use."),
    "TSLA_2025_salute": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "Inauguration gesture."),
    "TSLA_2025_Trump_feud": ("TSLA", "", "Elon Musk", "ceo", "VIRAL", 1, "Public feud with Trump."),
    "META_2025_Rogan": ("META", "", "Mark Zuckerberg", "ceo", "VIRAL", 1, "'Masculine energy' remarks."),
    "KSS_2025_Buchanan": ("KSS", "", "Ashley Buchanan", "ceo", "POLICY", 0, "Fired over vendor deal with a romantic partner."),
}

# --- links: source ref -> (case, kind) --------------------------------------------------------------
P, S, F = "primary", "stage", "follow_up"
SRC = {
    # D1 Gentry seeds (dismissal_dataset_id)
    "D1:498": ("BA_2005_Stonecipher", P), "D1:1713": ("HPQ_2010_Hurd", P), "D1:443": ("BBY_2012_Dunn", P),
    "D1:2103": ("LRCX_2018_Anstice", P), "D1:8761": ("WYNN_2018_Wynn", P), "D1:3563": ("TXN_2018_Crutcher", P),
    "D1:8205": ("BKNG_2016_Huston", P), "D1:8257": ("FFIV_2015_Rivelo", P), "D1:1857": ("INTC_2018_Krzanich", P),
    "D1:2301": ("MCD_2019_Easterbrook", P), "D1:10213": ("KDP_2022_Dokmecioglu", P), "D1:8540": ("TPR_2020_Zeitlin", P),
    "D1:8517": ("EQIX_2018_Smith", P), "D1:9379": ("CBOE_2023_Tilly", P), "D1:3668": ("UAL_2015_Smisek", P),
    "D1:536": ("BMY_2006_Dolan", P), "D1:307": ("ADP_2011_Butler", P), "D1:919": ("DXC_2007_Honeycutt", P),
    "D1:4319": ("KBH_2006_Karatz", P), "D1:1997": ("KLAC_2005_Schroeder", P), "D1:7657": ("MWW_2006_McKelvey", P),
    "D1:8578": ("MEE_2010_Blankenship", P), "D1:3407": ("SYK_2012_MacMillan", P), "D1:7956": ("VRSN_2007_Sclavos", P),
    "D1:4804": ("ODP_2010_Odland", P), "D1:6350": ("CHK_2013_McClendon", P), "D1:2691": ("FE_2020_Jones", P),
    "D1:7348": ("ALXN_2016_Hallal", P), "D1:8289": ("JNPR_2014_Kheradpir", P), "D1:9943": ("FE_2022_Strah", P),
    "D1:4610": ("XRAY_2022_Casey", P), "D1:162": ("AIG_2005_Greenberg", P), "D1:3712": ("UNH_2006_McGuire", P),
    "D1:8496": ("JNS_2009_Black", P), "D1:10625": ("UNH_2025_Witty", P),
    # D3 8-K rows (filingDate:cik)
    "D3:2005-03-10:12927": ("BA_2005_Stonecipher", P), "D3:2005-03-25:104169": ("WMT_2005_Coughlin", P),
    "D3:2005-06-10:104169": ("WMT_2005_Coughlin", S), "D3:2006-09-18:78239": ("PVH_2006_Russo", P),
    "D3:2007-05-31:1156039": ("ELV_2007_Colby", P), "D3:2010-08-06:47217": ("HPQ_2010_Hurd", P),
    "D3:2012-05-14:764478": ("BBY_2012_Dunn", S), "D3:2012-05-21:764478": ("BBY_2012_Dunn", F),
    "D3:2012-06-21:5272": ("AIG_2012_ILFC", P), "D3:2012-11-09:936468": ("LMT_2012_Kubasik", P),
    "D3:2015-12-14:1048695": ("FFIV_2015_Rivelo", P), "D3:2016-04-28:1075531": ("BKNG_2016_Huston", P),
    "D3:2016-11-17:24545": ("TAP_2016_Restrepo", P), "D3:2017-06-05:832988": ("SIG_2017_Morgan", P),
    "D3:2018-01-25:1101239": ("EQIX_2018_Smith", P), "D3:2018-03-02:1101239": ("EQIX_2018_Smith", F),
    "D3:2018-09-12:1101239": ("EQIX_2018_Smith", F), "D3:2018-02-22:37996": ("F_2018_Nair", P),
    "D3:2018-12-06:707549": ("LRCX_2018_Anstice", P), "D3:2019-01-23:875320": ("VRTX_2019_Smith", P),
    "D3:2019-11-04:63908": ("MCD_2019_Easterbrook", P), "D3:2020-02-24:91142": ("AOS_2020_China", P),
    "D3:2021-02-09:59478": ("LLY_2021_Smiley", P), "D3:2021-08-09:1176948": ("ARES_2021_McFerran", P),
    "D3:2022-03-02:1037038": ("RL_2022_Smith", P), "D3:2023-02-07:1555280": ("ZTS_2023_David", P),
    "D3:2023-04-24:1166691": ("CMCSA_2023_Shell", P), "D3:2023-09-19:1374310": ("CBOE_2023_Tilly", P),
    "D3:2017-04-18:4281": ("ARNC_2017_Kleinfeld", P), "D3:2017-05-22:4281": ("ARNC_2017_Kleinfeld", F),
    "D3:2006-09-15:14272": ("BMY_2006_Dolan", P), "D3:2015-10-23:100517": ("UAL_2015_Smisek", F),
    "D3:2018-06-21:50863": ("INTC_2018_Krzanich", P), "D3:2018-08-08:50863": ("INTC_2018_Krzanich", F),
    "D3:2019-01-31:50863": ("INTC_2018_Krzanich", F),
    "D3:2024-04-18:898293": ("JBL_2024_Wilson", P), "D3:2024-09-12:702165": ("NSC_2024_Shaw", P),
    "D3:2025-03-03:56873": ("KR_2025_McMullen", P), "D3:2026-06-08:1585364": ("PRGO_2026_CEO", P),
    "D3:2026-08-17:202058": ("LHX_2026_Kubasik", P),
    # D2 GDELT stories (story_id), >=10 outlets
    "D2:NWS_2015-10-08": ("NWS_2015_Murdoch_tweet", P), "D2:FFIV_2015-12-14": ("FFIV_2015_Rivelo", P),
    "D2:BKNG_2016-04-28": ("BKNG_2016_Huston", P), "D2:F_2016-07-05": ("F_2016_EdselFord", P),
    "D2:FB_2016-12-08": ("META_2016_Lavigne_meme", P), "D2:AMZN_2017-10-12": ("AMZN_2017_RoyPrice", P),
    "D2:DIS_2017-11-02": ("DIS_2017_Lasseter", P), "D2:EQIX_2018-01-25": ("EQIX_2018_Smith", P),
    "D2:WYNN_2018-01-26": ("WYNN_2018_Wynn", P), "D2:F_2018-02-19": ("F_2018_Nair", P),
    "D2:NKE_2018-03-16": ("NKE_2018_Edwards", P), "D2:INTC_2018-06-21": ("INTC_2018_Krzanich", P),
    "D2:FB_2018-07-11": ("META_2018_Holocaust_remark", P), "D2:TXN_2018-07-17": ("TXN_2018_Crutcher", P),
    "D2:CBS_2018-07-27": ("CBS_2018_Moonves", P), "D2:WMT_2018-11-13": ("WMT_2018_Bansal", P),
    "D2:AMZN_2019-01-10": ("AMZN_2019_Bezos_affair", P), "D2:MCD_2019-10-19": ("MCD_2019_Easterbrook", P),
    "D2:BBY_2020-01-17": ("BBY_2020_Barry", P), "D2:MSFT_2020-03-13": ("MSFT_2020_Gates_relationship", P),
    "D2:TPR_2020-07-21": ("TPR_2020_Zeitlin", P), "D2:MCD_2020-07-29": ("MCD_2019_Easterbrook", S),
    "D2:WFC_2020-09-21": ("WFC_2020_Scharf", P), "D2:VIAC_2020-09-24": ("VIAC_2020_Bakish", P),
    "D2:TSLA_2021-01-18": ("TSLA_2021_Dogecoin_meme", P), "D2:MSFT_2021-05-03": ("MSFT_2020_Gates_relationship", S),
    "D2:FB_2021-07-05": ("META_2021_surfboard_meme", P), "D2:MSFT_2021-08-03": ("MSFT_2019_Gates_Epstein", S),
    "D2:MCD_2021-10-25": ("MCD_2021_Kempczinski_texts", P), "D2:ATVI_2021-11-16": ("ATVI_2021_Kotick", P),
    "D2:MSFT_2022-04-23": ("TSLA_2022_Musk_Gates_meme", P), "D2:META_2022-06-09": ("META_2022_Sandberg", S),
    "D2:GOOG_2022-07-24": ("TSLA_2022_Musk_Brin_affair", P), "D2:TSN_2022-11-07": ("TSN_2022_JohnTyson", P),
    "D2:CMCSA_2023-04-23": ("CMCSA_2023_Shell", P), "D2:GOOG_2023-05-04": ("GOOGL_2023_Page_subpoena", P),
    "D2:UAL_2023-07-01": ("UAL_2023_Kirby_jet", P), "D2:TSLA_2023-11-14": ("TSLA_2023_Musk_antisemitic", P),
    "D2:TSN_2024-06-13": ("TSN_2024_JohnTyson_2", P), "D2:NSC_2024-09-08": ("NSC_2024_Shaw", P),
    "D2:JPM_2025-02-11": ("JPM_2025_Dimon_RTO", P), "D2:KR_2025-03-03": ("KR_2025_McMullen", P),
    "D2:TSLA_2025-07-02": ("TSLA_2025_Musk_backlash", P), "D2:CRM_2025-10-16": ("CRM_2025_Benioff_Guard", P),
    "D2:MSFT_2026-01-15": ("MSFT_2019_Gates_Epstein", S), "D2:GS_2026-02-07": ("GS_2026_Ruemmler", P),
    "D2:MCD_2026-03-02": ("MCD_2026_Kempczinski_burger", P), "D2:LHX_2026-08-17": ("LHX_2026_Kubasik", P),
    "D2:NVDA_2026-10-20": ("NVDA_2026_Huang", P),
    "D2:SBUX_2015-03-18": ("SBUX_2015_RaceTogether", P), "D2:UAL_2017-04-10": ("UAL_2017_Munoz", P),
    "D2:SBUX_2024-08-13": ("SBUX_2024_Niccol", P),
    "D2:WYNN_2018-06-08": ("WYNN_2018_Wynn", F), "D2:WYNN_2019-01-28": ("WYNN_2018_Wynn", F),
    "D2:WYNN_2019-04-30": ("WYNN_2018_Wynn", F), "D2:WYNN_2020-07-18": ("WYNN_2018_Wynn", F),
    "D2:WYNN_2020-10-21": ("WYNN_2018_Wynn", F), "D2:WYNN_2023-07-19": ("WYNN_2018_Wynn", F),
    "D2:DIS_2018-12-16": ("DIS_2017_Lasseter", F), "D2:MCD_2021-01-12": ("MCD_2019_Easterbrook", F),
    "D2:MSFT_2021-10-18": ("MSFT_2020_Gates_relationship", F), "D2:MSFT_2021-12-01": ("MSFT_2020_Gates_relationship", F),
    "D2:MSFT_2022-02-19": ("MSFT_2020_Gates_relationship", F), "D2:TSN_2023-01-24": ("TSN_2022_JohnTyson", F),
    "D2:GOOG_2023-06-20": ("TSLA_2022_Musk_Brin_affair", F), "D2:GOOG_2023-09-01": ("TSLA_2022_Musk_Brin_affair", F),
    "D2:GOOG_2024-04-17": ("TSLA_2022_Musk_Brin_affair", F), "D2:MSFT_2026-06-02": ("MSFT_2019_Gates_Epstein", F),
    # D2 GDELT stories, 3-9 outlets
    "D2:CPB_2016-01-08": ("IPG_2016_CampbellEwald", P), "D2:MSFT_2016-06-27": ("MSFT_2016_Gates_Thailand", P),
    "D2:NWS_2016-07-19": ("FOXA_2016_Ailes", P), "D2:JPM_2017-07-14": ("JPM_2017_Dimon_DC", P),
    "D2:JPM_2017-09-13": ("JPM_2017_Dimon_bitcoin", P), "D2:PEP_2018-02-06": ("PEP_2018_Nooyi", P),
    "D2:AMZN_2018-06-13": ("AMZN_2018_Mackey_audio", P), "D2:AVGO_2018-08-10": ("AVGO_2018_Nicholas", P),
    "D2:LRCX_2018-12-05": ("LRCX_2018_Anstice", P), "D2:MSFT_2019-09-21": ("MSFT_2019_Gates_Epstein", P),
    "D2:MSFT_2021-01-27": ("MSFT_2021_Gates_beef", P), "D2:NFLX_2021-10-12": ("NFLX_2021_Sarandos", P),
    "D2:JPM_2021-11-24": ("JPM_2021_Dimon_China", P), "D2:EL_2022-02-28": ("EL_2022_Demsey", P),
    "D2:RL_2022-03-02": ("RL_2022_Smith", P), "D2:FB_2022-04-11": ("META_2022_Sandberg", P),
    "D2:KDP_2022-11-10": ("KDP_2022_Dokmecioglu", P), "D2:ATVI_2023-05-31": ("ATVI_2023_Kotick_remark", P),
    "D2:MSFT_2023-06-29": ("MSFT_2023_Gates_hiring", P), "D2:F_2023-07-11": ("F_2023_LouisVictor", P),
    "D2:GS_2023-08-08": ("GS_2023_Solomon", P), "D2:META_2023-08-09": ("META_2023_cagefight_meme", P),
    "D2:CBOE_2023-09-19": ("CBOE_2023_Tilly", P), "D2:IBM_2023-12-13": ("IBM_2023_Krishna", P),
    "D2:LULU_2024-01-04": ("LULU_2024_Wilson", P), "D2:AMZN_2024-11-22": ("AMZN_2024_Bezos_Trump", P),
    "D2:T_2025-08-17": ("T_2025_Stankey_memo", P), "D2:TSN_2025-09-04": ("TSN_2025_exec", P),
    "D2:CPB_2025-11-26": ("CPB_2025_exec_rant", P), "D2:CRM_2026-02-02": ("CRM_2026_Benioff_ICE", P),
    "D2:JPM_2026-04-21": ("JPM_2026_Dimon_AI", P), "D2:TSLA_2026-10-03": ("TSLA_2026_Musk_jihadis", P),
    "D2:SMCI_2026-03-20": ("SMCI_2026_cofounder", P),
    "D2:NWS_2016-08-11": ("FOXA_2016_Ailes", F), "D2:WYNN_2018-11-09": ("WYNN_2018_Wynn", F),
    "D2:WYNN_2018-12-05": ("WYNN_2018_Wynn", F), "D2:AMZN_2021-01-09": ("AMZN_2019_Bezos_affair", F),
    "D2:MCD_2023-02-28": ("MCD_2019_Easterbrook", F), "D2:TSN_2024-10-18": ("TSN_2024_JohnTyson_2", F),
    "D2:T_2025-12-10": ("T_2025_Stankey_memo", F),
}
# D5 recall: approximate first-report dates (from memory, [VERIFY]). Cases already found by other routes
# are listed too, so recall of D1-D3 can be measured.
D5 = {
    "WFM_2007_Mackey_sockpuppet": "2007-07-11", "WFM_2009_Mackey_oped": "2009-08-11", "CFC_2008_Mozilo_email": "2008-05-20",
    "GM_2008_Wagoner_jet": "2008-11-19", "BRCM_2008_Nicholas": "2008-06-05", "BAC_2009_Thain": "2009-01-22",
    "HPQ_2006_Dunn_pretexting": "2006-09-05", "MYL_2008_Bresch_degree": "2007-12-21", "BRK_2011_Sokol": "2011-03-30",
    "AABA_2012_Thompson": "2012-05-03", "GOOGL_2013_Brin_affair": "2013-08-28", "ANF_2013_Jeffries_remark": "2013-05-09",
    "UAA_2017_Plank_Trump": "2017-02-07", "NFLX_2018_Friedland": "2018-06-22", "EFX_2018_Ying": "2018-03-14",
    "TWTR_2018_Dorsey_Myanmar": "2018-12-09", "LB_2019_Wexner_Epstein": "2019-07-25", "GOOGL_2019_Drummond": "2019-08-15",
    "TSLA_2022_SpaceX_harassment": "2022-05-19", "TSLA_2022_Zilis_twins": "2022-07-06", "TSLA_2024_drug_use": "2024-01-06",
    "TSLA_2025_salute": "2025-01-20", "TSLA_2025_Trump_feud": "2025-06-05", "META_2025_Rogan": "2025-01-10",
    "KSS_2025_Buchanan": "2025-05-01",
    # already found elsewhere
    "BA_2005_Stonecipher": "2005-03-07", "HPQ_2010_Hurd": "2010-08-06", "BBY_2012_Dunn": "2012-04-10",
    "BKNG_2016_Huston": "2016-04-28", "INTC_2018_Krzanich": "2018-06-21", "WYNN_2018_Wynn": "2018-01-26",
    "CBS_2018_Moonves": "2018-07-27", "MCD_2019_Easterbrook": "2019-11-03", "AMZN_2019_Bezos_affair": "2019-01-09",
    "ATVI_2021_Kotick": "2021-11-16", "TSLA_2023_Musk_antisemitic": "2023-11-15", "FOXA_2016_Ailes": "2016-07-06",
    "TSLA_2022_Musk_Brin_affair": "2022-07-24", "CMCSA_2023_Shell": "2023-04-24", "NSC_2024_Shaw": "2024-09-11",
}
for k, d in D5.items():
    SRC[f"D5:{k}"] = (k, P)
# HAND: acts the user kept by decision, with no discovery-route row of their own (dates checked in s40 from public
# sources). Not a discovery route: they do not count towards route recall.
USER_ACT = "valid (user, 2026-11-13: act from the TSLA_2025_Musk_backlash shortlist)"
HAND = {"TSLA_2024_AfD_post": "2024-12-20", "TSLA_2025_past_guilt": "2025-01-25", "TSLA_2025_chainsaw": "2025-02-20",
        "TSLA_2025_empathy": "2025-02-28"}
for k in HAND:
    SRC[f"HAND:{k}"] = (k, P)
# Membership lookup only: earlier tickers of the same firm in the fja05680 list (FB -> META 2022, ANTM -> ELV 2022).
TICKER_HIST = {"META": ["META", "FB"], "ELV": ["ELV", "ANTM"], "GOOGL": ["GOOGL", "GOOG"], "HWM": ["HWM", "ARNC"]}
# The list maps "GM" only to the post-2009 company; pre-bankruptcy GM is missing, so this is checked by hand.
MANUAL_MEMBER = {"GM_2008_Wagoner_jet": "check_old_GM"}

# --- collect source rows ----------------------------------------------------------------------------
rows = []
g = pd.read_csv(INTERIM/"gentry_conduct_seeds_sp500.csv")
for _, r in g.iterrows():
    rows.append(dict(ref=f"D1:{r.dismissal_dataset_id}", route="D1", date=r.ref_date, first_pass="gentry_code4",
                     your_decision="", note=f"Gentry code 4: {r.exec_fullname}", link=f"gentry id {r.dismissal_dataset_id}"))
for f in ["d3_review_2005_2023.csv", "d3_review_2024plus.csv"]:
    d = pd.read_csv(INTERIM/f)
    for _, r in d[~d.first_pass.isin(["out", "comparison"])].iterrows():
        rows.append(dict(ref=f"D3:{r.filingDate}:{r.cik}", route="D3", date=r.filingDate, first_pass=r.first_pass.rstrip("?"),
                         your_decision=r.your_decision if pd.notna(r.your_decision) else "", note=r.first_pass_note, link=r.url))
comp = []
for f, sheet in [("d2_review_gdelt_10plus.csv", "10plus"), ("d2_review_gdelt_3to9.csv", "3to9")]:
    d = pd.read_csv(INTERIM/f)
    comp.append(d[d.first_pass == "comparison"].assign(sheet=sheet))
    for _, r in d[~d.first_pass.isin(["out", "duplicate", "comparison"])].iterrows():
        rows.append(dict(ref=f"D2:{r.story_id}", route="D2", date=r.first_day, first_pass=r.first_pass,
                         your_decision=r.your_decision if pd.notna(r.your_decision) else "",
                         note=f"[{sheet} row {r.row}, {r.n_strong_outlets} outlets] {r.first_pass_note}", link=r.first_url))
ep = pd.read_csv(INTERIM/"d2_review_gdelt_episodes.csv")
for _, r in ep[ep.case_id.notna() & ~ep.first_pass.isin(["out", "comparison"])].iterrows():
    ref = f"D2E:{r.episode_id}"
    SRC[ref] = (r.case_id, r.link_kind)  # links are set in s39
    rows.append(dict(ref=ref, route="D2", date=r.first_day, first_pass=r.first_pass, your_decision="",
                     note=f"[episode, {r.n_outlets} outlets, peak {r.peak_day}] {r.first_pass_note}", link=r.first_url))
for k, d in D5.items():
    rows.append(dict(ref=f"D5:{k}", route="D5", date=d, first_pass="recall", your_decision="",
                     note="Recall list (from memory) [VERIFY]", link=""))
for k, d in HAND.items():
    rows.append(dict(ref=f"HAND:{k}", route="HAND", date=d, first_pass="user_act", your_decision=USER_ACT,
                     note="Act split from TSLA_2025_Musk_backlash; dated by hand in s40", link=""))
src = pd.DataFrame(rows)

missing = sorted(set(src.ref) - set(SRC))
unused = sorted(set(SRC) - set(src.ref))
bad = sorted({c for c, _ in SRC.values()} - set(C))
assert not missing, f"source rows with no case link: {missing}"
assert not unused, f"links with no source row: {unused}"
assert not bad, f"links to unknown cases: {bad}"
src["case_id"] = src.ref.map(lambda x: SRC[x][0])
src["link_kind"] = src.ref.map(lambda x: SRC[x][1])
src["date"] = pd.to_datetime(src.date)

# --- membership on the first-report date (fja05680 intervals; CRSP will replace) ----------------------
m = pd.read_csv(INTERIM/"sp500_intervals_cik.csv", parse_dates=["start_date", "end_date"])
m["end_date"] = m.end_date.fillna(pd.Timestamp("2100-01-01"))


def member(tk, day):
    t = m[m.ticker.isin(TICKER_HIST.get(tk, [tk]))]
    if t.empty:
        return "ticker_not_in_list"
    return "yes" if ((t.start_date <= day) & (day < t.end_date)).any() else "no"


# Cases withdrawn after checking sources (coding errors). Kept in the file with status out_withdrawn.
WITHDRAWN = {
    "JPM_2026_Dimon_AI": "the viral AI comment ('lower-value human capital') was Standard Chartered CEO Bill Winters's; "
                         "Dimon only called it 'inartful' in a Bloomberg interview on 2026-05-21. Not Dimon's conduct.",
}
# Diffuse cases replaced by specific acts (user decision). Kept in the file with status out_split.
SPLIT = {
    "TSLA_2025_Musk_backlash": "diffuse backlash replaced by four dated acts (user, 2026-11-13): TSLA_2024_AfD_post, "
                               "TSLA_2025_past_guilt, TSLA_2025_chainsaw, TSLA_2025_empathy.",
}

# Open cases decided by the user. True -> valid_user, False -> out_user (kept in the file).
USER_OPEN = {
    "SBUX_2015_RaceTogether": True, "GOOGL_2018_NYT_payouts": True,
    "HPQ_2006_Dunn_pretexting": False, "DIS_2022_Chapek_DontSayGay": False,
    "SBUX_2024_Niccol": False, "SMCI_2026_cofounder": False,
    "UAL_2017_Munoz": True, "ARNC_2017_Kleinfeld": False, "EFX_2018_Ying": False,
    # borderline cases from the 2026-11-16 first-pass screen
    "LB_2019_Wexner_Epstein": True, "CHK_2013_McClendon": False, "JNPR_2014_Kheradpir": False,
    "BRCM_2008_Nicholas": False,
}
USER_OPEN_DATE = "2026-11-16"

# First-pass screen of the Gentry (to_screen_D1) and recall-only (D5_only_to_check) cases, by Claude on 2026-11-16,
# against codebook §1.1-1.2. NOT user decisions: "in" -> in_scope_first_pass, "out" -> out_first_pass,
# "open" -> open (borderline, for the user). Dates are not changed here; date notes are for s40.
SCREEN_DATE = "2026-11-16"
SCREEN = {
    # Gentry code 4: business misconduct or probes of company conduct (codebook §1.2) -> out
    "AIG_2005_Greenberg": ("out", "accounting / finite-reinsurance probe (business)"),
    "KLAC_2005_Schroeder": ("out", "options backdating (business)"),
    "BMY_2006_Dolan": ("out", "Plavix patent deal breached a deferred-prosecution agreement (business)"),
    "MWW_2006_McKelvey": ("out", "options backdating (business)"),
    "KBH_2006_Karatz": ("out", "options backdating (business)"),
    "UNH_2006_McGuire": ("out", "options backdating (business)"),
    "DXC_2007_Honeycutt": ("out", "restatement / options (business)"),
    "VRSN_2007_Sclavos": ("out", "options backdating (business)"),
    "JNS_2009_Black": ("out", "management and pay practices toward fund managers (business)"),
    "ODP_2010_Odland": ("out", "SEC Reg FD settlement about company disclosure (business)"),
    "MEE_2010_Blankenship": ("out", "Upper Big Branch mine disaster, safety violations (business)"),
    "UAL_2015_Smisek": ("out", "Port Authority bribery probe (business corruption)"),
    "ALXN_2016_Hallal": ("out", "sales-practice pressure / probe (business)"),
    "FE_2020_Jones": ("out", "Ohio HB6 bribery scheme (business corruption)"),
    "XRAY_2022_Casey": ("out", "accounting / fraud investigation (business)"),
    "FE_2022_Strah": ("out", "aftermath of the HB6 bribery case (business)"),
    "UNH_2025_Witty": ("out", "stated personal reasons; DOJ Medicare probe is about the company (business)"),
    # Gentry code 4: personal conduct -> in (first report is NOT the Gentry departure date)
    "ADP_2011_Butler": ("in", "CRIME: arrested 2011-11-06 on a domestic-violence charge (dropped 2012); retirement "
                              "announced 2011-11-08 as routine; arrest first reported about 2011-11-18/19 (AP) "
                              "[VERIFY date for s40]"),
    "SYK_2012_MacMillan": ("in", "REL: relationship with a former company-jet flight attendant; left 2012-02-08 citing "
                                 "family reasons; WSJ report about late May 2012 [VERIFY date for s40]"),
    # Gentry code 4: borderline -> user
    "CHK_2013_McClendon": ("open", "personal loans and well stakes tied to company deals (Reuters 2012-04-18 "
                                   "[VERIFY]): conflict of interest (POLICY) or personal finances (§1.2 out)?"),
    "JNPR_2014_Kheradpir": ("open", "board cited his conduct in a customer negotiation, never disclosed: unspecified "
                                    "conduct (POLICY) or business conduct? Leaning out."),
    # Recall list (D5): checked as real and in scope unless noted; exact dates still need the §7.6 two-source check
    "WFM_2007_Mackey_sockpuppet": ("in", "VIRAL: anonymous Yahoo-board posts revealed via the FTC Wild Oats case; "
                                         "business-adjacent (posts were about the merger target)"),
    "MYL_2008_Bresch_degree": ("in", "POLICY (false credential claim), executive (COO); Post-Gazette 2007-12-21"),
    "CFC_2008_Mozilo_email": ("in", "VIRAL; note: CFC was trading on the pending BAC takeover (announced 2008-01)"),
    "BRCM_2008_Nicholas": ("open", "drug indictment (personal CRIME) on the same day as his backdating indictment "
                                   "(business); founder with no role since 2003 (DOJ release 2008-06-05)"),
    "GM_2008_Wagoner_jet": ("in", "VIRAL; old-GM membership still to check; Ford's Mulally flew too (F same day)"),
    "BAC_2009_Thain": ("in", "POLICY (office renovation spend), executive; same-day news on Merrill losses/bonuses"),
    "WFM_2009_Mackey_oped": ("in", "VIRAL, political = 1"),
    "BRK_2011_Sokol": ("out", "trading in Lubrizol shares before pitching the deal: trading on company information, "
                              "treated like EFX_2018_Ying (user: not valid)"),
    "AABA_2012_Thompson": ("in", "POLICY: false degree on resume (Third Point letter 2012-05-03)"),
    "ANF_2013_Jeffries_remark": ("in", "VIRAL: 2006 Salon remarks resurfaced in Business Insider 2013-05-03, "
                                       "backlash mid-May [first report may be 05-03, not 05-09: for s40]"),
    "GOOGL_2013_Brin_affair": ("in", "AFFAIR/REL, founder_in_role"),
    "UAA_2017_Plank_Trump": ("in", "VIRAL, political = 1"),
    "NFLX_2018_Friedland": ("in", "VIRAL/POLICY, executive (comms chief)"),
    "LB_2019_Wexner_Epstein": ("open", "close ties to Epstein reported after his 2019 arrest: the leader's own conduct, "
                                       "or association only?"),
    "GOOGL_2019_Drummond": ("in", "REL, executive (CLO)"),
    "TSLA_2022_Zilis_twins": ("in", "AFFAIR"),
    "TSLA_2024_drug_use": ("in", "SUBST (WSJ, Saturday 2024-01-06)"),
    "META_2025_Rogan": ("in", "VIRAL, political = 1"),
    "TSLA_2025_salute": ("in", "VIRAL, political = 1 (market closed 01-20)"),
}

# --- one row per case -------------------------------------------------------------------------------
out = []
for cid, (tk, also, leader, role, typ, pol, note) in C.items():
    s = src[src.case_id == cid]
    dated = s[s.link_kind != F]
    non_d5 = dated[dated.route != "D5"]
    first = (non_d5 if len(non_d5) else dated).date.min()
    dec = "; ".join(x for x in s.your_decision.unique() if x)
    fp = set(s.first_pass)
    if any(x.startswith("valid") for x in s.your_decision):
        status = "valid_user"
    elif "in_scope" in fp:
        status = "in_scope_first_pass"
    elif fp & {"borderline"} or "OPEN" in note:
        status = "open"
    elif fp == {"gentry_code4"} or fp <= {"gentry_code4", "follow_up"}:
        status = "to_screen_D1"
    elif fp <= {"recall", "follow_up"}:
        status = "D5_only_to_check"
    else:
        status = "check"
    if "OPEN" in note or "OPEN" in dec:
        status = "open"
    if cid in SCREEN and status in ("to_screen_D1", "D5_only_to_check"):
        call, why = SCREEN[cid]
        status = {"in": "in_scope_first_pass", "out": "out_first_pass", "open": "open"}[call]
        note = f"{note} Screen {SCREEN_DATE} ({call}): {why}".strip()
    if cid in USER_OPEN:
        ok = USER_OPEN[cid]
        status = "valid_user" if ok else "out_user"
        note = note.replace("OPEN:", "was OPEN:")
        dec = "; ".join(filter(None, [dec, f"{'valid' if ok else 'not valid'} (user {USER_OPEN_DATE})"]))
    if cid in WITHDRAWN:
        status, note = "out_withdrawn", f"{note} WITHDRAWN: {WITHDRAWN[cid]}".strip()
    if cid in SPLIT:
        status, note = "out_split", f"{note} SPLIT: {SPLIT[cid]}".strip()
    mem = MANUAL_MEMBER.get(cid) or member(tk, first)
    if mem == "no":  # rule 2 (codebook §8): not an S&P 500 member on the first-report date. User confirmed 2026-11-13.
        status = "out_not_member"
    out.append(dict(
        case_id=cid, status=status, sp500_member_on_first_date=mem, ticker=tk, also_tickers=also, leader=leader,
        leader_role=role, core_leader=role in ("ceo", "chair", "founder_in_role"), conduct_type_hint=typ, political=pol,
        first_date=first.date(), n_stage_dates=int((s.link_kind == S).sum()),
        **{f"disc_{r}": bool((s.route == r).any()) for r in ["D1", "D2", "D3", "D5"]},
        d5_only=set(s.route) == {"D5"}, verify="[VERIFY]" in note or "[VERIFY]" in " ".join(s.note), note=note,
        your_decision=dec, refs=" | ".join(f"{r.ref} ({r.link_kind}, {r.date.date()})" for r in s.sort_values("date").itertuples())))
out = pd.DataFrame(out).sort_values("first_date")
out.to_csv(INTERIM/"candidates_merged.csv", index=False)
src.sort_values(["case_id", "date"]).to_csv(INTERIM/"candidate_sources.csv", index=False)
pd.concat(comp)[["sheet", "row", "story_id", "ticker", "first_day", "n_strong_outlets", "first_pass_note"]].to_csv(
    INTERIM/"d2_extra_comparison.csv", index=False)

print("source rows:", len(src), src.route.value_counts().to_dict())
print("cases:", len(out))
print(out.status.value_counts().to_string())
print("membership:", out.sp500_member_on_first_date.value_counts().to_dict())
print(out[out.sp500_member_on_first_date != "yes"][["case_id", "ticker", "first_date", "sp500_member_on_first_date"]].to_string(index=False))
pool = out[(out.status.isin(["valid_user", "in_scope_first_pass"]))]
print("in scope (valid or first pass):", len(pool), "| core leaders:", pool.core_leader.sum(),
      "| member yes:", (pool.sp500_member_on_first_date == "yes").sum())
print("routes found per in-scope case:", pool[[c for c in pool if c.startswith("disc_")]].sum().to_dict())
