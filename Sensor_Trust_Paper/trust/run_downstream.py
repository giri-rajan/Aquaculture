"""Experiment 4: calibration-anchored drift tracking on the original sensor stream (built-in pH drift
and turbidity fouling). Experiment 5: effect of the trust layer on the fish-health classifier."""
import time
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import f1_score
from common import *
from methods import TrustLayer, RollingZ
from repair import train_type_classifier, type_aware_repair

SEEDS = [11, 22, 33]
sens, truth = load()
base = base_stream(truth)
meas, removed = hard_clean(sens)
meas = fill(meas)
ponds_b = {p: base[base.pond_id == p].reset_index(drop=True) for p in PONDS}
ponds_m = {p: meas[meas.pond_id == p].reset_index(drop=True) for p in PONDS}
ponds_t = {p: truth[truth.pond_id == p].reset_index(drop=True) for p in PONDS}
N = len(ponds_m["P1"])
day = np.arange(N) / (24 * STEPS_H)
CAL = {"ph": 14, "turbidity_ntu": 7}      # recalibration / cleaning interval in the field protocol (days)
DAY = 24 * STEPS_H


def anchored_offset(x, g, interval):
    """Offset of sensor x relative to its virtual sensor g, re-anchored after each service visit."""
    r = pd.Series(x - g)
    trail = r.rolling(DAY, min_periods=STEPS_H).median().to_numpy()
    off = np.zeros(N)
    since = day % interval
    starts = np.where(np.diff(np.floor(day / interval), prepend=-1) > 0)[0]
    for k, s0 in enumerate(starts):
        s1 = starts[k + 1] if k + 1 < len(starts) else N
        anchor = np.median(r.iloc[s0:min(s0 + DAY, s1)])
        seg = slice(min(s0 + DAY, s1), s1)
        off[seg] = trail[seg] - anchor
    return off


def naive_offset(x, interval):
    r = pd.Series(x)
    trail = r.rolling(DAY, min_periods=STEPS_H).median().to_numpy()
    off = np.zeros(N)
    starts = np.where(np.diff(np.floor(day / interval), prepend=-1) > 0)[0]
    for k, s0 in enumerate(starts):
        s1 = starts[k + 1] if k + 1 < len(starts) else N
        anchor = np.median(r.iloc[s0:min(s0 + DAY, s1)])
        seg = slice(min(s0 + DAY, s1), s1)
        off[seg] = trail[seg] - anchor
    return off


