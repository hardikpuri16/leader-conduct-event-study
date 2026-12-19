"""Step 2.8a: anonymised blind-coding packets (codebook §10), one per in-scope event.

Text: GDELT headlines of the event's story and the cached 8-K item text (sec.gov), filtered to the leader's conduct;
where that is missing or off-topic, headlines of contemporaneous coverage found by web search (HAND_TEXT). Headlines
and metadata only: no article bodies are fetched. Firm, ticker, leader and listed other names become
[COMPANY], [LEADER], [PERSON]; dates and years become [DATE]; lines about stock prices or markets are dropped.
Packets are shuffled with a fixed seed so packet order does not reveal dates.

Outputs (coding/):
  packets.csv               packet_id, packet_kind, text            -> for coder 1 and coder 2
  coding_sheet_coder1.csv   packets + empty coding columns          -> you fill this in
  packet_key.csv            packet_id -> event_id, case_id, sources -> NOT for coder 2
The script stops if a packet has no text or if an identifying term or a year is left in a packet.
"""
import gzip, re
import pandas as pd
from common import INTERIM, RAW
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]/"coding"
OUT.mkdir(exist_ok=True)
MAX_HEADLINES, MAX_8K_CHARS, SEED = 6, 900, 20261120

# Names found by reading the packets (2026-11-20). LEADER_NAME: the person's name where the case list has a description.
LEADER_NAME = {
    "AIG_2012_ILFC": "Henri Courpron", "IPG_2016_CampbellEwald": "Jim Palmer", "WFC_2017_lending_head": "Franklin Codel",
    "AOS_2020_China": "Wei Ding", "CPB_2025_exec_rant": "Martin Bally", "META_2023_cagefight_meme": "Mark Zuckerberg / Elon Musk",
    # nicknames used in headlines
    "EQIX_2018_Smith": "Stephen Smith / Steve Smith", "FFIV_2015_Rivelo": "Manuel Rivelo / Manny Rivelo",
    "CBOE_2023_Tilly": "Edward Tilly / Ed Tilly", "LHX_2026_Kubasik": "Christopher Kubasik / Chris Kubasik",
    "PEP_2018_Nooyi": "Indra Nooyi / Indria Nooyi", "CBS_2018_Moonves": "Les Moonves / Leslie Moonves",
    "CMCSA_2023_Shell": "Jeff Shell / Jeffrey Shell", "TAP_2016_Restrepo": "Mauricio Restrepo", "SIG_2017_Morgan": "Bryan Morgan",
    "ELV_2007_Colby": "David Colby", "VRTX_2019_Smith": "Ian Smith", "NFLX_2018_Friedland": "Jonathan Friedland",
    "GOOGL_2019_Drummond": "David Drummond", "AMZN_2017_RoyPrice": "Roy Price", "LB_2019_Wexner_Epstein": "Les Wexner / Leslie Wexner",
}
# Headlines from the same GDELT story that are about something else, dropped by a substring (case, stage) -> list.
DROP = {
    ("F_2018_Nair", "FIRST_REPORT"): ["hearing", "harrowing", "workers sexual", "testify", "hospitality"],
    ("GOOGL_2023_Page_subpoena", "FIRST_REPORT"): ["Shrek"],
    ("MCD_2026_Kempczinski_burger", "FIRST_REPORT"): ["Mangione"],
    ("META_2021_surfboard_meme", "FIRST_REPORT"): ["Trump announces lawsuit"],
    ("META_2022_Sandberg", "INVESTIGATION"): ["Conservative Lawyers"],
    ("MSFT_2019_Gates_Epstein", "ESCALATION"): ["Arresto"],
    ("MSFT_2020_Gates_relationship", "FIRST_REPORT"): ["Hillicon"],
    ("MSFT_2021_Gates_beef", "FIRST_REPORT"): ["blackout"],
    ("TSLA_2022_Musketeers_meme", "FIRST_REPORT"): ["adviser on Russia"],
    ("TSLA_2022_Trudeau_meme", "FIRST_REPORT"): ["SEC"],
    ("TSLA_2023_Musk_antisemitic", "FIRST_REPORT"): ["Xi"],
    ("TSLA_2025_Trump_feud", "FIRST_REPORT"): ["lucky to get it"],
    ("TWTR_2018_Dorsey_Myanmar", "FIRST_REPORT"): ["teary"],
    ("WFC_2020_Scharf", "FIRST_REPORT"): ["regulator fines", "settle civil"],
    ("CRM_2025_Benioff_Guard", "FIRST_REPORT"): ["Conway", "ICE"],
}
# Brands, units and old names of the firm itself -> [COMPANY].
BRANDS = {
    "AMZN": ["Whole Foods", "Amazon Studios", "Amazon"], "DIS": ["Pixar", "Disney"], "CMCSA": ["NBCUniversal", "NBCU", "NBC"],
    "EL": ["Clinique", "Estee Lauder", "Estée Lauder"], "WMT": ["Flipkart", "Walmart", "Wal-Mart"],
    "TPR": ["Kate Spade", "Coach", "Tapestry"], "ATVI": ["Activision", "Blizzard"],
    "META": ["Facebook", "Facebooks", "Instagram", "WhatsApp", "Meta"], "GOOGL": ["Google Glass", "Glass", "Google", "Alphabet", "YouTube"],
    "TSLA": ["Tesla", "SpaceX", "Neuralink", "Twitter", "xAI"], "TWTR": ["Twitter"], "F": ["Ford"],
    "HPQ": ["Hewlett-Packard", "HP"], "PEP": ["PepsiCo", "Pepsi", "Doritos"], "MCD": ["McDonald's", "McDonald’s", "McDonalds", "McGarbage", "Big Arch", "I'm Loving It", "I’m Lovin’ It"],
    "UAL": ["United Airlines", "United Continental", "United"], "WYNN": ["Wynn Resorts"], "TSN": ["Tyson Foods", "Tyson"],
    "CPB": ["Campbell's", "Campbell"], "AOS": ["A. O. Smith", "A.O. Smith"], "IPG": ["Campbell Ewald", "Campbell-Ewald", "Interpublic", "Ewald"],
    "FOXA": ["Fox News", "Fox"], "NWS": ["News Corp", "Fox"], "CBS": ["CBS", "Viacom"], "VIAC": ["ViacomCBS", "CBS", "Viacom"],
    "BAC": ["Bank of America", "Merrill Lynch", "Merrill"], "LB": ["L Brands", "Victoria's Secret", "Victoria’s Secret"], "AABA": ["Yahoo!", "Yahoo"], "WFM": ["Whole Foods Market", "Whole Foods"], "ELV": ["WellPoint", "Anthem"], "TAP": ["Molson Coors"], "SIG": ["Signet Jewelers", "Signet"], "SYK": ["Stryker"], "VRTX": ["Vertex Pharma", "Vertex"], "NVDA": ["NVIDIA", "Nvidia"], "UAA": ["Under Armour"], "ANF": ["Abercrombie & Fitch", "Abercrombie"], "MYL": ["Mylan"], "CFC": ["Countrywide"], "ADP": ["ADP"],
    "JPM": ["JPMorgan Chase", "JPMorgan", "JP Morgan", "Chase"], "GS": ["Goldman Sachs", "Goldman"], "WFC": ["Wells Fargo"],
    "MSFT": ["Microsoft"], "NFLX": ["Netflix"], "CRM": ["Salesforce"], "T": ["AT&T"], "NKE": ["Nike"],
    "AVGO": ["Broadcom"], "BKNG": ["Priceline", "Booking Holdings"], "INTC": ["Intel"], "LHX": ["L3Harris", "L3 Harris"],
    "LMT": ["Lockheed Martin", "Lockheed"], "AIG": ["ILFC", "International Lease Finance"],
}
# People whose name alone points to one firm; replaced in every packet -> [PERSON].
FAMOUS = ["Mark Zuckerberg", "Zuckerberg", "Priscilla Chan", "Jeff Bezos", "Bezos", "MacKenzie", "Lauren Sanchez",
          "Elon Musk", "Musk", "Errol", "Bill Gates", "Melinda French", "Melinda", "Sundar Pichai", "Pichai",
          "Sergey Brin", "Nicole Shanahan", "Larry Page", "Eric Schmidt", "Bobby Kotick", "Kotick", "Sheryl Sandberg",
          "Sandberg", "Jamie Dimon", "Dimon", "Howard Schultz", "Warren Buffett", "Bob Swan", "Rich Templeton",
          "Peter van Camp", "Chris Kempczinski", "Bob Gamgort", "Tim Archer", "Sam Mehta", "Catherine A. Lesjak",
          "James A. Bell", "Anat Ashkenazi", "Michael Dastoor", "Hadley Gamble", "Jeffrey Epstein", "Epstein",
          "Ghislaine Maxwell", "Eva Dubin", "Richard Schulze", "Schulze", "Mehta", "James A", "Gretchen Carlson", "Steve Doocy", "Anne Wojcicki", "Wojcicki", "Amanda Rosenberg", "Jennifer Blakely",
          "Blakely", "Joe Manchin", "Manchin", "Colette Kress", "Kress", "Kimberly Powell", "Alice Huang", "Shivon Zilis",
          "Zilis", "Grimes", "Alice Weidel", "Weidel", "Steph Curry", "Stephen Curry", "Curry", "Misty Copeland",
          "Dwayne Johnson", "The Rock", "Rahodeb", "Dan Loeb", "Loeb", "Marillyn Hewson", "Nabanita Nag", "Reed Hastings",
          "Bowen Yang", "Aidy Bryant", "Laurette Koellner", "Koellner", "Ken Lewis", "Rupert Murdoch", "Murdoch", "Avril Lavigne", "Nickelback", "Peter Thiel", "Bill Cunningham",
          "Dave Chappelle", "Ron Conway", "Rohit Chopra", "Lori Lightfoot", "Kathy", "Elon", "Mark", "Andreessen"]
