"""Compares left-out-year predictions (nets.py, nets2.py, e5_simple.py). Folds 0-5 = 45 comparison stations, 1991-2020, years unseen; fold 6 = 2021, 14-day blocks (one year only, so a look). Rules are at the top of the scripts that made them.
Stack: mean = weighted mean of net and other model, spread = matching mix (moments); weight per variable and height band chosen on the other five blocks."""
from lib import *
S = os.environ["S34"]; L = lambda v, f: np.load(os.path.join(S, f"p_{v}_{f}.npz")); has = lambda v: all(os.path.exists(os.path.join(S, f"p_{v}_{f}.npz")) for f in range(7)); fm = lambda t: f"{t[0]:+5.1f} [{t[1]:+.1f},{t[2]:+.1f}]"
B = [L("base", f) for f in range(7)]; I = [b["i"] for b in B]; Y = [xy(i)[1] for i in I]; c0 = [crps_g(y, b["mu"], b["sd"]) for y, b in zip(Y, B)]; I6 = np.concatenate(I[:6]); yb = M["yr"][I6]; w6 = M["time"][I[6]].astype("datetime64[D]").astype(int) // 14; C0 = np.concatenate(c0[:6]); la = M["lat"][I6]; mo = M["mo"][I6]; ds = dssw(I6)
print("base: rmse/sd and cov90 in unseen years, u T by band:", {f"{v}{b}": (round(float(np.sqrt(np.nanmean(((np.concatenate(Y[:6]) - np.concatenate([x['mu'] for x in B[:6]])) / np.concatenate([x['sd'] for x in B[:6]]))[:, cols(v, b)] ** 2))), 3), round(float(np.nanmean(np.where(np.isfinite(np.concatenate(Y[:6])[:, cols(v, b)]), np.abs((np.concatenate(Y[:6]) - np.concatenate([x['mu'] for x in B[:6]])) / np.concatenate([x['sd'] for x in B[:6]]))[:, cols(v, b)] < 1.645, np.nan))), 3)) for v in "uT" for b in BAND})
def table(n, c):
    C = np.concatenate(c[:6]); print(f"\n{n}: CRPS change vs the base net, %, [95 % CI]: six left-out blocks (year blocks) | 2021 (14-day blocks)")
    for v in VARS: print(f"  {v}", "  ".join(f"{b} {fm(boot(np.nanmean((C - C0)[:, cols(v, b)], 1), yb, np.nanmean(C0[:, cols(v, b)], 1)))} | {fm(boot(np.nanmean((c[6] - c0[6])[:, cols(v, b)], 1), w6, np.nanmean(c0[6][:, cols(v, b)], 1)))} ;" for b in BAND))
    G = {"tropics": np.abs(la) < 15, "15-50": (np.abs(la) >= 15) & (np.abs(la) <= 50), "N>50 winter": (la > 50) & np.isin(mo, (11, 12, 1, 2, 3)), "N>50, 0-45 d after warming": (la > 50) & (ds >= 0) & (ds <= 45), "S<-50": la < -50}
    for v in "uT": cc = np.r_[cols(v, "23-26"), cols(v, "27-30"), cols(v, "32-34")]; print(f"  {v} 23-34 km:", "  ".join(f"{g} {fm(boot(np.nanmean((C - C0)[q][:, cc], 1), yb[q], np.nanmean(C0[q][:, cc], 1)))}" for g, q in G.items()))
W = np.array([0, .1, .2, .3, .4, .5, .6, .8])
for v in ("state1", "state30", "mix", "eof", "knn"):
    if not has(v): print("\n", v, "not run"); continue
    Q = [L(v, f) for f in range(7)]; table(v, [q["crps"] if "crps" in q.files else crps_g(y, q["mu"], q["sd"]) for q, y in zip(Q, Y)])
    if v in ("mix", "state1", "state30"): continue
    cs = [np.stack([crps_g(y, (1 - w) * b["mu"] + w * q["mu"], np.sqrt((1 - w) * b["sd"] ** 2 + w * q["sd"] ** 2 + w * (1 - w) * (b["mu"] - q["mu"]) ** 2)) for w in W]) for y, b, q in zip(Y, B, Q)]; out = []
    for f in range(7):
        o = np.empty_like(cs[f][0])
        for vv in VARS:
            for b in BAND: cc = cols(vv, b); k = np.argmin([np.mean([np.nanmean(cs[g][a][:, cc]) for g in range(6) if g != f]) for a in range(len(W))]); o[:, cc] = cs[f][k][:, cc]
        out.append(o)
    table(f"stack net + {v}", out)
