"""Shared data loading, fault injection and window utilities for the sensor-trust study."""
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SENSORS = ["temperature_c", "tds_ppm", "turbidity_ntu", "ph"]
SHORT = {"temperature_c": "Temp", "tds_ppm": "TDS", "turbidity_ntu": "Turbidity", "ph": "pH"}
TRUE_COL = {"temperature_c": "true_temperature_c", "tds_ppm": "true_tds_ppm",
            "turbidity_ntu": "true_turbidity_ntu", "ph": "true_ph"}
PONDS = ["P1", "P2", "P3", "P4", "P5"]
W = 12                      # samples per 1-h window (5-min sampling)
STEPS_H = 12
FAULT_TYPES = ["bias", "drift", "stuck", "noise", "spikes", "fouling"]
# characteristic scale of a fault per sensor, in physical units
SCALE = {"temperature_c": 1.0, "tds_ppm": 0.10, "turbidity_ntu": 10.0, "ph": 0.30}   # tds is relative
VALID = {  # which fault types are physically plausible for which sensor
    "temperature_c": ["bias", "drift", "stuck", "noise", "spikes"],
    "tds_ppm": ["bias", "drift", "stuck", "noise", "spikes", "fouling"],
    "turbidity_ntu": ["bias", "drift", "stuck", "noise", "spikes", "fouling"],
    "ph": ["bias", "drift", "stuck", "noise", "spikes", "fouling"],
}


def load():
    sens = pd.read_csv(ROOT / "training/aquaculture_fish_health_dataset.csv", parse_dates=["timestamp"])
    truth = pd.read_csv(ROOT / "training/aquaculture_ground_truth.csv", parse_dates=["timestamp"])
    return sens, truth


def hard_clean(df):
    """Rules every deployment already applies: sentinel/rail values, impossible ranges, gaps.
    Returns cleaned frame and a boolean frame of what was removed."""
    out = df.copy()
    rm = pd.DataFrame(False, index=df.index, columns=SENSORS)
    rm["temperature_c"] = (df.temperature_c <= -100) | (df.temperature_c > 50)
    rm["ph"] = (df.ph <= 0.01) | (df.ph >= 14.0)
    rm["tds_ppm"] = (df.tds_ppm < 0) | (df.tds_ppm > 5000)
    rm["turbidity_ntu"] = (df.turbidity_ntu < 0) | (df.turbidity_ntu > 3000)
    for s in SENSORS:
        out.loc[rm[s], s] = np.nan
    return out, rm


def fill(df):
    out = df.copy()
    for s in SENSORS:
        out[s] = out.groupby("pond_id")[s].transform(lambda x: x.interpolate(limit_direction="both"))
    return out


def base_stream(truth, seed=7):
    """A well-maintained sensor stream: truth + realistic noise/quantisation, no drift or fouling.
    TDS keeps the missing temperature compensation of the real firmware (systematic, not a fault)."""
    rng = np.random.default_rng(seed)
    n = len(truth)
    t = truth.true_temperature_c.to_numpy()
    b = pd.DataFrame({"timestamp": truth.timestamp, "pond_id": truth.pond_id})
    b["temperature_c"] = np.round((t + rng.normal(0, 0.08, n)) / 0.0625) * 0.0625
    b["tds_ppm"] = np.round(truth.true_tds_ppm * (1 + 0.02 * (t - 25)) * (1 + rng.normal(0, 0.015, n)) / 1.612) * 1.612
    tu = truth.true_turbidity_ntu.to_numpy()
    b["turbidity_ntu"] = np.clip(np.round((tu + rng.normal(0, 1.0, n) + tu * rng.normal(0, 0.03, n)) / 0.474) * 0.474, 0, None)
    b["ph"] = np.round((truth.true_ph + rng.normal(0, 0.03, n)) / 0.003626) * 0.003626
    return b


def inject(df_pond, seed, n_events=16, min_gap_h=6, start_day=8):
    """Inject labelled faults into one pond's stream (index must be 0..N-1).
    Returns faulty frame, per-sample label frame (fault id or -1) and event table."""
    rng = np.random.default_rng(seed)
    x = df_pond.copy().reset_index(drop=True)
    N = len(x)
    lab = pd.DataFrame(-1, index=x.index, columns=SENSORS)
    busy = np.zeros(N, bool)
    events = []
    tries = 0
    while len(events) < n_events and tries < 5000:
        tries += 1
        s = SENSORS[rng.integers(len(SENSORS))]
        ftype = VALID[s][rng.integers(len(VALID[s]))]
        dur_h = {"bias": (12, 48), "drift": (48, 120), "stuck": (6, 36), "noise": (6, 24),
                 "spikes": (6, 24), "fouling": (24, 72)}[ftype]
        D = int(rng.uniform(*dur_h) * STEPS_H)
        st = int(rng.integers(start_day * 24 * STEPS_H, N - D - 1))
        lo, hi = max(0, st - min_gap_h * STEPS_H), min(N, st + D + min_gap_h * STEPS_H)
        if busy[lo:hi].any():
            continue
        busy[lo:hi] = True
        seg = slice(st, st + D)
        v = x[s].to_numpy().copy()
        m = rng.uniform(1.5, 3.0)
        sc = SCALE[s] * (np.nanmedian(v) if s == "tds_ppm" else 1.0)
        sign = rng.choice([-1, 1])
        k = np.arange(D)
        if ftype == "bias":
            v[seg] += sign * m * sc
        elif ftype == "drift":
            v[seg] += sign * 1.5 * m * sc * k / D
        elif ftype == "stuck":
            v[seg] = v[st]
        elif ftype == "noise":
            v[seg] += rng.normal(0, 0.6 * m * sc, D)
        elif ftype == "spikes":
            hit = rng.random(D) < 0.10
            v[seg] += hit * rng.choice([-1, 1], D) * rng.uniform(3, 6, D) * sc
        elif ftype == "fouling":     # sluggish membrane: low-pass response + slow offset
            tau = rng.uniform(2, 6) * STEPS_H
            a = 1 - np.exp(-1 / tau)
            y = np.empty(D); y[0] = v[st]
            for i in range(1, D):
                y[i] = y[i - 1] + a * (v[st + i] - y[i - 1])
            v[seg] = y + sign * 0.8 * m * sc * k / D
        if s == "turbidity_ntu":
            v = np.clip(v, 0, None)
        x[s] = v
        lab.loc[st:st + D - 1, s] = len(events)
        events.append(dict(event=len(events), sensor=s, ftype=ftype, start=st, end=st + D,
                           dur_h=D / STEPS_H, magnitude=m))
    return x, lab, pd.DataFrame(events)


def windows_index(N):
    return np.arange(N) // W
