"""Test C (Morse theory / diffeomorphisms): shape of drawn members. Persistence (prominence) of extrema, jet core, cold point, largest shear.
Arms, all with the served marginals (mu, sd) at every height, 50 members, u, v, T:
 served  = served copula of the lead bin;  own = own C per lead x zone (2021);  tang = own C + tangent terms (tangent.py, kinds shift turn amp front), linear;
 warp    = as tang, but the 'shift' part really moves the corrected profile in height (monotone map) instead of its linearisation
 ownCal  = 'own', then each output (row) shifted and scaled with numbers fitted on 2021 (the dull baseline for derived outputs)
Outputs: jet speed max 5-16 km, jet height, cold point T and height 5-18 km, largest vector shear over 1 km (0-17 km).
Structure (rate against truth, no score): extrema of u with persistence > 3 m/s, Ri < 0.25 layers, superadiabatic layers.
KILL RULE (written before the run): tang or warp must beat ownCal by >= 3 % CRPS (CI < 0) in >= 2 of 5 outputs on the mean of days 3-9. 5 % = breakthrough."""
import numpy as np
from scipy.signal import find_peaks
import fclib as F, tangent as TG
from tangent import H, D

NC, M = 1200, 50; rng = np.random.default_rng(1); KG = TG.KINDS[:4]
OUT = ("jet max", "jet height", "cold point T", "cold p. height", "max shear 1km")
fs = np.load("models/global/modeF_v2_full/tables.npz")["C"][:, :D, :D].astype(float)
hj = (H >= 5000) & (H <= 16000); ht = H >= 5000; hs = np.arange(0, 17000, 500.)


def outputs(x):   # (..., 132) -> (..., 5)
    u, v, T = x[..., :44], x[..., 44:88], x[..., 88:]; w = np.hypot(u, v)[..., hj]; t = T[..., ht]
    i0 = np.searchsorted(H, hs); k0 = np.clip(i0, 0, 43); k1 = np.clip(np.searchsorted(H, H[k0] + 1000), 0, 43)
    sh = (np.hypot(u[..., k1] - u[..., k0], v[..., k1] - v[..., k0]) / (H[k1] - H[k0]) * 1000).max(-1)
    return np.stack([w.max(-1), H[hj][w.argmax(-1)] / 1000, t.min(-1), H[ht][t.argmin(-1)] / 1000, sh], -1)


def structure(x):   # (n, 132) -> extrema per profile, share Ri < .25 above 1 km, share superadiabatic above 1 km
    u, v, T = x[:, :44], x[:, 44:88], x[:, 88:]; n = np.mean([len(find_peaks(a, prominence=3)[0]) + len(find_peaks(-a, prominence=3)[0]) for a in u])
    dz = np.diff(H); th = T + .0098 * H; N2 = 9.81 / T.mean(-1, keepdims=True) * np.diff(th) / dz; S2 = (np.diff(u) ** 2 + np.diff(v) ** 2) / dz ** 2; k = H[:-1] >= 1000
    return n, (N2 / (S2 + 1e-8) < .25)[:, k].mean(), (N2 < 0)[:, k].mean()


def crps_ens(x, y):   # x (n, m, k), y (n, k); fair
    m = x.shape[1]; s = np.sort(x, 1); w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - (w * s).sum(1) / (m * (m - 1))


