"""Real-data benchmark: 2023 IoT pond record (pH, TDS, temperature; Siswanto et al., 2023).
Train on the first 40 % of the record, test on the rest with injected faults (time split, one pond).
Windows that are mostly interpolated across logger gaps are excluded from every metric."""
import os, pathlib
REAL_DIR = pathlib.Path(os.environ.get("REAL_DATA_DIR", pathlib.Path(__file__).resolve().parents[3] / "Real Datasets"))
OUT = pathlib.Path(__file__).resolve().parents[1] / "results"

import sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "trust"))
import numpy as np, pandas as pd
import common, methods
S3 = ["temperature_c", "tds_ppm", "ph"]
common.SENSORS = S3
methods.SENSORS = S3
from common import W, STEPS_H, inject
from methods import TrustLayer, RuleBased, RollingZ, IForest, AutoEnc

raw = pd.read_csv(str(REAL_DIR / "pond_iot_2023.csv"), encoding="utf-8-sig")
raw["timestamp"] = pd.to_datetime(raw.created_date, format="%m/%d/%Y %H:%M")
raw = raw.rename(columns={"water_pH": "ph", "TDS": "tds_ppm", "water_temp": "temperature_c"})
n_raw = len(raw)
hard = (raw.ph < 0) | (raw.ph > 14)
x = raw.set_index("timestamp")[S3].copy()
x.loc[hard.values, "ph"] = np.nan
x = x.resample("5min").median()
observed = x.notna().all(axis=1).to_numpy()
x = x.interpolate(limit_direction="both").reset_index()
x["pond_id"] = "R1"
N = len(x)
split = int(N * 0.4)
train = x.iloc[:split].reset_index(drop=True)
test = x.iloc[split:].reset_index(drop=True)
obs_test = observed[split:]
print(f"raw rows {n_raw}, pH outside 0-14: {hard.mean():.4%}; 5-min samples {N}, observed {observed.mean():.1%}; "
      f"train {split/288:.1f} d, test {(N-split)/288:.1f} d", flush=True)


def evaluate(scores, lab, events, valid_w, attributes=True):
    nwin = len(scores); n = nwin * W
    lw = {s: lab[s].to_numpy()[:n].reshape(-1, W) for s in S3}
    wt = pd.DataFrame({s: (lw[s] >= 0).mean(1) >= 0.5 for s in S3})
    any_t = wt.any(axis=1).to_numpy()
    flags = scores > 1.0
    any_p = flags.any(axis=1).to_numpy()
    v = valid_w[:nwin]
    tp = np.sum(any_p & any_t & v); fp = np.sum(any_p & ~any_t & v); fn = np.sum(~any_p & any_t & v)
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1); f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    touched = np.zeros(nwin, bool)
    for s in S3:
        touched |= (lw[s] >= 0).any(1)
    touched = touched | np.roll(touched, 1) | np.roll(touched, -1)
    fa, i = 0, 0
    pv = any_p & v
    while i < nwin:
        if pv[i]:
            j = i
            while j < nwin and pv[j]:
                j += 1
            if not touched[i:j].any():
                fa += 1
            i = j
        else:
            i += 1
    days = v.sum() / 24
    det, att, delay = [], [], []
    for _, ev in events.iterrows():
        w0, w1 = ev.start // W, (ev.end - 1) // W + 1
        hit = flags.iloc[w0:w1].any(axis=1).to_numpy()
        det.append(hit.any())
        if hit.any():
            delay.append(float(np.argmax(hit)))
            if attributes:
                att.append(scores.iloc[w0:w1][hit].sum().idxmax() == ev.sensor)
    return dict(precision=prec, recall=rec, f1=f1, fa_per_day=fa / days, event_recall=float(np.mean(det)),
                attribution=float(np.mean(att)) if att else np.nan,
                median_delay_h=float(np.median(delay)) if delay else np.nan), events.assign(detected=det)


valid_w = (obs_test[: len(obs_test) // W * W].reshape(-1, W).mean(1) >= 0.5)
t0 = time.time()
ms = {"Static rules": RuleBased().fit([train]), "Rolling robust z": RollingZ().fit([train]),
      "Isolation Forest": IForest().fit([train]), "Autoencoder": AutoEnc().fit([train]),
      "Trust layer (this work)": TrustLayer().fit([train]), "Trust layer, training baseline": TrustLayer(baseline="train").fit([train])}
print("fitted", f"{time.time()-t0:.0f}s", flush=True)
rows, evs = [], []
for seed in [11, 22, 33, 44, 55]:
    fx, flab, fev = inject(test, seed=seed, n_events=8)
    for name, m in ms.items():
        sc = m.score(fx)[0] if name.startswith("Trust") else m.score(fx)
        r, e = evaluate(sc, flab, fev, valid_w, attributes=(name != "Isolation Forest"))
        rows.append(dict(method=name, seed=seed, **r)); evs.append(e.assign(method=name, seed=seed))
R = pd.DataFrame(rows)
R.to_csv(str(OUT) + "/real_2023f_runs.csv", index=False)
pd.concat(evs).to_csv(str(OUT) + "/real_2023f_events.csv", index=False)
cols = ["precision", "recall", "f1", "fa_per_day", "event_recall", "attribution", "median_delay_h"]
print(R.groupby("method")[cols].agg(["mean", "std"]).round(3).to_string())
E = pd.concat(evs)
print(E.groupby(["method", "ftype"]).detected.mean().unstack().round(2).to_string())

# natural faults: hours where the raw pH stayed above 10 (not possible in a freshwater aquaponic pond)
tl = ms["Trust layer, training baseline"]
sc_nat = tl.score(test)[0]
rb = ms["Static rules"].score(test)
nw = len(sc_nat)
ph_hours = test.ph.to_numpy()[: nw * W].reshape(-1, W)
susp = (np.median(ph_hours, axis=1) > 10) & valid_w[:nw]
print("hours with median pH > 10:", int(susp.sum()), "of", int(valid_w[:nw].sum()))
print("trust layer flags pH on", round(float((sc_nat['ph'].to_numpy() > 1)[susp].mean()), 3), "of them;",
      "on other hours", round(float((sc_nat['ph'].to_numpy() > 1)[~susp & valid_w[:nw]].mean()), 3))
print("static rules flag pH on", round(float((rb['ph'].to_numpy() > 1)[susp].mean()), 3), "of them;",
      "on other hours", round(float((rb['ph'].to_numpy() > 1)[~susp & valid_w[:nw]].mean()), 3))

# save the benchmark streams for later use
import os
od = str(OUT / "benchmark_2023_filtered"); os.makedirs(od, exist_ok=True)
base = x.copy(); base["observed"] = observed
base.to_csv(f"{od}/clean_stream_5min.csv", index=False)
for seed in [11, 22, 33, 44, 55]:
    fx, flab, fev = inject(test, seed=seed, n_events=8)
    out = fx[["timestamp"] + S3].copy()
    for s in S3:
        out[f"fault_id_{s}"] = flab[s].values
    out.to_csv(f"{od}/test_with_faults_seed{seed}.csv", index=False)
    fev.assign(start_time=test.timestamp.iloc[fev.start].values,
               end_time=test.timestamp.iloc[(fev.end - 1)].values).to_csv(f"{od}/fault_events_seed{seed}.csv", index=False)
print("saved")
