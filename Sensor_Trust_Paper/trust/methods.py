"""Detectors: proposed cross-sensor trust layer and four baselines. All work per pond frame (index 0..N-1)."""
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.ensemble import IsolationForest
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from common import SENSORS, W, STEPS_H

EPS = 1e-6
TRANSFORM = {"temperature_c": (lambda v: v, lambda v: v),
             "tds_ppm": (np.log, np.exp),
             "turbidity_ntu": (np.log1p, np.expm1),
             "ph": (lambda v: v, lambda v: v)}


def hour_feats(ts):
    h = ts.dt.hour + ts.dt.minute / 60
    return np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)


def cross_features(df, target):
    f = pd.DataFrame(index=df.index)
    for s in SENSORS:
        if s == target:
            continue
        v = TRANSFORM[s][0](df[s].clip(lower=1e-3) if s != "temperature_c" and s != "ph" else df[s])
        f[s] = v
        f[s + "_m1"] = v.rolling(STEPS_H, min_periods=1).mean()
        f[s + "_m6"] = v.rolling(6 * STEPS_H, min_periods=1).mean()
        f[s + "_d1"] = v - v.shift(STEPS_H).bfill()
        f[s + "_s6"] = v.rolling(6 * STEPS_H, min_periods=2).std().bfill()
    f["hs"], f["hc"] = hour_feats(df.timestamp)
    return f


def window_mean(a):
    n = len(a) // W * W
    return np.nanmean(a[:n].reshape(-1, W), axis=1)


class TrustLayer:
    """Self-supervised: virtual sensors learnt from unlabelled data; thresholds from the
    training residual distribution. No fault labels are used for detection."""

    def __init__(self, q=99.5, commission_days=7, baseline="commission"):
        self.q = q
        self.baseline = baseline
        self.commission = commission_days * 24 * STEPS_H
        self.models, self.stats, self.tau = {}, {}, {}

    # ---------- per-sample residuals
    def _resid(self, df, s):
        fwd, inv = TRANSFORM[s]
        y = fwd(df[s].clip(lower=1e-3)) if s in ("tds_ppm", "turbidity_ntu") else df[s]
        pred = self.models[s].predict(cross_features(df, s))
        e = (y.to_numpy() - pred)
        g_phys = inv(pred)
        x = df[s].to_numpy()
        med = pd.Series(x).shift(1).rolling(7, min_periods=1).median().bfill().to_numpy()
        h = x - med
        return e, h, g_phys

    def _window_stats(self, df, s, e, h):
        st = self.stats[s]
        # commissioning: the first days after installation/calibration set this pond's residual baseline
        if self.baseline == "train" and "e_sc" in st:
            ze = (e - st["e_med"]) / st["e_sc"]
            zh = np.abs(h) / st["h_sc"]
        else:
            c = e[:self.commission]
            med = np.median(c)
            sc = 1.4826 * np.median(np.abs(c - med)) + EPS
            ze = (e - med) / sc
            hc = h[:self.commission]
            zh = np.abs(h) / (1.4826 * np.median(np.abs(hc)) + EPS)
        x = df[s].to_numpy()
        n = len(x) // W * W
        m1 = window_mean(ze)
        m6 = pd.Series(m1).rolling(6, min_periods=1).mean().to_numpy()
        m24 = pd.Series(m1).rolling(24, min_periods=1).mean().to_numpy()
        spk = np.nanmax(zh[:n].reshape(-1, W), axis=1)
        dx = np.diff(x, prepend=x[0])[:n].reshape(-1, W)
        dstd = np.log(np.std(dx[:, 1:], axis=1) + st["d_eps"])
        flat = np.mean(np.abs(dx[:, 1:]) < 1e-9, axis=1)
        slope = pd.Series(m1).diff(6).fillna(0).to_numpy() / 6
        return pd.DataFrame(dict(m1=m1, m6=m6, m24=m24, spk=spk, dstd=dstd, flat=flat, slope=slope))

    def fit(self, train_frames):
        tr = pd.concat(train_frames, ignore_index=True)
        for s in SENSORS:
            X = pd.concat([cross_features(f, s) for f in train_frames], ignore_index=True)
            fwd = TRANSFORM[s][0]
            y = fwd(tr[s].clip(lower=1e-3)) if s in ("tds_ppm", "turbidity_ntu") else tr[s]
            m = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.05, num_leaves=31,
                                  min_child_samples=50, subsample=0.8, subsample_freq=1,
                                  colsample_bytree=0.8, verbose=-1, random_state=0)
            m.fit(X, y)
            self.models[s] = m
        # residual scales and thresholds from training ponds
        for s in SENSORS:
            es, hs, ds = [], [], []
            for f in train_frames:
                e, h, _ = self._resid(f, s)
                es.append(e); hs.append(h)
                x = f[s].to_numpy(); n = len(x) // W * W
                dx = np.diff(x, prepend=x[0])[:n].reshape(-1, W)
                ds.append(np.std(dx[:, 1:], axis=1))
            e = np.concatenate(es); h = np.concatenate(hs); d = np.concatenate(ds)
            med = np.median(e)
            self.stats[s] = dict(e_med=med, e_sc=1.4826 * np.median(np.abs(e - med)) + EPS,
                                 h_sc=1.4826 * np.median(np.abs(h)) + EPS,
                                 d_eps=max(np.median(d) * 0.01, 1e-6))
            ws = pd.concat([self._window_stats(f, s, *self._resid(f, s)[:2]) for f in train_frames])
            ws["dstd"] -= np.median(ws.dstd)
            self.stats[s]["dstd_med"] = np.median(np.concatenate(
                [self._window_stats(f, s, *self._resid(f, s)[:2]).dstd for f in train_frames]))
            self.tau[s] = dict(m1=np.percentile(np.abs(ws.m1), self.q), m6=np.percentile(np.abs(ws.m6), self.q),
                               m24=np.percentile(np.abs(ws.m24), self.q), spk=np.percentile(ws.spk, self.q),
                               up=np.percentile(ws.dstd, self.q), lo=np.percentile(ws.dstd, 100 - self.q),
                               flat=max(np.percentile(ws.flat, self.q), 0.5))
        return self

    def score(self, df, components=("cross", "temporal", "noise")):
        """Returns per-sensor window scores (>1 = fault), window features and virtual-sensor estimates."""
        scores, feats, virt = {}, {}, {}
        for s in SENSORS:
            e, h, g = self._resid(df, s)
            ws = self._window_stats(df, s, e, h)
            ws["dstd"] -= self.stats[s]["dstd_med"]
            t = self.tau[s]
            parts = []
            if "cross" in components:
                # long-horizon means only count while the current hour still deviates the same way,
                # so the score does not linger for a day after a fault has cleared
                live6 = np.clip(np.sign(ws.m6) * ws.m1 / (0.3 * t["m1"]), 0, None)
                live24 = np.clip(np.sign(ws.m24) * ws.m1 / (0.3 * t["m1"]), 0, None)
                parts += [np.abs(ws.m1) / t["m1"],
                          np.minimum(np.abs(ws.m6) / t["m6"], live6),
                          np.minimum(np.abs(ws.m24) / t["m24"], live24)]
            if "temporal" in components:
                parts += [ws.spk / t["spk"]]
            if "noise" in components:
                parts += [ws.dstd / t["up"], ws.dstd / t["lo"], ws.flat / t["flat"]]
            scores[s] = np.max(np.vstack(parts), axis=0)
            feats[s] = ws
            virt[s] = g
        return pd.DataFrame(scores), feats, virt