# Other firms whose name with the story identifies the case -> [OTHER COMPANY].
OTHER_FIRMS = ["23andMe", "Wild Oats", "Megaspeed", "Third Point", "Facebook", "Berkshire Hathaway", "Activision", "Microsoft", "Pixar", "SpaceX", "JPMorgan", "Kate Spade",
               "National Enquirer", "Hollywood Reporter", "Fox News", "Wall Street Journal", "WSJ", "New Yorker",
               "Clinique", "Flipkart"]
# Packet text found by hand for events with no usable text held, or with the wrong GDELT story: headlines of
# contemporaneous coverage from web-search results (titles only, verbatim; searched 2026-11-20).
# Key: (case_id, stage_hint, day0).
HAND_TEXT = {
    ("AABA_2012_Thompson", "FIRST_REPORT", "2012-05-03"): [
        "Yahoo CEO accused of faking education", "Yahoo! to review 'error' in CEO's background"],
    ("ADP_2011_Butler", "FIRST_REPORT", "2011-11-18"): [
        "Former ADP CEO arrested before retirement",
        "Recently retired ADP CEO arrested a few days before Nov. 9 retirement announcement"],
    ("AIG_2012_ILFC", "FIRST_REPORT", "2012-06-22"): [
        "AIG Says Koellner to Lead ILFC as CEO Relationship Probed", "AIG Demotes ILFC Head for Improper Relationship",
        "AIG Names Executive Chairman for ILFC as CEO's Relationship Reviewed",
        "Courpron Has Pay Cut After Probe in Latest ILFC Setback", "ILFC CEO Punished"],
    ("ANF_2013_Jeffries_remark", "FIRST_REPORT", "2013-05-03"): [
        "Abercrombie & Fitch Refuses To Make Clothes For Large Women",
        "Why Doesn't Abercrombie & Fitch Sell Larger Sizes For Women?"],
    ("BAC_2009_Thain", "FIRST_REPORT", "2009-01-22"): [
        "Report: Merrill Lynch CEO Spent Over $1M to Redecorate Office",
        "Former Merrill Lynch boss ousted in bitter bank battle"],
    ("BBY_2012_Dunn", "FIRST_REPORT", "2012-04-10"): [
        "Best Buy CEO resigns amid internal investigation", "Best Buy CEO steps down following 'personal conduct' probe",
        "Best Buy CEO resigns under cloud", "CEO Brian Dunn leaves Best Buy over 'personal conduct'"],
    ("CFC_2008_Mozilo_email", "FIRST_REPORT", "2008-05-20"): [
        "Countrywide CEO Accidentally Emails Homeowner, Calls His Plea For Help \"Disgusting\"",
        "Countrywide CEO criticizes customer e-mail", "Compassion Just Ain't Mozilo's Thing",
        "Countrywide, Mozilo in hot water over troubled borrower flap"],
    ("ELV_2007_Colby", "FIRST_REPORT", "2007-05-31"): [
        "WellPoint CFO Colby resigns after violating conduct code", "Wellpoint CFO resigns amid misconduct allegations",
        "WellPoint Asks for Resignation of Chief Financial Officer, Appoints CFO",
        "WellPoint Executive Resigns; Company Cites Conduct Violation"],
    ("FOXA_2016_Ailes", "FIRST_REPORT", "2016-07-06"): [
        "Former Fox News Anchor Gretchen Carlson Sues Roger Ailes For Harassment",
        "Fox News Host Sues Roger Ailes Over Sexual Harassment",
        "Fox Anchor Gretchen Carlson Files Sexual Harassment Lawsuit Against Fox News CEO Roger Ailes",
        "Ex-Fox News anchor accuses former boss Ailes of sexual harassment"],
    ("FOXA_2016_Ailes", "OUTCOME_DEPART", "2016-07-22"): [
        "Roger Ailes resigns as CEO of Fox News amid sexual harassment claims",
        "Roger Ailes Resigns as Fox News Chief After Sexual Harassment Accusations",
        "Roger Ailes Out as Fox News Chairman", "Ailes quits as Fox News boss amid sex harassment suit"],
    ("GOOGL_2013_Brin_affair", "FIRST_REPORT", "2013-08-28"): [
        "Google co-founders, husband and wife, split then comes 'a new romance'",
        "23andMe founder dumps Google co-founder after he starts dating Glass employee", "Google's Brin Splits With Wife"],
    ("GOOGL_2019_Drummond", "FIRST_REPORT", "2019-08-15"): [
        "Ex-Google Worker Elaborates on Claims About Executive Drummond",
        "Alphabet's legal chief, David Drummond, comes under the spotlight following new allegations about his personal conduct",
        "Google legal chief David Drummond romances subordinates",
        "Top Google exec faces renewed scrutiny after former employee details alleged affair"],
    ("JPM_2017_Dimon_bitcoin", "FIRST_REPORT", "2017-09-12"): [
        "Jamie Dimon Slams Bitcoin as a 'Fraud'", "JPMorgan's Dimon says bitcoin is a fraud",
        "'I would fire any employee trading Bitcoin for being stupid': JPMorgan Chase CEO",
        "JPMorgan CEO Jamie Dimon Trashes Bitcoin as Fraud"],
    ("LB_2019_Wexner_Epstein", "FIRST_REPORT", "2019-07-25"): [
        "L Brands Confirms It Will Review Jeffrey Epstein's Role at Company",
        "Jeffrey Epstein's business relationship with Victoria's Secret owner Leslie Wexner was far deeper than the CEO led on, New York Times reports"],
    ("LMT_2012_Kubasik", "FIRST_REPORT", "2012-11-12"): [
        "Lockheed's Kubasik resigns after ethics investigation", "Lockheed CEO-elect Kubasik resigns after ethics probe",
        "Lockheed Martin's Incoming CEO Resigns Over Relationship With Subordinate",
        "Lockheed Martin ousts incoming CEO over alleged improper relationship"],
    ("META_2018_Holocaust_remark", "FIRST_REPORT", "2018-07-18"): [
        "Zuckerberg faces backlash for comments on Holocaust deniers", "Zuckerberg at center of Holocaust denial controversy",
        "Facebook CEO Zuckerberg Draws Fire Over Holocaust Remarks",
        "Mark Zuckerberg criticised for 'highly problematic' Holocaust denial remarks"],
    ("META_2025_Rogan", "FIRST_REPORT", "2025-01-10"): [
        "Zuckerberg Says Most Companies Need More 'Masculine Energy'",
        "Mark Zuckerberg stirs debate with 'masculine energy' comments and criticism of Biden's Policies",
        "Mark Zuckerberg: 'Feminine Energy' Has 'Gone Too Far'"],
    ("MYL_2008_Bresch_degree", "FIRST_REPORT", "2007-12-21"): [
        "MBA mystery in Morgantown", "WVU, Manchin's Daughter Under Fire Over MBA Degree"],
    ("NFLX_2018_Friedland", "FIRST_REPORT", "2018-06-22"): [
        "Netflix Fires Chief Communications Officer After Use of N-Word", "Netflix fires official who used N-word",
        "Netflix Just Fired Its Top PR Boss For Using The N-Word Twice",
        "Netflix's top spokesman fired over use of racial term"],
    ("NSC_2024_Shaw", "OUTCOME_DEPART", "2024-09-12"): [
        "Norfolk Southern fires CEO Alan Shaw for an inappropriate relationship with an employee",
        "Norfolk Southern fires CEO over 'consensual relationship' with chief legal officer",
        "Norfolk Southern fires CEO and chief legal officer over consensual workplace relationship"],
    ("NVDA_2026_Huang", "ESCALATION", "2026-11-09"): [
        "Nvidia board opens investigation into CEO Jensen Huang after affair admission",
        "NVIDIA Board opens investigation into reported foreign intelligence targeting of CEO",
        "Nvidia board launches independent probe after report links Jensen Huang to alleged Chinese intelligence effort"],
    ("NVDA_2026_Huang", "ESCALATION", "2026-11-11"): [
        "Jensen Huang Said to Have Had Relationship With Nvidia Executive Who Reports to Him",
        "Nvidia CEO Huang faces 2nd relationship report as NYT links him to senior executive",
        "Nvidia board reportedly weighs Jensen Huang's future amid affair scandal"],
    ("NVDA_2026_Huang", "OUTCOME_DEPART", "2026-11-12"): [
        "Jensen Huang resigns as Nvidia CEO, and Colette Kress takes over immediately",
        "Nvidia CEO Jensen Huang resigns after scandal",
        "NVIDIA President Jensen Huang Resigns, Board Names Interim CEO"],
    ("SIG_2017_Morgan", "FIRST_REPORT", "2017-06-06"): ["Signet COO resigns from the company", "Signet's COO resigns"],
    ("SYK_2012_MacMillan", "FIRST_REPORT", "2012-05-23"): [
        "CEO Sought Nod for Romance", "Stryker pushed out CEO despite his having sought permission for office romance",
        "Details emerge on ex-Stryker CEO MacMillan's departure"],
    ("TAP_2016_Restrepo", "FIRST_REPORT", "2016-11-18"): [
        "Molson Coors CFO resigns over \"personal conduct\" issues",
        "Molson Coors CFO Mauricio Restrepo steps down over personal conduct issue"],
    ("TSLA_2021_Dogecoin_meme", "ESCALATION", "2022-06-16"): [
        "Elon Musk sued for $258 billion over alleged Dogecoin pyramid scheme",
        "Elon Musk, Tesla and SpaceX Hit With $258 Billion Dogecoin Lawsuit",
        "Elon Musk sued for $258 billion over dogecoin tweets"],
    ("TSLA_2021_Musk_SNL", "FIRST_REPORT", "2021-04-26"): [
        "SNL: Elon Musk Backlash Grows As 2 Cast Members Slam Hosting Decision",
        "Online Backlash Percolates Over Elon Musk's 'SNL' Hosting Gig",
        "'SNL' Cast Members Bowen Yang, Aidy Bryant Delete Posts Swiping at Upcoming Host Elon Musk"],
    ("TSLA_2022_Ukraine_plan", "FIRST_REPORT", "2022-10-04"): [
        "Zelenskyy, Musk in Twitter showdown over Ukraine 'peace' plan",
        "Musk suggests Ukraine should cede Crimea, draws rebuke from Zelenskyy",
        "Elon Musk in row with Zelensky over Russia 'peace plan'"],
    ("TSLA_2022_Zilis_twins", "FIRST_REPORT", "2022-07-06"): [
        "Elon Musk had twins last year with one of his top executives: Business Insider",
        "Musk had twins last with one of Neuralink's top executives last year: Report",
        "Elon Musk Secretly Fathered Twins With His Company's Executive: Report"],
    ("TSLA_2024_AfD_post", "FIRST_REPORT", "2024-12-20"): [
        "Elon Musk Praises German Far-Right AfD As 'Only' Party That Can 'Save' Country", "Musk's post angers Germans",
        "Backlash builds as Elon Musk endorses Germany's far right"],
    ("TSLA_2024_AfD_post", "ESCALATION", "2025-01-10"): [
        "Musk says 'only AfD can save Germany' in talk with German populist leader",
        "Elon Musk promotes German far-right leader in latest European intervention",
        "Elon Musk's latest foray into politics: a live chat with Germany's far-right candidate"],
    ("TSLA_2024_drug_use", "FIRST_REPORT", "2024-01-08"): [
        "Elon Musk Has Used Illegal Drugs, Worrying Leaders at Tesla and SpaceX",
        "Elon Musk's 'unhinged' behaviour raised concerns about drug use among SpaceX executives: WSJ",
        "Musk denies using illegal drugs after report about colleagues' concerns"],
    ("TSLA_2025_chainsaw", "FIRST_REPORT", "2025-02-20"): [
        "Musk waves a chainsaw and charms conservatives talking up Trump's cost-cutting efforts",
        "\"The chainsaw for bureaucracy\": Musk waves power tool onstage at CPAC following mass IRS layoffs",
        "Elon Musk's 'Cringe AF' CPAC Stunt Is Mercilessly Mocked Online"],
    ("TSLA_2025_empathy", "FIRST_REPORT", "2025-02-28"): [
        "Elon Musk wants to save Western civilization from empathy",
        "Fact Check: Yes, Musk said 'The fundamental weakness of Western civilization is empathy.' Here's context"],
    ("TSLA_2025_past_guilt", "FIRST_REPORT", "2025-01-27"): [
        "'Too much focus on past guilt': Elon Musk appears on video at German far-right rally",
        "Amid 'Nazi salute' allegations, Musk tells German crowd there's 'too much focus on past guilt'",
        "Musk tells Germans to 'move beyond' past guilt in right-wing party speech"],
    ("TSLA_2025_salute", "FIRST_REPORT", "2025-01-21"): [
        "Musk raises eyebrows with salute gesture at Trump rally",
        "Elon Musk 'Salute' Causes Controversy at Trump Inauguration",
        "Elon Musk facing pushback for post-inauguration arm gesture, with some comparing it to Nazi salute"],
    ("T_2025_Stankey_memo", "FIRST_REPORT", "2025-08-04"): [
        "AT&T's CEO isn't sure why his corporate culture memo went viral, but he says it has spurred 'the right kind of dialogue'",
        "Is employer loyalty dead? AT&T CEO memo raises big questions"],
    ("UAA_2017_Plank_Trump", "FIRST_REPORT", "2017-02-07"): [
        "Under Armour tries to recover from Donald Trump compliment",
        "Stephen Curry Blasts Under Armour CEO For Praising Donald Trump", "Now Under Armour has a Trump problem, too"],
    ("VRTX_2019_Smith", "FIRST_REPORT", "2019-01-24"): [
        "Vertex fires COO Ian Smith for unspecified code of conduct violation",
        "Vertex fires COO for \"personal behavior\"", "Vertex Pharma boots out COO for \"personal behavior\" violations"],
    ("WFM_2007_Mackey_sockpuppet", "FIRST_REPORT", "2007-07-11"): [
        "Whole Foods CEO panned rival online", "Whole Foods CEO John Mackey's wacky Web rants",
        "Using Pseudonym, Whole Foods CEO Bashes Wild Oats"],
    ("WFM_2009_Mackey_oped", "FIRST_REPORT", "2009-08-11"): [
        "The Whole Foods Alternative to ObamaCare", "Boycott Whole Foods",
        "Health Care Stirs Up Whole Foods CEO John Mackey, Customers Boycott Organic Grocery Store"],
    ("WMT_2005_Coughlin", "FIRST_REPORT", "2005-03-28"): [
        "Wal-Mart director resigns after internal probe", "Wal-Mart's Coughlin Out"],
    ("WYNN_2018_Wynn", "OUTCOME_DEPART", "2018-02-07"): [
        "Casino mogul Steve Wynn resigns as CEO of Wynn Resorts according to statement",
        "Steve Wynn resigns as CEO of Wynn Resorts after sexual misconduct allegations"],
}
# Non-Latin scripts can spell names in ways the scrub cannot catch: such headlines are dropped.
NONLATIN = re.compile(r"[^\x00-\u024F\u2000-\u206F\u20AC]")
CONDUCT = re.compile(r"harass|misconduct|relationship|affair|arrest|charg|sexual|conduct|resign|fired|fires|ousted|"
                     r"oust|apolog|backlash|slur|racist|tweet|meme|viral|drunk|drug|intoxicat|investigat|probe|lawsuit|"
                     r"sue[sd]?\b|allegation|alleg|accus|rant|comment|remark|mock|outrage|critici|slam|blast|step(s|ped)? "
                     r"down|leave|exit|suspend|terminat|violat|polic|ethic|judgment|personal|inappropriate|scandal|"
                     r"divorce|blackmail|extortion|abuse|assault|spy|honeytrap|fury|troll|video|joke|post", re.I)