def health_features(df):
    f = pd.DataFrame(index=df.index)
    for s in SENSORS:
        x = df[s]
        for w, nm in [(STEPS_H, "1h"), (6 * STEPS_H, "6h"), (DAY, "24h")]:
            r = x.rolling(w, min_periods=1)
            f[f"{s}_mean_{nm}"] = r.mean(); f[f"{s}_std_{nm}"] = r.std().fillna(0)
            f[f"{s}_min_{nm}"] = r.min(); f[f"{s}_max_{nm}"] = r.max()
        f[f"{s}_d1h"] = x - x.shift(STEPS_H).bfill()
        f[f"{s}_d6h"] = x - x.shift(6 * STEPS_H).bfill()
        f[s] = x
    f["ph_range_x_turb"] = (f["ph_max_24h"] - f["ph_min_24h"]) * f["turbidity_ntu_mean_24h"]
    h = df.timestamp.dt.hour + df.timestamp.dt.minute / 60
    f["hs"], f["hc"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
    return f


def mask_rollingz(df):
    out = df.copy()
    sc = RollingZ().score(df)          # windows; re-derive per-sample mask
    for s in SENSORS:
        x = df[s]
        med = x.rolling(DAY, min_periods=STEPS_H).median().bfill()
        mad = (x - med).abs().rolling(DAY, min_periods=STEPS_H).median().bfill() * 1.4826 + 1e-6
        bad = ((x - med).abs() / mad) > 5
        out.loc[bad, s] = np.nan
        out[s] = out[s].interpolate(limit_direction="both")
    return out


def repair(df, scores, virt):
    out = df.copy()
    for s in SENSORS:
        flag = np.repeat(scores[s].to_numpy() > 1.0, W)
        flag = np.concatenate([flag, np.zeros(len(df) - len(flag), bool)])
        v = out[s].to_numpy().copy()
        v[flag] = virt[s][flag]
        out[s] = v
    return out


ALARM = {"temperature_c": (22, 33), "ph": (6.5, 9.0), "tds_ppm": (None, 600), "turbidity_ntu": (None, 60)}


def alarm_hours(vals):
    n = len(next(iter(vals.values()))) // W * W
    out = {}
    for s, (lo, hi) in ALARM.items():
        v = vals[s][:n]
        bad = np.zeros(n, bool)
        if lo is not None:
            bad |= v < lo
        if hi is not None:
            bad |= v > hi
        out[s] = bad.reshape(-1, W).sum(1) >= W // 2
    return out


def alarm_metrics(df, tr, faulty_mask=None):
    A = alarm_hours({s: df[s].to_numpy() for s in SENSORS})
    T = alarm_hours({s: tr[TRUE_COL[s]].to_numpy() for s in SENSORS})
    fa = sum(np.sum(A[s] & ~T[s]) for s in ALARM)
    miss = sum(np.sum(~A[s] & T[s]) for s in ALARM)
    tot = sum(np.sum(T[s]) for s in ALARM)
    days = len(df) / DAY
    return dict(false_alarm_h_per_day=fa / days, missed_alarm_frac=miss / max(tot, 1))


def reading_error(df, tr, lab):
    """Mean absolute error against the true water value, inside injected-fault periods only,
    expressed in units of each sensor's fault scale so sensors can be averaged."""
    errs = []
    for s in SENSORS:
        m = lab[s].to_numpy() >= 0
        if m.sum() == 0:
            continue
        sc = SCALE[s] * (np.median(tr[TRUE_COL[s]]) if s == "tds_ppm" else 1)
        errs.append(np.mean(np.abs(df[s].to_numpy()[m] - tr[TRUE_COL[s]].to_numpy()[m])) / sc)
    return float(np.mean(errs))


def recalibrate(df, virt):
    out = df.copy()
    for s, iv in [("turbidity_ntu", 7)]:   # pH correction did not help in Experiment 4
        out[s] = df[s].to_numpy() - anchored_offset(df[s].to_numpy(), virt[s], iv)
    return out


def health_metrics(y, p):
    y = np.asarray(y); p = np.asarray(p)
    healthy = y == "Healthy"
    crit = y == "Critical"
    return dict(macro_f1=f1_score(y, p, average="macro"),
                critical_recall=np.mean(p[crit] == "Critical"),
                false_critical_rate=np.mean(p[healthy] == "Critical"),
                healthy_to_critical=int(np.sum(healthy & (p == "Critical"))))


recal_rows, ds_rows, offset_trace = [], [], {}
t0 = time.time()
for test in PONDS:
    train_ps = [p for p in PONDS if p != test]
    contam = [inject(ponds_b[p], seed=1000 + i, n_events=4)[0] for i, p in enumerate(train_ps)]
    tl = TrustLayer().fit(contam)
    tclf = train_type_classifier(tl, [ponds_b[p] for p in train_ps])
    m = ponds_m[test]; tr = ponds_t[test]
    # ---- Experiment 4: drift tracking on the original stream
    _, _, virt = tl.score(m)
    for s, iv in CAL.items():
        x = m[s].to_numpy(); xt = tr[TRUE_COL[s]].to_numpy()
        true_off = pd.Series(x - xt).rolling(DAY, min_periods=STEPS_H).median().to_numpy()
        est = anchored_offset(x, virt[s], iv)
        nai = naive_offset(x, iv)
        late = (day % iv) >= iv - 3      # last three days before service, when drift is largest
        for name, corr in [("Uncorrected", x), ("Level tracking (naive)", x - nai),
                           ("Anchored virtual-sensor correction", x - est)]:
            err = np.abs(corr - xt)
            recal_rows.append(dict(pond=test, sensor=s, method=name, mae=err.mean(),
                                   mae_late=err[late].mean(), p95=np.percentile(err, 95)))
        ok = ~np.isnan(true_off)
        recal_rows.append(dict(pond=test, sensor=s, method="offset_estimate",
                               r=np.corrcoef(est[ok & (day % iv >= 1)], true_off[ok & (day % iv >= 1)])[0, 1],
                               mae=np.mean(np.abs(est - true_off)[ok & (day % iv >= 1)])))
        offset_trace[(test, s)] = (true_off, est, nai)
    # ---- Experiment 5: downstream effects. Each pipeline is applied the same way to the
    # training ponds before the fish-health classifier is trained, so train and test match.
    def fit_clf(frames):
        X = pd.concat([health_features(f) for f in frames], ignore_index=True)
        y_ = pd.concat([f.health_status for f in frames], ignore_index=True)
        return lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, min_child_samples=100,
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
                                  verbose=-1, random_state=0).fit(X, y_)

    def trust(d):
        sc_, ff_, vf_ = tl.score(d)
        r_, _ = type_aware_repair(d, sc_, ff_, vf_, tclf)
        return r_, recalibrate(r_, vf_)

    clf_raw = fit_clf([ponds_m[p] for p in train_ps])
    clf_z = fit_clf([mask_rollingz(ponds_m[p]) for p in train_ps])
    clf_tl = fit_clf([trust(ponds_m[p])[1] for p in train_ps])
    y = m.health_status
    orig_tl = trust(m)[1]
    for seed in SEEDS:
        fx, flab, fev = inject(m, seed=seed * 100 + PONDS.index(test), n_events=16)
        rep, rep_cal = trust(fx)
        zmask = mask_rollingz(fx)
        conds_s = {"Original stream": (m, clf_raw), "Original + trust layer": (orig_tl, clf_tl),
                   "Injected faults, no screening": (fx, clf_raw),
                   "Injected faults + rolling z masking": (zmask, clf_z),
                   "Injected faults + type-aware repair": (rep, None),
                   "Injected faults + trust layer (repair + recalibration)": (rep_cal, clf_tl)}
        for name, (d, c) in conds_s.items():
            row = dict(pond=test, seed=seed, condition=name, **alarm_metrics(d, tr))
            if c is not None:
                row.update(health_metrics(y, c.predict(health_features(d))))
            row["reading_error"] = reading_error(d, tr, flab) if name.startswith("Injected") else np.nan
            ds_rows.append(row)
    print(test, f"{time.time() - t0:.0f}s", flush=True)

out = ROOT / "results"
R = pd.DataFrame(recal_rows); R.to_csv(out / "recalibration.csv", index=False)
D = pd.DataFrame(ds_rows); D.to_csv(out / "downstream.csv", index=False)
import pickle
pickle.dump(offset_trace, open(out / "offset_trace.pkl", "wb"))
print(R[R.method != "offset_estimate"].groupby(["sensor", "method"])[["mae", "mae_late", "p95"]].mean().round(4).to_string())
print(R[R.method == "offset_estimate"].groupby("sensor")[["r", "mae"]].agg(["mean", "std"]).round(3).to_string())
print(D.groupby("condition")[["macro_f1", "critical_recall", "false_critical_rate", "healthy_to_critical",
                              "false_alarm_h_per_day", "missed_alarm_frac", "reading_error"]]
      .agg(["mean", "std"]).round(3).to_string())
