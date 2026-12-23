"""Does anchor_splice itself shrink the spread? Data draw and anchor draw are both members of i5e_base (same case,
different member), so a loss-free splice must give sd ratio 1. No fit to truth. DEV 2022-23 cases, looked at only."""
from slope import *
c, m = load("dev", "i5e_base"); K = H >= 10000
rng2 = np.random.default_rng(0); pick = np.sort(rng2.choice(len(c), min(3000, len(c)), False))
_, t = load("dev", "dev_truth"); _, f = load("dev", "gxs_lr4nf4k_s100")
print("km   ", " ".join(f"{h/1000:5.1f}" for h in H[K]))
sd = lambda x: np.sqrt(np.nanmean(x.var(1, ddof=1), 0))
line = lambda n, x: print(f"{n:34s}", " ".join(f"{q:5.2f}" for q in x[K]))
for v in V:
    x = m[v][pick]; d, a = x[:, :50], x[:, 50:]          # independent draws of the same case
    da = a - a.mean(1, keepdims=True); base = np.sqrt(.5 * (d.var(1, ddof=1) + a.var(1, ddof=1)).mean(0))
    for z0 in (9500, 11000, 12500):
        s = int(np.argmax(H >= z0)); w = np.where(H >= H[s], np.clip(1 - (H - H[s]) / 4500, 0, 1), 0)
        g = (da * da[:, :, s - 1:s]).mean((0, 1)) / (da[:, :, s - 1] ** 2).mean()          # Matheron gain
        off = d[:, :, s - 1:s] - a[:, :, s - 1:s]
        out = {}
        for n, q in (("taper", w), ("gain", g)):
            y = a + q * off; y[:, :, :s] = d[:, :, :s]; out[n] = y
            line(f"{v} seam {z0/1000:g} {n}: 1/sd ratio", base / sd(y))
        if z0 == 11000:
            line(f"{v} gain beta", g); line(f"{v} taper w", w)
            r0 = lambda y: np.mean([np.corrcoef((y[:, :, s - 5] - y[:, :, s - 5].mean(1, keepdims=True)).ravel(), (y[:, :, j] - y[:, :, j].mean(1, keepdims=True)).ravel())[0, 1] for j in [int(np.argmax(H >= 14000))]])
            print(f"   corr(level s-5, 14 km): base {r0(x):.2f} taper {r0(out['taper']):.2f} gain {r0(out['gain']):.2f}")
            sh = lambda y: np.sqrt(np.nanmean(np.diff(y, axis=2).var(1, ddof=1), 0))
            print("   step sd ratio to base: taper", " ".join(f"{q:.2f}" for q in (sh(out["taper"]) / sh(x))[K[1:]]), "| gain", " ".join(f"{q:.2f}" for q in (sh(out["gain"]) / sh(x))[K[1:]]))
            b = np.clip((H - H[s]) / 3000, 0, 1)
            line(f"{v} fade 3 km up on taper", base / sd(d + b * (out["taper"] - d)))
    for n, q in (("i5e_base", m), ("gxs_lr4nf4k_s100", f)):
        e2 = (t[v] - q[v].mean(1)) ** 2; s2 = np.where(np.isfinite(e2), q[v].var(1, ddof=1) * 1.01, np.nan)
        line(f"{v} observed rmse/spread {n}"[:34], np.sqrt(np.nanmean(e2, 0) / np.nanmean(s2, 0)))
