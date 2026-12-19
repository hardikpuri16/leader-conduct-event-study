"""Phase 6 step 6.3: contamination flags (codebook §8 rules 4a-4d, §9) for the locked personal-shock list. No returns.

Same rules as s41 (conduct sample): 8-Ks dated by the §7.2 day-0 rule; windows in XNYS sessions.
  earn_pm2            4a  8-K with Item 2.02 within +-2
  firmnews_pm2        4b  8-K within +-2 (not the event's own 8-K) that is business news: Items 1.01/2.01/4.02 without
                          5.02 automatically; Items 7.01/8.01 or 1.01/2.01/4.02 + 5.02 by hand (HAND, s41 rule). A
                          conduct event of the same firm within +-2 also counts (firm news about the same leader).
  near_same_firm_pm2  4b  another shock event of the same firm within +-2
  truncated_20        §9  a later shock event of the same firm within 20 sessions
  crisis / macro_day0 4c / 4d (FOMC only, as s41 MACRO_ON)
clean: 1 = no 4a-4c flag and no pending hand check; 0 = flagged; empty = pending.
Hand checks (user decision 2026-12-19): Claude decides under the s41 rule, every call logged here; done for first
disclosures; UPDATE/EXIT rows keep pending checks (exploratory only, run clean-or-not).
Inputs: data/shock_list_locked.csv, edgar_8k_index(_extra).parquet; CIKs missing there are fetched once from the EDGAR
submissions API into edgar_8k_index_shock.parquet. Output: data/interim/p_flags.csv, p_firmnews_review.csv.
Usage (from src/): python s68_p_flags.py
"""
import gzip, json
import pandas as pd
import exchange_calendars as xc
from common import INTERIM, RAW, ROOT, SecSession

NY = "America/New_York"
cal = xc.get_calendar("XNYS", start="2004-01-01", end="2027-12-31")
sessions = cal.sessions.tz_localize(None) if cal.sessions.tz is not None else cal.sessions
CRISIS = [("2008-09-15", "2009-03-31"), ("2020-02-24", "2020-04-30")]
MATERIAL, CHECK = ["item_1_01", "item_2_01", "item_4_02"], ["item_7_01", "item_8_01"]
# accession: ("1" business news / "0" not, note). Rule as s41: 1 = new information on operations, earnings/guidance,
# sales, capital actions other than routine straight debt, legal/accounting problems, M&A, investor days;
# 0 = the same shock story, or routine administration.
HAND = {  # all hand-checked 2026-12-19 from the 8-K text and Ex. 99 (texts in data/raw/edgar/p_flag_8k/)
    "0001193125-07-128109": ("1", "Newmont: Batu Hijau (Indonesia) ownership / divestiture terms (operations)."),
    "0001299933-07-005850": ("0", "Progress Energy: McGehee death release (day +1 after the stroke release) - same story; "
                                  "noted: the death falls inside CAR[-1,+1] of the ILLNESS first disclosure."),
    "0001299933-07-005832": ("0", "Progress Energy: stroke release - the event's own news."),
    "0000016918-09-000060": ("1", "Constellation Brands: sale of European cider business to C&C Group."),
    "0000950123-10-096870": ("0", "AIG: board statement on succession planning after the CEO health release - same story."),
    "0000950123-10-095725": ("0", "AIG: Benmosche health release - the event's own news."),
    "0000950123-10-095032": ("1", "AIG: AIA IPO priced (capital action)."),
    "0001104659-12-001205": ("1", "Helmerich & Payne: investor and analyst conference slides."),
    "0001193125-12-046927": ("0", "Hudson City: annual meeting date (routine)."),
    "0001193125-14-103887": ("1", "Mosaic: $275m share repurchase from Cargill-family holders (capital action)."),
    "0001193125-14-135726": ("1", "Leucadia: Jefferies Group 10-Q filed (quarterly results)."),
    "0000019617-14-000386": ("0", "JPMorgan: Dimon letter - the event's own news."),
    "0000019617-14-000384": ("0", "JPMorgan: warrant exercise price reset under the warrant terms (routine)."),
    "0001193125-15-227389": ("0", "Comcast: prospectus supplement for resale by selling shareholders (routine)."),
    "0001193125-15-324989": ("0", "Goldman Sachs: Blankfein message - the event's own news."),
    "0000804753-16-000052": ("0", "Cerner: Patterson note - the event's own news."),
    "0001193125-16-642476": ("0", "Accenture: Nanterme message - the event's own news."),
    "0001065696-17-000010": ("1", "LKQ: investor-conference presentation (as s41 United: may contain guidance)."),
    "0001193125-17-243839": ("0", "Costco: regular quarterly dividend (routine)."),
    "0001193125-17-371469": ("0", "M&T: Wilmers death release - the event's own news."),
    "0001193125-18-176061": ("0", "AMG: Healey letter on the management transition - same story."),
    "0000882835-18-000056": ("0", "Roper: senior notes priced 2018-08-14, closed in window (routine straight debt)."),
    "0000072333-18-000180": ("0", "Nordstrom: Blake Nordstrom message - the event's own news."),
    "0001574842-19-000010": ("1", "H&R Block: preliminary fiscal year-to-date U.S. tax results."),
    "0001193125-19-135717": ("0", "Marriott: Sorenson health release - the event's own news."),
    "0000019617-20-000259": ("0", "JPMorgan: letter on Dimon's medical event - the event's own news."),
    "0000950157-20-001013": ("0", "Hasbro: Goldner email - the event's own news."),
    "0001193125-21-184344": ("1", "CSX: three-for-one stock split (as s41 Starbucks)."),
    "0000922224-23-000002": ("0", "PPL: notice of a business-update call on 2023-01-11, outside the window (routine notice)."),
    "0001193125-23-285240": ("0", "Berkshire: yen senior notes, underwriting agreement 2023-11-17 (routine straight debt)."),
    "0000882184-24-000030": ("0", "D.R. Horton: Horton death release - the event's own news."),
    "0000731766-24-000340": ("0", "UnitedHealth: Thompson death release - the event's own news."),
    "0000731766-24-000338": ("1", "UnitedHealth: 2024 outlook and 2025 projections for the investor conference on day 0."),
    "0001193125-25-144345": ("0", "FedEx: Smith death release and board change - the event's own news."),
}


