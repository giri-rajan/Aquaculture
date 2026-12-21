"""Fault-type classifier (trained on synthetic faults in training ponds) and type-aware repair."""
import numpy as np
import pandas as pd
import lightgbm as lgb
from common import SENSORS, W, STEPS_H, inject

DAY = 24 * STEPS_H


def train_type_classifier(tl, frames, seed0=5000):
    Xt, yt = [], []
    for i, f0 in enumerate(frames):
        for k in range(3):
            fx, flab, fev = inject(f0, seed=seed0 + 10 * i + k, n_events=16)
            sc, feats, _ = tl.score(fx)
            for _, ev in fev.iterrows():
                w0, w1 = ev.start // W, (ev.end - 1) // W + 1
                f = feats[ev.sensor].iloc[w0:w1].copy()
                f = f[sc[ev.sensor].iloc[w0:w1].to_numpy() > 1.0]
                if len(f) == 0:
                    continue
                f["sensor"] = SENSORS.index(ev.sensor)
                Xt.append(f); yt += [ev.ftype] * len(f)
    return lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, verbose=-1,
                              class_weight="balanced", random_state=0).fit(pd.concat(Xt), yt)


def runs(mask):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def type_aware_repair(df, scores, feats, virt, clf, merge_gap=2, allowed=None):
    """Each flagged run of windows gets one fault type; the repair keeps as much of the
    real signal as the fault type allows."""
    out = df.copy()
    log = []
    for s in SENSORS:
        fl = scores[s].to_numpy() > 1.0
        # bridge short gaps between flagged windows of the same fault
        for a, b in runs(~fl):
            if 0 < a and b < len(fl) and b - a <= merge_gap:
                fl[a:b] = True
        x = df[s].to_numpy().astype(float)
        g = virt[s]
        v = x.copy()
        for a, b in runs(fl):
            f = feats[s].iloc[a:b].copy(); f["sensor"] = SENSORS.index(s)
            ftype = pd.Series(clf.predict(f)).value_counts().idxmax()
            i0, i1 = a * W, min(b * W, len(x))
            pre = slice(max(0, i0 - DAY), i0)
            base = np.median((x - g)[pre]) if i0 > STEPS_H else 0.0
            seg = slice(i0, i1)
            if ftype == "spikes":
                med = pd.Series(x).rolling(7, center=True, min_periods=1).median().to_numpy()
                mad = pd.Series(np.abs(x - med)).rolling(STEPS_H, center=True, min_periods=1).median().to_numpy()
                bad = np.abs(x - med) > 4 * 1.4826 * mad + 1e-9
                v[seg] = np.where(bad[seg], med[seg], x[seg])
            elif ftype == "noise":
                v[seg] = pd.Series(x).rolling(STEPS_H, center=True, min_periods=1).median().to_numpy()[seg]
            elif ftype == "stuck":
                v[seg] = g[seg] + base
            else:   # bias, drift, fouling: remove the slowly varying offset, keep the dynamics
                r = pd.Series((x - g)).rolling(6 * STEPS_H, min_periods=1).median().to_numpy()
                v[seg] = x[seg] - (r[seg] - base)
            if allowed is not None and ftype not in allowed:
                v[seg] = x[seg]
            log.append(dict(sensor=s, start=i0, end=i1, ftype=ftype))
        out[s] = v
    return out, pd.DataFrame(log)
