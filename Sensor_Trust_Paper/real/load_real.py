import os, pathlib
REAL_DIR = pathlib.Path(os.environ.get("REAL_DATA_DIR", pathlib.Path(__file__).resolve().parents[3] / "Real Datasets"))
OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
import pandas as pd, numpy as np, glob, re
D = str(REAL_DIR) + "/"
def std_cols(df):
    m = {}
    for c in df.columns:
        lc = c.lower()
        if lc.startswith('temp'): m[c] = 'temperature_c'
        elif lc.startswith('turb'): m[c] = 'turbidity_ntu'
        elif 'oxygen' in lc: m[c] = 'do'
        elif lc.strip() == 'ph': m[c] = 'ph'
        elif lc.startswith('ammonia'): m[c] = 'ammonia'
        elif lc.startswith('nitrate'): m[c] = 'nitrate'
    return df.rename(columns=m)
def load_udanor():
    out = {}
    for f in sorted(glob.glob(D + "IoT*ond*.csv")):
        p = re.findall(r'(\d+)', f.split('/')[-1])[0]
        df = pd.read_csv(f, low_memory=False)
        tcol = df.columns[0]
        ts = df[tcol].astype(str).str.replace(' CET', '').str.replace(' UTC', '')
        df['timestamp'] = pd.to_datetime(ts, errors='coerce', utc=True).dt.tz_localize(None)
        df = std_cols(df)
        keep = ['timestamp', 'temperature_c', 'turbidity_ntu', 'do', 'ph', 'ammonia', 'nitrate']
        df = df[[c for c in keep if c in df.columns]].dropna(subset=['timestamp']).sort_values('timestamp')
        for c in keep[1:]:
            if c in df: df[c] = pd.to_numeric(df[c], errors='coerce')
        out['U' + p] = df.reset_index(drop=True)
    return out
if __name__ == "__main__":
    U = load_udanor()
    for k, d in U.items():
        print(k, len(d), d.timestamp.min(), d.timestamp.max(), "median dt s", d.timestamp.diff().dt.total_seconds().median())
        print(d.describe(percentiles=[.01,.5,.99]).T[['min','1%','50%','99%','max']].round(2).to_string())
