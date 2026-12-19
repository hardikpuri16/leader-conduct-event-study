"""Step 5.1: paper tables and figures (PHASE5_PLAN 5.1; restyled 2026-12-19 to the research-paper-writing skill). Main .venv.

Reads only result files (logs/h1_results.csv, logs/phase4_results.csv, logs/h1_extra_results.csv, logs/s_results.csv),
the locked lists, the codes and the sealed CAR/AR files (hash-checked against CODEBOOK §14). Runs no new test, except
the Holm adjustment approved in the Phase 5 plan (decision 3).
Writes paper/tables/T*.csv, .md and .tex (journal style: "Table N: Title" above, booktabs, note below) and
paper/figures/F*.pdf (Latin Modern, for the PDF) and .png (Times New Roman, for Word), each in its paper's body font
(style: src/paper.mplstyle).
  Table 1 = T1 sample funnel   2 = T2 descriptives   3 = T3 H1   4 = T4 H2   5 = T5 H3 and H6   6 = T6 H4   7 = T7 H5
  8 = T8 Holm   9 = T9 personal shocks S1-S3   A1 = T3b H1 codebook §8 checks   A2 = T4b H2 robustness
  F1 CAAR path over days [-1, +20]: H1 headline conduct events vs forced and voluntary ordinary CEO exits
     (the sealed ARs cover the event window from day -1 only, so the plan's [-10, +20] was not possible)
  F2 first reports per year by conduct group
Holm family (decision 3): one p per hypothesis, the reported test of the primary specification. H1 headline mean
CAR[-1, +1], KP paper's form (the reported test, §14 2026-12-11); H2 severity, H2 primary, p_wcb; H3 three attention
terms of "H3 all attention", combined by Bonferroni (3 x min p_wcb, capped at 1); H4 stayed minus departed, primary,
mm, p_wcb; H5 difference in means, headline vs all unplanned, mm, p_wcb; H6 two interactions, Bonferroni (2 x min).
Usage (from src/): ../.venv/bin/python s59_tables.py
"""
import hashlib
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator, MultipleLocator

from texutil import tex

ROOT = Path(__file__).resolve().parents[1]
LOGS, DATA, SEALED, RAW = ROOT/"logs", ROOT/"data", ROOT/"data"/"sealed", ROOT/"data"/"raw"/"wrds"
TAB, FIG = ROOT/"paper"/"tables", ROOT/"paper"/"figures"
plt.style.use(Path(__file__).with_name("paper.mplstyle"))
LM = Path(subprocess.run(["kpsewhich", "lmroman10-regular.otf"], capture_output=True, text=True, check=True)
          .stdout.strip()).parent  # Latin Modern (the PDF's body font), from the TeX installation
for f in ("lmroman10-regular.otf", "lmroman10-italic.otf"):
    matplotlib.font_manager.fontManager.addfont(str(LM/f))
FONTS = [("pdf", "Latin Modern Roman", "cm"), ("png", "Times New Roman", "stix")]  # each format in its body font
CRSP_END = pd.Timestamp("2025-12-31")
SHA = {SEALED/"car_shock.parquet": "b71db3b5fb505a96cfab0894fdb1757c5ac16533671583808c7e20300c7ef940",
       SEALED/"car_events.parquet": "0161e70ce74ac3fe33ac726721f7e006c795cbfe791661538f83836434b74d37",
       SEALED/"ar_events.parquet": "b851560bc7d7dbe1ca41f2adde6550d4af0a57bf01bccf3d8d56c891641815c3",
       SEALED/"car_comparison.parquet": "eaff37033fd3defd86724b691cdbc3f7e975cdbbff3b8e069e7aae51e7e6e464",
       SEALED/"ar_comparison.parquet": "7fc3f100b68e84ae88b74a5a819a84e96d49164bf3a8b34844c16c0e5e42f00b",
       DATA/"comparison_list_locked.csv": "1c237e6e399ac51ffc175573b1c8c252a9f3d00638bbc58ab51cae714c952e3d",
       LOGS/"phase4_results.csv": "21bf83973c85aba8dc37c9147806d6c0d5e764fc0188bdfadea88b3ffa7a8bae"}
GROUPS = {"VIRAL": "Viral incident", "POLICY": "Policy violation", "REL": "Relationship", "AFFAIR": "Relationship",
          "HARASS": "Harassment", "CRIME": "Crime or substance", "SUBST": "Crime or substance"}
ROLE = {"ceo": "CEO", "chair": "Chair", "founder_in_role": "Founder holding a role", "executive": "Other executive",
        "unit_ceo": "Head of a major unit", "director": "Director", "founder_no_role": "Founder without a role"}
OUTCOME = {"stayed": "Stayed", "departed": "Departed", "open": "Open",
           "out_of_h4": "Outside H4", "stayed minus departed": "Stayed minus departed"}
