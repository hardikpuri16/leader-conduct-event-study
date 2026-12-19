"""First-pass review sheet for route D3 hits, 2005-2023 (same layout as d3_review_2024plus.csv).

Keyword candidates: hand labels for the real leader-conduct filings (read in full); every other
keyword hit was contract, release or policy boilerplate or a business/accounting matter.
Abrupt-exit filings: Gentry's reason code where Gentry has the exit (±90 days, same CIK);
otherwise hand labels from the filing text plus a news check for genuine exits.
The `your_decision` column is left blank for you."""
import pandas as pd
from common import INTERIM

d = pd.read_csv(INTERIM/"d3_2005_2023_vs_gentry.csv", parse_dates=["filingDate"])

# --- keyword candidates: (entity substring, filing date) -> (first_pass, note) ---------------
KW = {
    ("BOEING", "2005-03-10"): ("in_scope", "Gentry code 4. CEO Stonecipher: relationship with a female executive; Code of Conduct violation (REL)."),
    ("HP INC", "2010-08-06"): ("in_scope", "Gentry code 4. CEO Hurd: harassment claim by contractor; harassment policy not violated, Standards of Business Conduct violated (expense reports)."),
    ("BEST BUY", "2012-05-14"): ("in_scope", "Gentry code 4. CEO Dunn: investigation findings re relationship with female employee. Later stage; first report Apr 2012."),
    ("F5", "2015-12-14"): ("in_scope", "Gentry code 4. CEO Rivelo resigned 'for matters regarding personal conduct'. Unspecified conduct (POLICY, conduct_unspecified=1)."),
    ("Booking", "2016-04-28"): ("in_scope", "Gentry code 4. CEO Huston: personal relationship with an employee (REL)."),
    ("EQUINIX", "2018-01-25"): ("in_scope", "Gentry code 4. CEO Smith: 'poor judgment with respect to an employee matter'."),
    ("LAM RESEARCH", "2018-12-06"): ("in_scope", "Gentry code 4. CEO Anstice: allegations of workplace misconduct."),
    ("MCDONALDS", "2019-11-04"): ("in_scope", "Gentry code 4. CEO Easterbrook: consensual relationship with employee (REL)."),
    ("Cboe", "2023-09-19"): ("in_scope", "Gentry code 4. CEO Tilly: undisclosed personal relationships with colleagues (REL). Found after sentence-split fix."),
    ("FIRSTENERGY", "2020-10-30"): ("out", "Gentry code 4 but business misconduct (HB6 bribery scandal); out of conduct scope per codebook §1."),
    ("Howmet", "2017-04-18"): ("borderline", "CEO Kleinfeld left after an unauthorised letter to Elliott Management the board called 'poor judgment'. Conduct in a business dispute: your call."),
    ("LOCKHEED MARTIN", "2012-11-09"): ("in_scope", "leader_role=executive (CEO-designate). Kubasik resigned over a relationship with a subordinate (REL). Same person as L3Harris 2026."),
    ("AMERICAN INTERNATIONAL", "2012-06-21"): ("in_scope", "leader_role=unit_ceo (ILFC CEO), intra-office relationship (REL)."),
    ("COMCAST", "2023-04-24"): ("in_scope", "leader_role=unit_ceo (NBCUniversal CEO Jeff Shell), harassment complaint / inappropriate conduct (HARASS)."),
    ("Elevance", "2007-05-31"): ("in_scope", "leader_role=executive (WellPoint CFO & vice chairman Colby), code-of-conduct violation (POLICY)."),
    ("MOLSON", "2016-11-17"): ("in_scope", "leader_role=executive (CFO Restrepo), personal conduct, unspecified (POLICY, conduct_unspecified=1)."),
    ("FORD", "2018-02-22"): ("in_scope", "leader_role=executive (President North America Nair), inappropriate behaviour (POLICY/HARASS)."),
    ("VERTEX", "2019-01-23"): ("in_scope", "leader_role=executive (COO/interim CFO Ian Smith), personal behaviour, unspecified (POLICY)."),
    ("SMITH A O", "2020-02-24"): ("in_scope", "leader_role=unit_ceo (President, A. O. Smith China), code-of-conduct violation, unspecified (POLICY)."),
    ("ELI LILLY", "2021-02-09"): ("in_scope", "leader_role=executive (CFO Smiley), personal relationships with employees (REL)."),
    ("Ares", "2021-08-09"): ("in_scope", "leader_role=executive (COO/CFO McFerran), inappropriate personal relationships (REL). [VERIFY Ares was in the S&P 500 in Aug 2021.]"),
    ("RALPH LAUREN", "2022-03-02"): ("in_scope", "leader_role=executive (Chief Commercial Officer Howard Smith), personal conduct, code violation (POLICY)."),
    ("CHURCH & DWIGHT", "2012-01-10"): ("out", "Litigation/document-handling matter in FTC condom case; business, CEO stayed."),
    ("WALMART", "2005-03-25"): ("in_scope", "leader_role=executive/director (vice chairman Tom Coughlin), gift-card and expense misuse (POLICY; later criminal)."),
    ("WALMART", "2005-06-10"): ("follow_up", "Coughlin story: investigation results, benefits forfeited."),
    ("PVH", "2006-09-18"): ("in_scope", "leader_role=executive (principal accounting officer Russo) fired for policy violation, unspecified (POLICY). Check it was personal, not accounting."),
    ("SIGNET", "2017-06-05"): ("in_scope", "leader_role=executive (COO Bryan Morgan) resigned over policy violations unrelated to financial matters, unspecified (POLICY)."),
    ("Zoetis", "2023-02-07"): ("in_scope", "leader_role=executive (EVP & Group President Glenn David), undisclosed consensual relationship (REL)."),
    ("Apple", "2006-10-04"): ("out", "Options backdating investigation; business."),
    ("UNITED RENTALS", "2006-01-26"): ("out", "Accounting/SEC inquiry; business."),
    ("Aon", "2007-08-15"): ("out", "Options review found no misconduct; business."),
    ("HUNTINGTON INGALLS", "2011-04-04"): ("out", "Shipbuilding quality investigation; business."),
    ("Ventas", "2014-07-09"): ("out", "Auditor (EY partner) relationship; not a firm leader."),
}

