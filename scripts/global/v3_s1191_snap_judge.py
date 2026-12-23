"""V3 s1.191 judge: member snap (tempest.output.member_snap, step `snap` of v3_post_stack_snap) vs the V3 recipe, DEV 2022-23.
Scores are copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/s1_member_snap.py (nothing imported from it):
CRPS of derived T shape measures, T height bands, T variogram, T and joint u-v-T energy; % change vs the recipe, 1000 station bootstrap.
Rule set before (V3_SPRINT_PLAN s1.191):
  R0 port: seed a reproduces the offline DEV scores (s1_dev.log) within .3 points on every measure
  then seeds b and c, each judged once:
  R1 steepest lapse 5-18 km and T roughness at least 5 % below the recipe, CI upper < 0
  R2 T 10-50 m step (T60-T10) and strongest inversion 0-3 km not worse (CI lower <= 0)
  R3 no T height band worse by over .3 %
  R4 T variogram, T energy, joint u-v-T energy, ln p drop 0-18 km not worse by over .5 %
  R5 u and v bit for bit
  python scripts/global/v3_s1191_snap_judge.py OUT_PREFIX     (writes OUT_PREFIX.log / .json, never overwrites)
"""
import os, sys, json
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd

R = "data/kit/rebuild/"; SRC = "lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap"
OFFLINE_A = {"T60-T10": -7.4, "T300-T60": -1.6, "T1000-T300": -.5, "T3-T1km": -.5, "T6-T3km": -.9, "T10-T6km": .1, "T14-T10km": -.1,
             "T18-T14km": .1, "inversion 0-3": -.3, "lapse 0-3": -6.1, "inversion 5-18": -3.0, "lapse 5-18": -25.4, "rough T": -16.5,
             "coldest T": -.1, "ln p 0-5": -.1, "ln p 0-18": 0., "T 10-10 m": .2, "T 50-1000 m": 0., "T 1001-5000 m": 0.,
             "T 5001-12000 m": .1, "T 12001-18000 m": .1, "vario T": -1.2, "energy T": 0., "energy uvT": 0.}


def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2))
    return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))


