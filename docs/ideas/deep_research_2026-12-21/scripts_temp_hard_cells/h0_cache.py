"""Cache T of every sounding (rows <= 2021 only) of the benchmark stations in the scratch folder argv[1]."""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
B = "data/kit/rebuild/"; b, d = pd.read_csv(B + "b5_cases.csv"), pd.read_csv(B + "dev_cases.csv"); d = d[d.year <= 2023]
st = sorted(set(b.station) | set(d.station)); print("stations b5, dev, union", b.station.nunique(), d.station.nunique(), len(st))
X, T, S = [], [], []
for i, s in enumerate(st):
    t, la, lo, el, p = EG.load_station(f"data/igra_heights/{s}.npz"); k = np.asarray(t.year <= 2021); x = p["T"][k].astype(np.float32); t = t[k]
    q = np.isfinite(x[:, 15:]).mean(1) > .5; X.append(x[q]); T.append(np.asarray(t[q], "datetime64[h]")); S.append(np.full(q.sum(), i, np.int16))
np.savez(sys.argv[1] + "/st_T.npz", x=np.concatenate(X), t=np.concatenate(T), s=np.concatenate(S), names=np.array(st))
print("soundings", sum(map(len, X)), "last", max(t.max() for t in T)); print("heights", EG.heights().tolist())