# --- abrupt-exit filings with no Gentry match: hand labels ---------------------------------
AB = {
    ("CITIGROUP", "2007-11-09"): ("comparison", "CEO Prince resigned 4 Nov 2007 after subprime write-downs (performance).",
                                  "https://www.npr.org/2007/11/04/15943168/citigroup-ceo-steps-down"),
    ("People's United", "2007-11-09"): ("out", "CEO leave to recuperate from surgery (health), per filing.", ""),
    ("E TRADE", "2009-12-21"): ("comparison", "CEO Layton left at contract end; Druskin interim.",
                                "https://www.bloomberg.com/news/articles/2009-12-21/e-trade-names-druskin-interim-ceo-to-replace-layton"),
    ("GENWORTH", "2012-05-01"): ("comparison", "CEO Fraizer resigned after stock fall on Australian mortgage losses (performance).",
                                 "https://www.thinkadvisor.com/2012/05/02/genworth-financial-ceo-resigns-acting-chief-named/"),
    ("ADVANCE AUTO", "2007-05-16"): ("comparison", "CEO Coppola resigned 7 May 2007 'to pursue other business opportunities'; no reason given in press.",
                                     "https://www.sec.gov/Archives/edgar/data/0001158449/000115844907000074/ex99-1.htm"),
    ("CENTERPOINT", "2020-02-19"): ("comparison", "CEO Prochazka left; Somerhalder interim. No conduct reported.",
                                    "https://news.wnin.org/local-news/2020-02-20/centerpoint-ceo-resigns"),
    ("EXPAND ENERGY", "2021-04-27"): ("comparison", "Chesapeake CEO Lawler left after bankruptcy exit; company said not performance-related.",
                                      "https://www.worldoil.com/news/2021/4/27/chesapeake-searches-for-next-ceo-after-lawler-s-abrupt-exit"),
    ("American Water", "2022-01-21"): ("out", "CEO Lynch on leave after injury/hospitalisation (health); reinstated then retired.",
                                       "https://exechange.com/21316/american-water-ceo-walter-lynch-takes-medical-leave"),
    ("American Water", "2022-01-27"): ("out", "Same story: Lynch reinstated (health).", ""),
    ("HASBRO", "2021-10-27"): ("out", "Follow-up to CEO Goldner's medical leave and death (Oct 2021).",
                               "https://fortune.com/2021/10/12/hasbro-ceo-brian-goldner-dies-at-58/"),
    ("DXC", "2023-12-20"): ("comparison", "CEO Salvino out (performance); same story as the 2024+ review.", ""),
    ("EQUINIX", "2018-03-02"): ("follow_up", "Amendment to the Smith (conduct) 8-K; same story.", ""),
    ("EQUINIX", "2018-09-12"): ("follow_up", "Permanent CEO named after Smith (conduct) exit; same story.", ""),
    ("INTEL", "2019-01-31"): ("follow_up", "Swan named permanent CEO after Krzanich (conduct) exit; same story.", ""),
    ("Howmet", "2017-05-22"): ("follow_up", "Interim CEO pay after Kleinfeld exit; same story.", ""),
}
GENTRY_LABEL = {1: "out", 2: "out", 3: "comparison", 4: "gentry_code4", 5: "comparison", 6: "comparison", 7: "out"}
GENTRY_NOTE = {1: "death", 2: "illness", 3: "performance", 4: "legal/behavioural", 5: "retired", 6: "new opportunity", 7: "other (often interim CEO)"}


