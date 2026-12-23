"""Q1: best station climatology against the current stack. Window, hour rule and years are tuned on 2019-21 soundings with pools <= 2018 (never on DEV);
then DEV cases with pools <= 2020 (and <= 2021 as a check), b5 cases with pools <= 2018. Fair CRPS; the mean-swap sampling credit of the stack is added back."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
t0 = time.time(); C = wc.Clim(); rng = np.random.default_rng(0)
g = rng.normal(size=(20000, 20, 1)); assert abs(wc.fair(g, rng.normal(size=(20000, 1))).mean() * np.pi ** .5 - 1) < .02
CO = {}


def coef(st, last):
    if (st, last) not in CO: i = C.ix[st]; i = i[C.y[i] <= last]; CO[st, last] = wc.hmean(C.x[i].reshape(len(i), -1), wc.harm(C.d[i], C.hr[i]))
    return CO[st, last]


def members(st, doy, hour, last, spec, cap=400):
    win, hr, first, adj = spec; i = C.pool(st, doy, hour, last, win, hr, first)
    if len(i) > cap: i = i[np.random.default_rng(int(doy) * 100 + int(st)).choice(len(i), cap, replace=False)]
    x = C.x[i]
    if adj:   # move every member from its own day and hour to the target day and hour
        k = coef(st, last); m = wc.harm(np.array([doy]), np.array([hour])) @ k - wc.harm(C.d[i], C.hr[i]) @ k; x = x + m.reshape(x.shape).astype(np.float32)
    return x


def score(st, doy, hr, y, last, spec, cap=400):
    out = np.full(y.shape, np.nan)
    for n in range(len(y)): out[n] = wc.fair(members(st[n], doy[n], hr[n], last, spec, cap)[None], y[n][None])[0]
    return out


SP = {f"w{w}{'h' if q else ''}{'-15y' if f > 1991 else ''}{'+adj' if a else ''}": (w, q, f, a) for w, q, f, a in
      [(10, 2, 1991, 0), (20, 2, 1991, 0), (30, 2, 1991, 0), (45, 2, 1991, 0), (20, None, 1991, 0), (30, 2, 2004, 0), (30, 2, 1991, 1), (45, 2, 1991, 1), (60, 2, 1991, 1), (45, 2, 2004, 1), (45, None, 1991, 1)]}
tu = np.concatenate([(lambda i: i[rng.choice(len(i), min(45, len(i)), replace=False)])(ix[C.y[ix] == y]) for ix in C.ix for y in (2019, 2020, 2021)])
R = {n: wc.band(score(C.s[tu], C.d[tu], C.hr[tu], C.x[tu], 2018, s, 250)) for n, s in SP.items()}; bo = wc.Boot(C.s[tu]); ref = "w30h"
print("tuning set", len(tu), "soundings 2019-21, pools <= 2018; change against w30h, %", round(time.time() - t0), "s"); cells = list(R[ref]); best = {}
for c in cells: best[c] = min(R, key=lambda n: np.nanmean(R[n][c]))
print(pd.DataFrame({c: {n: bo.txt(R[n][c], R[ref][c]) for n in R} for c in cells}).to_string()); print("best", best)
save = {}
for tag, lasts in (("dev", (2020, 2021)), ("b5", (2018,))):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench(tag, tag + "_truth", k)
    st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy(); bo = wc.Boot(st)
    hv = np.mean([(lambda x: (x[:, :50].mean(1) - x[:, 50:].mean(1)) / 2)(wc.bench(tag, wc.bname(tag, f"gxs_lr4nf4k_s{s}"), k)) for s in (100, 200, 300)], 0) ** 2
    mod = []
    for f in wc.STACK:
        x = wc.bench(tag, wc.bname(tag, f), k); mod.append(wc.fair(x, y)); var = x.var(1, ddof=1)
    cr = {n: 100 * (a.mean() / 100 - b.mean()) / (2 * a.mean()) for (n, a), b in zip(wc.band(var).items(), wc.band(hv).values())}
    mb = wc.band(np.mean(mod, 0)); print(f"\n{tag}: {len(q)} cases; swap credit % {({a: round(float(b), 2) for a, b in cr.items()})}  mean fair CRPS {({a: round(float(np.nanmean(b)), 3) for a, b in mb.items()})}")
    old = wc.band(wc.fair(wc.bench(tag, tag + "_clim", k), y))
    print("station climatology against the stack (mean of a, b, c), fair, credit corrected, %  (> 0: the stack is better)"); print("  repo bank    ", {n: bo.txt(old[n], mb[n], -cr[n]) for n in cells})
    for last in lasts:
        sc = {n: wc.band(score(st, t.dayofyear.to_numpy(), t.hour.to_numpy(), y, last, SP[n], 1500)) for n in sorted(set(best.values()) | {"w30h"})}
        print(f"  tuned <= {last}", {n: bo.txt(sc[best[n]][n], mb[n], -cr[n]) for n in cells}); print(f"  w30h  <= {last}", {n: bo.txt(sc["w30h"][n], mb[n], -cr[n]) for n in cells})
        for n in cells: save[f"{tag}_{last}_{n}"] = sc[best[n]][n]
    for n in cells: save[f"{tag}_model_{n}"] = mb[n]
    print(round(time.time() - t0), "s")
np.savez(wc.S + "w1.npz", **save)
