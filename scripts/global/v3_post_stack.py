"""V3 s1.136-s1.137 (opt-in post steps on a DEV bench, CPU; port of deep_research_2026-12-21/scripts_main/full_post_stack.py).
Steps, applied in the order given, each keeping member order unless it is the re-order step:
  a16  dr.26: add the quantile difference of the 16k and 8k 3-seed swaps (lr4nf4kb16_msw3R minus lr4nf4k_msw3R), ramp 9-12 km
  bl   dr.01: 50/50 quantile blend with i5e_base, ramp 11-14 km (v3_base_blend.blend)
  ro   dr.02: T member re-order, 4-band map fitted on b5 <= 2021 (b5_lr4nf4k_msw3R vs b5 truth), 10 deg Gaussian kernel on |lat|,
       the case's station left out, faded out over 45-55 deg, off below 1 km (ramp 1-2 km); T marginals unchanged
  cap  dr.11: lapse-rate cap on T members, isotonic, layer mean kept, 10.5 K/km from 300 to 1000 m and 9.8 K/km above
Only member arrays are read for DEV cases (never DEV truth); the 2024 rows of the bench are transformed but never scored.

  python scripts/global/v3_post_stack.py make R STEPS IN OUT     e.g. make a a16,bl lr4nf4k_msw3a_lqm70s50_sshigh_uv <out tag>
  python scripts/global/v3_post_stack.py share NAME [NAME ...]   share of member layers above the lapse limits, 500-1000 / 1-5 / 5-12 km, DEV 2022-23
  python scripts/global/v3_post_stack.py selftest
"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

B = "data/kit/rebuild/"


def _H():
    import rebuild_exp as RE
    return np.asarray(RE.H, float)


def _members(name, cases=None):
    import rebuild_exp as RE
    z = np.load(B + name + ".npz")
    if cases is not None:
        assert list(z["case"]) == list(cases), f"{name}: case list differs"
    return z["case"], {v: z[v].astype(float) for v in RE.V}


def rk(x):
    return x.argsort(1).argsort(1)


def std(x):
    return (x - x.mean(1, keepdims=True)) / x.std(1, ddof=1, keepdims=True)


def aloft16(x, a8, a16, h):
    up = np.clip((h - 9000) / 3000, 0, 1)
    return {v: x[v] + up * np.take_along_axis(np.sort(a16[v], 1) - np.sort(a8[v], 1), rk(x[v]), 1) for v in x}


def _root(S, p):
    v, Q = np.linalg.eigh(S)
    return (Q * np.clip(v, 1e-8, None) ** p) @ Q.T


def _G():
    import rebuild_exp as RE
    return np.stack([j / j.sum() for j in RE.BAND.values()], 1).astype(float)


def fit_map(ef, rf, w, G):
    """ef (n, M, L) standardised members, rf (n, L) standardised residuals, w (n,) case weights -> (L, L) map (common.fit)."""
    k = w > 0; ef, rf, w = ef[k], rf[k], w[k]; n, M = ef.shape[:2]; L = ef.shape[2]
    g = (ef @ G).reshape(-1, G.shape[1]); wm = np.repeat(w, M); S0 = np.cov(g.T, aweights=wm); s = np.sqrt(np.diag(S0))
    ok = np.isfinite(rf).all(1); C = np.cov((rf[ok] @ G).T, aweights=w[ok]); d = np.sqrt(np.diag(C)); S1 = C / d / d[:, None] * s * s[:, None]
    h, hi = _root(S0, .5), _root(S0, -.5); A = hi @ _root(h @ S1 @ h, .5) @ hi
    return G @ (A - np.eye(G.shape[1])) @ np.linalg.solve(S0, (g * wm[:, None]).T @ ef.reshape(-1, L) / wm.sum())


def reorder_T(T, lat_d, st_d, xf_T, yf_T, lat_f, st_f, h, G):
    ef = std(xf_T); rf = (yf_T - xf_T.mean(1)) / xf_T.std(1, ddof=1); E = std(T); d = np.zeros_like(E)
    la, ld = np.abs(lat_f), np.abs(lat_d)
    for s in np.unique(st_d):
        m = st_d == s; w = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (st_f != s); w[w < 1e-3] = 0
        d[m] = E[m] @ fit_map(ef, rf, w, G)
    d *= np.clip((55 - ld) / 10, 0, 1)[:, None, None] * np.clip((h - 1000) / 1000, 0, 1)
    return np.take_along_axis(np.sort(T, 1), (E + d).argsort(1).argsort(1), 1)


def cap_T(T, h):
    from scipy.optimize import isotonic_regression
    j = h >= 300; z = h[j]; mid = (z[1:] + z[:-1]) / 2
    g = np.r_[0, np.cumsum(np.where(mid < 1000, .0105, .0098) * np.diff(z))]; ww = np.gradient(z); s = T[..., j] + g; out = T.copy()
    for i, m in zip(*np.where((np.diff(s, axis=-1) < -1e-9).any(-1))):
        s[i, m] = isotonic_regression(s[i, m], weights=ww).x
    out[..., j] = s - g
    return out


def make(r, steps, src, out_tag):
    import rebuild_exp as RE
    from v3_base_blend import blend
    out = B + out_tag + ".npz"
    assert not os.path.exists(out), f"{out} exists (never overwrite; use a new tag)"
    h = _H(); case, x = _members(src); cd = pd.read_csv(B + "dev_cases.csv"); assert cd.case.astype(str).tolist() == list(case)
    for s in steps:
        if s == "a16":
            x = aloft16(x, _members(f"lr4nf4k_msw3{r}", case)[1], _members(f"lr4nf4kb16_msw3{r}", case)[1], h)
        elif s == "bl":
            b = _members("i5e_base", case)[1]; x = {v: blend(x[v], b[v], h) for v in RE.V}
        elif s == "ro":
            cf = pd.read_csv(B + "b5_cases.csv"); k = (cf.year <= 2021).to_numpy(); t = np.load(B + "b5_truth.npz")
            cb, xf = _members(f"b5_lr4nf4k_msw3{r}"); assert list(cb) == cf.case.astype(str).tolist() == list(t["case"])
            x = {**x, "T": reorder_T(x["T"], cd.lat.to_numpy(), cd.station.to_numpy(), xf["T"][k], t["T"][k].astype(float),
                                     cf.lat.to_numpy()[k], cf.station.to_numpy()[k], h, _G())}
        elif s == "cap":
            x = {**x, "T": cap_T(x["T"], h)}
        else:
            raise SystemExit(f"unknown step {s}")
        print("step", s, "done", flush=True)
    np.savez_compressed(out, case=case, **{v: x[v].astype(np.float32) for v in RE.V})
    print("wrote", out, "r", r, "steps", ",".join(steps), "from", src)


def share(names):
    h = _H(); cd = pd.read_csv(B + "dev_cases.csv"); k = cd.year.isin([2022, 2023]).to_numpy()
    t = np.load(B + "dev_truth.npz")["T"][k].astype(float)

    def sh(T, a, b, lim):
        j = np.flatnonzero((h >= a) & (h <= b)); q = -1000 * np.diff(T[..., j], axis=-1) / np.diff(h[j]); q = q[np.isfinite(q)]
        return 100 * (q > lim + .01).mean()
    for n, T in [("balloons", t)] + [(n, _members(n)[1]["T"][k]) for n in names]:
        print(f"{n:50s} share above limit 500-1000 / 1-5 / 5-12 km: {sh(T, 500, 1000, 10.5):.2f} / {sh(T, 1000, 5000, 9.8):.2f} / {sh(T, 5000, 12000, 9.8):.2f} %")


def selftest():
    rng = np.random.default_rng(0); h = np.arange(0, 18001, 500, dtype=float)
    x = {v: rng.normal(size=(4, 30, len(h))) for v in "uvT"}
    z = aloft16(x, x, x, h)
    assert all(np.allclose(z[v], x[v]) for v in x)                          # equal swaps add nothing
    a16 = {v: x[v] + 1.0 for v in x}; z = aloft16(x, x, a16, h)
    assert np.allclose(z["u"][..., h <= 9000], x["u"][..., h <= 9000]) and np.allclose(z["u"][..., h >= 12000], x["u"][..., h >= 12000] + 1)
    T = 290 - 0.0065 * h + rng.normal(0, 0.3, (4, 30, len(h))); T[0, 0, 3] -= 8           # one super-steep layer near 1.5 km
    c = cap_T(T, h); lap = -1000 * np.diff(c, axis=-1) / np.diff(h)
    assert lap[..., h[1:] > 1000].max() <= 9.8 + 1e-6 and np.allclose(c[..., h < 300], T[..., h < 300])
    w = np.gradient(h[h >= 300]); assert np.allclose((c[..., h >= 300] * w).sum(-1), (T[..., h >= 300] * w).sum(-1))   # layer mean kept
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["make"] and len(a) == 5:
        make(a[1], a[2].split(","), a[3], a[4])
    elif a[:1] == ["share"]:
        share(a[1:])
    else:
        raise SystemExit(__doc__)