MODEL = {"mm": "Market", "ff3": "Three-factor"}
SAMPLE = {"headline": "Headline", "core tier, core leaders, clean or not": "Core tier, core leaders, clean or not",
          "core tier, all roles, clean": "Core tier, all roles, clean", "all first reports": "All first reports",
          "adjacent tier, core leaders, clean": "Adjacent tier, core leaders, clean",
          "headline without exit_same_day": "Headline, without same-day exits",
          "headline without political": "Headline, without political posts",
          "headline without conduct_unspecified": "Headline, without unspecified conduct"}
DROP = {"time_known = 0": "unknown report time", "macro_day0 = 1": "FOMC decision on day 0", "either": "both"}
NOTE_P = ("p-values are two-sided. ")


def pct(x, d=2):
    return "" if pd.isna(x) else f"{x*100:+.{d}f}".replace("-", "−")


def pv(p):
    return "" if pd.isna(p) else ("< 0.001" if p < 0.001 else f"{p:.3f}")


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    adj = np.maximum.accumulate(np.minimum(1, (m - np.arange(m)) * p[o]))
    out = np.empty(m); out[o] = adj
    return out


assert np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])  # self-check: textbook example


def panel(text, ncol):
    """A panel heading row: first cell holds the text, the rest are empty."""
    return [text] + [""] * (ncol - 1)


def is_panel(row):
    return str(row[0]).startswith("Panel ") and all(v == "" for v in row[1:])