PRICE = re.compile(r"\b(shares?|stocks?|investors?|wall street|nasdaq|nyse|s&p|dow jones|market cap\w*|valuation|"
                   r"plunge\w*|plummet\w*|slump\w*|tumbl\w*|soar\w*|rall(y|ies|ied)|sell-?off|selloff|"
                   r"(fall(s|ing)?|fell|drop(s|ped|ping)?|jump(s|ed|ing)?|surg(e|es|ed|ing)|ris(e|es|ing)|rose|gain(s|ed)?|sink(s|ing)?|sank|slid(e|es|ing)?|higher|lower)"
                   r"|price target|analysts?|downgrade\w*|upgrade\w*|premarket|trading)\b|%|\$\d", re.I)
MONTHS = r"(jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|jun(e)?|jul(y)?|aug(ust)?|sep(t|tember)?|oct(ober)?|nov(ember)?|dec(ember)?)"
DATE = re.compile(rf"\b{MONTHS}\.?\s+\d{{1,2}}(st|nd|rd|th)?(,?\s+(19|20)\d\d)?\b|\b(19|20)\d\d\b|"
                  r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b(mon|tues|wednes|thurs|fri|satur|sun)day\b", re.I)

ev = pd.read_csv(INTERIM/"event_dates_firstpass.csv", parse_dates=["day0"])
fl = pd.read_csv(INTERIM/"contamination_flags.csv", dtype=str)
ev = ev[ev.event_id.isin(fl[fl.in_scope == "1"].event_id)].copy()
cases = pd.read_csv(INTERIM/"candidates_merged.csv").set_index("case_id")
art = pd.read_parquet(INTERIM/"d2_gdelt_story_articles.parquet")
art["day"] = pd.to_datetime(art.day)
epi = pd.read_csv(INTERIM/"d2_review_gdelt_episodes.csv", parse_dates=["first_day"]).set_index("episode_id")
d3 = pd.concat([pd.read_csv(INTERIM/f) for f in ["d3_review_2005_2023.csv", "d3_review_2024plus.csv"]])
d3_url = {f"D3:{r.filingDate}:{r.cik}": r.url for r in d3.itertuples()}
names = pd.concat([pd.read_csv(INTERIM/"sp500_intervals_cik.csv")[["ticker", "name"]],
                   pd.read_csv(INTERIM/"firm_aliases_2015plus.csv")[["ticker", "alias"]].rename(columns={"alias": "name"})])


GENERIC = {"bank", "united", "american", "general", "first", "international", "national", "public", "global", "best"}


def firm_terms(tickers):
    out = set(tickers) | {b for t in tickers for b in BRANDS.get(t, [])}
    for n in names[names.ticker.isin(tickers)].name.dropna():
        n = re.sub(r"[,.]|\b(inc|corp(oration)?|co|company|group|holdings?|ltd|plc|the|class [ab])\b", " ", n, flags=re.I)
        n = " ".join(n.split())
        if len(n) >= 3:
            out.add(n)
            if len(n.split()[0]) >= 4 and n.split()[0].lower() not in GENERIC:
                out.add(n.split()[0])  # "Starbucks Corp" -> "Starbucks"
    return out


def person_terms(leader):
    out = set()
    for p in str(leader).split("/"):
        p = re.sub(r"\(.*?\)", "", p)
        parts = [w for w in p.split() if w[:1].isupper() and len(w) > 2 and not w.endswith(".")]
        if parts:
            out |= {" ".join(p.split()), parts[-1]} | ({parts[0]} if len(parts) > 1 else set())
    return out


def tagger(firm, people):
    """term -> tag; the leader wins over the firm, the firm over other names. Longest terms are replaced first."""
    tags = {}
    for terms, tag in [(OTHER_FIRMS, "[OTHER COMPANY]"), (FAMOUS, "[PERSON]"), (firm, "[COMPANY]"), (people, "[LEADER]")]:
        tags.update({t.lower(): (t, tag) for t in terms})
    return sorted(tags.values(), key=lambda x: len(x[0]), reverse=True)


def scrub(text, tags):
    for t, tag in tags:
        # one- and two-letter tickers only match in capitals: "T" must not hit the t in "isn't"
        flags = 0 if t.isupper() and len(t) <= 2 and tag == "[COMPANY]" else re.I
        text = re.sub(rf"(?<![\w\[]){re.escape(t)}('s|’s|s|')?(?![\w\]])", tag, text, flags=flags)
    return DATE.sub("[DATE]", text)


def relevant(t, firm, people):
    """Headline names the leader, or names the firm and a conduct word (drops other news in the same GDELT story)."""
    has = lambda terms: any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", t, re.I) for x in terms)
    return has(people) or (has(firm) and bool(CONDUCT.search(t)))


def headlines(story, d_from, d_to, firm, people, drop=()):
    a = art[(art.story_id == story) & art.day.between(d_from, d_to)]
    a = a.assign(conduct=a.conduct_themes.fillna("") != "").sort_values(["conduct", "gdelt_datetime"], ascending=[False, True])
    seen, out = set(), []
    for t in a.title.dropna():
        t = " ".join(str(t).split())
        k = re.sub(r"\W", "", t.lower())[:60]
        if (k and k not in seen and not PRICE.search(t) and relevant(t, firm, people) and not NONLATIN.search(t)
                and not any(d.lower() in t.lower() for d in drop)):
            seen.add(k); out.append(t)
        if len(out) == MAX_HEADLINES:
            break
    return out


def eightk(url, people):
    """Sentences of the 8-K item text that name the leader or describe conduct; empty if none."""
    acc = re.search(r"(\d{10}-\d{2}-\d{6})", url or "")
    path = RAW/"edgar/text_5_02"/f"{acc.group(1)}.txt.gz" if acc else None
    if not path or not path.exists():
        return ""
    t = gzip.decompress(path.read_bytes()).decode(errors="ignore")
    m = re.search(r"Item\s*(5\.02|8\.01|7\.01)", t[2000:], re.I)  # skip the cover page
    if not m:
        return ""
    body = re.split(r"Item\s*9\.01|SIGNATURES?\b|Forward[- ]Looking Statements", t[2000 + m.start():], flags=re.I)[0]
    body = re.sub(r"Item\s*\d\.\d\d[^.]*?Officers\.?|Item\s*\d\.\d\d\.?\s*(Regulation FD Disclosure|Other Events)?\.?", " ", body, flags=re.I)
    sents = [s.strip() for s in re.split(r"(?<=[.;])\s+", body)]
    keep = [s for s in sents if not PRICE.search(s) and CONDUCT.search(s)
            and (any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", s, re.I) for x in people) or re.search(
                r"conduct|relationship|polic|investigat|harass|misconduct|personal|violat", s, re.I))]
    return " ".join(keep)[:MAX_8K_CHARS].rsplit(" ", 1)[0] if keep else ""


