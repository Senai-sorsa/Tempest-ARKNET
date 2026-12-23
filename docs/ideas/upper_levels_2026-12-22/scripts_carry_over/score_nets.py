"""Score of the nets.py variants: CRPS of 100 members (same noise for all, shipped 42 x 42 noise matrix) against `base`. Usage: score_nets.py <ref> <variants ...> ; ref 'ship' = strat_v2_fit2021."""
from co import *
ref, vs = sys.argv[1], sys.argv[2:]; BB = {"19-22": slice(0, 4), "23-26": slice(4, 8), "27-30": slice(8, 12), "32-34": slice(12, 14), "19-30": slice(0, 12)}
def load(v, nm, s, c, tp, sd0="0"):
    v, sd0 = v.split(":") if ":" in v else (v, "0"); n = len(c)
    if v == "ship": S = ext(c, tp, 11); return np.stack([S[k] for k in VARS], 2)
    z = np.load(f"{CACHE}/net_{v}_{sd0}.npz"); mu, sd = z[f"{nm}_{s}_mu"], z[f"{nm}_{s}_sd"]; e = (np.random.default_rng(11).standard_normal((n * 100, 3 * E)) @ EXT.L.T).reshape(n, 100, 3, E); return mu + sd * e
for nm, s in (("b5", "a"), ("dev", "a"))[:1 if any("Q" in v for v in vs) else 2]:
    c, X, tp, ot, oe, B = cases(nm, s); X = None; st = c.station.to_numpy(); lb = lat_band(c.lat); so = c.lat.to_numpy() < 0; mon = pd.DatetimeIndex(c.t).month.to_numpy(); O = np.stack([oe[k] for k in VARS], 1)
    def sc(v):
        q = load(v, nm, s, c, tp); r = np.stack([cr(q[:, :, i], O[:, i]) for i in range(3)], 1); return r, q.mean(1) - O
    P0, b0 = sc(ref); print(f"\n=== {nm} {s}: change vs {ref} (%), station bootstrap; bias in m/s, K")
    for v in vs:
        P, b = sc(v); print("--", v)
        for g, m in {"all": lb >= 0, **{BN[k]: lb == k for k in range(3)}, "50-90N DJFM": (lb == 2) & ~so & np.isin(mon, (12, 1, 2, 3)), "50-90S SON": (lb == 2) & so & np.isin(mon, (9, 10, 11))}.items():
            ch = boots(st[m]); print(f"{g:12s} n {m.sum():4d} " + " | ".join(f"{k} " + " ".join(f"{z}:{ch(np.nanmean(P[m][:, i, q], 1), np.nanmean(P0[m][:, i, q], 1))}" for z, q in BB.items()) + f" bias {np.nanmean(b0[m][:, i, :12]):+.2f}>{np.nanmean(b[m][:, i, :12]):+.2f}" for i, k in enumerate(VARS)))
