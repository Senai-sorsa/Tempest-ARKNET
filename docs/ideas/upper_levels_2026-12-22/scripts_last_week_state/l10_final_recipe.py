"""The recipe put together from l3, l6, l7 (T). Usage: l10_final_recipe.py <cache dir>
18-32 km: own + old state and old chain error + step operator forecast (BL of l7). 34-48 km: the same on top of F1a run on corrected inputs. 50-64 km: F1a on corrected inputs, + operator forecast.
66-76 km: F1a on corrected inputs only. (The MLS map is not in it: tested apart in l7.)
No arm uses today's whole chain map (J of l7), which is not old information.
CAVEAT: the parts were chosen on 2015-21, so 2015-21 is slightly flattering here; 2022-23 was never used to choose and is printed as a look.
RULE (row s1.172): 5 d at least 5 % below own at 18-34 and 34-50 km, 95 % range below 0, 50-65 km not worse, 40 d control under 2 %."""
from lw import *
fx = np.load(W + "/l8_fx.npz")
R0, V0 = run(lambda k: {"own": own(k)}, {"chain": [], "own": ["own"]})
for L in (5, 10, 20, 40):
    lim = np.load(f"{W}/lim_{L}.npy", mmap_mode="r"); base = z_mB.astype("f4").copy(); base[:, 8:] = fx[str(L)][:, 0, 8:]
    def cols(k):
        f = np.asarray(F(L)[:, :, min(k, 16)], "f4"); return {"own": own(k), "B": sea(f), "L": sea(np.asarray(lim[:, :1, k], "f4"))}
    R, V = run(cols, {"BL": ["own", "B", "L"], "L": ["own", "L"], "0": ["own"]}, base); pick = np.where(Z < 50, 0, np.where(Z < 65, 1, 2)); r = np.stack([R["BL"], R["L"], R["0"]])[pick, :, np.arange(30)].T; v = np.stack([V["BL"], V["L"], V["0"]])[pick, :, np.arange(30)].T
    for nm, per in (("2015-21", JUD), ("2022-23 look", DEV)):
        for kd, kn in ((0, "MLS"), (1, "SABER")):
            for ln, ks in LAY.items(): m = per & (kind == kd); print(f"{nm} {kn} {ln} age {L:2d}: vs own {ratio(r, R0['own'], m, ks)} | vs chain {ratio(r, R0['chain'], m, ks)} | cov90 {cov(v, m, ks):.3f} | CRPS {np.nanmean(r[m][:, ks].astype('f4')):.2f} K", flush=True)