def pos(day):
    return int(sessions.searchsorted(pd.Timestamp(day).normalize()))


def day0_pos(ts_utc):
    t = ts_utc.tz_convert(NY)
    d = t.tz_localize(None).normalize()
    p = pos(d)
    return p + 1 if p < len(sessions) and sessions[p] == d and t.hour * 60 + t.minute >= 16 * 60 else p


ev = pd.read_csv(ROOT/"data/shock_list_locked.csv", parse_dates=["day0"])
ev["p0"] = ev.day0.map(pos)
assert (sessions[ev.p0] == ev.day0).all(), "day0 not a trading session"

f = pd.concat([pd.read_parquet(INTERIM/"edgar_8k_index.parquet"), pd.read_parquet(INTERIM/"edgar_8k_index_extra.parquet")])
extra_path = INTERIM/"edgar_8k_index_shock.parquet"
miss = sorted(set(ev.cik) - set(f.cik.astype(int)))
if miss and not extra_path.exists():  # same fetch as s24, metadata only
    s, raw, rows = SecSession(rate=8), RAW/"edgar/submissions", []
    keep = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items", "primaryDocument"]
    for cik in miss:
        name = f"CIK{cik:010d}.json"
        r = s.get(f"https://data.sec.gov/submissions/{name}")
        (raw/(name + ".gz")).write_bytes(gzip.compress(r.content))
        main = r.json()
        blocks = [main["filings"]["recent"]] + [s.get(f"https://data.sec.gov/submissions/{x['name']}").json()
                                                for x in main["filings"].get("files", [])]
        for b in blocks:
            df = pd.DataFrame({k: b.get(k, []) for k in keep})
            df = df[df.form.isin(["8-K", "8-K/A"]) & (df.filingDate >= "2004-12-01")]
            df.insert(0, "cik", cik); df.insert(1, "entity_name", main.get("name"))
            rows.append(df)
    x = pd.concat(rows, ignore_index=True).drop_duplicates("accessionNumber")
    x["items"] = x["items"].fillna("")
    for it in ["5.02", "2.02", "1.01", "2.01", "4.02", "7.01", "8.01"]:
        x["item_" + it.replace(".", "_")] = x["items"].str.split(",").map(lambda l: it in [y.strip() for y in l])
    x["source"] = "shock CIK"
    x.to_parquet(extra_path, index=False)
if extra_path.exists():
    f = pd.concat([f, pd.read_parquet(extra_path)])
f = f[f.cik.astype(int).isin(ev.cik)].drop_duplicates("accessionNumber").copy()
f["cik"] = f.cik.astype(int)
assert not (set(ev.cik) - set(f.cik)), "shock firm without 8-K index"
f["acc_ts"] = pd.to_datetime(f.acceptanceDateTime, utc=True)
f["p0"] = f.acc_ts.map(day0_pos)
f["accept_et"] = f.acc_ts.dt.tz_convert(NY).dt.strftime("%Y-%m-%d %H:%M")
f["url"] = ("https://www.sec.gov/Archives/edgar/data/" + f.cik.astype(str) + "/"
            + f.accessionNumber.str.replace("-", "") + "/" + f.primaryDocument.fillna(""))

