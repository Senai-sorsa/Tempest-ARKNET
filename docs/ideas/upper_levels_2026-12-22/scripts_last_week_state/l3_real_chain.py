"""Idea 1 on the real chain (net copy <= 2014 + F1a), T against MLS and SABER. Usage: l3_real_chain.py <cache dir>
Arms (all get the same bias, tide and spread refit per 15 deg band and season): chain = nothing more; own = + the chain's own anomaly and the same day's 16-18 km column;
 Sx = own + ERA5 anomaly x days old (split into zonal mean, waves 1, 2 with free phase shift, rest; + zonal-mean u); Dx = own + the chain's error x days ago (ERA5 minus chain);
 Bx = both; 1x = own + ONE column: total chain error x days ago (plain damping, no split). Above 50 km the source level stays at 50 km. raw = same level even above 50 km.
RULE (row s1.172, before the run): fit <= 2014, judge 2015-21. PASS: 5-day arm at least 5 % below the chain (the stricter own counts here) at 18-34 AND 34-50 km, 95 % range
below 0, 50-65 km not worse, 40-day control under 2 %. KILL: under 2 % at 34-50 km. 2022-23 printed only."""
from lw import *
src = lambda k: min(k, 16); LS = (5, 10, 20, 40, 365)
def cols(k):
    o = {"own": own(k)}
    for L in LS: f = np.asarray(F(L)[:, :, src(k)], "f4"); o[f"S{L}"] = sea(f[:, [0, 1, 2, 3, 4, 5, 12]]); o[f"D{L}"] = sea(f[:, 6:12]); o[f"1{L}"] = sea(f[:, [6, 7, 9, 11]].sum(1, keepdims=True))
    o["raw5"] = sea(np.asarray(F(5)[:, [0, 1, 2, 3, 4, 5, 12], k], "f4")); return o
A = {"chain": [], "own": ["own"], "raw5": ["own", "raw5"]}
for L in LS: A[f"S{L}"] = ["own", f"S{L}"]; A[f"D{L}"] = ["own", f"D{L}"]; A[f"B{L}"] = ["own", f"S{L}", f"D{L}"]; A[f"1{L}"] = ["own", f"1{L}"]
if __name__ == "__main__":
    R, V = run(cols, A)
    for nm, per in (("2015-21", JUD), ("2022-23 look", DEV)):
        for kd, kn in ((0, "MLS"), (1, "SABER")):
            m = per & (kind == kd)
            for ln, ks in LAY.items():
                print(f"== {nm} {kn} {ln} km  CRPS chain {np.nanmean(R['chain'][m][:, ks].astype('f4')):.2f} own {np.nanmean(R['own'][m][:, ks].astype('f4')):.2f} K; own vs chain {ratio(R['own'], R['chain'], m, ks)}; cov90 chain {cov(V['chain'], m, ks):.3f}")
                for a in list(R)[2:]:
                    if nm == "2015-21" or a in ("S5", "D5", "B5", "B10", "B40"): print(f"   {a:5s} vs own {ratio(R[a], R['own'], m, ks)}  vs chain {ratio(R[a], R['chain'], m, ks)}  cov90 {cov(V[a], m, ks):.3f}")
