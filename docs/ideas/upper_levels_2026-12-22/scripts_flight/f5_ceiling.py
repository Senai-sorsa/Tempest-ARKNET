"""How much room is left in the any-date landing point? DEV 2022-23, look only, nothing fitted.
Arms against the V3 recipe: hist = the station's own past balloons (dev_clim: same site, season and hour, earlier years), both = energy score of the two sets pooled half and half.
Also splits the landing error of the recipe: share of the squared error that is common to all cases of one station (fixed bias), of one station-season, and the rest (weather of the day).
Reading fixed before the run: if hist is less than 3 % better than the recipe at 3-12 km, any-date landing is at its limit and only live weather can improve it."""
import sys
sys.argv = [sys.argv[0]]
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/f1_landing.py", encoding="utf8").read().split("arms = sys.argv")[0])
R = "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap"
z, h = (dict(np.load(f"data/kit/rebuild/{a}.npz")) for a in (R, "dev_clim"))
X = np.stack([z["u"][dev], z["v"][dev]], -1); C = np.stack([h["u"][dev], h["v"][dev]], -1); mon = c.time_utc.astype(str).str[5:7].astype(int).to_numpy()[dev] if "time_utc" in c else None
us = np.unique(st); rng = np.random.default_rng(0); K = 40; fill = np.isfinite(Y).all(-1); yl = land(np.nan_to_num(Y)); fc = np.isfinite(C).all(-1); xl = land(np.nan_to_num(X)); cl_ = land(np.nan_to_num(C))
def boot(a, b, s):
    A = np.array([a[s == q].sum() for q in us]); B = np.array([b[s == q].sum() for q in us]); r = rng.integers(0, len(us), (2000, len(us))); g = 100 * (A[r].sum(1) / B[r].sum(1) - 1)
    return f"{100 * (A.sum() / B.sum() - 1):+.1f} % [{np.quantile(g, .025):+.1f},{np.quantile(g, .975):+.1f}]"
for i, t in enumerate(TOPS):
    ok = (fill | (H > t)).all(1) & np.isfinite(X).all((1, 2, 3)); mem = (fc | (H > t)).all(2); ok &= mem.sum(1) >= K; n = np.where(ok)[0]
    G = np.stack([cl_[j][rng.permutation(np.where(mem[j])[0])[:K], i] for j in n]); F = np.stack([xl[j][rng.permutation(X.shape[1])[:K], i] for j in n]); T = yl[n, i]; s = st[n]
    ef, eg, eb = es(F, T), es(G, T), es(np.concatenate([F[:, :K // 2], G[:, :K // 2]], 1), T)   # pooled: every pair counted once, members of both kinds
    e = T - xl[n, :, i].mean(1); sp = xl[n, :, i].var(1, ddof=1).sum(1); tot = (e ** 2).sum()
    def share(key):                                                                   # variance of group means, corrected for within-group noise
        b = 0.
        for q in np.unique(key):
            d = e[key == q]
            if len(d) > 1: b += len(d) * ((d.mean(0) ** 2).sum() - d.var(0, ddof=1).sum() / len(d))
        return b / tot
    se = np.array([f"{a}{((m_ % 12) // 3)}" for a, m_ in zip(s, mon[n])]); sy = np.array([f"{a}{b}" for a, b in zip(se, yr[dev][n])])
    print(f"top {t:6d} n {len(n)}: own past balloons vs recipe {boot(eg, ef, s)} | half and half {boot(eb, ef, s)} | error split: station bias {share(s):.3f}, station x season {share(se):.3f}, station x season x year {share(sy):.3f} | spread^2/err^2 {sp.sum() / tot:.2f}", flush=True)
