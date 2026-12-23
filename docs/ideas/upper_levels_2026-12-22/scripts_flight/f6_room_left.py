"""Where do a station's own past balloons (real profiles) beat the V3 recipe? Those are the faults still left at 0-18 km. DEV 2022-23, look only.
Fair CRPS ratio own past / recipe, station bootstrap; 40 members each. Blocks: single heights, changes over a layer, products that couple variables. Below -3 % with the range below 0 = marked <<."""
import sys
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/f1_landing.py", encoding="utf8").read().split("arms = sys.argv")[0])
R = "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap"; K = 40; us = np.unique(st); rng = np.random.default_rng(0)
z, h = (dict(np.load(f"data/kit/rebuild/{a}.npz")) for a in (R, "dev_clim")); V = ("u", "v", "T")
F, G, T = np.stack([z[v][dev] for v in V], -1).astype(float), np.stack([h[v][dev] for v in V], -1).astype(float), np.stack([y[v][dev] for v in V], -1).astype(float)
mem = np.isfinite(G).all((2, 3)); ok = np.isfinite(F).all((1, 2, 3)) & (mem.sum(1) >= K); n = np.where(ok)[0]; s = st[n]
G = np.stack([G[j][rng.permutation(np.where(mem[j])[0])[:K]] for j in n]); F = np.stack([F[j][rng.permutation(F.shape[1])[:K]] for j in n]); T = T[n]; print("cases", len(n), "stations", len(np.unique(s)))
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
def line(name, f, unit=1.):
    a, b, t = f(G), f(F), f(T[:, None])[:, 0]; g = np.isfinite(t); q = lambda x: np.where(g, crps(x, np.where(g, t, 0.)), np.nan); ca, cb = q(a), q(b); A = np.array([np.nansum(ca[s == k]) for k in us]); B = np.array([np.nansum(cb[s == k]) for k in us])
    r = rng.integers(0, len(us), (1000, len(us))); v = 100 * (A[r].sum(1) / B[r].sum(1) - 1); lo, hi = np.quantile(v, [.025, .975]); m = 100 * (A.sum() / B.sum() - 1)
    cov = lambda x: np.nanmean(np.where(g, (t >= np.quantile(x, .05, 1)) & (t <= np.quantile(x, .95, 1)), np.nan))
    print(f"  {name:34s} own past vs recipe {m:+6.1f} % [{lo:+.1f},{hi:+.1f}] in 5-95 % recipe {cov(b):.3f} own {cov(a):.3f} | mean seen {np.nanmean(t):8.3f} recipe {np.nanmean(b[g]):8.3f} own {np.nanmean(a[g]):8.3f}" + ("  <<" if m < -3 and hi < 0 else ""), flush=True)
B_ = [(10, 60), (60, 300), (300, 1000), (1000, 3000), (3000, 6000), (6000, 10000), (10000, 14000), (14000, 18000)]
at = lambda x, z0: x[:, :, int(np.argmin(abs(H - z0)))]
for vi, v in enumerate(V):
    print(v)
    for z0 in (10, 100, 500, 1000, 2000, 4000, 7000, 10000, 12000, 14000, 16000, 18000): line(f"{v} at {z0} m", lambda x: at(x, z0)[..., vi])
    for a, b in B_: line(f"{v} change {a}-{b} m", lambda x: at(x, b)[..., vi] - at(x, a)[..., vi])
print("coupled")
sp = lambda x: np.hypot(x[..., 0], x[..., 1])
def rho_int(x, a, b):                                                                # ln pressure drop over a layer
    k = (H >= a) & (H <= b); return np.trapezoid(9.80665 / 287.05 / x[:, :, k, 2], H[k], axis=2)
for z0 in (10, 100, 1000, 5000, 10000, 12000, 16000): line(f"speed at {z0} m", lambda x: at(sp(x), z0))
line("ln p drop 0-5 km (x100)", lambda x: 100 * rho_int(x, 0, 5100)); line("ln p drop 0-18 km (x100)", lambda x: 100 * rho_int(x, 0, 18100))
line("ln density at 10 km (x100)", lambda x: 100 * (-rho_int(x, 0, 10100) - np.log(at(x, 10000)[..., 2]))); line("ln density at 16 km (x100)", lambda x: 100 * (-rho_int(x, 0, 16100) - np.log(at(x, 16000)[..., 2])))
gT = lambda x: 1e3 * np.diff(x[..., 2], axis=2) / np.diff(H)
lowk = H[1:] <= 3000; up = H[:-1] >= 5000
line("strongest inversion 0-3 km (K/km)", lambda x: gT(x)[:, :, lowk].max(2)); line("steepest lapse 0-3 km", lambda x: gT(x)[:, :, lowk].min(2)); line("strongest inversion 5-18 km", lambda x: gT(x)[:, :, up].max(2)); line("steepest lapse 5-18 km", lambda x: gT(x)[:, :, up].min(2))
line("coldest T 8-18 km", lambda x: x[:, :, H >= 8000, 2].min(2)); line("height of coldest T (km)", lambda x: H[H >= 8000][x[:, :, H >= 8000, 2].argmin(2)] / 1e3)
line("top speed 0-18 km", lambda x: sp(x).max(2)); line("height of top speed (km)", lambda x: H[sp(x).argmax(2)] / 1e3); line("top speed 0-3 km", lambda x: sp(x)[:, :, H <= 3000].max(2))
line("lowest speed 1-18 km", lambda x: sp(x)[:, :, H >= 1000].min(2)); line("turning 0-3 km (cos)", lambda x: (at(x, 10)[..., :2] * at(x, 3000)[..., :2]).sum(-1) / (at(sp(x), 10) * at(sp(x), 3000) + 1e-3))
line("turning 3-12 km (cos)", lambda x: (at(x, 3000)[..., :2] * at(x, 12000)[..., :2]).sum(-1) / (at(sp(x), 3000) * at(sp(x), 12000) + 1e-3))
line("storm-like: bulk shear 0-6 km", lambda x: np.hypot(*np.moveaxis(at(x, 6000)[..., :2] - at(x, 10)[..., :2], -1, 0)))
line("v x T product at 5 km (heat flux)", lambda x: at(x, 5000)[..., 1] * (at(x, 5000)[..., 2] - 260)); line("roughness u (mean |2nd diff|)", lambda x: abs(np.diff(x[..., 0], 2, axis=2)).mean(2)); line("roughness T (mean |2nd diff|)", lambda x: abs(np.diff(x[..., 2], 2, axis=2)).mean(2))
