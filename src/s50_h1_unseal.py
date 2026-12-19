"""Step 3.5: unseal and report H1 (PHASE3_PLAN 3.5; codebook §8, §9, §11, §12). Main .venv.

Checks the sealed files against their §14 hashes, refits every event (s48.fit) and asserts the refit CARs equal the
sealed ones, then reports for FIRST_REPORT events:
  - Samples: headline (h1_headline = 1: core tier, core leader, clean), core tier all (clean or not), core tier all
    roles clean, adjacent tier core leaders clean, all first reports.
  - Headline robustness (§12): without exit_same_day = 1, without political = 1, without conduct_unspecified = 1,
    at most 3 earliest events per firm (§9), leave-one-firm-out range (§9).
  - Per sample, model (mm primary, ff3 robustness) and window: N, mean, median, share negative, firm-clustered t,
    and the §11 tests from s49 (Patell, BMP, KP paper's form, KP window overlap, rank, generalized sign).
H1 (§12): negative mean CAR[-1, +1]; tests BMP and KP (paper's form). Events with truncated_20 = 1 are left out of
[0, +20] and [+2, +20] (§9). Output: logs/h1_results.csv.
Usage: python s50_h1_unseal.py [--extra]   (--extra: §8 further robustness only, to logs/h1_extra_results.csv)
"""
import hashlib
import sys

import numpy as np
import pandas as pd

import s48_abnormal_returns as A
import s49_tests as T

SEALED_SHA = {"car_events.parquet": "0161e70ce74ac3fe33ac726721f7e006c795cbfe791661538f83836434b74d37",
              "ar_events.parquet": "b851560bc7d7dbe1ca41f2adde6550d4af0a57bf01bccf3d8d56c891641815c3"}
for f, h in SEALED_SHA.items():
    assert hashlib.sha256((A.SEALED/f).read_bytes()).hexdigest() == h, f"{f} changed since it was sealed"
sealed = pd.read_parquet(A.SEALED/"car_events.parquet")

key = pd.read_csv(A.ROOT/"coding"/"packet_key.csv")[["packet_id", "event_id"]]
unspec = key.merge(pd.read_csv(A.ROOT/"coding"/"coded_final.csv")[["packet_id", "conduct_unspecified"]], on="packet_id")
ev = A.ev[A.ev.event_id.isin(sealed.event_id) & (A.ev.stage == "FIRST_REPORT")].merge(
    unspec[["event_id", "conduct_unspecified"]], on="event_id", how="left", validate="one_to_one")
assert ev.loc[ev.h1_headline == 1, "conduct_unspecified"].notna().all()  # GM E019 (adjacent) has no packet

fits = {}
for e in ev.itertuples():
    why, fs = A.fit(e)
    assert why is None
    for f in fs:
        s = sealed[(sealed.event_id == e.event_id) & (sealed.model == f["model"])].iloc[0]
        assert np.isclose(A.car(f, -1, 1)[0], s.car_m1p1) and np.isclose(A.car(f, 0, 5)[0], s.car_0p5), "refit differs"
        fits[(e.event_id, f["model"])] = f


def clustered_t(c, g):
    """t of the mean with SEs clustered by firm: V = G/(G-1) sum_g (sum_i in g (c_i - mean))^2 / N^2, df G - 1."""
    u = pd.Series(c - c.mean()).groupby(np.asarray(g)).sum()
    G = len(u)
    if G < 2:
        return np.nan, np.nan
    t = c.mean() / np.sqrt(G / (G - 1) * (u ** 2).sum() / len(c) ** 2)
    return t, T.t_p(t, G - 1)


def report(label, sub, windows=A.WINDOWS):
    rows = []
    for model in ("mm", "ff3"):
        for wname, (a, z) in windows.items():
            s = sub[(sub.truncated_20 != 1) | (wname not in A.LONG)]
            if len(s) < 3:
                continue
            fl = [fits[(i, model)] for i in s.event_id]
            c = np.array([A.car(f, a, z)[0] for f in fl])
            tc, pc = clustered_t(c, s.permno)
            res, _ = T.tests(fl, (a, z))
            r = dict(sample=label, model=model, window=wname, n=len(s), firms=s.permno.nunique(), mean=c.mean(),
                     median=np.median(c), share_neg=(c < 0).mean(), t_cluster=tc, p_cluster=pc)
            for t, (st, p) in res.items():
                r[t], r["p_" + t] = st, p
            rows.append(r)
    return rows


