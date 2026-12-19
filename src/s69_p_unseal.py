"""Phase 6 step 6.4: unseal and report S1-S3 once (PHASE6_PLAN 6.4; CODEBOOK §12.1). Main .venv.

Checks the sealed shock CARs against their hashes (s48 --real --shock, run notes 2026-12-19) and refits every event.
Headline shock sample: FIRST_DISCLOSURE, core leader, clean (s68). Fallback (§12.1) if < 15 with returns: clean or not.
  S1: mean CAR[-1,+1] of the headline shocks; reported test Kolari-Pynnonen (paper's form), other §11 tests beside.
  S2: CAR[-1,+1] on a conduct dummy, H1 headline conduct events (as locked) + headline shocks; WCR bootstrap by firm
      (Webb, 9,999 draws), CR1 t(G-1) beside.
  S3: CAR[-1,+1] on gone_day0 within the headline shocks; same inference.
  Holm across S1-S3 (primary rows). Robustness rows as §12.1; for S2 the conduct side follows each change.
Before the results, a simulated power figure for S2 at the real sample sizes (normal CARs with each event's own model
variance; no real CAR used) and the placebo summary are written; both are reported whatever they show.
Exploratory: types separately, UPDATE / EXIT stages, conduct headline vs the comparison sample's death and illness exits.
Outputs: logs/s_results.csv, logs/s_power.csv, logs/s_exploratory.csv.
Usage (from src/): ../.venv/bin/python s69_p_unseal.py
"""
import hashlib
import sys

sys.argv.append("--shock")  # s48 loads the shock list and prices
import numpy as np
import pandas as pd

import s48_abnormal_returns as A
import s49_tests as T
import s53_cross_section as M

ROOT, INTERIM = A.ROOT, A.ROOT/"data"/"interim"
SHA = {"car_shock.parquet": "b71db3b5fb505a96cfab0894fdb1757c5ac16533671583808c7e20300c7ef940",
       "ar_shock.parquet": "987b5e8c60b1d04e2d83bf5174dc450c6fbdb3950bc1f1a655288e4207e306cd",
       "car_events.parquet": "0161e70ce74ac3fe33ac726721f7e006c795cbfe791661538f83836434b74d37"}
for f, h in SHA.items():
    assert hashlib.sha256((A.SEALED/f).read_bytes()).hexdigest() == h, f"{f} changed since it was sealed"
LIST_SHA = "f1ec5d7b1c87fcb54ac6931d87f2624d38897fed7317f228250ea997f7e6096d"
assert hashlib.sha256((ROOT/"data/shock_list_locked.csv").read_bytes()).hexdigest() == LIST_SHA, "shock list changed"
W = (-1, 1)

# ---------- shock side ----------
sealed = pd.read_parquet(A.SEALED/"car_shock.parquet")
fl = pd.read_csv(INTERIM/"p_flags.csv")[["cand_id", "clean", "macro_day0"]].rename(columns={"cand_id": "event_id"})
sh = A.ev[A.ev.event_id.isin(sealed.event_id)].merge(fl, on="event_id", validate="one_to_one")
fits = {}
for e in sh.itertuples():
    why, fs = A.fit(e)
    assert why is None
    for f in fs:
        s = sealed[(sealed.event_id == e.event_id) & (sealed.model == f["model"])].iloc[0]
        assert np.isclose(A.car(f, *W)[0], s.car_m1p1), "refit differs from sealed CAR"
        fits[(e.event_id, f["model"])] = f
for m in ("mm", "ff3"):
    sh["car_" + m] = [A.car(fits[(i, m)], *W)[0] for i in sh.event_id]
    sh["var_" + m] = [A.car(fits[(i, m)], *W)[1] for i in sh.event_id]
fd = sh[sh.stage == "FIRST_DISCLOSURE"]
head = fd[(fd.core == 1) & (fd.clean == 1)]
FALLBACK = len(head) < 15
if FALLBACK:
    head = fd[fd.core == 1]

