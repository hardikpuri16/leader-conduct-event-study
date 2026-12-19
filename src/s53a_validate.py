"""Step 4.4 check: s53's OLS, CR1 SEs and wild-cluster bootstrap on simulated CARs over the real designs (no real CARs).
Null: y = firm effect + noise (no slope effect); reports rejection rates at 5% for every bootstrapped slope.
Power: severity effect of -1.5 pp per level. Output: logs/s53_validation.csv.
Usage (from src/): ../.venv/bin/python s53a_validate.py
"""
import numpy as np
import pandas as pd

import s53_cross_section as M

SIMS, DRAWS = 1000, 199
d = M.load()
d = d[d.car_mm.notna()].drop(columns=["car_mm", "car_ff3", "abs_car_mm"])  # same events as s53; CAR values never used
rng = np.random.default_rng(7)
for lab, f, _, terms, _ in M.models(d):  # every reported design is full rank on the real events
    X, _, k = M.design(f, terms)
    M.ols(rng.normal(size=len(k)), X, k.permno.to_numpy())
    print(f"design ok: {lab} (n {len(k)}, firms {k.permno.nunique()}, terms {len(terms)})")
rows = []
for lab, f, _, terms, boot in M.models(d):
    if not boot or not lab.startswith(("H2 primary (", "H2 all years, no", "H6", "H3 all attention")):
        continue
    X, names, k = M.design(f, terms)
    g = k.permno.to_numpy()
    codes = pd.factorize(g)[0]
    yt = rng.normal(size=len(k))
    assert np.allclose(M.ols(yt, X, g)[0], np.linalg.lstsq(X, yt, rcond=None)[0])
    sev = names.index("severity")
    for effect in (0.0, -0.015):
        rej = {n: [0, 0] for n in names if not n.startswith(M.FIXED)}
        for s in range(SIMS):
            y = 0.02 * rng.normal(size=codes.max() + 1)[codes] + 0.03 * rng.standard_t(4, size=len(k)) \
                + effect * X[:, sev]
            b, se, _, _ = M.ols(y, X, g)
            for j, n in enumerate(names):
                if n in rej:
                    t = b[j] / se[j]
                    rej[n][0] += M.T.t_p(t, codes.max()) < 0.05
                    rej[n][1] += M.wcr_p(y, X, g, j, t, draws=DRAWS, seed=s) < 0.05
        for n, (a, w) in rej.items():
            rows.append(dict(model=lab, n=len(k), firms=codes.max() + 1, severity_effect=effect, term=n,
                             rej_cluster_t=a / SIMS, rej_wcb=w / SIMS))
        print(lab, effect, {n: (a / SIMS, w / SIMS) for n, (a, w) in rej.items()}, flush=True)
pd.DataFrame(rows).to_csv(M.A.ROOT/"logs"/"s53_validation.csv", index=False)