H1 = {"car_m1p1": A.WINDOWS["car_m1p1"]}
fr = ev
head = fr[fr.h1_headline == 1]
if "--extra" in sys.argv:  # §8 further robustness, run 2026-12-18 (user: "run both"); h1_results.csv untouched
    base = {"headline": head, "core tier, core leaders, clean or not": fr[(fr.tier == "core") & fr.core_leader],
            "core tier, all roles, clean": fr[(fr.tier == "core") & (fr.clean == 1)], "all first reports": fr}
    assert fr.time_known.isin([0, 1]).all()
    rows = []
    for lab, s in base.items():
        rows += report(f"{lab} without time_known = 0", s[s.time_known == 1], H1)
        rows += report(f"{lab} without macro_day0 = 1", s[s.macro_day0 != 1], H1)
        rows += report(f"{lab} without either", s[(s.time_known == 1) & (s.macro_day0 != 1)], H1)
    pd.DataFrame(rows).to_csv(A.ROOT/"logs"/"h1_extra_results.csv", index=False)
    print(pd.DataFrame(rows)[["sample", "model", "n", "firms", "mean", "p_kp", "p_bmp"]].to_string(index=False))
    sys.exit(0)
rows = report("headline", head)
rows += report("core tier, core leaders, clean or not", fr[(fr.tier == "core") & fr.core_leader], H1)
rows += report("core tier, all roles, clean", fr[(fr.tier == "core") & (fr.clean == 1)], H1)
rows += report("adjacent tier, core leaders, clean", fr[(fr.tier == "adjacent") & fr.core_leader & (fr.clean == 1)], H1)
rows += report("all first reports", fr, H1)
rows += report("headline without exit_same_day", head[head.exit_same_day != 1], H1)
rows += report("headline without political", head[head.political != 1], H1)
rows += report("headline without conduct_unspecified", head[head.conduct_unspecified != 1], H1)
rows += report("headline, max 3 earliest per firm", head.sort_values("day0").groupby("permno").head(3), H1)
lofo = []
for p in head.permno.unique():
    lofo += report(f"headline without {head[head.permno == p].ticker.iloc[0]}", head[head.permno != p], H1)
out = pd.DataFrame(rows + lofo)
out.to_csv(A.ROOT/"logs"/"h1_results.csv", index=False)

pd.set_option("display.width", 250, "display.max_rows", 200)
pct = lambda x: f"{x:+.2%}"
show = ["sample", "n", "firms", "mean", "median", "share_neg", "t_cluster", "bmp", "p_bmp", "kp", "p_kp", "kp_win",
        "p_kp_win", "patell", "p_patell", "rank", "p_rank", "gsign", "p_gsign"]
fmt = {"mean": pct, "median": pct, "share_neg": "{:.2f}".format}
fmt.update({c: "{:+.2f}".format for c in ["t_cluster", "bmp", "kp", "kp_win", "patell", "rank", "gsign"]})
fmt.update({c: "{:.3f}".format for c in show if c.startswith("p_")})
d = pd.DataFrame(rows)
print("HEADLINE, all windows (mm = market model, primary):")
print(d[d["sample"] == "headline"][["model", "window"] + show[1:]].to_string(index=False, formatters=fmt))
print("\nH1 window CAR[-1, +1], market model, by sample:")
print(d[(d.window == "car_m1p1") & (d.model == "mm")][show].to_string(index=False, formatters=fmt))
print("\nSame, Fama-French 3:")
print(d[(d.window == "car_m1p1") & (d.model == "ff3")][show].to_string(index=False, formatters=fmt))
lf = pd.DataFrame(lofo)
lf = lf[(lf.model == "mm") & (lf.window == "car_m1p1")]
print(f"\nLeave-one-firm-out (mm, CAR[-1,+1], {len(lf)} firms): mean {lf['mean'].min():+.2%} to {lf['mean'].max():+.2%}; "
      f"BMP p {lf.p_bmp.min():.3f} to {lf.p_bmp.max():.3f}; KP p {lf.p_kp.min():.3f} to {lf.p_kp.max():.3f}")
print("\nHeadline events:", ", ".join(head.sort_values("day0").event_id))
