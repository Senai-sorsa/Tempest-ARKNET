"""Test A: is the served forecast for one valid time a martingale in lead, and can that be used?
m_L = served mean at lead day L (same valid time). Fit on 2021, look at 2022.
KILL RULES (written before the run)
A1 free skill: shift the mean by b*(m_L - m_{L+1}) (b per level x lead, fitted 2021), against the dull baseline (constant shift
   and scale per level x lead, fitted 2021). Also the last three older leads at once (ridge). Dead if < 2 % CRPS on every u, v, T mean over days 1-9.
A1b spread from the size of the last revision. Dead if < 1 %.
A2 identity: E(m_{L-1}-m_L)^2 = E r_L^2 - E r_{L-1}^2. Ratio outside 0.9-1.1 = predictable revisions.
A3 forecast of tomorrow's forecast: m_{L-1} ~ N(m_L, sd_L^2 (1-q)), q = mean error variance ratio (2021), no revision data used.
   New ability only if 90 % coverage is .87-.93 for every variable (days 2-10) and CRPS is no worse than a Gaussian with the 2021
   revision sd per level x lead (dull).
A4 wait or decide: event = wind component u above the place's 2021 80 % value; launch loses 1 if the event comes, scrub costs a.
   Decide at day 5, or pay c and decide at day 2. Rule from A3 against the better of 'always now' and 'always wait' (best chosen on 2022 itself).
   Useful if the loss is >= 5 % lower over the middle range of c."""
import warnings
import numpy as np, fclib as F
from scipy.stats import norm
warnings.simplefilter("ignore", RuntimeWarning)
V = [*F.VAR]


def get(y):
    C = F.load(y); C["err"] += C.pop("mu"); C["r"] = C.pop("err"); return C          # r = served mean - truth


A, B = get(2021), get(2022)
print("cases", len(A["valid"]), len(B["valid"]), "NaN share", float(np.isnan(A["r"]).mean()), float(np.isnan(B["r"]).mean()), flush=True)
ms = lambda a: np.nanmean(a, (0, 2), dtype=float).astype(np.float32)                  # per lead x level
bias = ms(A["r"])
A["r"] -= bias[None, :, None]; raw = F.crps(B["r"], B["sd"]); B["r"] -= bias[None, :, None]   # from here on r is without the constant shift
sc = np.sqrt(ms((A["r"] / A["sd"]) ** 2))
base = F.crps(B["r"], B["sd"] * sc[None, :, None])
cm = lambda x: np.nanmean(x, (1, 2) if x.ndim == 3 else (2, 3))


def rep(name, x, L=slice(None)):
    s = [f"{name:24s}"]
    for v in V:
        g = F.boot(cm(x[:, L][..., F.VAR[v]]), cm(base[:, L][..., F.VAR[v]]))
        s.append(f"{v} {100*(g[0]-1):+.2f} [{100*(g[1]-1):+.2f},{100*(g[2]-1):+.2f}]")
    print("  ".join(s), flush=True)


rep("served net vs dull", raw)
print("\nA2 ratio E(rev^2) / (E r_L^2 - E r_{L-1}^2), L = 2..10 (1 = efficient)")
for nm, C in (("2021", A), ("2022", B)):
    for v in V:
        r = C["r"][..., F.VAR[v]]; e = [np.nanmean(r[:, i] ** 2) for i in range(10)]
        print(nm, v, np.round([np.nanmean((r[:, i-1] - r[:, i]) ** 2) / (e[i] - e[i-1]) for i in range(1, 10)], 2), flush=True)


def lagfit(K, lam=1e-3):
    """truth - m_L regressed on (m_L - m_{L+k}), k = 1..K, pooled over places, per level x lead"""
    out = base.copy(); coef = np.full((10, 176), np.nan)
    for i in range(9):
        kk = [k for k in range(1, K + 1) if i + k < 10]
        for d in range(176):
            Xa = np.stack([A["r"][:, i, :, d] - A["r"][:, i+k, :, d] for k in kk], -1).reshape(-1, len(kk)).astype(float)
            ra = A["r"][:, i, :, d].ravel(); sa = A["sd"][:, i, :, d].ravel()
            g = np.isfinite(Xa).all(1) & np.isfinite(ra); Xa, ra, sa = Xa[g], ra[g], sa[g]
            G = Xa.T @ Xa; w = np.linalg.solve(G + lam * np.trace(G) * np.eye(len(kk)), -Xa.T @ ra); coef[i, d] = w[0]
            f = np.sqrt(np.mean(((ra + Xa @ w) / sa) ** 2))
            nb = B["r"][:, i, :, d] + sum(w[j] * (B["r"][:, i, :, d] - B["r"][:, i+k, :, d]) for j, k in enumerate(kk))
            out[:, i, :, d] = F.crps(nb, B["sd"][:, i, :, d] * f)
    return out, coef


print()
for K in (1, 3):
    x, co = lagfit(K)
    if K == 1:
        for v in V: print("slope on last revision", v, "L=1..9", np.round(np.nanmean(co[:9, F.VAR[v]], 1), 3))
    for t, L in (("d1-9", slice(0, 9)), ("d1-3", slice(0, 3)), ("d7-9", slice(6, 9))): rep(f"A1 lags {K} {t}", x, L)
    c, b0 = F.cells(x[:, :9]), F.cells(base[:, :9]); print("   cells %", {k: round(100*(c[k]/b0[k]-1), 2) for k in c}, flush=True)

