"""I19b: why does the wind vector tie Earth-GRAM 2026 at 1-12 km (0eu)? Per component (u, v) and band: CRPS ratio model / GRAM,
spread / skill (ensemble sd / RMSE of the mean, x sqrt(M/(M+1))), and bias, DEV 2022-23, ratios and dimensionless only.
Rule (set before the run): "dispersion cause" if, in 1-5 or 5-12 km, the model's v spread/skill is outside [0.9, 1.1] while u's
is inside [0.95, 1.05]; otherwise "information cause" (spread is right, the mean is not sharper than GRAM's)."""
import sys, numpy as np
sys.path[:0] = [".", "scripts/global"]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
arm = sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k"
c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
mods = {arm: RB.load_model(arm, c), "gram26": RB.load_model("dev_gram26m", c)}
Hh = np.asarray(HEIGHTS); B = np.digitize(Hh, [1000.5, 5000.5, 12000.5]); names = ["0-1", "1-5", "5-12", "12-18"]

def crps(e, yy):   # (n, M, L), (n, L)
    M = e.shape[1]; es = np.sort(e, 1); w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return np.mean(np.abs(e - yy[:, None]), 1) - np.sum(w * es, 1) / M ** 2

def ss(e, yy):     # spread, skill per level
    M = e.shape[1]; sp = np.sqrt(np.nanmean(e.var(1, ddof=1), 0)); sk = np.sqrt(np.nanmean((e.mean(1) - yy) ** 2, 0)) * np.sqrt(M / (M + 1))
    return sp, sk

_e = np.random.default_rng(0).standard_normal((4000, 50, 1)); _y = np.random.default_rng(1).standard_normal((4000, 1))
_sp, _sk = ss(_e, _y); assert abs(_sp[0] / _sk[0] - 1) < 0.05            # calibrated ensemble -> 1
verdict = {}
for v in ("u", "v"):
    yy = y[v][dev]; out = {}
    for k, m in mods.items():
        e = m[v][dev]; sp, sk = ss(e, yy); cr = np.nanmean(crps(e, yy), 0); bi = np.nanmean(e.mean(1) - yy, 0)
        out[k] = (cr, sp, sk, bi)
    for b in range(4):
        mk = B == b; cm, cg = (np.nanmean(out[k][0][mk]) for k in mods)
        r = {k: np.sqrt(np.mean(out[k][1][mk] ** 2)) / np.sqrt(np.mean(out[k][2][mk] ** 2)) for k in mods}
        rmr = np.sqrt(np.mean(out[arm][2][mk] ** 2)) / np.sqrt(np.mean(out["gram26"][2][mk] ** 2))
        bb = np.nanmean(np.abs(out[arm][3][mk])) / np.sqrt(np.mean(out[arm][2][mk] ** 2))
        verdict[(v, b)] = r[arm]
        print(f"{v} {names[b]:5s} km: CRPS ratio {cm / cg:.3f}  RMSE(mean) ratio {rmr:.3f}  spread/skill {arm} {r[arm]:.2f} gram26 {r['gram26']:.2f}  |bias|/RMSE {bb:.2f}", flush=True)
disp = any(not 0.9 <= verdict[("v", b)] <= 1.1 and 0.95 <= verdict[("u", b)] <= 1.05 for b in (1, 2))
print(f"I19b verdict: {'dispersion cause' if disp else 'information cause'}")
