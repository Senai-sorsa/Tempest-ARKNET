"""Test B: Stein / empirical Bayes. 400 places x 176 levels x leads: thousands of small mean offsets at once. The net knows latitude,
height and season but not longitude or place. Offsets of the served net's error per place, fitted on 2021 (60 times), shrunk with the
measured signal share, applied to 2022. Baseline: constant shift and scale per level x lead (2021).
KILL RULE (before the run): dead if no u, v or T band at days 1-3 gains >= 2 % CRPS with CI < 0. Breakthrough bar 5 %.
Variants: B0 no shrink; B1 James-Stein per level x lead; B2 one offset per place x level from days 1-3, shrunk;
B3 = each place gets a kernel mean of OTHER places' offsets (new place), 2 ranges; B4 = B2 + shrunk log-spread per place;
B5 placebo: B2 offsets of a random other place within 5 degrees latitude."""
import warnings
import numpy as np, fclib as F
warnings.simplefilter("ignore", RuntimeWarning)


def get(y):
    C = F.load(y); C["err"] += C.pop("mu"); C["r"] = C.pop("err"); return C


A, B = get(2021), get(2022)
bias = np.nanmean(A["r"], (0, 2), dtype=float).astype("f4")
A["r"] -= bias[None, :, None]; B["r"] -= bias[None, :, None]
sc = np.sqrt(np.nanmean((A["r"] / A["sd"]) ** 2, (0, 2))); A["sd"] *= sc[None, :, None]; B["sd"] *= sc[None, :, None]
base = F.crps(B["r"], B["sd"])


def rep(name, x):
    print(name, "(* CI < 0, ! CI > 0)")
    for L, t in ((slice(0, 3), "d1-3 "), (slice(3, 6), "d4-6 "), (slice(6, 10), "d7-10")):
        o = []
        for v, s in F.VAR.items():
            for b, (lo, hi) in F.BANDS.items():
                k = np.flatnonzero((F.HEIGHTS >= lo) & (F.HEIGHTS <= hi)) + s.start
                g = F.boot(np.nanmean(x[:, L][..., k], (1, 2, 3)), np.nanmean(base[:, L][..., k], (1, 2, 3)))
                o.append(f"{v}{b} {100*(g[0]-1):+.1f}{'*' if g[2] < 1 else ('!' if g[1] > 1 else '')}")
        print("  ", t, " ".join(o), flush=True)


def sm(a):
    """5-level running mean inside each variable, last axis = 176"""
    b = np.atleast_2d(a); o = np.empty_like(b, dtype=float)
    for s in F.VAR.values():
        for i in range(len(b)): o[i, s] = np.convolve(np.pad(b[i, s], 2, "edge"), np.ones(5) / 5, "valid")
    return o.reshape(a.shape)


n = len(A["valid"]); half = [np.arange(n) % 2 == k for k in (0, 1)]                    # interleaved times
off = np.nan_to_num(np.nanmean(A["r"], 0)); h0, h1 = (np.nan_to_num(np.nanmean(A["r"][h], 0)) for h in half)         # lead, place, level; missing (top of high places) = 0
tau2 = np.maximum(((h0 - h0.mean(1, keepdims=True)) * (h1 - h1.mean(1, keepdims=True))).mean(1), 0); tot = np.nanmean(A["r"] ** 2, (0, 2))
print("share of the 2021 error variance that is a fixed place offset, % (split halves)")
for i in (0, 2, 4, 9): print("  day", i + 1, {k: round(100 * v, 1) for k, v in F.cells(tau2[i] / tot[i]).items()})
rep("B0 raw offsets", F.crps(B["r"] - off[None], B["sd"]))
k1 = np.clip(sm(tau2) / sm(off.var(1)), 0, 1); f1 = np.sqrt(np.clip(1 - sm(tau2) / sm(tot), .3, 1))
rep("B1 James-Stein per lead", F.crps(B["r"] - (k1[:, None] * off)[None], B["sd"] * f1[None, :, None]))
o2, a0, a1 = off[:3].mean(0), h0[:3].mean(0), h1[:3].mean(0)
t2 = np.maximum(((a0 - a0.mean(0)) * (a1 - a1.mean(0))).mean(0), 0); k2 = np.clip(sm(t2) / sm(o2.var(0)), 0, 1)
print("shrink factor of B2", {k: round(v, 2) for k, v in F.cells(k2).items()})
O2 = k2 * o2; f2 = np.sqrt(np.clip(1 - sm(t2)[None] / sm(tot), .3, 1))
rep("B2 one offset from days 1-3", F.crps(B["r"] - O2[None, None], B["sd"] * f2[None, :, None]))
la, lo = np.radians(A["lat"]), np.radians(A["lon"]); X = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
d = 6371 * np.arccos(np.clip(X @ X.T, -1, 1)); print("median distance to the nearest sample place", round(float(np.median(np.where(d > 1, d, 9e9).min(1)))), "km")
for R in (150, 400):
    K = np.exp(-d / R) * (d > 1); K = K @ o2 / (K.sum(1, keepdims=True) + .3)
    sl = np.clip(sm((K * o2).mean(0) / (K ** 2).mean(0)), 0, 1.5)                      # slope learned across places in 2021; no place sees itself
    rep(f"B3 new place, range {R} km", F.crps(B["r"] - (sl * K)[None, None], B["sd"]))
lz = lambda r, s: np.nan_to_num(np.log(np.sqrt(np.nanmean((r[:, :3] - O2) ** 2 / s[:, :3] ** 2, (0, 1)))))
z = lz(A["r"], A["sd"]); z -= z.mean(0); z0, z1 = (lz(A["r"][h], A["sd"][h]) for h in half)
c = np.maximum(((z0 - z0.mean(0)) * (z1 - z1.mean(0))).mean(0), 0); z *= np.clip(sm(c) / sm(z.var(0)), 0, 1)
rep("B4 = B2 + spread per place", F.crps(B["r"] - O2[None, None], B["sd"] * f2[None, :, None] * np.exp(z)[None, None]))
rng = np.random.default_rng(0); near = [np.flatnonzero((np.abs(A["lat"] - x) < 5) & (np.arange(len(la)) != i)) for i, x in enumerate(A["lat"])]
pm = np.array([rng.choice(q) if len(q) else i for i, q in enumerate(near)])
rep("B5 placebo", F.crps(B["r"] - O2[pm][None, None], B["sd"]))
