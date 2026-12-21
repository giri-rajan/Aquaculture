"""Experiment 1-3: fault detection, sensor attribution, fault-type identification (leave-one-pond-out)."""
import json, time
import numpy as np
import pandas as pd
import lightgbm as lgb
from common import *
from methods import TrustLayer, RuleBased, RollingZ, IForest, AutoEnc

SEEDS = [11, 22, 33]
sens, truth = load()
base = base_stream(truth)
ponds = {p: base[base.pond_id == p].reset_index(drop=True) for p in PONDS}


def evaluate(scores, lab, events, attributes=True):
    """scores: windows x sensors (>1 flagged). lab: samples x sensors fault id."""
    nwin = len(scores)
    n = nwin * W
    lw = {s: lab[s].to_numpy()[:n].reshape(-1, W) for s in SENSORS}
    # window truth per sensor: >=50 % of samples in a fault
    wt = pd.DataFrame({s: (lw[s] >= 0).mean(1) >= 0.5 for s in SENSORS})
    any_t = wt.any(axis=1).to_numpy()
    flags = scores > 1.0
    any_p = flags.any(axis=1).to_numpy()
    tp = np.sum(any_p & any_t); fp = np.sum(any_p & ~any_t); fn = np.sum(~any_p & any_t)
    prec = tp / max(tp + fp, 1); rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    # false alarm episodes per day: runs of flagged windows with no overlap with any fault (+-1 h)
    touched = np.zeros(nwin, bool)
    for s in SENSORS:
        touched |= (lw[s] >= 0).any(1)
    touched = touched | np.roll(touched, 1) | np.roll(touched, -1)
    fa, i = 0, 0
    while i < nwin:
        if any_p[i]:
            j = i
            while j < nwin and any_p[j]:
                j += 1
            if not touched[i:j].any():
                fa += 1
            i = j
        else:
            i += 1
    days = n / (24 * STEPS_H)
    # event-level
    det, att, delay = [], [], []
    for _, ev in events.iterrows():
        w0, w1 = ev.start // W, (ev.end - 1) // W + 1
        fl = flags.iloc[w0:w1]
        hit = fl.any(axis=1).to_numpy()
        det.append(hit.any())
        if hit.any():
            delay.append(np.argmax(hit) * 1.0)  # hours (1 window = 1 h)
            if attributes:
                # sensor with the highest summed score over the flagged windows
                sc = scores.iloc[w0:w1][hit].sum()
                att.append(sc.idxmax() == ev.sensor)
    events = events.assign(detected=det)
    return dict(precision=prec, recall=rec, f1=f1, fa_per_day=fa / days,
                event_recall=float(np.mean(det)), attribution=float(np.mean(att)) if att else np.nan,
                median_delay_h=float(np.median(delay)) if delay else np.nan), events


rows, ev_rows, type_rows, ablation, sweep = [], [], [], [], []
t0 = time.time()
for test in PONDS:
    train_ps = [p for p in PONDS if p != test]
    # unlabelled training data lightly contaminated with faults (detector never sees labels)
    contam = [inject(ponds[p], seed=1000 + i, n_events=4)[0] for i, p in enumerate(train_ps)]
    methods = {"Static rules": RuleBased().fit(contam), "Rolling robust z": RollingZ().fit(contam),
               "Isolation Forest": IForest().fit(contam), "Autoencoder": AutoEnc().fit(contam)}
    tl = TrustLayer().fit(contam)
    # synthetic labelled faults on training ponds -> fault-type classifier
    Xt, yt = [], []
    for i, p in enumerate(train_ps):
        for k in range(3):
            fx, flab, fev = inject(ponds[p], seed=5000 + 10 * i + k, n_events=16)
            sc, feats, _ = tl.score(fx)
            for _, ev in fev.iterrows():
                w0, w1 = ev.start // W, (ev.end - 1) // W + 1
                f = feats[ev.sensor].iloc[w0:w1].copy()
                f = f[sc[ev.sensor].iloc[w0:w1].to_numpy() > 1.0]
                if len(f) == 0:
                    continue
                f["sensor"] = SENSORS.index(ev.sensor)
                Xt.append(f); yt += [ev.ftype] * len(f)
    Xt = pd.concat(Xt)
    clf = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, verbose=-1,
                             class_weight="balanced", random_state=0).fit(Xt, yt)
    for seed in SEEDS:
        fx, flab, fev = inject(ponds[test], seed=seed * 100 + PONDS.index(test), n_events=16)
        sc, feats, _ = tl.score(fx)
        allsc = {name: m.score(fx) for name, m in methods.items()}
        allsc["Proposed trust layer"] = sc
        for name, S in allsc.items():
            r, evr = evaluate(S, flab, fev, attributes=(name != "Isolation Forest"))
            rows.append(dict(method=name, pond=test, seed=seed, **r))
            ev_rows.append(evr.assign(pond=test, seed=seed, method=name))
            for c in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.4, 1.7, 2.0, 2.5, 3.0]:
                rc, _ = evaluate(S / c, flab, fev, attributes=False)
                sweep.append(dict(method=name, pond=test, seed=seed, c=c, **rc))
        for comp_name, comps in [("Cross-sensor residual only", ("cross",)),
                                 ("Temporal residual only", ("temporal",)),
                                 ("Without noise/flat-line statistics", ("cross", "temporal")),
                                 ("Full", ("cross", "temporal", "noise"))]:
            sca, _, _ = tl.score(fx, components=comps)
            ra, _ = evaluate(sca, flab, fev)
            ablation.append(dict(variant=comp_name, pond=test, seed=seed, **ra))
        # fault type: majority vote over flagged windows of the correct sensor
        for _, ev in fev.iterrows():
            w0, w1 = ev.start // W, (ev.end - 1) // W + 1
            f = feats[ev.sensor].iloc[w0:w1].copy()
            f = f[sc[ev.sensor].iloc[w0:w1].to_numpy() > 1.0]
            if len(f) == 0:
                continue
            f["sensor"] = SENSORS.index(ev.sensor)
            pred = pd.Series(clf.predict(f)).value_counts().idxmax()
            type_rows.append(dict(pond=test, seed=seed, sensor=ev.sensor, true=ev.ftype, pred=pred))
    print(test, f"{time.time() - t0:.0f}s", flush=True)

out = ROOT / "results"; out.mkdir(exist_ok=True)
R = pd.DataFrame(rows); R.to_csv(out / "detection_runs.csv", index=False)
pd.concat(ev_rows).to_csv(out / "events_all.csv", index=False)
pd.DataFrame(sweep).to_csv(out / "threshold_sweep.csv", index=False)
pd.DataFrame(type_rows).to_csv(out / "fault_types.csv", index=False)
pd.DataFrame(ablation).to_csv(out / "ablation_runs.csv", index=False)
cols = ["precision", "recall", "f1", "fa_per_day", "event_recall", "attribution", "median_delay_h"]
print(R.groupby("method")[cols].agg(["mean", "std"]).round(3).to_string())
A = pd.DataFrame(ablation)
print(A.groupby("variant")[cols].mean().round(3).to_string())
T = pd.DataFrame(type_rows)
print("type acc", (T.true == T.pred).mean(), len(T))
print(pd.crosstab(T.true, T.pred))
