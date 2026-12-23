"""Arm 4: does better tropical u at 27-34 km (nets of a_fit.py) carry over above 36 km in the served chain (u = half F1a, half climatology layer tied to the 34 km value)?
Every tropical judge balloon 2016-21 that reached 34 km gives the real error profile of each net (mean minus balloon, 18-34 km; 0 at 18 km because the net gets the true value there) and its own spread.
Test 1: MERRA-2 columns (|lat| <= 20, 2016-21), same month, latitude within 6 deg: input = column + error of the net + made-up member spread (8 members), scored against MERRA-2 u at 36-76 km.
Test 2: rocketsondes |lat| < 15, 1969-88 (3-5 stations): error profile of a random judge balloon, same calendar month (another year, so only the size of the error is tested), scored against the rocket wind.
All nets use the same balloon and the same random members, so differences come from the nets alone. 'none' = no error at 18-34 km, the best any net can do.
RULE (before the run): 'carries over' if the arm beats q2same on u at 36-46 km by at least 1 % with the month (rockets: station-month) interval below 0 in BOTH tests; else 'does not reach'.
Usage: d_carry.py <rocket.npz> [why]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RKP = os.path.abspath(sys.argv[1])
import q as Qm, numpy as np
from q import te, y, LA, M, xy, inp, net, mix, mon, E as NE, EXT_M
UD = os.path.join(Qm.HERE, "..")
for f in ("scripts_upper_34_80", "scripts_main"): sys.path.insert(0, os.path.join(UD, f))
from common import load, crps_g, boot_ratio, bi, BANDS, ZO, uf
from w1_wind import layer, join
from w2_noisy import eps
import rocket_wind as rw
AR = ("q2same", "q2prev", "q7", "fade7", "phase2", "blend30"); I = te[(LA[te] <= 20) & (y[te] >= 2016)]; X, Y = xy(I)
ok = np.isfinite(Y[:, [NE - 1, 2 * NE - 1, 3 * NE - 1]]).all(1); I, X, Y = I[ok], X[ok], Y[ok]; print("balloons to 34 km", len(I), "months", len(np.unique(mon[I])), flush=True)
zi = uf.Z[:9]; zn = np.r_[18000.0, EXT_M]; ER, SD = {}, {}
for a in AR:
    e, d = np.zeros((3, len(I), 3, 9), "f4"), np.zeros((3, len(I), 3, 9), "f4")
    for s in range(3):
        m, sd = net(a, s)(inp(a, X, I)) if a != "blend30" else mix(I, net("trop30", s)(inp("trop30", X, I)), net("q2same", s)(X))
        r = m - Y; ix = np.arange(NE)
        for v in range(3):                                             # gaps between seen levels filled in height
            b = r[:, v * NE:(v + 1) * NE]; miss = ~np.isfinite(b)
            for j in np.flatnonzero(miss.any(1)): b[j, miss[j]] = np.interp(ix[miss[j]], ix[~miss[j]], b[j, ~miss[j]])
            for z, t in enumerate(zi):
                k = np.clip(np.searchsorted(zn, t) - 1, 0, NE - 1); w = (t - zn[k]) / (zn[k + 1] - zn[k]); bb, ss = np.c_[0 * b[:, :1], b], np.c_[0 * b[:, :1], sd[:, v * NE:(v + 1) * NE]]
                e[s, :, v, z] = (1 - w) * bb[:, k] + w * bb[:, k + 1]; d[s, :, v, z] = (1 - w) * ss[:, k] + w * ss[:, k + 1]
    ER[a], SD[a] = e, d
print("u error rms at 26 30 34 km:", {a: np.sqrt((ER[a][:, :, 0] ** 2).mean((0, 1)))[[4, 6, 8]].round(1).tolist() for a in AR}, flush=True)
B0 = uf.load()
def chain(d, pick, seed=3, nm=8):
    """d = columns, pick = balloon row for each column -> {arm: (mean, sd)} of served u at 36-76 km"""
    n = len(d["lat"]); s = np.arange(n) % 3; out = {}
    for a in ("none", *AR):
        rng = np.random.default_rng(seed); acc = []
        for _ in range(nm):
            Xm = d["X"].astype(float).copy()
            for i, v in ((0, 2), (1, 0), (2, 1)):
                z = eps(rng, n)
                if a != "none": Xm[:, i, :9] += ER[a][s, pick, v] + SD[a][s, pick, v] * z
            _, mu, sd = uf.predict(B0, dict(d, X=Xm, month=d["month"].astype(int), hour=d["hour"].astype(float))); acc.append((.5 * mu[:, 1] + .5 * layer(d, "u", Xm[:, 1, 8])[0], .5 * sd[:, 1]))
        m = np.stack([x[0] for x in acc]); v2 = np.stack([x[1] for x in acc]); out[a] = m.mean(0), np.sqrt(m.var(0, ddof=1) + (v2 ** 2).mean(0)); print("chain", a, flush=True)
    return out
def show(o, yy, clu, name):
    C = {a: np.where(np.isfinite(yy), crps_g(yy, *x), np.nan) for a, x in o.items()}; print(f"\n{name}: rows {len(yy)}, clusters {len(np.unique(clu))}; u CRPS change vs q2same by band {BANDS}; q2same itself " + " ".join("%.2f" % np.nanmean(C["q2same"][:, bi(*B)]) for B in BANDS))
    for a in o:
        if a != "q2same": print(f"  {a:8s}" + " | ".join("%+5.1f [%+.1f, %+.1f]" % boot_ratio(np.nanmean(C[a][:, bi(*B)], 1), np.nanmean(C["q2same"][:, bi(*B)], 1), clu) for B in BANDS) + " || mean only, rms m/s 36-46 km %.2f vs %.2f" % tuple(np.sqrt(np.nanmean((o[x][0] - yy)[:, bi(36, 46)] ** 2)) for x in (a, "q2same")))
rng = np.random.default_rng(1); d = join(load("saber", 2016, 2021), load("mls", 2016, 2021)); g = np.flatnonzero(np.abs(d["lat"]) <= 20)[::3]; d = {k: v[g] for k, v in d.items()}
mm = (d["year"].astype(int) - 1970) * 12 + d["month"].astype(int); lb, mb = M["lat"][I], mon[I]; pick = np.full(len(mm), -1)
for j in range(len(mm)):
    c = np.flatnonzero((mb == mm[j]) & (np.abs(lb - d["lat"][j]) <= 6))
    if len(c): pick[j] = rng.choice(c)
k = pick >= 0
if len(sys.argv) > 2:      # 'why' (added after the first run, which gave opposite answers in the two tests; explanation only, no pass)
    d = {a: v[k] for a, v in d.items()}; p0 = pick[k]; cm = M["mo"][I] - 1; yt = d["X"][:, 1, uf.OUT_K].astype(float); s = np.arange(len(p0)) % 3
    for lo, hi in ((0, 8), (8, 20.1)):
        g = (np.abs(d["lat"]) >= lo) & (np.abs(d["lat"]) < hi); u34 = d["X"][:, 1, 8].astype(float)
        print(f"|lat| {lo}-{hi:.0f}, n {g.sum()}: correlation of the net's u error at 34 km with the true u at 34 | 36 | 40 | 46 km; rms error 34 km", {a: [round(float(np.corrcoef(ER[a][s, p0, 0, 8][g], x[g])[0, 1]), 2) for x in (u34, yt[:, 0], yt[:, 2], yt[:, 5])] + [round(float(np.sqrt((ER[a][s, p0, 0, 8][g] ** 2).mean())), 1)] for a in AR})
    p1 = np.array([rng.choice(np.flatnonzero((cm == d["month"][j]) & (np.abs(lb - d["lat"][j]) <= 6))) for j in range(len(d["lat"]))])
    show(chain(d, p1), yt, mm[k], "Test 1b, MERRA-2 with the error of a balloon of the same calendar month in any year (error size only)"); sys.exit()
print("MERRA-2 columns", len(k), "with a balloon", k.sum()); d = {a: v[k] for a, v in d.items()}; show(chain(d, pick[k]), d["X"][:, 1, uf.OUT_K].astype(float), mm[k], "Test 1, MERRA-2")
sys.argv[1] = RKP; rw.RK = RKP; d = rw.rockets(); g = np.abs(d["lat"]) < 15; d = {a: v[g] for a, v in d.items()}; cm = M["mo"][I] - 1
pick = np.array([rng.choice(np.flatnonzero((cm == d["month"][j]) & (np.abs(lb - d["lat"][j]) <= 6))) for j in range(len(d["lat"]))])
clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]; print("stations", len(np.unique(d["st"]))); show(chain(d, pick), d["Y"][:, 0], clu, "Test 2, rocketsondes")