conduct = pd.read_csv(INTERIM/"contamination_flags.csv", usecols=["event_id", "cik", "day0", "in_scope"])
conduct = conduct[conduct.in_scope == 1].assign(p0=lambda d: d.day0.map(pos))
macro = pd.read_csv(INTERIM/"macro_dates.csv")
fomc = set(macro[macro.kind == "FOMC"].date.map(pos))

rows, chk = [], []
for e in ev.itertuples():
    own = {e.cand_id[3:]} if e.cand_id.startswith("P8_") else set()
    g = f[(f.cik == e.cik) & (f.p0 - e.p0).abs().le(2) & ~f.accessionNumber.isin(own)].copy()
    g["rel"] = g.p0 - e.p0
    desc = lambda h: "; ".join(f"{r.accept_et} d{r.rel:+d} [{r['items']}] {r.accessionNumber}" for _, r in h.iterrows())
    earn = g[g.item_2_02]
    rev = g[(g[MATERIAL].any(axis=1) | g[CHECK].any(axis=1)) & ~g.item_2_02]
    bn = pd.Series([HAND.get(a, ("1" if (m and not five) else "", ""))[0] for a, m, five in
                    zip(rev.accessionNumber, rev[MATERIAL].any(axis=1), rev.item_5_02)], index=rev.index, dtype=str)
    for (_, r), b in zip(rev.iterrows(), bn):
        chk.append(dict(cand_id=e.cand_id, stage=e.stage, firm=e.firm, person=e.person, day0=e.day0.date(), rel=r.rel,
                        accept_et=r.accept_et, items=r["items"], accession=r.accessionNumber, url=r.url,
                        business_news=b, note=HAND.get(r.accessionNumber, ("", "auto: 1.01/2.01/4.02" if b else ""))[1]))
    news, pending = rev[bn == "1"], rev[bn == ""]
    cn = conduct[(conduct.cik == e.cik) & (conduct.p0 - e.p0).abs().le(2)]
    same = ev[(ev.cik == e.cik) & (ev.cand_id != e.cand_id)]
    dd = same.p0 - e.p0
    rows.append(dict(
        cand_id=e.cand_id, stage=e.stage, core=e.core, cik=e.cik, day0=e.day0.date(),
        earn_pm2=int(len(earn) > 0), earn_detail=desc(earn),
        firmnews_pm2=int(len(news) > 0 or len(cn) > 0),
        firmnews_detail="; ".join(filter(None, [desc(news)] + [f"conduct {c.event_id} d{c.p0 - e.p0:+d}" for c in cn.itertuples()])),
        firmnews_check_pending=len(pending),
        near_same_firm_pm2=int((dd.abs() <= 2).any()),
        truncated_20=int(((dd >= 0) & (dd <= 20)).any()),
        crisis=int(any(pd.Timestamp(a) <= e.day0 <= pd.Timestamp(b) for a, b in CRISIS)),
        macro_day0=int(e.p0 in fomc)))
out = pd.DataFrame(rows)
FLAGS = ["earn_pm2", "firmnews_pm2", "near_same_firm_pm2", "crisis"]
out["flag_reasons"] = out[FLAGS].apply(lambda r: ",".join(c for c in FLAGS if r[c]), axis=1)
out["clean"] = ""
out.loc[out.flag_reasons != "", "clean"] = "0"
out.loc[(out.flag_reasons == "") & (out.firmnews_check_pending == 0), "clean"] = "1"
out.to_csv(INTERIM/"p_flags.csv", index=False)
pd.DataFrame(chk).to_csv(INTERIM/"p_firmnews_review.csv", index=False)

fd = out[out.stage == "FIRST_DISCLOSURE"]
for name, s in (("FD core", fd[fd.core == 1]), ("FD extended", fd[fd.core == 0])):
    print(f"{name}: {len(s)} | " + " | ".join(f"{c} {int(s[c].sum())}" for c in FLAGS + ["truncated_20", "macro_day0"])
          + f" | pending events {int((s.firmnews_check_pending > 0).sum())} ({int(s.firmnews_check_pending.sum())} 8-Ks)"
          + f" | clean 1/0/pending {(s.clean == '1').sum()}/{(s.clean == '0').sum()}/{(s.clean == '').sum()}")