# ---------- conduct side (H1 sample as locked; CARs from Phase 3, hash-checked) ----------
cev = pd.read_csv(ROOT/"data/event_list_locked.csv", parse_dates=["day0"])
cev = cev[(cev.include == "yes") & (cev.stage == "FIRST_REPORT")].merge(
    pd.read_csv(A.RAW/"event_permno_link.csv")[["event_id", "permno"]], on="event_id")
cc = pd.read_parquet(A.SEALED/"car_events.parquet").pivot(index="event_id", columns="model", values="car_m1p1")
cev = cev.merge(cc.rename(columns=lambda m: "car_" + m), left_on="event_id", right_index=True)
c_head = cev[cev.h1_headline == 1]


def first3(d):
    return d.sort_values("day0").groupby("permno").head(3)


# variant: (shock sample, conduct sample, model)
VAR = {
    "primary": (head, c_head, "mm"),
    "three-factor": (head, c_head, "ff3"),
    "clean or not": (fd[fd.core == 1], cev[(cev.tier == "core") & cev.core_leader], "mm"),
    "without FAMILY and VIOLENCE": (head[~head.shock_type.isin(["FAMILY", "VIOLENCE"])], c_head, "mm"),
    "CEO only": (head[head.leader_role == "ceo"], c_head[c_head.leader_role == "ceo"], "mm"),
    "without time_known = 0": (head[head.time_known == 1], c_head[c_head.time_known == 1], "mm"),
    "without macro_day0 = 1": (head[head.macro_day0 != 1], c_head[c_head.macro_day0 != 1], "mm"),
    "at most three events per firm": (first3(head), first3(c_head), "mm"),
    "adding extended leaders": (fd[fd.clean == 1], cev[(cev.tier == "core") & (cev.clean == 1)], "mm"),
}


def s1(s, model):
    c = s["car_" + model].to_numpy()
    res, _ = T.tests([fits[(i, model)] for i in s.event_id], W)
    r = dict(test="S1", n=len(s), firms=s.permno.nunique(), mean=c.mean(), median=np.median(c), share_neg=(c < 0).mean(),
             coef=c.mean(), stat=res["kp"][0], p=res["kp"][1])
    r.update({f"p_{k}": v[1] for k, v in res.items()})
    return r


def reg(label, d, y, term, boot=True):
    rows, _ = M.run(label, d.assign(event_id=d.event_id.astype(str)), y, [term], boot=boot)
    r = next(x for x in rows if x["term"] == term)
    return dict(n=r["n"], firms=r["firms"], coef=r["coef"], stat=r["t"], p=r["p_wcb"], p_cluster=r["p_cluster"])


def s2(s, c, model):
    d = pd.concat([s[["event_id", "permno", "car_" + model]].assign(conduct=0),
                   c[["event_id", "permno", "car_" + model]].assign(conduct=1)])
    r = reg("S2", d, "car_" + model, "conduct")
    return dict(test="S2", n_conduct=len(c), mean_conduct=c["car_" + model].mean(), mean=s["car_" + model].mean(), **r)


def s3(s, model):
    r = reg("S3", s, "car_" + model, "gone_day0") if s.gone_day0.nunique() == 2 else dict(coef=np.nan, p=np.nan)
    return dict(test="S3", n_gone=int(s.gone_day0.sum()), mean_gone=s.loc[s.gone_day0 == 1, "car_" + model].mean(),
                mean_stay=s.loc[s.gone_day0 == 0, "car_" + model].mean(), **r)


def holm(p):
    o = np.argsort(p)
    adj, run = np.empty(len(p)), 0.0
    for k, i in enumerate(o):
        run = max(run, min(1.0, (len(p) - k) * p[i]))
        adj[i] = run
    return adj


assert np.allclose(holm(np.array([0.01, 0.04, 0.03])), [0.03, 0.06, 0.06])


