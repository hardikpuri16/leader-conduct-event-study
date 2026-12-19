"""Step 5.3: check the numbers in paper/draft.md against their source files (PHASE5_PLAN 5.3). Main .venv.

Each check recomputes a value from a data, code or result file, formats it the way the draft writes it, and requires
that exact text in the draft. Prints every failure; exits 1 if any. Only sections written so far are covered; add
checks with each new section. Facts that live only in logs/run_notes.md are checked against that file's text.
Usage (from src/): ../.venv/bin/python s60_check_draft.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D, LOGS, CODING = ROOT/"data", ROOT/"logs", ROOT/"coding"
draft = (ROOT/"paper"/"draft.md").read_text()
fails, n_ok = [], 0


def need(text, why):
    global n_ok
    if text in draft:
        n_ok += 1
    else:
        fails.append(f"{why}: expected '{text}'")


def k2(x):  # kappa to two decimals, as written in the draft
    return f"{x:.2f}"


# --- 3.2 discovery ---
cand = pd.read_csv(D/"interim"/"candidates_merged.csv")
ev = pd.read_csv(D/"event_list_locked.csv", parse_dates=["day0"])
inc = ev[ev.include == "yes"]
routes = ["disc_D1", "disc_D2", "disc_D3", "disc_D5"]
m = inc.merge(cand[["case_id"] + routes].drop_duplicates("case_id"), on="case_id", how="left")
r = m[routes].fillna(0).astype(int)
need(f"produced {len(cand)} candidate cases", "candidates")
need(f"Of the {len(inc)} events finally included, D2 found {r.disc_D2.sum()}, D5 {r.disc_D5.sum()}, D3 "
     f"{r.disc_D3.sum()} and D1 {r.disc_D1.sum()}", "routes")
only5 = ((r.disc_D5 == 1) & (r[["disc_D1", "disc_D2", "disc_D3"]].sum(axis=1) == 0)).sum()
need(f"{['Zero','One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten','Eleven','Twelve','Thirteen','Fourteen','Fifteen'][only5]} were found only by recall", "D5 only")
none = (r.sum(axis=1) == 0).sum()
need(f"{['Zero','One','Two','Three','Four','Five'][none]} have no route flag", "no route")
nr = m[r.sum(axis=1) == 0]
assert (nr.ticker == "TSLA").all() and (nr.stage == "FIRST_REPORT").sum() == 3 and (nr.stage == "ESCALATION").sum() == 1

# --- 3.3 list ---
need(f"The locked event list has {len(ev)} screened events. Of these, {len(inc)} are included, from {inc.case_id.nunique()} "
     f"stories at {inc.ticker.nunique()} firms.", "list")
x = ev[ev.include == "no"].exclude_reason.value_counts()
need(f"Of the {len(ev) - len(inc)} excluded, {x['status out_first_pass'] + x['status out_user']} were ruled out of scope "
     f"at screening ({x['status out_first_pass']} by the scope rules, {x['status out_user']} borderline cases by "
     f"my own decision), {x['status out_not_member']} involve firms", "exclusions")
need(f"{x['fails the two-source rule (rule 5)']} fail the two-source rule, and "
     f"{x['status out_split'] + x['status out_withdrawn']} were split or withdrawn", "exclusions 2")
need(f"Three events fail this rule and are dropped", "two-source") if x["fails the two-source rule (rule 5)"] == 3 else fails.append("two-source count")
s = inc.stage.value_counts()
need(f"{s.FIRST_REPORT} are first reports, {s.ESCALATION} escalations, {s.OUTCOME_DEPART} departures of the leader, "
     f"{s.INVESTIGATION} investigations, {s.LEGAL} legal steps and {s.OUTCOME_STAY} outcome", "stages")
t = inc.tier.value_counts()
need(f"{t.core} are core and {t.adjacent} adjacent", "tiers")
h1 = pd.read_csv(LOGS/"h1_results.csv")
hh = h1[(h1["sample"] == "headline") & (h1.model == "mm") & (h1.window == "car_m1p1")].iloc[0]
need(f"It contains {hh.n} events at {hh.firms} firms", "headline")
car = pd.read_parquet(D/"sealed"/"car_events.parquet")
fr = inc[(inc.stage == "FIRST_REPORT") & inc.event_id.isin(car.event_id)]
need(f"describes the {len(fr)} first reports with returns", "T2 n")

# --- 3.5 coding ---
ag = pd.read_csv(CODING/"agreement"/"agreement.csv")
a = ag[(ag.comparison == "coder1_vs_coder2") & (ag.subset == "all")].set_index("field")
need(f"coded all {a.loc['conduct_type', 'n']} packets", "packets")
need(f"{k2(a.loc['conduct_type','kappa'])} for conduct type", "k type")
need(f"{k2(a.loc['severity','kappa'])} for severity ({k2(a.loc['severity','kappa_weighted'])} quadratic-weighted)", "k sev")
need(f"{k2(a.loc['firm_response','kappa'])} for firm response", "k resp")
need(f"{k2(a.loc['credibility','kappa'])} for credibility", "k cred")
st = ag[ag.comparison == "coder2_run1_vs_run2"].kappa
need(f"κ between {k2(st.min())} and {k2(st.max())}", "stability")
rs = ag[(ag.comparison == "coder1_vs_coder2") & (ag.field == "conduct_type")].set_index("subset")
n_rec = ag[(ag.comparison == "coder1_vs_coder2") & (ag.subset == "recognised") & (ag.field == "conduct_type")].n.iloc[0]
need(f"for {round(100*n_rec/a.loc['conduct_type','n'])}% of packets", "recognition")
need(f"(κ for conduct type {k2(rs.loc['recognised','kappa'])} vs {k2(rs.loc['not_recognised','kappa'])})", "rec kappa")
adj = pd.read_csv(CODING/"agreement"/"adjudication.csv")
c1 = (adj.final.astype(str) == adj.coder1.astype(str)).sum(); c2 = (adj.final.astype(str) == adj.coder2_run1.astype(str)).sum()
j = adj.reason.str.startswith("judgement")
assert (adj[j].final.astype(str) == adj[j].coder1.astype(str)).all()
need(f"Of the {len(adj)} disagreements, {c1} ended at coder 1's code and {c2} at coder 2's", "adjudication")
need(f"{['Zero','One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten'][j.sum()]} of the {c1} were not settled", "judgement")

# --- 3.6 variables ---
ms = pd.read_csv(D/"interim"/"media_share.csv")
need(f"{ms.ceo_media_share.notna().sum()} of {len(ms)} events from July 2015 have a value", "media share")
att = pd.read_csv(D/"interim"/"attention.csv")
need(f"(up to {att.wiki_z_leader.max():.0f})", "leader z max")
lv = pd.read_csv(D/"interim"/"leader_vars.csv")
o = lv.groupby("case_id").leader_outcome.first().value_counts()
assert lv.groupby("case_id").leader_outcome.nunique().eq(1).all()
need(f"Of the {lv.case_id.nunique()} stories, {o.stayed} stayed, {o.departed} departed, {o.open} are open and "
     f"{o.out_of_h4} are kept out of H4", "outcomes")

# --- 3.7 comparison ---
co = pd.read_csv(D/"comparison_list_locked.csv"); ci = co[co.include == "yes"]
need(f"starts from the {len(co)} departures", "comp start")
need(f"Every case the rules could not settle ({len(pd.read_csv(D/'interim'/'comparison_check.csv'))} rows)", "check rows")
xc = co.exclude_reason.value_counts()
need(f"{xc['hand: takeover']} exits under a pending takeover", "takeover")
need(f"{xc['hand: interim']} interim or returning CEOs", "interim")
need(f"{xc['hand: data error']} data error", "data error")
need(f"keeps {len(ci)} departures at {ci.gvkey.nunique()} firms: {int(ci.forced.eq(1).sum())} forced and "
     f"{int(ci.forced.eq(0).sum())} voluntary", "comp kept")
need(f"planned or of unknown timing ({xc['planned or unknown']}), outside 2005–2023 ({xc['outside 2005-2023']}), "
     f"excluded by the hand check ({xc.filter(like='hand:').sum()}) or already in the conduct sample "
     f"({xc['in conduct sample']})", "comp dropped")
cc = pd.read_parquet(D/"sealed"/"car_comparison.parquet")
need(f"For comparison events, {cc.event_id.nunique()} of the {len(ci)} have returns", "comp returns")

# --- 3.8 returns ---
pre = inc[inc.day0 <= "2025-12-31"]
need(f"Two of the {len(pre)} included events dated before 2026", "pre-2026") if len(pre) - car.event_id.nunique() == 2 else fails.append("rule-6 drops")
need(f"leaves {car.event_id.nunique()} events with returns, {len(fr)} of them first reports", "returns")
need(f"Eleven events dated in 2026", "pending") if (inc.day0 > "2025-12-31").sum() == 11 else fails.append("2026 count")

# --- 4.2 placebo ---
pl = pd.read_csv(LOGS/"s49_placebo_validation.csv")
p0 = pl[(pl.sample_size == "h1_headline") & (pl.model == "mm") & (pl.window == "car_m1p1") & (pl.shock == 0)].set_index("test").reject_5pct
need(f"{p0.patell*100:.1f}% for Patell, {p0.bmp*100:.1f}% for BMP, {p0.kp*100:.1f}% for KP, {p0['rank']*100:.1f}% for "
     f"the rank test and {p0.gsign*100:.1f}% for the sign test", "placebo size")
p2 = pl[(pl.sample_size == "h1_headline") & (pl.model == "mm") & (pl.window == "car_m1p1") & (pl.shock == -0.02)
        & pl.test.isin(["patell", "bmp", "kp", "rank", "gsign"])].reject_5pct
need(f"detected {p2.min()*100:.0f}–{p2.max()*100:.0f}% of the time", "placebo power")

# --- 4.3 regressions ---
p4 = pd.read_csv(LOGS/"phase4_results.csv")
g = lambda mdl: p4[p4.model == mdl].iloc[0]
need(f"the {g('H2 primary (2015-07+)').n} events from then on", "primary n")
need(f"uses all years ({g('H2 all years, no media share').n} events)", "all years n")
need(f"Tesla, which has {g('H2 primary (2015-07+)').n - g('R primary (2015-07+): without TSLA').n} of the {g('H2 primary (2015-07+)').n} events", "TSLA")
need(f"only {g('H2 primary (2015-07+)').firms} firm clusters", "clusters")
sv = pd.read_csv(LOGS/"s53_validation.csv"); s0 = sv[sv.severity_effect == 0]
ot, me = s0[s0.term != "ceo_media_share"], s0[s0.term == "ceo_media_share"]
pc = lambda v: f"{v*100:.1f}"
need(f"rejected {pc(ot.rej_cluster_t.min())}–{pc(ot.rej_cluster_t.max())}% of the time for every slope except media share, "
     f"and {pc(me.rej_cluster_t.min())}–{pc(me.rej_cluster_t.max())}% for media share", "cluster size")
need(f"rejected {pc(ot.rej_wcb.min())}–{pc(ot.rej_wcb.max())}% of the time, and {pc(me.rej_wcb.min())}–"
     f"{pc(me.rej_wcb.max())}% for media share", "wcb size")

# --- 4.5 H5 ---
h5 = p4[(p4.part == "H5") & (p4.term == "conduct") & (p4.y == "car_mm")]
nc = lambda k: int(h5[h5.model.str.contains(k)].n_conduct.iloc[0])
need(f"{nc('headline')} events with returns", "H5 headline")
need(f"CEO only ({nc('CEO only')}) and all roles ({nc('all roles')})", "H5 variants")
need(f"all {cc.event_id.nunique()} unplanned ordinary departures", "H5 comparison")
forced_car = int(ci[ci.event_id.isin(cc.event_id)].forced.eq(1).sum())
need(f"the {forced_car} forced departures alone", "H5 forced")
notes = (LOGS/"run_notes.md").read_text()
assert "wcb 0.050\n  (difference) / 0.055 (pooled)" in notes  # H5 size check, 2026-12-17 run notes
need("rejected 5.0–5.5% of the time at the 5% level", "H5 size")

# --- 5-6 results and robustness ---
def sg(x, d=2):  # signed number as the draft writes it: −0.62 / +0.06
    return f"{x:+.{d}f}".replace("-", "−")


def ng(x, d=2):  # negative numbers keep the sign, positives none: −0.62 / 0.43
    return f"{x:.{d}f}".replace("-", "−")


def p3(p):
    return f"{p:.3f}"


H = lambda smp, mdl="mm", w="car_m1p1": h1[(h1["sample"] == smp) & (h1.model == mdl) & (h1.window == w)].iloc[0]
per = fr.day0.dt.year
grp = fr.merge(pd.read_csv(CODING/"packet_key.csv")[["packet_id", "event_id"]], on="event_id", how="left").merge(
    pd.read_csv(CODING/"coded_final.csv")[["packet_id", "conduct_type", "severity"]], on="packet_id", how="left")
need(f"Only {(per <= 2014).sum()} of the {len(fr)} first reports with returns fall in 2005–14, against "
     f"{per.between(2015, 2019).sum()} in 2015–19 and {(per >= 2020).sum()} in 2020–25", "periods")
ct = grp.conduct_type.value_counts()
need(f"Viral incidents are the largest group ({ct.VIRAL}), followed by policy breaches ({ct.POLICY}) and relationships "
     f"({ct.REL + ct.AFFAIR})", "groups")
sv_ = grp.severity.value_counts()
need(f"{sv_[1]} have severity 1 and {sv_[2]} severity 2, while only {sv_[3]} reach a civil allegation and {sv_[4]} a "
     f"criminal one", "severity dist")
need(f"only {sv_[3] + sv_[4]} first reports reach severity 3 or 4", "sev 3-4")
gh = grp[grp.h1_headline == 1]
need(f"Of its {len(gh)} events, {gh.severity.isin([1, 2]).sum()} are severity 1 or 2. The leader is coded as the CEO in "
     f"{(gh.leader_role == 'ceo').sum()} and as a founder holding a role in {(gh.leader_role == 'founder_in_role').sum()}", "headline mix")
r = H("headline")
need(f"the mean CAR[−1, +1] is {ng(r['mean']*100)}% and the median {ng(r['median']*100)}%, with "
     f"{r.share_neg*100:.0f}% of events negative", "H1 mean")
need(f"Kolari–Pynnönen test gives p = {p3(r.p_kp)} (BMP p = {p3(r.p_bmp)})", "H1 p")
r = H("headline", "ff3")
need(f"three-factor version gives a mean of {ng(r['mean']*100)}% (p = {p3(r.p_kp)})", "H1 ff3")
need(f"Three-factor returns give a mean of {ng(r['mean']*100)}% (p = {p3(r.p_kp)})", "rob ff3")
for smp, txt in [("core tier, core leaders, clean or not", "clean or not, fall by"), ("core tier, all roles, clean", "clean only, by"),
                 ("all first reports", "all first reports by")]:
    r = H(smp); assert r["mean"] < 0
    need(f"{txt} {abs(r['mean'])*100:.2f}% (n = {r.n}, {'KP ' if 'fall' in txt else ''}p = {p3(r.p_kp)})", smp)
need(f"the {ng(H('core tier, core leaders, clean or not')['mean']*100)}% of the broader sample", "broad mean again")
r = H("adjacent tier, core leaders, clean")
need(f"the largest mean, {ng(r['mean']*100)}% (n = {r.n}, p = {p3(r.p_kp)})", "adjacent")
need(f"a median of only {ng(r['median']*100)}%", "adjacent median")
r = H("headline without conduct_unspecified"); hh_ = H("headline")
need(f"Dropping the {['','','','','','','','','','nine'][hh_.n - r.n]} events where the conduct was never described takes the mean to "
     f"{ng(r['mean']*100)}% (p = {p3(r.p_kp)})", "unspecified")
lo = h1[h1["sample"].str.startswith("headline without ") & (h1.model == "mm") & (h1["sample"].str.len() < 25)
        & ~h1["sample"].isin(["headline without political"])]
need(f"between {ng(lo['mean'].min()*100)}% and {ng(lo['mean'].max()*100)}%, and the KP p-value between "
     f"{p3(lo.p_kp.min())} and {p3(lo.p_kp.max())}", "LOFO")
a5, a20 = H("headline", w="car_0p5"), H("headline", w="car_0p20")
need(f"{ng(a5['mean']*100)}% for [0, +5] and {ng(a20['mean']*100)}% for [0, +20], neither significant "
     f"(p = {p3(a5.p_kp)} and {p3(a20.p_kp)})", "long windows")
for smp, txt in [("headline without exit_same_day", "announced together gives"), ("headline without political", "political posts gives")]:
    r = H(smp)
    need(f"{txt} {ng(r['mean']*100)}% (p = {p3(r.p_kp)})", smp)
assert H("headline, max 3 earliest per firm").n == hh_.n
for smp, txt in [("core tier, core leaders, clean or not", "core tier, core leaders, clean or not"), ("all first reports", "all first reports")]:
    r = H(smp, "ff3")
    need(f"{txt} {ng(r['mean']*100)}%, p = {p3(r.p_kp)}", smp + " ff3")

c = lambda mdl, term: p4[(p4.model == mdl) & (p4.term == term)].iloc[0]
r = c("H2 primary (2015-07+)", "severity")
need(f"lowers CAR[−1, +1] by {abs(r.coef)*100:.2f} percentage points (pp; bootstrap p = {p3(r.p_wcb)})", "H2 sev")
for mdl, txt in [("H2 primary, year FE", "with year fixed effects"), ("R primary (2015-07+): FF3 CAR", "with three-factor CARs"),
                 ("H2 all years, no media share", "over all years without media share")]:
    r = c(mdl, "severity")
    need(f"{txt} ({ng(r.coef*100)}, p = {p3(r.p_wcb)})", mdl)
r, r2 = c("H2 primary, clean only", "severity"), c("H2 all years, clean only", "severity")
need(f"({ng(r.coef*100)}, p = {p3(r.p_wcb)}, n = {r.n}; all years {ng(r2.coef*100)}, p = {p3(r2.p_wcb)}, n = {r2.n})", "clean H2")
r = c("H2 primary (2015-07+)", "ln_mktcap")
need(f"{ng(r.coef*100)} pp per log unit of market value (p = {p3(r.p_wcb)})", "mktcap")
r, r2 = c("H2 primary (2015-07+)", "ceo_media_share"), c("R primary (2015-07+): without TSLA", "ceo_media_share")
need(f"({ng(r.coef*100)} pp per standard deviation, p = {p3(r.p_wcb)})", "media")
need(f"falls to {ng(r2.coef*100)} (p = {p3(r2.p_wcb)})", "media no TSLA")
r = c("H2 primary (2015-07+)", "founder_ceo")
need(f"({sg(r.coef*100)}, p = {p3(r.p_wcb)})", "founder")
rob = p4[p4.model.str.startswith("R ") & (p4.term == "severity")]
ext = rob.model.str.contains("extended")
r15, rall = rob[~ext & rob.model.str.contains("2015")], rob[~ext & rob.model.str.startswith("R all")]
need(f"twelve robustness models. All twelve are negative, from {ng(rob.coef.max()*100)} to {ng(rob.coef.min()*100)} pp", "rob range") \
    if len(rob) == 12 and (rob.coef < 0).all() else fails.append("rob count/sign")
need(f"gives {ng(r15.coef.max()*100)} to {ng(r15.coef.min()*100)} pp (p {p3(r15.p_wcb.min())}–{p3(r15.p_wcb.max())})", "rob 2015")
need(f"give {ng(rall.coef.max()*100)} to {ng(rall.coef.min()*100)} pp (p {p3(rall.p_wcb.min())}–{p3(rall.p_wcb.max())})", "rob all")
e15, eall = rob[ext & rob.model.str.contains("2015")].iloc[0], rob[ext & rob.model.str.startswith("R all")].iloc[0]
need(f"gives {ng(e15.coef*100)} pp (p = {p3(e15.p_wcb)}) from July 2015 and {ng(eall.coef*100)} pp (p = {p3(eall.p_wcb)})", "rob ext")
assert (rob[~ext].p_wcb > 0.05).all() and e15.p_wcb < 0.05 and eall.p_wcb > 0.05

h3 = p4[p4.model == "H3 all attention"].set_index("term")
need(f"({h3.n.iloc[0]} events at {h3.firms.iloc[0]} firms, from 2015)", "H3 n")
need(f"abnormal news volume has a coefficient of {sg(h3.loc['news_z_log'].coef*100)} pp per unit of log z (p = "
     f"{p3(h3.loc['news_z_log'].p_wcb)})", "H3 news")
need(f"firm pageviews (p = {p3(h3.loc['wiki_z_firm_log'].p_wcb)})", "H3 firm")
need(f"leader pageviews (p = {p3(h3.loc['wiki_z_leader_log'].p_wcb)})", "H3 leader")
assert (h3.loc[["news_z_log", "wiki_z_firm_log", "wiki_z_leader_log"]].p_wcb > 0.05).all()  # "none is significant"
i2 = lambda mdl: p4[p4.model == mdl].incr_r2.dropna().iloc[0]
need(f"Together they add {i2('H3 all attention'):.3f} to R²", "H3 r2")
need(f"Without leader pageviews ({p4[p4.model == 'H3 without leader pageviews'].n.iloc[0]} events) they add "
     f"{i2('H3 without leader pageviews'):.3f}, and with raw rather than log z-scores {i2('H3 raw z'):.3f}", "H3 r2 alt")

h4 = p4[p4.part == "H4"]
q = lambda smp, out, mdl="mm": h4[(h4["sample"] == smp) & (h4.outcome == out) & (h4.model == mdl)].iloc[0]
s_, d_, k_ = q("primary", "stayed"), q("primary", "departed"), q("primary", "stayed minus departed")
need(f"When the leader stayed ({s_.n} events), CAR[+2, +20] averaged {ng(s_.mean_p2p20*100)}% (median {ng(s_.median_p2p20*100)}%)", "H4 stayed")
need(f"when the leader departed ({d_.n} events), it averaged {ng(d_.mean_p2p20*100)}% (median {sg(d_.median_p2p20*100)}%)", "H4 departed")
need(f"stayed minus departed, is {ng(k_.mean_p2p20*100)} pp (p = {p3(k_.p_wcb)})", "H4 diff")
k2_ = q("all first reports", "stayed minus departed")
need(f"({ng(k2_.mean_p2p20*100)} pp, p = {p3(k2_.p_wcb)})", "H4 all")
need(f"opposite direction ({s_.share_opposite*100:.0f}%)", "H4 share")
for (smp, mdl), txt in [(("primary", "ff3"), "with three-factor returns"),
                        (("primary, without exit_same_day", "mm"), "without exits announced with the conduct"),
                        (("all first reports, without exit_same_day", "mm"), "over all first reports without those exits")]:
    r = q(smp, "stayed minus departed", mdl); assert r.p_wcb > 0.05
    need(f"{ng(r.mean_p2p20*100)} pp (p = {p3(r.p_wcb)}) {txt}", txt)

hx = p4[(p4.part == "H5") & (p4.term == "conduct")]
z = lambda k, y="car_mm": hx[hx.model.str.contains(k, regex=False) & (hx.y == y)].iloc[0]
r = z("difference in means: headline (decision 3) vs all unplanned")
need(f"is {abs(r.coef)*100:.2f} pp below that of ordinary ones (p = {p3(r.p_wcb)})", "H5 diff")
lo95, hi95 = (r.coef - 1.96*r.se)*100, (r.coef + 1.96*r.se)*100
need(f"With a standard error of {r.se*100:.2f} pp, a 95% interval for the headline difference runs from about "
     f"{ng(lo95)} to {sg(hi95)} pp", "H5 CI")
r = z("pooled regression: headline (decision 3) vs all unplanned")
need(f"the gap is {ng(r.coef*100)} pp (p = {p3(r.p_wcb)})", "H5 pooled")
r = z("difference in means: headline (decision 3) vs forced only")
need(f"Against forced exits alone it is {ng(r.coef*100)} pp (p = {p3(r.p_wcb)})", "H5 forced")
need(f"Across all {len(hx)} specifications", "H5 n specs")
need(f"lies between {ng(hx.coef.min()*100)} and {sg(hx.coef.max()*100)} pp, and no p-value is below {hx.p_wcb.min():.2f}", "H5 range")
f1d = pd.read_csv(ROOT/"paper"/"tables"/"F1_data.csv"); e20 = f1d[f1d.Day == 20].set_index("Group")
need(f"At day +20 the conduct events stand at {ng(e20.loc['Conduct first reports (H1 headline)', 'CAAR']*100)}%, against "
     f"{ng(e20.loc['Forced CEO exits', 'CAAR']*100)}% for forced and {ng(e20.loc['Voluntary unplanned CEO exits', 'CAAR']*100)}% "
     f"for voluntary exits", "F1 day 20")
nn = e20.N
need(f"(n = {nn['Conduct first reports (H1 headline)']}, after dropping", "F1 n conduct")
need(f"forced (n = {nn['Forced CEO exits']}) and voluntary (n = {nn['Voluntary unplanned CEO exits']})", "F1 n comp")
h6 = p4[p4.model == "H6 exploratory (2015-07+)"].set_index("term")
need(f"the interaction with founder CEO is {ng(h6.loc['sev_x_founder'].coef*100)} pp (p = {p3(h6.loc['sev_x_founder'].p_wcb)})", "H6 founder")
need(f"the interaction with media share {sg(h6.loc['sev_x_media'].coef*100)} pp (p = {p3(h6.loc['sev_x_media'].p_wcb)})", "H6 media")
t8 = pd.read_csv(ROOT/"paper"/"tables"/"T8.csv")
need(f"the smallest adjusted p-value is {t8['p Holm'].astype(float).min():.3f}", "Holm")

# --- 7 limits ---
import math
import numpy as np


def t_p(x, df):  # two-sided Student t p-value, as s49_tests.t_p (scipy is not installed; s49 import loads prices)
    g = np.linspace(0, abs(x), 20001)
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)
    return max(0.0, 1 - 2 * np.trapezoid(c * (1 + g * g / df) ** (-(df + 1) / 2), g))


r = H("headline")
lo_, hi_ = 1.0, 4.0
for _ in range(60):  # bisection for the 97.5% t quantile with G - 1 df
    mid = (lo_ + hi_) / 2
    lo_, hi_ = (mid, hi_) if t_p(mid, r.firms - 1) > 0.05 else (lo_, mid)
se_ = r["mean"] / r.t_cluster
need(f"interval for the headline mean runs from {ng((r['mean'] - lo_*se_)*100)}% to {sg((r['mean'] + lo_*se_)*100)}%", "H1 CI")
need(f"The headline sample has {r.n} events at {r.firms} firms, and the primary regression "
     f"{g('H2 primary (2015-07+)').n} events at {g('H2 primary (2015-07+)').firms} firms", "limits n")
pw = sv[(sv.severity_effect == -0.015) & (sv.term == "severity")].set_index("model").rej_wcb
need(f"a true effect of −1.5 pp per severity level would be detected by the bootstrap only "
     f"{pw['H2 primary (2015-07+)']*100:.1f}% of the time in the primary model, and "
     f"{pw['H2 all years, no media share']*100:.1f}% over all years", "power")
need(f"Tesla supplies {g('H2 primary (2015-07+)').n - g('R primary (2015-07+): without TSLA').n} of the "
     f"{g('H2 primary (2015-07+)').n} events", "TSLA 2")
need(f"between {ng(lo['mean'].min()*100)}% and {ng(lo['mean'].max()*100)}%", "LOFO 2")
need(f"with {g('H2 primary (2015-07+)').firms} clusters", "clusters 2")
nsev = ((p4.term == "severity") & p4.model.str.match("H2|R ")).sum()
need(f"report {nsev} estimates of the severity coefficient", "n severity")
need(f"treat the other {nsev - 1} as", "n severity 2")
pre15 = m[(m.event_id.isin(fr.event_id)) & (m.day0.dt.year < 2015)]
assert pre15[["disc_D2"]].fillna(0).sum().iloc[0] == 0  # the news route starts in 2015
need(f"The {len(pre15)} first reports before 2015", "pre-2015")
need(f"in 55% of packets", "recognition 2")
need(f"(κ = {k2(a.loc['credibility','kappa'])})", "cred 2")
need(f"In {(fr.time_known == 0).sum()} of the {len(fr)} first reports ({(fr[fr.h1_headline == 1].time_known == 0).sum()} of "
     f"the {(fr.h1_headline == 1).sum()} headline events)", "time unknown")
need(f"FOMC decision on day 0 ({int(fr.macro_day0.fillna(0).sum())} first reports, "
     f"{int(fr[fr.h1_headline == 1].macro_day0.fillna(0).sum())} in the headline sample)", "macro")
assert not h1["sample"].str.contains("time|macro").any()  # pre-set results file untouched by the §8 checks
hx8 = pd.read_csv(LOGS/"h1_extra_results.csv")
E = lambda smp, mdl="mm": hx8[(hx8["sample"] == smp) & (hx8.model == mdl)].iloc[0]
for smp, txt in [("headline without time_known = 0", "whose time of day is unknown, the headline mean is"),
                 ("headline without macro_day0 = 1", "FOMC decision on day 0, the headline mean is")]:
    r = E(smp)
    need(f"{txt} {ng(r['mean']*100)}% (n = {r.n}, p = {p3(r.p_kp)})", smp)
r = E("headline without either")
need(f"Dropping both gives {ng(r['mean']*100)}% (n = {r.n}, p = {p3(r.p_kp)})", "both")
assert (hx8[~hx8["sample"].str.startswith("headline")].p_kp < 0.05).all() and (hx8["mean"] < 0).all()
r = E("all first reports without time_known = 0")
assert r.p_kp < 0.001
need(f"grows to {ng(r['mean']*100)}% (n = {r.n}, p < 0.001)", "all FR no time")
need(f"({(ci.age >= 60).sum()} of {len(ci)})", "age 60")
need(f"pushed out ({int(ci[ci.age >= 60].forced.sum())} of them)", "forced 60+")
need(f"{['Zero','One','Two','Three','Four','Five'][ci.hand_note.fillna('').str.contains('inferred day').sum()]} announcement dates were inferred", "inferred")
need(f"cuts the full H3 model to {h3.n.iloc[0]} events at {h3.firms.iloc[0]} firms", "H3 n 2")

# --- 1-2 introduction and background ---
need(f"The final sample has {len(fr)} first reports of conduct with returns. A comparison sample of "
     f"{cc.event_id.nunique()} ordinary", "intro samples")
r = H("headline")
need(f"In the {r.n} events that are cleanest by design", "intro headline n")
need(f"is {ng(r['mean']*100)}%, with p = {p3(r.p_kp)}", "intro H1")
br = [H(s_)["mean"]*100 for s_ in ["core tier, core leaders, clean or not", "core tier, all roles, clean", "all first reports"]]
assert all(H(s_).p_kp < 0.05 for s_ in ["core tier, core leaders, clean or not", "core tier, all roles, clean", "all first reports"])
need(f"significant falls of about {abs(max(br)):.1f}% to {abs(min(br)):.1f}%", "intro broad")
r = c("H2 primary (2015-07+)", "severity")
need(f"about {abs(r.coef)*100:.2f} percentage points per step on a four-level scale. This is only borderline significant "
     f"(p = {p3(r.p_wcb)})", "intro H2")
r = z("difference in means: headline (decision 3) vs all unplanned")
need(f"the difference is {ng(r.coef*100)} percentage points, with a 95% interval of about "
     f"{ng((r.coef - 1.96*r.se)*100, 1)} to {sg((r.coef + 1.96*r.se)*100, 1)} points", "intro H5")
assert (t8["p Holm"].astype(float) > 0.05).all()
need("After a Holm adjustment across the six headline tests, none is significant", "intro Holm")
assert (ev[ev.include == "yes"].stage == "OUTCOME_STAY").sum() == 1
need("outcomes in the leader's favor are too few to analyze", "intro stay")

# --- abstract ---
r = H("headline")
need(f"I hand-collect {len(fr)} first reports of conduct by leaders of S&P 500 firms from "
     f"{fr.day0.dt.year.min()} to {fr.day0.dt.year.max()}", "abs sample")
assert r.p_kp > 0.05
need(f"In the {r.n} cleanest events, the mean three-day abnormal return is {ng(r['mean']*100)}% and statistically "
     f"indistinguishable from zero", "abs H1")
need(f"Broader samples fall by about {abs(max(br)):.1f}% to {abs(min(br)):.1f}%", "abs broad")
assert c("H2 primary, clean only", "severity").p_wcb > 0.05  # abstract: severity matters only outside clean events
need(f"the {cc.event_id.nunique()} ordinary unplanned CEO exits", "abs comparison")

# --- Phase 6: personal shocks (sections 2.3, 3.9, 4.7, 5.9, 6, 7, abstract, intro) ---
sr, se_ = pd.read_csv(LOGS/"s_results.csv"), pd.read_csv(LOGS/"s_exploratory.csv")
S = lambda v, t_: sr[(sr.variant == v) & (sr.test == t_)].iloc[0]
pw = pd.read_csv(LOGS/"s_power.csv").set_index("delta").reject_5pct
spl = pd.read_csv(LOGS/"s49_placebo_validation_shock.csv")
spl = spl[(spl.model == "mm") & (spl.window == "car_m1p1") & (spl.test == "kp")].set_index("shock").reject_5pct
lk = pd.read_csv(D/"shock_list_locked.csv"); pf = pd.read_csv(D/"interim/p_flags.csv")
fdk = lk[lk.stage == "FIRST_DISCLOSURE"]; hd = fdk.merge(pf[["cand_id", "clean"]], on="cand_id").query("core == 1 and clean == 1")
s1, s2_, s3_ = S("primary", "S1"), S("primary", "S2"), S("primary", "S3")
assert len(hd) == s1.n
need(f"The locked list has {len(lk)} rows: {len(fdk)} first disclosures, {(lk.stage == 'UPDATE').sum()} updates and "
     f"{(lk.stage == 'EXIT').sum()} exits", "3.9 list")
ct = fdk[fdk.core == 1].shock_type.value_counts()
need(f"{(fdk.core == 1).sum()} are by core leaders (illness {ct['ILLNESS']}, medical leave {ct['MEDLEAVE']}, death {ct['DEATH']}) "
     f"and {(fdk.core == 0).sum()} by extended leaders", "3.9 core")
ht, hr = hd.shock_type.value_counts(), hd.leader_role.value_counts()
need(f"The headline shock sample has {len(hd)} clean first disclosures at {hd.permno.nunique()} firms (illness {ht['ILLNESS']}, "
     f"medical leave {ht['MEDLEAVE']}, death {ht['DEATH']}; {hr['ceo']} CEOs and {hr['chair']} chairs), from "
     f"{pd.to_datetime(hd.day0).dt.year.min()} to {pd.to_datetime(hd.day0).dt.year.max()}", "3.9 headline")
need(f"In {int(hd.gone_day0.sum())} of them the leader is gone on day 0", "3.9 gone")
need(f"leaves {pd.read_parquet(D/'sealed/car_shock.parquet').event_id.nunique()} events with returns", "3.9 returns")
need(f"the KP test rejected {spl[0.0]*100:.1f}% of the time with no effect and {spl[-0.02]*100:.1f}% of the time", "4.7 placebo")
hu = lambda x: int(x * 100 + 0.5 + 1e-9)  # round half up, as written (72.5 -> 73)
need(f"a power of {hu(pw[0.01])}% for a true difference of 1 pp, {hu(pw[0.02])}% for 2 pp and {hu(pw[0.03])}% for 3 pp", "4.7 power")
need(f"mean CAR[−1, +1] of {ng(s1['mean']*100)}% (median {ng(s1['median']*100)}%; {s1.share_neg*100:.0f}% negative). "
     f"The KP test gives p = {p3(s1.p)} (BMP {p3(s1.p_bmp)})", "5.9 S1")
need(f"The rank test (p = {p3(s1.p_rank)}) and the generalized sign test (p = {p3(s1.p_gsign)})", "5.9 S1 other")
sse = s2_.coef / s2_.stat
need(f"The headline conduct events average {ng(s2_.mean_conduct*100)}%, the headline shocks {ng(s2_['mean']*100)}%. The difference is "
     f"{ng(s2_.coef*100)} pp (p = {p3(s2_.p)}), with a 95% interval of about {ng((s2_.coef - 1.96*sse)*100)} to "
     f"{sg((s2_.coef + 1.96*sse)*100)} pp", "5.9 S2")
need(f"gone on day 0 ({int(s3_.n_gone)} events), the mean is {ng(s3_.mean_gone*100)}%; when the leader stays "
     f"({int(s3_.n - s3_.n_gone)}), it is {ng(s3_.mean_stay*100)}%. The difference, {sg(s3_.coef*100)} pp (p = {p3(s3_.p)})", "5.9 S3")
need("adjusted p-values are " + ", ".join(p3(S("primary", k).p_holm) for k in ("S1", "S2")) + f" and {p3(s3_.p_holm)}", "5.9 Holm")
ex = se_.set_index("sample")
for typ, lab in (("ILLNESS", "illness"), ("MEDLEAVE", "medical leave")):
    r = ex.loc[f"headline, {typ}"]
    need(f"{lab} ({ng(r['mean']*100)}%, n = {int(r.n)}, p = {p3(r.p)})", f"5.9 {typ}")
r = ex.loc["headline, DEATH"]
need(f"deaths are not ({sg(r['mean']*100)}%, n = {int(r.n)}, p = {p3(r.p)})", "5.9 death")
r = ex.loc[[i for i in ex.index if i.startswith("S2 vs comparison")][0]]
need(f"the conduct headline events differ by {sg(r.coef*100)} pp (p = {p3(r.p)})", "5.9 comparison")
for v, lab in (("clean or not", "clean or not"), ("without time_known = 0", "without unknown report times")):
    r = S(v, "S1")
    need(f"{lab} ({ng(r['mean']*100)}%, n = {int(r.n)}, p = {p3(r.p)})", f"6 S1 {v}")
r = S("adding extended leaders", "S2")
need(f"conduct events fall {abs(r.coef)*100:.2f} pp more than shocks (p = {p3(r.p)})", "6 S2 ext")
need(f"average about zero ({ng(S('adding extended leaders', 'S1')['mean']*100)}%)", "6 S1 ext")
r = S("adding extended leaders", "S3")
need(f"({sg(r.coef*100)} pp, p = {p3(r.p)})", "6 S3 ext")
assert sr[(sr.test == "S2") & (sr.variant != "adding extended leaders")].coef.abs().max() * 100 <= 0.63 + 1e-9
assert s2_.p > 0.05 and s1.p > 0.05
need(f"clean conduct news like blameless news of a leader's illness, medical leave or death ({ng(s1['mean']*100)}%)", "abs S")
need(f"In {s1.n} clean first disclosures by core leaders", "intro S n")
need(f"S2 has a power of about {hu(pw[0.01])}% for a 1 pp difference", "B power")
need(f"Table 9 lists the {['', '', '', '', '', '', '', '', 'eight'][sr.variant.nunique() - 1]} pre-set versions", "S versions")
need(f"Clean first reports of conduct fall by about {abs(H('headline')['mean'])*100:.1f}% over three days", "conclusion")
need(f"The figure counts the {len(fr)} first reports of conduct", "F2 note")
need(f"compares the {nc('headline')} events in which a CEO left over conduct", "5.5 n")
need(f"with the {cc.event_id.nunique()} ordinary unplanned exits (Table 7)", "5.5 comparison")
assert len(hx) == 3 * 2 * 2 * 2  # three conduct groups, two comparisons, two return models, two estimators
need(f"the mean three-day abnormal return is {ng(s1['mean']*100)}% (p = {p3(s1.p)}), close to the {ng(s2_.mean_conduct*100)}% of clean "
     f"conduct events; the difference is {ng(s2_.coef*100)} percentage points (p = {p3(s2_.p)})", "intro S")

print(f"{n_ok} checks pass, {len(fails)} fail")
print("\n".join(fails))
sys.exit(1 if fails else 0)
