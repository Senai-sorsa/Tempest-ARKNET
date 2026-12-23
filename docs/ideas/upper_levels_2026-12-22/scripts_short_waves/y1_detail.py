"""Detail layer 18-34 km for wind and T (short waves between the served heights 19..30 km every 1 km, 32, 34 km), fitted on fine balloons.
Usage: y1_detail.py <dir with bal_t>. Fit 2017-18, judge 2019.
Form: residual from the straight line through the served heights = spectral draw (broken power law) pinned to 0 at the served heights, times a table
amplitude per |lat| belt and band, times one lognormal size per layer. Wind components independent; T its own draw with its own spectrum.
RULE L3 (set 2026-12-23 before any number, w1_extract.py): grid + layer has D within [0.9, 1.1] of 2019 balloons at 100, 300, 500 m, 18-32 km; served heights
unchanged. Added here before running: belts <25, 25-50, >50 all reported, the rule is read on all belts pooled per band 18-24, 24-30, 30-34; and the
share of 100 m steps beyond the balloons' own 99.9 % level must be .5-2 times .1 %."""
import glob, os, sys
import numpy as np
P = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.npz")))]
X = np.concatenate([p["X"] for p in P]).astype("f4")[:, :, 200:]; yr = np.concatenate([p["year"] for p in P]); la = np.abs(np.concatenate([p["lat"] for p in P]))
Z = np.arange(18000, 34001, 10); H = np.r_[np.arange(18000, 30001, 1000), 32000, 34000]; ND = (H - 18000) // 10
SEG = np.clip(np.searchsorted(H, Z, side="right") - 1, 0, len(H) - 2); W = ((Z - H[SEG]) / np.diff(H)[SEG]).astype("f4")
line = lambda x: x[..., ND[SEG]] * (1 - W) + x[..., ND[SEG + 1]] * W
BANDS = ((18000, 24000), (24000, 30000), (30000, 34000)); BELT = (la >= 25).astype(int) + (la >= 50); BN = ("<25", "25-50", ">50")
DZ = [30, 50, 100, 200, 300, 500, 1000]
G = line(X); ok = np.isfinite(G)                       # layer counts only where both its ends were reached
X = np.where(ok, X, np.nan)
def D(x, band):
    a, b = [(q - 18000) // 10 for q in band]; s = x[..., a:b + 1]
    return np.array([np.nanmean((s[..., d // 10::3] - s[..., :-(d // 10):3][..., :s[..., d // 10::3].shape[-1]]) ** 2, dtype="f8") for d in DZ])
K = np.fft.rfftfreq(4096, 10.)
def spec(bs, bl, lb, n, rng):
    kb = 1 / lb; a = np.zeros_like(K); k = K[1:]; a[1:] = np.where(k <= kb, k ** (-(bl + 1) / 2), kb ** (-(bl + 1) / 2) * (k / kb) ** (-(bs + 1) / 2))
    w = np.fft.irfft((rng.standard_normal((n, len(K))) + 1j * rng.standard_normal((n, len(K)))) * a, n=4096)[:, :len(Z)]; return w - line(w)
fit, jud = yr < 2019, yr == 2019; rng = np.random.default_rng(0); amps = np.exp(np.linspace(np.log(1e-4), np.log(3), 260))
print("balloons fit", fit.sum(), "judge", jud.sum())
units = {}
for bs in (1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.4):
    for bl in np.arange(.4, 2.01, .2):
        for lb in (200., 400., 600., 800., 1000., 1500.):
            w = spec(bs, bl, lb, 250, rng); units[bs, round(float(bl), 1), lb] = [D(w, b) for b in BANDS]
TAB = {}
for vn, iv in (("wind", [0, 1]), ("T", [2])):
    for ib, band in enumerate(BANDS):
        for c in range(3):
            s = fit & (BELT == c); dx, dg = D(X[s][:, iv], band), D(G[s][:, iv], band); best = (9e9, None)
            for key, du in units.items():
                e = (np.log(dg + amps[:, None] ** 2 * du[ib]) - np.log(dx))[:, 1:]; e = (e ** 2).sum(1); i = int(e.argmin())
                if e[i] < best[0]: best = (e[i], key + (amps[i],))
            # patchiness: spread of the log layer variance beyond what the pinned Gaussian draw itself gives
            a, b = [(q - 18000) // 10 for q in band]; r = (X - G)[s][:, iv]; u = spec(*best[1][:3], 400, rng); segs = np.unique(SEG[a:b])
            lv = lambda q: np.concatenate([np.log(np.nanmean(q[..., SEG == j] ** 2, -1) + 1e-9).ravel() for j in segs]); v1 = lv(r); v1 = v1[np.isfinite(v1) & (v1 > -18)]
            TAB[vn, ib, c] = best[1] + (float(np.sqrt(max(np.var(v1) - np.var(lv(u)), 0)) / 2),)
            print(vn, band, BN[c], "slope<break %.1f slope>break %.1f break %d m amp %.4g size-spread %.2f" % TAB[vn, ib, c], "err %.4f" % best[0])
def layer(n_belt, vn, seed):
    rng = np.random.default_rng([seed, 1186, vn == "T"]); o = np.zeros((len(n_belt), len(Z)), "f4")
    for ib, (a, b) in enumerate(BANDS):
        for c in range(3):
            t = np.where(n_belt == c)[0]
            if not len(t): continue
            bs, bl, lb, am, sp = TAB[vn, ib, c]; w = spec(bs, bl, lb, len(t), rng) * am * np.exp(sp * rng.standard_normal((len(t), len(H) - 1)) - sp * sp)[:, SEG]
            m = (Z >= a) & (Z < b + (ib == 2)); o[np.ix_(t, m)] = w[:, m]
    return o
if __name__ == "__main__":
    J = np.where(jud)[0]; Y = G[J] + np.stack([layer(BELT[J], "wind", 1), layer(BELT[J], "wind", 2), layer(BELT[J], "T", 1)], 1)
    assert np.nanmax(np.abs((Y - G[J])[..., ND])) < 1e-4
    allok = True
    for vn, iv in (("wind", [0, 1]), ("T", [2])):
        for ib, band in enumerate(BANDS):
            for c in (None, 0, 1, 2):
                s = np.ones(len(J), bool) if c is None else BELT[J] == c
                t, g, m = (D(q[s][:, iv], band) for q in (X[J], G[J], Y)); rr = m / t; a, b = [(q - 18000) // 10 for q in band]
                f = lambda q: np.abs(q[s][:, iv][..., a + 10:b + 1] - q[s][:, iv][..., a:b - 9]); q9 = np.nanquantile(f(X[J]), .999); ex = np.nanmean((f(Y) > q9)[np.isfinite(f(Y))]) / .001
                good = bool(np.all((rr[[2, 4, 5]] > .9) & (rr[[2, 4, 5]] < 1.1))) and .5 < ex < 2
                if c is None: allok &= good
                print(f"{vn:4s} {band[0]//1000}-{band[1]//1000} {'all' if c is None else BN[c]:5s} n {s.sum():4d} D model/seen at {DZ}: " + " ".join(f"{x:.2f}" for x in rr) + " | straight line " + " ".join(f"{x:.2f}" for x in g / t) + f" | rare 100 m steps x{ex:.2f} {'ok' if good else 'OUT'}")
    print("RULE L3:", "PASS" if allok else "FAIL")
    r = (X - G)[J]; k = np.isfinite(r).all(1); a = {}
    rr = r - 0; ru, rv, rt = (np.where(k, rr[:, i], 0) for i in range(3)); c0 = lambda p, q: (p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum())
    print("links between residuals: u-v %.3f u-T %.3f v-T %.3f; T with height-shifted u (250 m) %.3f / %.3f" % (c0(ru, rv), c0(ru, rt), c0(rv, rt), c0(ru[:, 25:], rt[:, :-25]), c0(ru[:, :-25], rt[:, 25:])))
    np.savez(os.path.join(os.path.dirname(os.path.abspath(__file__)), "detail_18_34.npz"), keys=np.array([f"{a}|{b}|{c}" for a, b, c in TAB]), tab=np.array(list(TAB.values()), float), bands=np.array(BANDS), belts=np.array([0, 25, 50, 90]), H=H)
