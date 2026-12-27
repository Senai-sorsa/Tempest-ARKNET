"""V3 mr.04 (FR-#9): one descent integrator for balloons and members, rocketry.landing_dispersion(descent="density").
Rule (plan row mr.04, set before the run): (a) a member used as the truth lands inside the 90 % ellipse of the other 99 in .88-.92 of
the cases, at apogee 3, 10 and 17.5 km; (b) height bookkeeping equal to 1 m: with a wind equal to the height above ground, the drift
gives back the mean height of the fall, for the member path (MonteCarlo) and the single-column path, at the real station elevations.
Balloons through the same call are printed as a look (2019-21, out-of-station model runs), no rule. DEV is not read.
rho / rho_ground comes from each column's own T by the hydrostatic equation (the bench files have no pressure, only the ratio counts).
usage: v3_mr04_descent.py OUT.json [--smoke] [--model=b5_lr4nf4k_msw3a]
"""
import json, os, sys, time
sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
from tempest.profiles.to_heights import HEIGHTS
from tempest_arknet import api, rocketry as rk

H = np.asarray(HEIGHTS, float); KD = "data/kit/rebuild/"; G, RD = 9.80665, 287.05
APO = (3000.0, 10000.0, 17500.0); KW = dict(main_agl_m=300.0, v_drogue=20.0, v_main=6.0, descent="density")
HELD = 5                                                               # members held out per case


def density(T):
    """rho relative to the lowest level, (n, L) T in K."""
    lp = np.concatenate([np.zeros((len(T), 1)), -np.cumsum(G / RD * np.diff(H) * .5 * (1 / T[:, 1:] + 1 / T[:, :-1]), 1)], 1)
    return np.exp(lp) * T[:, :1] / T


def column(u, v, T, elev):
    """(n, L) arrays -> MonteCarlo on the heights above the station's ground; the balloon is n = 1."""
    n, L = u.shape; site = api.LaunchSite("x", 0.0, 0.0, float(elev)); alt = elev + H
    r = pd.DataFrame(dict(run=np.repeat(np.arange(n), L), alt_m=np.tile(alt, n), u=u.ravel(), v=v.ravel(), temp=T.ravel(), rho=density(T).ravel()))
    return api.MonteCarlo(site, pd.Timestamp("2020-01-01", tz="UTC"), pd.DataFrame(dict(alt_m=alt)), {}, r)


def inside(p, t, q=.9):
    """is t (2,) inside the q ellipse of the points p (n, 2), as the tool draws it (sample covariance, chi-square)?"""
    d = t - p.mean(0); return float(d @ np.linalg.solve(np.cov(p.T), d) <= rk.CHI2_2(q))


def bookkeeping(elevs):
    """worst |height from the drift - height it should be| in m, member path and single-column path. The single-column path takes its
    first row as the ground, as the tool's own profiles have it (api._altitudes starts at the site), so it gets a ground row here;
    a column that starts at 10 m would read 10 m low there, which is why balloons go through the member path (n = 1)."""
    worst = {"members": 0.0, "single column": 0.0}
    for el in elevs:
        T = np.full((2, len(H)), 270.0); mc = column(np.tile(H, (2, 1)), 0 * T, T, el)
        one = column(np.ones_like(T), 0 * T, T, el)                    # wind 1 m/s: the drift is the time of the fall
        for ap in APO:
            rho = density(T)[0]; g = np.arange(.5, ap, 1.0); w = np.where(g > 300, 1 / 20, 1 / 6) * np.sqrt(np.exp(np.interp(g, H, np.log(rho))))
            want = (np.interp(g, H, H) * w).sum() / w.sum()
            ground = lambda m: (lambda f: pd.concat([f.iloc[:1].assign(alt_m=el), f], ignore_index=True))(m.run_profile(0))
            for nm, a, b in (("members", mc, one), ("single column", ground(mc), ground(one))):
                got = rk.landing_dispersion(a, ap, **KW)[0].east_m[0] / rk.landing_dispersion(b, ap, **KW)[0].east_m[0]
                worst[nm] = max(worst[nm], abs(got - want))
    return worst


def main():
    out = sys.argv[1]; smoke = "--smoke" in sys.argv; t0 = time.time()
    if os.path.exists(out): sys.exit(f"{out} exists: use a new name")
    model = next((a[8:] for a in sys.argv if a.startswith("--model=")), "b5_lr4nf4k_msw3a")
    c = pd.read_csv(KD + "b5_cases.csv"); assert c.year.max() <= 2021
    y, z = np.load(KD + "b5_truth.npz"), np.load(KD + model + ".npz"); assert z["case"].astype(str).tolist() == c.case.astype(str).tolist()
    X, Y = ({k: q[k].astype(float) for k in "uvT"} for q in (z, y))
    pick = np.arange(len(c))[::(15 if smoke else 1)]; rng = np.random.default_rng(4); rows = []; agree = 0.0
    for i in pick:
        x = [X[k][i] for k in "uvT"]; b = [Y[k][i][None] for k in "uvT"]
        if not all(np.isfinite(a).all() for a in x): continue
        mc = column(*x, c.elev[i]); good = all(np.isfinite(a).all() for a in b); obs = column(*b, c.elev[i]) if good else None
        held = rng.choice(100, HELD, replace=False)
        for ap in APO:
            pts, ell = rk.landing_dispersion(mc, ap, **KW); p = pts[["east_m", "north_m"]].to_numpy()
            e = ell.set_index("q").loc[.9]; lam = np.linalg.eigvalsh(np.cov(p.T))
            agree = max(agree, abs(np.sqrt(rk.CHI2_2(.9) * lam[1]) / e.semi_major_m - 1))        # my ellipse is the tool's ellipse
            m = np.mean([inside(np.delete(p, j, 0), p[j]) for j in held])
            o = inside(p, rk.landing_dispersion(obs, ap, **KW)[0][["east_m", "north_m"]].to_numpy()[0]) if good else np.nan
            rows.append((c.station[i], ap, m, o))
    r = pd.DataFrame(rows, columns=["station", "apogee", "member", "balloon"])
    cov = {f"{int(a)}": dict(member=round(float(g.member.mean()), 4), balloon_look=round(float(g.balloon.mean()), 4), cases=len(g), balloons=int(g.balloon.notna().sum()))
           for a, g in r.groupby("apogee")}
    bk = bookkeeping(sorted(set(c.elev.round(1)))[::(6 if smoke else 1)])
    pa = all(.88 <= q["member"] <= .92 for q in cov.values()); pb = bool(max(bk.values()) <= 1.0)
    res = dict(model=model, smoke=smoke, held_members_per_case=HELD, cover_90=cov, ellipse_vs_tool=float(agree), bookkeeping_worst_m={k: float(v) for k, v in bk.items()},
               pass_cover=pa, pass_heights=pb, verdict="PASS" if pa and pb else "FAIL", secs=round(time.time() - t0, 1))
    with open(out + ".tmp", "w", encoding="utf-8", newline="\n") as f: json.dump(res, f, indent=1)
    os.replace(out + ".tmp", out); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