def build(H):
    g = lambda x: 1e3 * np.diff(x, axis=-1) / np.diff(H); at = lambda x, h: x[..., int(np.argmin(abs(H - h)))]
    low = H[1:] <= 3000; up = H[:-1] >= 5000
    F = {"T60-T10": lambda x: at(x, 60) - at(x, 10), "T300-T60": lambda x: at(x, 300) - at(x, 60), "T1000-T300": lambda x: at(x, 1000) - at(x, 300),
         "T3-T1km": lambda x: at(x, 3000) - at(x, 1000), "T6-T3km": lambda x: at(x, 6000) - at(x, 3000), "T10-T6km": lambda x: at(x, 10000) - at(x, 6000),
         "T14-T10km": lambda x: at(x, 14000) - at(x, 10000), "T18-T14km": lambda x: at(x, 18000) - at(x, 14000),
         "inversion 0-3": lambda x: g(x)[..., low].max(-1), "lapse 0-3": lambda x: g(x)[..., low].min(-1), "inversion 5-18": lambda x: g(x)[..., up].max(-1),
         "lapse 5-18": lambda x: g(x)[..., up].min(-1), "rough T": lambda x: abs(np.diff(x, 2, axis=-1)).mean(-1), "coldest T": lambda x: x[..., H >= 8000].min(-1),
         "ln p 0-5": lambda x: np.trapezoid(3416 / x[..., H <= 5000], H[H <= 5000] / 1e3), "ln p 0-18": lambda x: np.trapezoid(3416 / x, H / 1e3)}
    iu = np.triu_indices(len(H), 1); wv = 1 / np.maximum(abs(H[iu[0]] - H[iu[1]]), 250.); wv /= wv.sum()

    def esc(x, t):
        M = x.shape[1]; a = np.sqrt(((x - t[:, None]) ** 2).sum(-1)).mean(1); s = np.zeros(len(x)); r = range(1, M, max(1, M // 24))
        for k in r:
            s += np.sqrt(((x - np.roll(x, k, 1)) ** 2).sum(-1)).mean(1)
        return a - .5 * s / len(r)

    def vario(x, t):
        return np.array([(((np.sqrt(abs(a[:, iu[0]] - a[:, iu[1]])).mean(0) - np.sqrt(abs(b[iu[0]] - b[iu[1]]))) ** 2) * wv).sum() for a, b in zip(x, t)])

    def scores(Xv, Y, sdv):
        r = {k: crps(f(Xv[:, :, 2]), f(Y[:, 2])) for k, f in F.items()}; e_ = crps(Xv[:, :, 2].reshape(len(Xv), Xv.shape[1], -1), Y[:, 2])
        r.update({f"T {lo_}-{hi_} m": e_[:, (H >= lo_) & (H <= hi_)].mean(1) for lo_, hi_ in ((10, 10), (50, 1000), (1001, 5000), (5001, 12000), (12001, 18000))})
        r["vario T"] = vario(Xv[:, :, 2], Y[:, 2]); r["energy T"] = esc(Xv[:, :, 2] / sdv[2], Y[:, 2] / sdv[2])
        r["energy uvT"] = esc((Xv / sdv).reshape(*Xv.shape[:2], -1), (Y / sdv).reshape(len(Y), -1)); return r
    return scores


def main(prefix):
    import rebuild_bench as RB, rebuild_exp as RE
    log, js = prefix + ".log", prefix + ".json"
    assert not os.path.exists(log) and not os.path.exists(js), "never overwrite"
    H = np.asarray(RE.H, float); scores = build(H); lines = []

    def say(s=""):
        print(s, flush=True); lines.append(s)
    c, y, _, _ = RB.load(); sel = c.year.isin([2022, 2023]).to_numpy(); V = ("u", "v", "T"); out = {}
    for r in "abc":
        z0 = dict(np.load(R + SRC.format(r=r) + ".npz")); z1 = dict(np.load(R + SRC.format(r=r) + "snap.npz"))
        assert list(z0["case"]) == list(z1["case"]) == c.case.tolist()
        uv_bit = all(np.array_equal(z0[v], z1[v], equal_nan=True) for v in ("u", "v"))
        X = np.stack([z0[v][sel] for v in V], 2).astype(np.float32); Z = np.stack([z1[v][sel] for v in V], 2).astype(np.float32)
        Y = np.stack([y[v][sel] for v in V], 1).astype(float); cs = c[sel].reset_index(drop=True)
        ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Z, Y, cs = X[ok], Z[ok], Y[ok], cs[ok].reset_index(drop=True)
        sdv = np.nanstd(Y, 0); st = cs.station.to_numpy(); us = np.unique(st); bs = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))
        base, a = scores(X, Y, sdv), scores(Z, Y, sdv); res = {}
        say(f"== seed {r}  cases {len(cs)}  stations {len(us)}  u,v bit for bit {uv_bit}")
        for k in a:
            A, B0 = (np.array([s_[st == u].sum() for u in us]) for s_ in (a[k], base[k])); w = 100 * (A[bs].sum(1) / B0[bs].sum(1) - 1)
            p = 100 * (A.sum() / B0.sum() - 1); lo, hi = np.quantile(w, [.025, .975]); res[k] = [round(p, 3), round(lo, 3), round(hi, 3)]
            say(f"  {k:15s} {p:+6.2f} % [{lo:+.2f},{hi:+.2f}]" + (f"   offline a {OFFLINE_A[k]:+.1f}" if r == "a" else ""))
        rules = {"R1": all(res[k][0] <= -5 and res[k][2] < 0 for k in ("lapse 5-18", "rough T")),
                 "R2": all(res[k][1] <= 0 for k in ("T60-T10", "inversion 0-3")),
                 "R3": all(res[k][0] <= .3 for k in res if k.startswith("T ") and k.endswith(" m")),
                 "R4": all(res[k][0] <= .5 for k in ("vario T", "energy T", "energy uvT", "ln p 0-18")), "R5": uv_bit}
        if r == "a":
            dmax = max(abs(round(res[k][0], 1) - OFFLINE_A[k]) for k in OFFLINE_A); rules["R0"] = bool(dmax <= .3 + 1e-9)
            say(f"  R0 port vs offline seed a: largest gap {dmax:.2f} points -> {'ok' if rules['R0'] else 'FAIL'}")
        say(f"  rules seed {r}: " + " ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in rules.items()))
        out[r] = {"cases": int(len(cs)), "scores": res, "rules": {k: bool(v) for k, v in rules.items()}}
    ver = "PASS" if out["a"]["rules"]["R0"] and all(all(out[r]["rules"][k] for k in ("R1", "R2", "R3", "R4", "R5")) for r in "bc") else "FAIL"
    say(f"VERDICT s1191 {ver} (R0 port on seed a, R1-R5 on seeds b and c)")
    for p_, t_ in ((log, "\n".join(lines) + "\n"), (js, json.dumps({"verdict": ver, **out}, indent=1))):
        with open(p_ + ".tmp", "w", encoding="utf-8") as f:
            f.write(t_)
        os.replace(p_ + ".tmp", p_)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
