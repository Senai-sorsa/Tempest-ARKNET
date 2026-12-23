import numpy as np
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); LB = np.array([1, 1, 1, 2, 2, 2, 3, 3, 3, 3])
CS = np.load("models/global/modeF_v2_full/tables.npz")["C"].astype(float); K = np.load("docs/ideas/forecast_research_2026-12-22/scripts_math_algebra/work_copulas.npz")
ch = lambda C: np.linalg.cholesky(C + 1e-5 * np.eye(176)).astype(np.float32)
CH = {b: {"S": ch(CS[b]), "I": np.eye(176, dtype=np.float32), "M": ch(K["M"][b - 1])} for b in (1, 2, 3)}
NAMES = ["drift east 0-18 km, km", "drift distance, km", "max wind 0-12 km", "height of max wind, km", "shear 0-6 km", "largest 1 km shear 0-12 km", "freezing level, km", "density 5 km, g/m3", "peak dynamic pressure 0-15 km, Pa"]
W = np.gradient(H) / 5e3
GR = np.arange(0, 12001, 1000.)


def lin(x, h):
    j = np.clip(np.searchsorted(H, h) - 1, 0, 42); a = np.clip((h - H[j]) / (H[j + 1] - H[j]), 0, 1); return x[..., j] * (1 - a) + x[..., j + 1] * a


def outcomes(x, oro):
    """x (case, member, 176) -> (case, member, 9)"""
    u, v, T, RH = (x[..., i:i + 44] for i in (0, 44, 88, 132)); T = np.where(T.mean() < 100, T + 273.15, T); s = np.hypot(u, v); o = []
    de, dn = (u * W).sum(-1), (v * W).sum(-1); o += [de, np.hypot(de, dn)]
    k = H <= 12000; i = s[..., k].argmax(-1); o += [s[..., k].max(-1), H[i] / 1e3]
    o.append(np.hypot(lin(u, 6000) - u[..., 0], lin(v, 6000) - v[..., 0]))
    ug, vg = (np.stack([lin(a, h) for h in GR], -1) for a in (u, v)); o.append(np.hypot(np.diff(ug), np.diff(vg)).max(-1))
    w = T > 273.15; top = 43 - w[..., ::-1].argmax(-1); top = np.where(w.any(-1), np.minimum(top, 42), 0)       # highest warm height
    a = np.take_along_axis(T, top[..., None], -1)[..., 0]; b = np.take_along_axis(T, top[..., None] + 1, -1)[..., 0]
    o.append(np.where(w.any(-1), H[top] + np.clip((a - 273.15) / np.maximum(a - b, 1e-3), 0, 1) * (H[top + 1] - H[top]), 0) / 1e3)
    tc = T - 273.15; p0 = 1013.25 * (1 - 2.25577e-5 * oro[:, None]) ** 5.25588
    e = np.clip(RH, 0, 100) / 100 * 6.112 * np.exp(17.67 * tc / (tc + 243.5)); lp = np.zeros_like(T); Tm = .5 * (T[..., 1:] + T[..., :-1])
    lp[..., 1:] = -np.cumsum(9.80665 / 287.05 * np.diff(H) / Tm, -1); p = p0[..., None] * np.exp(lp); rho = 100 * (p - .378 * e) / (287.05 * T)
    o.append(lin(rho, 5000) * 1e3); k = H <= 15000; o.append((.5 * rho * s * s)[..., k].max(-1))
    return np.stack(o, -1).astype(np.float32)


def ecrps(E, y):
    """fair CRPS of members (case, n)"""
    E = np.sort(E, 1); n = E.shape[1]; return np.abs(E - y[:, None]).mean(1) - (E * (2 * np.arange(n) - n + 1)).sum(1) / (n * (n - 1))


def bysum(x, vt): return np.bincount(vt, x)[np.unique(vt)][:, None]