# ------------------------------------------------------------------ baselines
def window_basic_feats(df):
    n = len(df) // W * W
    out = {}
    for s in SENSORS:
        x = df[s].to_numpy()[:n].reshape(-1, W)
        dx = np.diff(x, axis=1)
        out[s + "_mean"] = x.mean(1); out[s + "_std"] = x.std(1)
        out[s + "_min"] = x.min(1); out[s + "_max"] = x.max(1); out[s + "_dstd"] = dx.std(1)
    return pd.DataFrame(out)


class RuleBased:
    """Static rules used in practice: physical range, rate of change, flat-line."""
    LIM = {"temperature_c": (10, 40, 1.0), "tds_ppm": (30, 3000, None), "turbidity_ntu": (0, 400, 30),
           "ph": (4, 11, 0.3)}

    def fit(self, frames):
        return self

    def score(self, df):
        n = len(df) // W * W
        sc = {}
        for s in SENSORS:
            lo, hi, roc = self.LIM[s]
            x = df[s].to_numpy()
            d = np.abs(np.diff(x, prepend=x[0]))
            if s == "tds_ppm":
                bad_roc = d > 0.15 * np.maximum(x, 1)
            else:
                bad_roc = d > roc
            bad = (x < lo) | (x > hi) | bad_roc
            b = bad[:n].reshape(-1, W).any(1)
            flat = (d[:n].reshape(-1, W)[:, 1:] < 1e-9).all(1)
            sc[s] = (b | flat).astype(float) * 2
        return pd.DataFrame(sc)


class RollingZ:
    """Hampel-style robust z-score against a 24-h causal median."""
    def __init__(self, z=5.0):
        self.z = z

    def fit(self, frames):
        return self

    def score(self, df):
        n = len(df) // W * W
        sc = {}
        for s in SENSORS:
            x = df[s]
            med = x.rolling(24 * STEPS_H, min_periods=STEPS_H).median().bfill()
            mad = (x - med).abs().rolling(24 * STEPS_H, min_periods=STEPS_H).median().bfill() * 1.4826 + 1e-6
            z = np.abs((x - med) / mad).to_numpy()
            sc[s] = np.max(z[:n].reshape(-1, W), axis=1) / self.z
        return pd.DataFrame(sc)


class IForest:
    def __init__(self, q=99.5):
        self.q = q

    def fit(self, frames):
        X = pd.concat([window_basic_feats(f) for f in frames])
        self.sc = StandardScaler().fit(X)
        self.m = IsolationForest(n_estimators=300, random_state=0).fit(self.sc.transform(X))
        s = -self.m.score_samples(self.sc.transform(X))
        self.t = np.percentile(s, self.q)
        return self

    def score(self, df):
        s = -self.m.score_samples(self.sc.transform(window_basic_feats(df))) / self.t
        return pd.DataFrame({k: s for k in SENSORS})   # no sensor attribution


class AutoEnc:
    """Dense autoencoder on 1-h window features; per-sensor reconstruction error."""
    def __init__(self, q=99.5):
        self.q = q

    def fit(self, frames):
        X = pd.concat([window_basic_feats(f) for f in frames])
        self.cols = X.columns
        self.sc = StandardScaler().fit(X)
        Z = self.sc.transform(X)
        self.m = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=300, random_state=0,
                              early_stopping=True).fit(Z, Z)
        err = self._err(Z)
        self.t = {s: np.percentile(err[s], self.q) for s in SENSORS}
        return self

    def _err(self, Z):
        R = (self.m.predict(Z) - Z) ** 2
        R = pd.DataFrame(R, columns=self.cols)
        return {s: R[[c for c in self.cols if c.startswith(s)]].mean(1).to_numpy() for s in SENSORS}

    def score(self, df):
        err = self._err(self.sc.transform(window_basic_feats(df)))
        return pd.DataFrame({s: err[s] / self.t[s] for s in SENSORS})