def main():
    A21, zone, pa, lat = TG.load(2021); A22, _, pb, _ = TG.load(2022); tot = {}
    for l in TG.LE:
        a = A21[l]; na, pai = np.nonzero(a["ok"]); za = a["z"][a["ok"]]; sub = rng.permutation(len(na))[:12000]; zo = zone[pai]
        CZ = [np.linalg.cholesky(np.cov(za[zo == k].T) + 1e-4 * np.eye(D)) for k in range(3)]; CZ = [c / np.sqrt((c ** 2).sum(1))[:, None] for c in CZ]
        A, C = TG.em(za[sub], TG.tang(a["fc"][na[sub], pai[sub]], a["d"][na[sub], pai[sub]], a["s"][na[sub], pai[sub]], lat[pai[sub]], KG))
        LA, LC = np.linalg.cholesky(A), np.linalg.cholesky(C); day = l + 1; LS = np.linalg.cholesky(fs[1 if day <= 3 else 2 if day <= 6 else 3] + 1e-4 * np.eye(D))
        res = {}
        for yr, P in ((2021, a), (2022, A22[l])):
            n_, p_ = np.nonzero(P["ok"]); j = np.sort(rng.choice(len(n_), NC, replace=False)); n_, p_ = n_[j], p_[j]
            fc, s, z = P["fc"][n_, p_], P["s"][n_, p_], P["z"][n_, p_]; e = z * s   # residual fc + mu - obs
            mean = P["mean"][n_, p_]; obs = mean - e; g = rng.standard_normal((NC, M, D)); x = {}
            x["served"] = mean[:, None] - (g @ LS.T) * s[:, None]
            x["own"] = mean[:, None] - np.stack([g[i] @ CZ[zone[p_[i]]].T for i in range(NC)]) * s[:, None]
            T = TG.tang(fc, P["d"][n_, p_], s, lat[p_], KG); LT = np.einsum("ndk,kj->ndj", T, LA); dn = np.sqrt(np.diag(C)[None] + (LT ** 2).sum(-1))[:, None]
            q = rng.standard_normal((NC, M, LA.shape[0])) @ LA.T; ep = g @ LC.T
            x["tang"] = mean[:, None] - (ep + np.einsum("ndk,nmk->nmd", T, q)) / dn * s[:, None]
            zz = H[None, None] - 1000 * (q[..., :5] @ TG.bump) / dn[..., :44]; zz = np.maximum.accumulate(np.clip(zz, H[0], H[-1]), -1)
            W = np.empty_like(ep)
            for i in range(NC):
                for v in range(3):
                    W[i, :, 44 * v:44 * v + 44] = np.interp(zz[i], H, mean[i, 44 * v:44 * v + 44])
            x["warp"] = W - (ep + np.einsum("ndk,nmk->nmd", T[..., 5:], q[..., 5:])) / dn * s[:, None]
            oy = outputs(obs)
            for k, xx in x.items():
                o = outputs(xx); res[yr, k] = o
                if yr == 2022:
                    st = structure(xx[:, 0]); print(f"d{day} {k:7s} extrema {st[0]:.2f} Ri<.25 {100 * st[1]:.2f} % superad. {100 * st[2]:.2f} %   bias of outputs {(o.mean(1) - oy).mean(0).round(2)}", flush=True)
            res[yr, "y"], res[yr, "n"] = oy, n_
            if yr == 2022:
                st = structure(obs); st2 = structure(fc); print(f"d{day} truth   extrema {st[0]:.2f} Ri<.25 {100 * st[1]:.2f} % superad. {100 * st[2]:.2f} %   raw forecast {st2[0]:.2f} {100 * st2[1]:.2f} {100 * st2[2]:.2f}")
        o, y = res[2021, "own"], res[2021, "y"]; b = np.zeros(5); c = np.ones(5)   # dull recalibration per output, grid on 2021
        for k in range(5):
            m = o[..., k].mean(1); b[k] = np.median(y[:, k] - m)
            gr = np.arange(.6, 1.61, .05); c[k] = gr[np.argmin([crps_ens((m[:, None] + b[k] + r * (o[..., k] - m[:, None]))[..., None], y[:, k:k + 1]).mean() for r in gr])]
        o = res[2022, "own"]; m = o.mean(1, keepdims=True); res[2022, "ownCal"] = m + b + c * (o - m); y, n_ = res[2022, "y"], res[2022, "n"]
        cr = {k: crps_ens(res[2022, k], y) for k in ("ownCal", "served", "own", "tang", "warp")}
        for k in cr:
            tot.setdefault(k, []).append(np.stack([np.bincount(n_, cr[k][:, q], 61) for q in range(5)], -1))
    print("\n% CRPS against ownCal (minus = better, * = 95 % interval off 0):", OUT)
    for k in ("served", "own", "tang", "warp"):
        for nm, sel in [(f"d{l + 1}", [i]) for i, l in enumerate(TG.LE)] + [("d3-9", [1, 2, 3, 4])]:
            line = f"{k:7s}{nm:5s}"
            for q in range(5):
                r = F.boot(sum(tot[k][i][:, q] for i in sel)[:, None], sum(tot["ownCal"][i][:, q] for i in sel)[:, None]); line += f" {100 * (r[0] - 1):+7.2f}{'*' if r[1] > 1 or r[2] < 1 else ' '}"
            print(line, flush=True)


if __name__ == "__main__":
    main()
