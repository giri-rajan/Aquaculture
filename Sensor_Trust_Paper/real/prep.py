import os, pathlib
REAL_DIR = pathlib.Path(os.environ.get("REAL_DATA_DIR", pathlib.Path(__file__).resolve().parents[3] / "Real Datasets"))
OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
import pandas as pd, numpy as np
from load_real import load_udanor, D
RULES = {"temperature_c": (0, 45), "ph": (0, 14), "do": (0.05, 20), "turbidity_ntu": (0, 99.5)}
def fault_table(U):
    rows = []
    for k, d in U.items():
        n = len(d)
        r = dict(pond=k, readings=n, days=(d.timestamp.max() - d.timestamp.min()).days)
        r["temp_-127"] = (d.temperature_c <= -100).mean()
        r["ph_out_0_14"] = ((d.ph < 0) | (d.ph > 14)).mean()
        r["turb_negative"] = (d.turbidity_ntu < 0).mean()
        r["turb_at_100"] = (d.turbidity_ntu >= 100).mean()
        r["do_over_20"] = (d.do > 20).mean()
        r["do_zero"] = (d.do <= 0.01).mean()
        r["ammonia_over_100"] = (d.ammonia > 100).mean() if 'ammonia' in d else np.nan
        rows.append(r)
    return pd.DataFrame(rows)
def to5min(d, sensors):
    x = d.set_index('timestamp')[sensors].copy()
    for s in sensors:
        lo, hi = RULES[s]
        x.loc[(x[s] < lo) | (x[s] > hi), s] = np.nan
    x = x.resample('5min').median()
    return x
if __name__ == "__main__":
    U = load_udanor()
    T = fault_table(U); print(T.round(4).to_string())
    T.to_csv(str(OUT) + '/real_fault_prevalence.csv', index=False)
    S = ["temperature_c", "ph", "do", "turbidity_ntu"]
    for k in ['U1','U2','U3','U4','U6','U7','U8','U9']:
        x = to5min(U[k], S)
        valid = x.notna()
        allv = valid.all(axis=1)
        # longest run of all-valid (with gaps <=12 steps interpolated)
        xi = x.interpolate(limit=12, limit_area='inside')
        ok = xi.notna().all(axis=1).to_numpy()
        best=cur=0
        for v in ok:
            cur = cur+1 if v else 0; best=max(best,cur)
        print(k, len(x), 'valid frac', valid.mean().round(2).to_dict(), 'longest all-valid run days', round(best/288,1),
              'corr', xi.corr().round(2).loc['temperature_c'].to_dict())