def save(name, label, df, title, note, align=None, numbered=False, wide=False):
    """Write the table as .csv (data), .md (Word export) and .tex (paper). Two leading spaces in a first-column
    cell mean an indented row; a row with only 'Panel ...' in its first cell is a panel heading. wide=True sets the
    table on its own landscape page (sidewaystable, package rotating)."""
    df = df.astype(object).where(df.notna(), "")
    df.to_csv(TAB/f"{name}.csv", index=False)
    cols = [str(c) for c in df.columns]
    rows = [[str(v) for v in r] for r in df.itertuples(index=False)]
    md = [f"**{label}: {title}**", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    if numbered:
        md.append("| | " + " | ".join(f"({i})" for i in range(1, len(cols))) + " |")
    md += ["| " + " | ".join(f"**{r[0]}**" if is_panel(r) else v for v in ([r[0]] if is_panel(r) else r)) +
           (" |" * (len(cols) - 1) if is_panel(r) else "") + " |" for r in rows]
    (TAB/f"{name}.md").write_text("\n".join(md + ["", f"*Note:* {note}"]) + "\n")
    align = align or ("l" + "r" * (len(cols) - 1))
    assert len(align) == len(cols), (name, align, cols)
    env = "sidewaystable" if wide else "table"
    t = [rf"\begin{{{env}}}" + ("" if wide else "[tbp]"), r"\centering\linespread{1}\selectfont",
         rf"{{\normalsize {tex(label)}: {tex(title)}}}\par\medskip", r"\footnotesize",
         r"\resizebox{\ifdim\width>\linewidth\linewidth\else\width\fi}{!}{%", rf"\begin{{tabular}}{{{align}}}", r"\toprule",
         " & ".join(tex(c) for c in cols) + r" \\"]
    if numbered:
        t.append(" & " + " & ".join(f"({i})" for i in range(1, len(cols))) + r" \\")
    t.append(r"\midrule")
    first = True
    for r in rows:
        if is_panel(r):
            t += ([] if first else [r"\addlinespace"]) + [rf"\multicolumn{{{len(cols)}}}{{l}}{{\textit{{{tex(r[0])}}}}} \\"]
        else:
            c0 = tex(r[0].lstrip()) if r[0].startswith("  ") else tex(r[0])
            c0 = (r"\hspace{1em}" + c0) if r[0].startswith("  ") else c0
            t.append(" & ".join([c0] + [tex(v) for v in r[1:]]) + r" \\")
        first = False
    t += [r"\bottomrule", r"\end{tabular}}", r"\par\medskip",
          r"\begin{minipage}{\linewidth}\footnotesize " + tex(note) + r"\end{minipage}", rf"\end{{{env}}}"]
    (TAB/f"{name}.tex").write_text("\n".join(t) + "\n")


def load():
    for f, h in SHA.items():
        assert hashlib.sha256(f.read_bytes()).hexdigest() == h, f"{f.name} differs from its CODEBOOK §14 hash"
    ev = pd.read_csv(DATA/"event_list_locked.csv", parse_dates=["day0"])
    codes = pd.read_csv(ROOT/"coding"/"packet_key.csv")[["packet_id", "event_id"]].merge(
        pd.read_csv(ROOT/"coding"/"coded_final.csv"), on="packet_id")
    ev = ev.merge(codes[["event_id", "conduct_type", "severity", "conduct_unspecified"]], on="event_id", how="left",
                  validate="one_to_one")
    ev = ev.merge(pd.read_csv(DATA/"interim"/"leader_vars.csv")[["event_id", "leader_outcome", "founder_ceo"]],
                  on="event_id", how="left", validate="one_to_one")
    car = pd.read_parquet(SEALED/"car_events.parquet")
    co = pd.read_csv(DATA/"comparison_list_locked.csv", parse_dates=["day0"])
    return ev, car, co


EXCL = {"status out_first_pass": "Excluded: outside the scope rules",
        "status out_user": "Excluded: borderline case, ruled out by the author",
        "status out_not_member": "Excluded: firm not in the S&P 500 on day 0",
        "fails the two-source rule (rule 5)": "Excluded: fails the two-source rule",
        "status out_split": "Excluded: split into separate events", "status out_withdrawn": "Excluded: withdrawn",
        "planned or unknown": "Excluded: planned, or timing unknown", "outside 2005-2023": "Excluded: outside 2005–2023",
        "hand: interim": "Excluded by hand check: interim or returning CEO",
        "hand: takeover": "Excluded by hand check: exit under a pending takeover",
        "hand: data error": "Excluded by hand check: data error",
        "in conduct sample": "Excluded: already in the conduct sample"}


def t1(ev, car, co):
    inc = ev[ev.include == "yes"]
    withcar = set(car.event_id)
    fr = inc[(inc.stage == "FIRST_REPORT") & inc.event_id.isin(withcar)]
    link = pd.read_csv(RAW/"comparison_permno_link.csv").dropna(subset=["permno"])
    cin = co[co.include == "yes"]
    ccar = pd.read_parquet(SEALED/"car_comparison.parquet").event_id
    rows = [panel("Panel A: Conduct sample, 2005–2025", 2), ("Screened events on the locked list", len(ev))]
    rows += [(f"  {EXCL[r]}", n) for r, n in ev.exclude_reason.value_counts().items()]
    rows += [("Included events", len(inc)),
             ("  Dated in 2026, after the end of CRSP data", int((inc.day0 > CRSP_END).sum())),
             ("  Fewer than 120 estimation-window returns", int(((inc.day0 <= CRSP_END) & ~inc.event_id.isin(withcar)).sum())),
             ("Events with returns, all stages", len(withcar)),
             ("First reports with returns", len(fr)),
             ("  Core tier, core leader", int(((fr.tier == "core") & (fr.core_leader == True)).sum())),
             ("  Headline sample (core tier, core leader, clean)", int((fr.h1_headline == 1).sum())),
             panel("Panel B: Comparison sample of ordinary CEO departures, 2005–2023", 2),
             ("S&P 500 CEO departures in the Gentry et al. (2021) data, codes 1–3, 5 and 6", len(co))]
    rows += [(f"  {EXCL[r]}", n) for r, n in co.exclude_reason.value_counts().items()]
    rows += [("Included departures", len(cin)),
             ("  Linked to CRSP", int(cin.event_id.isin(link.event_id).sum())),
             ("Departures with returns", ccar.nunique()),
             ("  Of which forced", int(cin[cin.event_id.isin(ccar)].forced.eq(1).sum()))]
    save("T1", "Table 1", pd.DataFrame(rows, columns=["Step", "Events"]), "Sample Construction",
         "The table traces both samples from the screened lists to the events with abnormal returns. Conduct events "
         "with day 0 on or before 31 December 2025 enter the tests; events dated in 2026 wait for the next CRSP update. "
         "An event needs at least 120 valid returns in the estimation window (trading days −250 to −30). Core leaders "
         "are CEOs, chairs and founders who hold a role; core-tier events involve personal conduct not tied to the "
         "firm's business; clean events have no other firm news within two trading days.")
    return fr


def t2(fr):
    out = []
    for lab, s in [("All first reports", fr), ("Headline sample", fr[fr.h1_headline == 1])]:
        per = pd.cut(s.day0.dt.year, [2004, 2014, 2019, 2025], labels=["2005–14", "2015–19", "2020–25"])
        for var, x in [("Leader role", s.leader_role.map(ROLE)), ("Conduct group", s.conduct_type.map(GROUPS)),
                       ("Severity", s.severity.astype("Int64").astype(str).replace("<NA>", np.nan)),
                       ("Period", per.astype(str)), ("Leader outcome", s.leader_outcome.map(OUTCOME)),
                       ("Clean (no other firm news within ±2 days)", s.clean.map({1: "Yes", 0: "No"})),
                       ("Founder CEO", s.founder_ceo.map({1: "Yes", 0: "No"}))]:
            assert x.notna().sum() >= len(s) - 1, var  # only the one uncoded event may be missing
            vc = x.fillna("Not coded").value_counts().sort_index()
            for k, n in pd.concat([vc.drop("Not coded", errors="ignore"), vc.reindex(["Not coded"]).dropna()]).items():
                out.append((var, k, lab, n))
    d = pd.DataFrame(out, columns=["Variable", "Value", "sample", "n"])
    d = d.pivot_table(index=["Variable", "Value"], columns="sample", values="n", fill_value=0, sort=False).reset_index()
    d.columns.name = None
    key = list(dict.fromkeys((v, k) for v, k, _, _ in out))  # first-seen order, "Not coded" last within each variable
    d = d.set_index(["Variable", "Value"]).loc[key].reset_index()
    rows = []
    for var, g in d.groupby("Variable", sort=False):
        rows.append(panel(var, 3))
        rows += [(f"  {r.Value}", int(r["All first reports"]), int(r["Headline sample"])) for _, r in g.iterrows()]
    t = pd.DataFrame(rows, columns=["Characteristic", "All first reports", "Headline sample"])
    t = t.assign(Characteristic=[_panel_letter(t.Characteristic, i) for i in range(len(t))])
    save("T2", "Table 2", t, "First Reports with Returns, by Characteristic",
         "Counts of first reports of conduct with abnormal returns. Severity is the highest formal status of the conduct "
         "reported as of the event: 1 embarrassing only, 2 breach of company policy, 3 civil allegation or lawsuit, "
         "4 criminal allegation, arrest or charge. Leader outcome is recorded after the fact: Stayed means the leader "
         "still held the role 365 days after the first report, Departed means the story includes the leader's exit, Open means "
         "less than a year of follow-up by the end of 2025, and Outside H4 means the leader had no role to leave or left "
         "before the first report. One first report (an adjacent-tier event) has not been "
         "coded.", align="lrr")


def _panel_letter(col, i):
    """Turn the i-th group heading of T2 into 'Panel X: ...'; indented rows pass through."""
    c = col.iloc[i]
    if c.startswith("  "):
        return c
    k = sum(1 for x in col.iloc[:i] if not x.startswith("  "))
    return f"Panel {chr(65 + k)}: {c}"


def t3():
    h = pd.read_csv(LOGS/"h1_results.csv")
    main = ["headline", "core tier, core leaders, clean or not", "core tier, all roles, clean",
            "adjacent tier, core leaders, clean", "all first reports", "headline without exit_same_day",
            "headline without political", "headline without conduct_unspecified"]
    cols = ["Sample", "Window", "N", "Firms", "Mean (%)", "Median (%)", "Share < 0", "p KP", "p BMP", "p rank", "p sign"]

    def row(r, s, w):
        return [SAMPLE[s], w, r.n, r.firms, pct(r["mean"]), pct(r["median"]), f"{r.share_neg:.2f}", pv(r.p_kp),
                pv(r.p_bmp), pv(r.p_rank), pv(r.p_gsign)]
    rows = []
    for m, pan in [("mm", "Panel A: Market model, CAR[−1, +1]"), ("ff3", "Panel B: Three-factor model, CAR[−1, +1]")]:
        rows.append(panel(pan, len(cols)))
        for s in main:
            rows.append(row(h[(h["sample"] == s) & (h.model == m) & (h.window == "car_m1p1")].iloc[0], s, "[−1, +1]"))
    rows.append(panel("Panel C: Market model, longer windows, headline sample", len(cols)))
    for w, lab in [("car_0p5", "[0, +5]"), ("car_0p20", "[0, +20]"), ("car_p2p20", "[+2, +20]")]:
        rows.append(row(h[(h["sample"] == "headline") & (h.model == "mm") & (h.window == w)].iloc[0], "headline", lab))
    lo = h[h["sample"].str.startswith("headline without ") & ~h["sample"].isin(main) & (h.model == "mm")]
    note = ("Mean and median cumulative abnormal returns (CARs) of first reports of conduct, in percent. The headline "
            "sample (core tier, core leaders, clean) and the Kolari–Pynnönen (KP) test were fixed in advance. KP is "
            "the Boehmer–Musumeci–Poulsen (BMP) test adjusted for cross-correlation; rank is the multi-day Corrado "
            "test; sign is Cowan's generalized sign test. Share < 0 is the fraction of negative CARs. Same-day exits are first reports in which the conduct and the "
            "leader's exit were announced together. "
            f"Leaving out one firm at a time (headline, market model, {len(lo)} firms) moves the mean from "
            f"{pct(lo['mean'].min())}% to {pct(lo['mean'].max())}% and the KP p-value from {lo.p_kp.min():.3f} to "
            f"{lo.p_kp.max():.3f}. " + NOTE_P)
    save("T3", "Table 3", pd.DataFrame(rows, columns=cols), "Price Reaction to First Reports of Conduct (H1)", note,
         align="llrrrrrrrrr", wide=True)


def t3b():  # codebook §8 further robustness, run 2026-12-18 after all results (s50 --extra)
    h = pd.read_csv(LOGS/"h1_extra_results.csv")
    cols = ["Sample", "Dropped", "N", "Firms", "Mean (%)", "Median (%)", "Share < 0", "p KP", "p BMP"]
    rows = []
    for m, pan in [("mm", "Panel A: Market model"), ("ff3", "Panel B: Three-factor model")]:
        rows.append(panel(pan, len(cols)))
        for _, r in h[h.model == m].iterrows():
            base, drop = r["sample"].rsplit(" without ", 1)
            rows.append([SAMPLE[base], DROP[drop], r.n, r.firms, pct(r["mean"]), pct(r["median"]), f"{r.share_neg:.2f}",
                         pv(r.p_kp), pv(r.p_bmp)])
    save("T3b", "Table A1", pd.DataFrame(rows, columns=cols), "Price Reaction to First Reports: Report Time and FOMC Days",
         "CAR[−1, +1] in percent after dropping first reports whose time of day is unknown, those with a scheduled FOMC "
         "decision on day 0, or both. Both checks were listed in the codebook before any return was computed but run "
         "only after all other results were known. Tests as in Table 3. " + NOTE_P, align="llrrrrrrr", wide=True)


def t4_t5(p4):
    a = p4[p4.part == "H2, H3, H6"]
    cols = ["H2 primary (2015-07+)", "H2 primary, year FE", "H2 primary, clean only", "H2 all years, no media share",
            "H2 all years, clean only"]
    heads = ["From July 2015", "Year effects", "Clean only", "All years", "All years, clean"]
    terms = [("severity", "Severity (1–4)"), ("founder_ceo", "Founder CEO"), ("ceo_media_share", "Media share (SD)"),
             ("ln_mktcap", "Log market value")]
    rows = []
    for k, lab in terms:
        cf, pp = [lab], [""]
        for m in cols:
            x = a[a.model == m].set_index("term")
            cf.append(pct(x.loc[k].coef) if k in x.index else "")
            pp.append(f"({pv(x.loc[k].p_wcb)})" if k in x.index else "")
        rows += [cf, pp]
    fx = lambda m: a[a.model == m].iloc[0]
    rows += [["Time effects"] + ["Year" if "year FE" in m else "Period" for m in cols],
             ["Observations"] + [fx(m).n for m in cols], ["Firms"] + [fx(m).firms for m in cols],
             ["R²"] + [f"{fx(m).r2:.2f}" for m in cols]]
    save("T4", "Table 4", pd.DataFrame(rows, columns=["Variable"] + heads),
         "Severity of Conduct and the Price Reaction (H2)",
         "OLS regressions of the market-model CAR[−1, +1] (percentage points) on first reports in the core tier by core "
         "leaders. Column (1) is the primary specification, fixed in advance, on events from July 2015, when media share "
         "becomes available; column (2) replaces period dummies (2005–14, 2015–19, 2020–25) with year fixed effects; "
         "columns (3) and (5) keep clean events only; columns (4) and (5) use all years without media share. Severity "
         "runs from 1 (embarrassing only) to 4 (criminal); Founder CEO is 1 if the leader founded the firm; Media share "
         "is the share of the firm's news coverage naming the leader, standardized within period; Log market value is "
         "measured on day −30. Wild-cluster restricted bootstrap p-values (Webb weights, 9,999 draws, clustered by "
         "firm) in parentheses.", align="lccccc", numbered=True)
    r = a[a.model.str.startswith("R ") & (a.term == "severity")]
    spec = {"without conduct_unspecified": "Without unspecified conduct", "without political": "Without political posts",
            "without exit_same_day": "Without exits announced with the conduct", "FF3 CAR": "Three-factor CARs",
            "without TSLA": "Without Tesla", "extended leaders, role dummies": "Adding extended leaders, role dummies"}
    rows = []
    for per, pan in [("R primary (2015-07+): ", "Panel A: From July 2015 (primary specification)"),
                     ("R all years: ", "Panel B: All years, without media share")]:
        rows.append(panel(pan, 6))
        for _, x in r[r.model.str.startswith(per)].iterrows():
            rows.append([spec[x.model[len(per):]], x.n, x.firms, pct(x.coef), pv(x.p_wcb), pv(x.p_cluster)])
    assert sum(not is_panel(x) for x in rows) == len(r) == 12
    save("T4b", "Table A2", pd.DataFrame(rows, columns=["Specification", "N", "Firms", "Severity (pp)", "p bootstrap",
                                                       "p clustered t"]),
         "Severity Coefficient across Robustness Specifications (H2)",
         "Coefficient on severity from the regressions of Table 4, columns (1) and (4), changed one way at a time. "
         "p bootstrap is the wild-cluster restricted bootstrap (the reported test); p clustered t uses firm clusters "
         "and G − 1 degrees of freedom. Extended leaders are founders without a role, directors, other senior "
         "executives and heads of major units. " + NOTE_P, align="lrrrrr")
    b = a[a.model.isin(["H3 all attention", "H3 without leader pageviews", "H3 raw z", "H6 exploratory (2015-07+)"])
          & a.term.str.contains("_z|news|sev_x")]
    mod = {"H3 all attention": "H3, all three measures (log)", "H3 without leader pageviews": "H3, without leader pageviews (log)",
           "H3 raw z": "H3, all three measures (raw)", "H6 exploratory (2015-07+)": "H6, interactions (exploratory)"}
    term = {"news_z_log": "Abnormal news volume", "wiki_z_firm_log": "Firm pageviews", "wiki_z_leader_log": "Leader pageviews",
            "news_z": "Abnormal news volume", "wiki_z_firm": "Firm pageviews", "wiki_z_leader": "Leader pageviews",
            "sev_x_founder": "Severity × founder CEO", "sev_x_media": "Severity × media share"}
    rows, cur = [], None
    for _, x in b.iterrows():
        if x.model != cur:
            cur = x.model
            rows.append(panel(mod[cur], 5))
        rows.append([f"  {term[x.term]}", x.n, pct(x.coef), pv(x.p_wcb), "" if pd.isna(x.incr_r2) else f"{x.incr_r2:.3f}"])
    rows = _h3_panels(rows)
    save("T5", "Table 5", pd.DataFrame(rows, columns=["Term", "N", "Coefficient (pp)", "p bootstrap", "Added R²"]),
         "Attention (H3) and Leader Centrality (H6)",
         "Panel A regresses the absolute market-model CAR[−1, +1] on the H2 terms plus abnormal attention, from 2015. "
         "Abnormal attention is the mean over days −1 to +1 less the mean over trading days −250 to −30, divided by "
         "the standard deviation over those days, for news articles naming the firm and for Wikipedia pageviews of the "
         "firm's and the leader's articles; the log versions compute the same z-score on log(1 + daily count). Added R² is the gain over the same "
         "model without the attention terms. Panel B adds the two interactions to the primary H2 model of Table 4, "
         "column (1). Wild-cluster restricted bootstrap p-values, clustered by firm. " + NOTE_P, align="lrrrr")


def _h3_panels(rows):
    """Label the T5 model blocks Panel A1-A3 (H3) and B (H6) consistently."""
    out, k = [], 0
    for r in rows:
        if not str(r[0]).startswith("  ") and all(v == "" for v in r[1:]):
            name = r[0]
            if name.startswith("H6"):
                out.append(panel("Panel B: " + name, len(r)))
            else:
                k += 1
                out.append(panel(f"Panel A{k}: " + name, len(r)))
        else:
            out.append(r)
    assert k == 3
    return out


def t6(p4):
    h = p4[p4.part == "H4"]
    sm = {"primary": "Primary", "primary, without exit_same_day": "Primary, without same-day exits",
          "all first reports": "All first reports", "all first reports, without exit_same_day": "All first reports, without same-day exits"}
    cols = ["Leader outcome", "N", "Firms", "CAR[−1, +1]", "Mean CAR[+2, +20]", "Median CAR[+2, +20]",
            "Reversing", "p clustered t", "p bootstrap"]
    note = ("CARs in percent for first reports with a full 20-day post-event window. Primary: core-tier first reports by "
         "core leaders, clean or not; same-day exits are first reports in which the conduct and the leader's exit were "
         "announced together. Leader outcome is recorded after the fact: Stayed (still in the role 365 days "
         "later), Departed (the story includes the leader's exit), Open (under a year of follow-up by the end of 2025) "
         "and Outside H4 (no role to leave, or left before the first report). Reversing is the fraction whose "
         "CAR[+2, +20] has the opposite sign to CAR[−1, +1]. The Stayed minus departed row gives the difference in mean "
         "CAR[+2, +20] in percentage points, from an OLS regression on a stayed dummy; p clustered t tests each mean "
         "(and the difference) with firm clusters; p bootstrap is the wild-cluster restricted bootstrap. " + NOTE_P)
    n_rows = 0
    for m, name, label, title in [("mm", "T6", "Table 6", "Drift after the First Report, by Leader Outcome (H4)"),
                                  ("ff3", "T6b", "Table A3", "Drift after the First Report, Three-Factor Model (H4)")]:
        rows = []
        for k, s in enumerate(sm):
            rows.append(panel(f"Panel {chr(65 + k)}: {sm[s]}", len(cols)))
            for _, r in h[(h.model == m) & (h["sample"] == s)].iterrows():
                rows.append([OUTCOME[r.outcome], r.n, r.firms, pct(r.mean_m1p1), pct(r.mean_p2p20),
                             pct(r.median_p2p20), "" if pd.isna(r.share_opposite) else f"{r.share_opposite:.2f}",
                             pv(r.p_cluster), pv(r.p_wcb)])
                n_rows += 1
        save(name, label, pd.DataFrame(rows, columns=cols), title,
             note if m == "mm" else "As Table 6, with abnormal returns from the Fama–French three-factor model. " + NOTE_P,
             align="lrrrrrrrr", wide=True)
    assert n_rows == len(h)


def t7(p4):
    h = p4[(p4.part == "H5") & (p4.term == "conduct")]
    grp = {"headline (decision 3)": "Headline", "CEO only": "CEO only", "all roles": "All roles"}
    cmp_ = {"all unplanned": "All unplanned", "forced only": "Forced only"}
    est = {"difference in means": "Difference in means", "pooled regression": "Pooled regression"}
    rows = []
    for _, r in h.iterrows():
        e, rest = r.model[3:].split(": ", 1)
        g, c = rest.split(" vs ")
        rows.append([grp[g], cmp_[c], est[e], MODEL[r.y[4:]], r.n, int(r.n_conduct), pct(r.coef), f"{r.se*100:.2f}",
                     pv(r.p_wcb)])
    assert len(rows) == 24
    save("T7", "Table 7", pd.DataFrame(rows, columns=["Conduct group", "Comparison", "Estimator", "Returns", "N",
                                                      "Conduct events", "Difference (pp)", "SE (pp)", "p bootstrap"]),
         "Conduct-Driven Departures versus Ordinary CEO Exits (H5)",
         "Difference in CAR[−1, +1] (percentage points) between departures driven by conduct and ordinary unplanned CEO "
         "departures. Headline: every included departure stage plus every first report in which the conduct and the "
         "CEO's exit were announced together; CEO only and All roles vary the leaders included. All unplanned compares "
         "with every ordinary unplanned departure; Forced only with forced departures. The pooled regression controls "
         "for founder CEO, log market value, a forced dummy (when voluntary exits are included; conduct exits count as "
         "forced) and year dummies. Wild-cluster restricted bootstrap p-values, clustered by firm. " + NOTE_P,
         align="lllllrrrr", wide=True)


def t8(p4):
    h = pd.read_csv(LOGS/"h1_results.csv")
    h1 = h[(h["sample"] == "headline") & (h.model == "mm") & (h.window == "car_m1p1")].iloc[0].p_kp
    a = p4[p4.part == "H2, H3, H6"]
    h2 = a[(a.model == "H2 primary (2015-07+)") & (a.term == "severity")].p_wcb.iloc[0]
    att = a[(a.model == "H3 all attention") & a.term.str.contains("_z")].p_wcb
    h6 = a[(a.model == "H6 exploratory (2015-07+)") & a.term.str.startswith("sev_x")].p_wcb
    assert len(att) == 3 and len(h6) == 2
    h4 = p4[(p4.part == "H4") & (p4.model == "mm") & (p4["sample"] == "primary") & (p4.outcome == "stayed minus departed")].p_wcb.iloc[0]
    h5 = p4[(p4.part == "H5") & (p4.term == "conduct") & (p4.y == "car_mm")
            & (p4.model == "H5 difference in means: headline (decision 3) vs all unplanned")].p_wcb.iloc[0]
    tests = [("H1", "Headline mean CAR[−1, +1], KP test", h1), ("H2", "Severity, primary regression", h2),
             ("H3", "Three attention terms, Bonferroni-combined", min(1, 3*att.min())),
             ("H4", "Stayed minus departed, CAR[+2, +20]", h4),
             ("H5", "Conduct versus all unplanned exits, difference in means", h5),
             ("H6", "Two interactions, Bonferroni-combined", min(1, 2*h6.min()))]
    d = pd.DataFrame(tests, columns=["Hypothesis", "Test", "p"])
    d["p Holm"] = holm(d.p)
    d[["p", "p Holm"]] = d[["p", "p Holm"]].map(pv)
    save("T8", "Table 8", d, "Headline Tests Adjusted for Multiple Testing",
         "One test per hypothesis: the pre-set test of the primary specification. H2 to H6 use the wild-cluster "
         "restricted bootstrap. For H3 and H6, which test several coefficients, the smallest p-value times the number "
         "of coefficients (capped at 1) is the hypothesis's p. p Holm applies the Holm (1979) step-down adjustment "
         "across the six tests. The adjustment was chosen after all results were known; the unadjusted p-values are "
         "the pre-set tests.", align="llrr")


def t9():
    r = pd.read_csv(LOGS/"s_results.csv")
    ver = {"primary": "Primary (pre-set)", "three-factor": "Three-factor CARs", "clean or not": "Clean or not",
           "without FAMILY and VIOLENCE": "Without family and violence events", "CEO only": "CEOs only",
           "without time_known = 0": "Without unknown report times", "without macro_day0 = 1": "Without FOMC days",
           "at most three events per firm": "At most three events per firm",
           "adding extended leaders": "Adding extended leaders"}
    rows = []
    for v, g in r.groupby("variant", sort=False):
        s1, s2, s3 = (g[g.test == k].iloc[0] for k in ("S1", "S2", "S3"))
        rows.append([ver[v], int(s1.n), int(s1.firms), pct(s1["mean"]), pv(s1.p), int(s2.n_conduct), pct(s2.coef), pv(s2.p),
                     int(s3.n_gone), pct(s3.coef), pv(s3.p)])
    p = r[r.variant == "primary"].set_index("test").p_holm
    save("T9", "Table 9", pd.DataFrame(rows, columns=["Version", "Shocks", "Firms", "S1 mean (%)", "S1 p", "Conduct",
                                                      "S2 diff. (pp)", "S2 p", "Gone", "S3 diff. (pp)", "S3 p"]),
         "Personal Shocks to the Leader (S1–S3)",
         "CAR[−1, +1], market model unless noted. Shocks are first disclosures of a core leader's illness, medical "
         "leave or death; the primary sample keeps clean events. S1: mean CAR of shocks (KP test). S2: conduct minus "
         "shock difference in mean CAR, against the headline conduct sample, whose definition follows each change "
         "(Conduct gives its size). S3: difference between shocks where the leader is gone on day 0 (Gone gives their "
         "number) and those where the leader stays. S2 and S3 use the wild-cluster restricted bootstrap, clustered by "
         f"firm. Holm-adjusted p-values for the primary row, fixed in advance: S1 {pv(p['S1'])}, S2 {pv(p['S2'])}, "
         f"S3 {pv(p['S3'])}. " + NOTE_P, align="lrrrrrrrrrr", wide=True)


def f1(ev, co, ext):
    ar = pd.read_parquet(SEALED/"ar_events.parquet")
    car_all = pd.concat([pd.read_parquet(SEALED/f"car_{k}.parquet") for k in ["events", "comparison"]])
    arc = pd.read_parquet(SEALED/"ar_comparison.parquet")
    head = ev[(ev.include == "yes") & (ev.stage == "FIRST_REPORT") & (ev.h1_headline == 1)].event_id
    cin = co[co.include == "yes"]
    groups = [("Conduct first reports (H1 headline)", "Headline conduct first reports", ar, head, "-"),
              ("Forced CEO exits", "Forced CEO exits", arc, cin[cin.forced == 1].event_id, "--"),
              ("Voluntary unplanned CEO exits", "Voluntary unplanned CEO exits", arc, cin[cin.forced == 0].event_id, ":")]
    fig, ax = plt.subplots()
    rows, ends, paths = [], [], {}
    trunc = set(car_all[car_all.truncated_20 == 1].event_id)  # §9: next same-firm event inside [0, +20]
    for lab, legend, a, ids, ls in groups:
        x = a[(a.model == "mm") & (a.phase == "event") & a.event_id.isin(ids)].pivot(index="event_id", columns="rel", values="ar")
        x = x[~x.index.isin(trunc)].dropna()
        cum = x.cumsum(axis=1)
        m, se = cum.mean(), cum.std(ddof=1)/np.sqrt(len(cum))
        line, = ax.plot(m.index, m*100, ls, marker="o", label=f"{legend} (n = {len(cum)})")
        if ls == "-":  # one band only: the headline group's 95% interval
            ax.fill_between(m.index, (m - 1.96*se)*100, (m + 1.96*se)*100, color=line.get_color(), alpha=0.12, lw=0)
        ends.append((m.iloc[-1]*100, line.get_color()))
        paths[lab] = (m, se)
        rows += [(lab, len(cum), int(r), m[r], se[r]) for r in m.index]
    hm, hse = paths["Conduct first reports (H1 headline)"]
    for lab in ["Forced CEO exits", "Voluntary unplanned CEO exits"]:  # the text says both paths stay inside the band
        assert ((paths[lab][0] >= hm - 1.96*hse) & (paths[lab][0] <= hm + 1.96*hse)).all(), lab
    ax.autoscale_view()  # settle the y-limits before placing labels in points
    y_prev, gap = np.inf, 1.2 * 9  # end labels in the line's colour, pushed apart to at least 1.2 lines (points)
    to_pt = lambda y: ax.transData.transform((20, y))[1] * 72 / fig.dpi
    for y, col in sorted(ends, reverse=True):
        y_lab = y if to_pt(y_prev) - to_pt(y) >= gap else ax.transData.inverted().transform(
            (0, (to_pt(y_prev) - gap) * fig.dpi / 72))[1]
        y_prev = y_lab
        ax.annotate(f"{y:+.1f}%".replace("-", "−"), (20, y_lab), xytext=(5, 0), textcoords="offset points",
                    va="center", fontsize=9, color=col)
    ax.axhline(0, color="#B3B3B3", lw=0.8, zorder=0)
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.set_xlabel("Trading days relative to day 0"); ax.set_ylabel("Cumulative abnormal return (%)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17))
    fig.savefig(FIG/f"F1_caar_path.{ext}", dpi=300); plt.close(fig)
    d = pd.DataFrame(rows, columns=["Group", "N", "Day", "CAAR", "SE"])
    d.to_csv(TAB/"F1_data.csv", index=False)


def f2(fr, ext):
    g = fr.assign(year=fr.day0.dt.year, group=fr.conduct_type.map(GROUPS).fillna("Not coded"))
    order = ["Viral incident", "Policy violation", "Relationship", "Harassment", "Crime or substance", "Not coded"]
    assert set(g.group) <= set(order), set(g.group) - set(order)
    t = g.pivot_table(index="year", columns="group", values="event_id", aggfunc="count", fill_value=0)
    t = t.reindex(range(2005, 2026), fill_value=0)[[o for o in order if o in t.columns]]
    fig, ax = plt.subplots()
    bottom = np.zeros(len(t))
    for col in t.columns:
        kw = {"color": "#BFBFBF"} if col == "Not coded" else {}
        ax.bar(t.index, t[col], bottom=bottom, width=0.75, label=col, edgecolor="white", linewidth=0.6, **kw)
        bottom += t[col].values
    ax.set_ylabel("First reports"); ax.set_xticks(range(2005, 2026, 4))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    fig.savefig(FIG/f"F2_events_per_year.{ext}", dpi=300); plt.close(fig)
    t.reset_index().to_csv(TAB/"F2_data.csv", index=False)
    assert t.values.sum() == len(fr)


if __name__ == "__main__":
    TAB.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True)
    ev, car, co = load()
    p4 = pd.read_csv(LOGS/"phase4_results.csv")
    fr = t1(ev, car, co)
    t2(fr); t3(); t3b(); t4_t5(p4); t6(p4); t7(p4); t8(p4); t9()
    for ext, font, math in FONTS:
        with plt.rc_context({"font.serif": [font], "mathtext.fontset": math}):
            f1(ev, co, ext); f2(fr, ext)
    print("\n\n".join((TAB/f"{n}.md").read_text() for n in ["T1", "T2", "T5", "T8"]))