rows = []
for e in ev.itertuples():
    c = cases.loc[e.case_id]
    firm = firm_terms([e.ticker] + [t for t in str(c.also_tickers).split(";") if t and t != "nan"])
    people = person_terms(LEADER_NAME.get(e.case_id, e.leader))
    tags = tagger(firm, people)
    refs = [r.split()[0] for r in str(e.all_sources).split(" | ")] + [str(e.dated_by)]
    # Text may run a little past day 0 (late 8-Ks, next-day coverage) but never into the case's next stage,
    # which would tell the coder how the story went on.
    nxt = ev[(ev.case_id == e.case_id) & (ev.day0 > e.day0)].day0
    stop = nxt.min() - pd.Timedelta(days=1) if len(nxt) else e.day0 + pd.Timedelta(days=7)
    hl, k8, used = [], "", []
    for r in dict.fromkeys(refs):
        if r.startswith("D2:") and not hl:
            hl = headlines(r[3:], e.day0 - pd.Timedelta(days=3), min(e.day0 + pd.Timedelta(days=1), stop), firm, people,
                           DROP.get((e.case_id, e.stage_hint), ()))
            used += [r] * bool(hl)
        elif r.startswith("D2E:") and not hl and r[4:] in epi.index:
            q = epi.loc[r[4:]]
            hl = headlines(q.parent_story, q.first_day, min(q.first_day + pd.Timedelta(days=1), stop), firm, people,
                           DROP.get((e.case_id, e.stage_hint), ()))
            used += [r] * bool(hl)
        elif r.startswith("D3:") and not k8 and pd.Timestamp(r.split(":")[1]) <= min(e.day0 + pd.Timedelta(days=7), stop):
            k8 = eightk(e.source_url if str(e.dated_by) == r else d3_url.get(r), people)
            used += [r] * bool(k8)
    hand = HAND_TEXT.get((e.case_id, e.stage_hint, str(e.day0.date())))
    if hand:
        hl, k8, used = hand, "", ["hand: headlines found by search"]
    parts = [f"Headline: {scrub(h, tags)}" for h in hl]
    if k8:
        parts.append(f"Company filing excerpt: {scrub(k8, tags)}")
    kind = "+".join(k for k, v in [("headlines", hl), ("8k", k8)] if v) or "gap"
    rows.append(dict(event_id=e.event_id, case_id=e.case_id, stage_hint=e.stage_hint, packet_kind=kind,
                     sources=" | ".join(used), text="\n".join(parts), leak_terms=[t for t, _ in tags]))

p = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
p.insert(0, "packet_id", [f"P{i + 1:03d}" for i in range(len(p))])

# Self-check: no identifying term or date survives in a packet.
leaks = [(r.packet_id, t) for r in p.itertuples() for t in r.leak_terms
         if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", r.text, 0 if t.isupper() and len(t) <= 2 else re.I)]
leaks += [(r.packet_id, "DATE") for r in p.itertuples() if re.search(r"\b(19|20)\d\d\b", r.text)]
assert not leaks, f"identifying terms left in packets: {leaks[:20]}"

p[["packet_id", "packet_kind", "text"]].to_csv(OUT/"packets.csv", index=False)
p[["packet_id", "event_id", "case_id", "stage_hint", "packet_kind", "sources"]].to_csv(OUT/"packet_key.csv", index=False)
sheet = p[["packet_id", "text"]].copy()
for col in ["conduct_type", "conduct_type_2", "conduct_unspecified", "severity", "credibility", "firm_response", "comment"]:
    sheet[col] = ""
target = OUT/"coding_sheet_coder1.csv"
if target.exists() and pd.read_csv(target, dtype=str).drop(columns=["packet_id", "text"]).notna().any().any():
    target = OUT/"coding_sheet_coder1_NEW.csv"  # never overwrite codes already entered
    print("coding_sheet_coder1.csv already has codes: new sheet written to", target.name, "(packet IDs may differ)")
sheet.to_csv(target, index=False)
assert not (p.packet_kind == "gap").any(), f"packets with no text, add to HAND_TEXT: {p[p.packet_kind == 'gap'].case_id.tolist()}"
print("packets:", len(p), "|", p.packet_kind.value_counts().to_dict())
print("mean headlines per headline packet:", round(p[p.packet_kind.str.contains("headlines")].text.str.count("Headline:").mean(), 1))