def lookup(table, r):
    for (name, date), v in table.items():
        if name.lower() in r.entity_name.lower() and str(r.filingDate.date()) == date:
            return v
    return None


# Gentry reason codes for abrupt exits (all codes, not only 4)
g = pd.concat([pd.read_csv(INTERIM/f) for f in ["gentry_conduct_seeds.csv", "gentry_comparison.csv", "gentry_review.csv"]])
g = g.dropna(subset=["cik"]).assign(cik=lambda x: x.cik.astype(int), ref_date=lambda x: pd.to_datetime(x.ref_date))

rows = []
for _, r in d.iterrows():
    base = {"filingDate": r.filingDate.date(), "acceptanceDateTime": r.acceptanceDateTime, "entity_name": r.entity_name,
            "cik": r.cik, "snippet": r.snippet, "url": r.url}
    if r.candidate:
        fp, note = lookup(KW, r) or ("out", "Contract, release, plan or policy boilerplate; no leader conduct event.")
        rows.append({"route": "keyword", "first_pass": fp, "first_pass_note": note, "news_sources": "", **base})
    else:
        hit = lookup(AB, r)
        if hit:
            fp, note, src = hit
        else:
            gg = g[(g.cik == r.cik) & ((g.ref_date - r.filingDate).dt.days.abs() <= 90)]
            if len(gg):
                gr = gg.iloc[((gg.ref_date - r.filingDate).dt.days.abs()).argsort().iloc[0]]
                c = int(gr.departure_code)
                fp = GENTRY_LABEL[c]
                note = f"Gentry code {c} ({GENTRY_NOTE[c]}): {gr.exec_fullname}."
                if c == 4:
                    note += " Already a conduct seed (D1); screen in 2.6."
            else:
                fp, note = "out", "Routine filing: director bio, follow-up, interim pay or permanent CEO named. No new exit."
            src = ""
        rows.append({"route": "abrupt_exit", "first_pass": fp, "first_pass_note": note, "news_sources": src, **base})

out = pd.DataFrame(rows)
out.insert(2, "your_decision", "")
order = {"in_scope": 0, "borderline": 1, "gentry_code4": 2, "comparison": 3, "follow_up": 4, "out": 5}
out = out.sort_values(["first_pass", "filingDate"], key=lambda s: s.map(order) if s.name == "first_pass" else s)
out = out[["route", "first_pass", "your_decision", "filingDate", "acceptanceDateTime", "entity_name", "cik",
           "first_pass_note", "snippet", "url", "news_sources"]]
out.to_csv(INTERIM/"d3_review_2005_2023.csv", index=False)
print(pd.crosstab(out.first_pass, out.route, margins=True))