W = np.exp(-.5 * ((np.arange(44)[:, None] - np.arange(44)) / 4) ** 2); W /= W.sum(1, keepdims=True)
x = base.copy(); ks = {}
for i in range(9):
    for v in V:
        s = F.VAR[v]
        qa, qb = (np.nan_to_num((C["r"][:, i, :, s] - C["r"][:, i+1, :, s]) ** 2) @ W.T for C in (A, B))
        best = None
        for k in (0, .05, .1, .2, .4, .8):
            S = np.sqrt(A["sd"][:, i, :, s] ** 2 + k * qa); f = np.sqrt(np.nanmean((A["r"][:, i, :, s] / S) ** 2, (0, 1)))
            m = np.nanmean(F.crps(A["r"][:, i, :, s], S * f))
            if best is None or m < best[0]: best = (m, k, f)
        ks.setdefault(v, []).append(best[1])
        x[:, i, :, s] = F.crps(B["r"][:, i, :, s], np.sqrt(B["sd"][:, i, :, s] ** 2 + best[1] * qb) * best[2])
print("A1b k", ks); rep("A1b spread d1-9", x, slice(0, 9)); x = None

q0 = ms(A["r"] ** 2)
print("\nA3 forecast of a later forecast, day i -> day j. dull = 2021 revision sd per level; fitted = sd x fitted factor")


def a3(i, j):
    q = np.clip(q0[j] / q0[i], 0, .98); rev, reva = B["r"][:, j] - B["r"][:, i], A["r"][:, j] - A["r"][:, i]
    s1 = B["sd"][:, i] * sc[i] * np.sqrt(1 - q); s0 = np.broadcast_to(np.sqrt(np.nanmean(reva ** 2, (0, 1))), s1.shape)
    s2 = B["sd"][:, i] * np.sqrt(np.nanmean((reva / A["sd"][:, i]) ** 2, (0, 1))); out = []
    for v in V:
        s = F.VAR[v]; c1, c0, c2 = (cm(F.crps(rev[..., s], t[..., s])) for t in (s1, s0, s2))
        ok = np.isfinite(rev[..., s] + s1[..., s]); cov = [np.mean((np.abs(rev[..., s]) < 1.645 * t[..., s])[ok]) for t in (s1, s0, s2)]; g, h = F.boot(c1, c0), F.boot(c2, c0)
        out.append(f"{v}: theory/dull {100*(g[0]-1):+.1f} [{100*(g[1]-1):+.1f},{100*(g[2]-1):+.1f}] fitted/dull {100*(h[0]-1):+.1f}, cov {cov[0]:.3f} / dull {cov[1]:.3f} / fitted {cov[2]:.3f}")
    print(f"day {i+1}->{j+1}\n   " + "\n   ".join(out), flush=True)


for i, j in ((1, 0), (2, 1), (4, 3), (6, 5), (9, 8), (4, 1), (6, 2)): a3(i, j)

print("\nA4 wait or decide; u at 8 heights 0-12 km; loss x 100")
gh, gw = np.polynomial.hermite_e.hermegauss(21); gw = gw / gw.sum()
lv = np.arange(0, 36, 5)[:8]; print("heights", F.HEIGHTS[lv]); thr = np.nanquantile(A["obs"][..., lv], .8, 0); ev = B["obs"][..., lv] > thr
good = np.isfinite(B["r"][..., lv]).all((0, 1, 3)) & np.isfinite(B["sd"][..., lv]).all((0, 1, 3)) & np.isfinite(thr).all(1); print("places used", int(good.sum()))
ev = ev[:, good]; thr = thr[good]
for i, j in ((4, 1), (6, 2)):
    m5, s5 = B["obs"][..., lv][:, good] + B["r"][:, i][..., lv][:, good], B["sd"][:, i][..., lv][:, good] * sc[i, lv]
    m2, s2 = B["obs"][..., lv][:, good] + B["r"][:, j][..., lv][:, good], B["sd"][:, j][..., lv][:, good] * sc[j, lv]
    p5, p2 = norm.cdf((m5 - thr) / s5), norm.cdf((m2 - thr) / s2); qq = np.clip(q0[j, lv] / q0[i, lv], 0, .98)
    for a in (.1, .3):
        now, late = np.where(p5 > a, a, ev), np.where(p2 > a, a, ev)
        val = sum(w * np.minimum(a, norm.cdf((m5 + g * s5 * np.sqrt(1 - qq) - thr) / (s5 * np.sqrt(qq)))) for g, w in zip(gh, gw))
        gain = np.minimum(a, p5) - val; real = now - late
        print(f"day {i+1}->{j+1} a={a}: loss now {100*now.mean():.2f}, wait {100*late.mean():.2f}; promised gain {100*gain.mean():.2f}, real {100*real.mean():.2f}")
        b = np.digitize(gain, np.quantile(gain, [.2, .4, .6, .8])); print("   promised/real by fifth", [(round(100*gain[b == k].mean(), 2), round(100*real[b == k].mean(), 2)) for k in range(5)])
        for f in (.25, .5, 1, 1.5, 2):
            c = f * real.mean(); w = gain > c; L = np.where(w, late + c, now); ref = now if now.mean() < late.mean() + c else late + c
            u = np.abs(p5 - a) < np.quantile(np.abs(p5 - a), w.mean()); L0 = np.where(u, late + c, now)      # dull rule, same share of waiting
            g, h, k = F.boot(cm(L), cm(ref)), F.boot(cm(L0), cm(ref)), F.boot(cm(L), cm(L0)); t = lambda q: f"{100*(q[0]-1):+.1f} [{100*(q[1]-1):+.1f},{100*(q[2]-1):+.1f}]"
            print(f"   c={100*c:.2f} wait share {w.mean():.2f}: vs better fixed rule {t(g)} | 'p near limit' rule {t(h)} | ours vs that {t(k)}", flush=True)
