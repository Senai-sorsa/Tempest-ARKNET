"""Mean curve and spread judged apart, three instruments, 36-76 km T and hydrostatic pressure from the true 34 km pressure (SABER, MLS).
Arms: base = served; S0 = served mean + s1.179 matrices; Sh = half curve; S1 = full curve (= s1.179); Sr = every member draws its own share a ~ U(0,1) of the curve
(mean half curve, variance + curve^2/12: the instruments' disagreement carried as uncertainty; scored as Gaussian).
RULE, written before the run: an arm is 'safe' if T CRPS (36-76 km mean) is at least 3 % better than base on SABER and lidar and not more than .5 % worse on MLS, in 2019-21 AND in 2022-23.
2022-23 is unseen; matrices and curve were fitted on SABER (+ lidar) up to 2021, MLS never. No choice between arms is made on 2022-23.
Second table: mean error seen - served by instrument, winter and summer half, SAME years for all three (p3 mixed 2016-21 with 2019-21)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *

ts = dict(np.load(os.path.join(HERE, "..", "scripts_any_date", "t_shape.npz")))
K = np.einsum("cij,ckj->cik", ts["chol"], ts["chol"])
c = ts["curve"]
R6 = np.exp(-.5 * ((ZO[:, None] - ZO[None]) / 6000.) ** 2)
dz = np.diff(np.r_[34e3, ZO])
verdict = {}
for y0, y1 in ((2019, 2021), (2022, 2023)):
    for kind in ("saber", "mls", "lidar"):
        d = load(kind, y0, y1)
        _, mu, sd = predict(d)
        m, s, lat = mu[:, 0], sd[:, 0], d["lat"]
        n = len(m)
        win = np.isin((d["month"].astype(int) + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3])
        cell = np.digitize(abs(lat), [25, 50]) * 2 + win
        y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan)
        KL = K[cell]
        arms = dict(base=(0., np.broadcast_to(R6, KL.shape)), S0=(0., KL), Sh=(.5, KL), S1=(1., KL), Sr=(.5, KL))
        C0, P0 = None, {}
        print(f"\n{kind} {y0}-{y1} n {n}")
        T34 = d["T"][:, 0].astype(float)
        for a, (f, R) in arms.items():
            mm = m + f * c
            V = s[:, :, None] * R * s[:, None]
            if a == "Sr":
                V = V + np.outer(c, c) / 12
            sa = np.sqrt(np.einsum("nii->ni", V))
            cr = crps_g(y - mm, 0., sa)
            z = np.abs((y - mm) / sa)
            z = z[np.isfinite(z)]
            pc = np.nanmean(cr, 1)
            if C0 is None:
                C0 = (cr, pc)
            q = boot_ratio(pc, C0[1], d["day"])
            r = f" {a:4s} cov90 {np.mean(z < 1.645):.3f} beyond99.8 {100*np.mean(z > 3.09):.1f} % | T {q[0]:+.1f} [{q[1]:+.1f},{q[2]:+.1f}] bands "
            r += " ".join(f"{100*(np.nanmean(cr[:, bi(*b)])/np.nanmean(C0[0][:, bi(*b)])-1):+.1f}" for b in BANDS)
            verdict[a, kind, y0] = float(q[0])
            if kind != "lidar":
                lp, lp34 = d["lr"] + np.log(RD * y), d["lnrho"][:, 0] + np.log(RD * T34)
                Tk = np.c_[T34, mm]
                for h in (56, 66, 74):
                    j = int(np.argmin(abs(ZO - h * 1e3)))
                    w = np.zeros((n, 21))
                    for k in range(j + 1):
                        w[:, k] = .5 * (dz[k] + (dz[k + 1] if k < j else 0)) * G0 / RD / mm[:, k] ** 2
                    ep = lp[:, j] - lp34 + G0 / RD * np.sum(.5 * (1 / Tk[:, 1:j + 2] + 1 / Tk[:, :j + 1]) * dz[:j + 1], 1)
                    sp = np.sqrt(np.einsum("ni,nij,nj->n", w, V, w))
                    cp = np.nanmean(crps_g(ep, 0., sp))
                    P0.setdefault(h, cp)
                    r += f" | p{h} {100*(cp/P0[h]-1):+.1f} size {np.sqrt(np.nanmean(ep**2)/np.mean(sp**2)):.2f}"
            print(r)
        for nm, g in (("25-50 N winter", (cell == 3) & (lat > 0)), ("25-50 N summer", (cell == 2) & (lat > 0)), ("<25 all", cell < 2)):
            print(f"   seen-served K {nm:15s} n {g.sum():5d}", *[f"{np.nanmean((y - m)[g][:, bi(*b)]):+.1f}" for b in BANDS], "| curve", *[f"{c[bi(*b)].mean():+.1f}" for b in BANDS])
print()
for a in ("S0", "Sh", "S1", "Sr"):
    ok = all(verdict[a, k, y] <= -3 for k in ("saber", "lidar") for y in (2019, 2022)) and all(verdict[a, "mls", y] <= .5 for y in (2019, 2022))
    print(a, "SAFE" if ok else "not safe", {f"{k}{y}": round(verdict[a, k, y], 1) for k in ("saber", "lidar", "mls") for y in (2019, 2022)})
