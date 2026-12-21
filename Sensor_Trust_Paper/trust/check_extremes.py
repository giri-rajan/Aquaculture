import numpy as np, pandas as pd
from common import *
from methods import TrustLayer
sens, truth = load(); base = base_stream(truth)
meas, _ = hard_clean(sens); meas = fill(meas)
pb = {p: base[base.pond_id == p].reset_index(drop=True) for p in PONDS}
pm = {p: meas[meas.pond_id == p].reset_index(drop=True) for p in PONDS}
pt = {p: truth[truth.pond_id == p].reset_index(drop=True) for p in PONDS}
ALARM = {"temperature_c": (22, 33), "ph": (6.5, 9.0), "tds_ppm": (None, 600), "turbidity_ntu": (None, 60)}
rows = []
for test in PONDS:
    tr_ps = [p for p in PONDS if p != test]
    tl = TrustLayer().fit([inject(pb[p], seed=1000 + i, n_events=4)[0] for i, p in enumerate(tr_ps)])
    sc, _, _ = tl.score(pm[test])
    n = len(sc) * W
    t = pt[test]
    alarm = np.zeros(len(sc), bool)
    for s, (lo, hi) in ALARM.items():
        v = t[TRUE_COL[s]].to_numpy()[:n]
        b = np.zeros(n, bool)
        if lo is not None: b |= v < lo
        b |= v > hi
        alarm |= b.reshape(-1, W).sum(1) >= W // 2
    crit = (t.health_status.to_numpy()[:n].reshape(-1, W) == "Critical").mean(1) >= 0.5
    fl = (sc > 1).any(axis=1).to_numpy()
    rows.append(dict(pond=test, flag_rate_all=fl.mean(), flag_rate_alarm=fl[alarm].mean(), flag_rate_normal=fl[~alarm].mean(),
                     flag_rate_critical=fl[crit].mean(), flag_rate_noncritical=fl[~crit].mean()))
    print(rows[-1], flush=True)
print(pd.DataFrame(rows).mean(numeric_only=True).round(3))