# ---------- power for S2 at the real sizes (before results; no real CAR used) ----------
def power(reps=400, draws=999, seed=20261219):
    s, c, _ = VAR["primary"]
    sd_c = np.sqrt(pd.read_parquet(A.SEALED/"car_events.parquet").query("model == 'mm'").set_index("event_id")
                   .var_car_m1p1.reindex(c.event_id).to_numpy())
    sd = np.r_[np.sqrt(s.var_mm.to_numpy()), sd_c]
    X = np.column_stack([np.ones(len(sd)), np.r_[np.zeros(len(s)), np.ones(len(c))]])
    g = np.r_[s.permno.to_numpy(), c.permno.to_numpy()]
    rng, rows = np.random.default_rng(seed), []
    for delta in (0.0, 0.01, 0.02, 0.03, 0.05):
        rej = 0
        for k in range(reps):
            y = delta * X[:, 1] + rng.normal(0, sd)
            b, se, _, _ = M.ols(y, X, g)
            rej += M.wcr_p(y, X, g, 1, b[1] / se[1], draws=draws, seed=seed + k) < 0.05
        rows.append(dict(delta=delta, n_shock=len(s), n_conduct=len(c), firms=len(set(g)), reps=reps, reject_5pct=rej / reps))
    return pd.DataFrame(rows)


pw = power()
pw.to_csv(ROOT/"logs/s_power.csv", index=False)
print("S2 power at real sizes (simulated, WCR 999 draws):\n" + pw.to_string(index=False))

# ---------- results ----------
rows = []
for name, (s, c, m) in VAR.items():
    for r in (s1(s, m), s2(s, c, m), s3(s, m)):
        rows.append(dict(variant=name, model=m, **r))
out = pd.DataFrame(rows)
prim = out.variant == "primary"
out.loc[prim, "p_holm"] = holm(out.loc[prim, "p"].to_numpy())
out.to_csv(ROOT/"logs/s_results.csv", index=False)

# ---------- exploratory ----------
ex = []
for t, g in head.groupby("shock_type"):
    ex.append(dict(sample=f"headline, {t}", **{k: v for k, v in s1(g, "mm").items() if k != "test"}) if len(g) >= 3
              else dict(sample=f"headline, {t}", n=len(g), mean=g.car_mm.mean()))
for st in ("UPDATE", "EXIT"):
    g = sh[(sh.stage == st) & (sh.core == 1)]
    ex.append(dict(sample=f"{st}, core leaders, clean or not", **{k: v for k, v in s1(g, "mm").items() if k != "test"}))
co = pd.read_csv(ROOT/"data/comparison_list_locked.csv")
co = co[(co.include == "yes") & co.departure_code.isin([1, 2])].merge(
    pd.read_csv(A.RAW/"comparison_permno_link.csv")[["event_id", "permno"]].dropna(), on="event_id")
cm = pd.read_parquet(A.SEALED/"car_comparison.parquet").query("model == 'mm'").set_index("event_id").car_m1p1
co = co.assign(car_mm=co.event_id.map(cm)).dropna(subset=["car_mm"])
r = s2(co, c_head, "mm")
ex.append(dict(sample="S2 vs comparison death/illness exits (conduct headline vs Gentry codes 1-2)", **r))
pd.DataFrame(ex).to_csv(ROOT/"logs/s_exploratory.csv", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30)
print(f"\nheadline shocks: {len(head)} events, {head.permno.nunique()} firms{' (FALLBACK: clean or not)' if FALLBACK else ''}")
cols = ["variant", "model", "test", "n", "firms", "n_conduct", "n_gone", "mean", "mean_conduct", "mean_gone",
        "mean_stay", "coef", "stat", "p", "p_cluster", "p_bmp", "p_holm"]
print(out[[c for c in cols if c in out]].to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("\nExploratory:\n" + pd.DataFrame(ex)[["sample", "n", "mean", "p"]].to_string(index=False, float_format=lambda x: f"{x:.4f}"))
