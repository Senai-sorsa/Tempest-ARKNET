"""G3 (12.2/3.3) wind-frame corrector, G4 (12.1/6.1) error ellipse and T-u-v link, G5 (2.1) tails. usage: g4_frame.py <work dir>
Fit 2016-21, strengths chosen on 2020-21, test DEV 2022-23; G4, G5 also on rocketsondes 1969-88 with the numbers from 2016-21.
G3: F1a mean error of T (SABER/MLS), v and u (MERRA-2) regressed on features in the frame of the 34 km wind: speed, turning 18-26 and 26-34 km, shear along and
across, speed^2 x turning (temperature advection), each x (1, sin lat, winter, winter x sin lat). Control: the same count of east/north features.
RULE G3: PASS if T CRPS 36-70 km improves with CI < 0 and by >= 1 % for |lat| >= 50 in local winter, and beats the control. Breakthrough >= 5 %.
RULE G4: error covariance turned into the flow frame (sd along / across, 2 numbers) or a constant u-v-T correlation: PASS if CRPS of wind speed OR the 2-D Gaussian log score
(nats; > 0.02) improves with CI < 0 on MERRA-2 and rockets.
RULE G5: pinball loss of the 0.5 % and 99.5 % values, Student or generalised-Pareto tail against Gaussian at the same five-number sd: PASS if >= 5 % lower, CI < 0, DEV and rockets."""
import contextlib, io
from gs import *
from common import boot_day
from scipy import stats
with contextlib.redirect_stdout(io.StringIO()): import g1_spread as g1
f, e = g1.f, g1.e; r = {k: v.astype(float) if v.dtype.kind == "f" else v for k, v in np.load(os.path.join(sys.argv[1], "rock.npz")).items()}
clu = np.unique(np.char.add(np.char.add(r["st"].astype(str), "_"), (r["year"] * 12 + r["month"]).astype(str)), return_inverse=True)[1]


def geo(d):
    s = np.sin(np.deg2rad(d["lat"])); w = np.cos(2 * np.pi * (d["doy"] - 10) / 365.25) * np.sign(d["lat"]); return s, w


def feats(d, frame):
    U = d["Xm"][:, 1] + 1j * d["Xm"][:, 2]; a, b, c = U[:, :3].mean(1), U[:, 3:6].mean(1), U[:, 6:].mean(1)
    if frame:
        h = c / (np.abs(c) + 3); t1, t2 = np.angle(b * np.conj(a + 1e-6)), np.angle(c * np.conj(b + 1e-6))
        k = [np.abs(c) / 30, np.abs(b) / 30, t1 * np.minimum(np.abs(a * b), 900) / 900, t2 * np.minimum(np.abs(b * c), 900) / 900,
             ((c - b) * np.conj(h)).real / 10, ((c - b) * np.conj(h)).imag / 10, ((b - a) * np.conj(h)).real / 10, ((b - a) * np.conj(h)).imag / 10]
    else: k = [c.real / 30, c.imag / 30, b.real / 30, b.imag / 30, a.real / 30, a.imag / 30, np.abs(c.real) / 30, np.abs(c.imag) / 30]
    s, w = geo(d); K = np.stack([np.ones_like(s)] + k, 1); return np.concatenate([K, K * s[:, None], K * w[:, None], K * (w * s)[:, None]], 1)


def ridge(A, E, l): return np.linalg.solve(A.T @ A + l * np.eye(A.shape[1]), A.T @ np.nan_to_num(np.clip(E, -80, 80)))


print("G3"); win = lambda d: (np.abs(d["lat"]) >= 50) & (geo(d)[1] > .5)
for i, c in ((0, "T"), (1, "u"), (2, "v")):
    Y = lambda d: d["yT"] if i == 0 else d["Y"][:, i - 1]
    m = lambda d: d["F"][:, 0] if i == 0 else .5 * d["F"][:, i] + .5 * d["L"][:, i - 1]
    b = g1.fit(g1.feat(f, i), Y(f) - m(f)); s, sf = g1.sdv(g1.feat(e, i), b), g1.sdv(g1.feat(f, i), b); C0 = score(Y(e), m(e), s); R = {}
    for nm, fr in (("control", False), ("frame", True)):
        A, Ae = feats(f, fr), feats(e, fr); E = Y(f) - m(f); a, z = f["year"] <= 2019, f["year"] >= 2020
        l = min((30, 300, 3000, 30000), key=lambda q: np.nanmean(score(Y(f)[z], m(f)[z] + A[z] @ ridge(A[a], E[a], q), sf[z])[:, Q])); R[nm] = score(Y(e), m(e) + Ae @ ridge(A, E, l), s)
        line(f"{c} {nm} all (l {l})", R[nm], C0, e["day"]); line(f"{c} {nm} polar winter", R[nm][win(e)], C0[win(e)], e["day"][win(e)])
    line(f"{c} frame vs control, pw", R["frame"][win(e)], R["control"][win(e)], e["day"][win(e)])

print("\nG4"); Z = {}
for nm, d, day in (("fit", f, f["day"]), ("MERRA-2 DEV", e, e["day"]), ("rockets", r, clu)):
    q = {}
    for i in (1, 2):
        m = lambda d: .5 * d["F"][:, i] + .5 * d["L"][:, i - 1]; b = g1.fit(g1.feat(f, i), f["Y"][:, i - 1] - m(f)); q[i] = (m(d), g1.sdv(g1.feat(d, i), b), d["Y"][:, i - 1])
    if nm != "rockets":
        b = g1.fit(g1.feat(f, 0), f["yT"] - f["F"][:, 0]); q[0] = (d["F"][:, 0], g1.sdv(g1.feat(d, 0), b), d["yT"])
    Z[nm] = q; z = {k: np.clip((v[2] - v[0]) / v[1], -6, 6) for k, v in q.items()}
    th = np.arctan2(d["Xm"][:, 2, 8], d["Xm"][:, 1, 8])[:, None]; eu, ev = q[1][2] - q[1][0], q[2][2] - q[2][0]; al, ac = eu * np.cos(th) + ev * np.sin(th), -eu * np.sin(th) + ev * np.cos(th)

    def cc(x, y):
        o = []
        for B in BANDS:
            p, t = x[:, bi(*B)].ravel(), y[:, bi(*B)].ravel(); k = np.isfinite(p) & np.isfinite(t); o.append(round(float(np.corrcoef(p[k], t[k])[0, 1]), 3))
        return o
    print(f" {nm}: corr u-v", cc(z[1], z[2]), *(("| T-u", cc(z[0], z[1]), "| T-v", cc(z[0], z[2])) if 0 in z else ()), "| sd along/across", [round(float(np.nanstd(al[:, bi(*B)]) / np.nanstd(ac[:, bi(*B)])), 2) for B in BANDS], "| sd u/v", [round(float(np.nanstd(eu[:, bi(*B)]) / np.nanstd(ev[:, bi(*B)])), 2) for B in BANDS])
    s2 = (q[1][1] ** 2 + q[2][1] ** 2) / 2
    if nm == "fit": ka, kc = np.nanmean(al ** 2 / s2, 0), np.nanmean(ac ** 2 / s2, 0); continue
    ls0 = np.log(q[1][1] * q[2][1]) + .5 * (z[1] ** 2 + z[2] ** 2); ls1 = .5 * np.log(ka * kc) + np.log(s2) + .5 * (np.clip(al ** 2 / (s2 * ka), 0, 36) + np.clip(ac ** 2 / (s2 * kc), 0, 36))
    print("  log score gain of flow frame, nats %.4f [%.4f, %.4f]" % boot_day(np.nanmean((ls0 - ls1)[:, Q], 1), day))
    rng = np.random.default_rng(0); n = 20; g = rng.standard_normal((2, n) + eu.shape).astype("f4"); spd = np.hypot(q[1][2], q[2][2]); C = []
    for fr in (0, 1):
        if fr: a, k = g[0] * np.sqrt(s2 * ka), g[1] * np.sqrt(s2 * kc); x, y = a * np.cos(th) - k * np.sin(th), a * np.sin(th) + k * np.cos(th)
        else: x, y = g[0] * q[1][1], g[1] * q[2][1]
        S = np.sort(np.hypot(q[1][0] + x, q[2][0] + y), 0); C.append(np.abs(S - spd).mean(0) - (S * (2 * np.arange(1, n + 1) - n - 1)[:, None, None]).sum(0) / (n * (n - 1)))
    line("wind speed CRPS", C[1], C[0], day)

print("\nG5")
for i, c in ((0, "T"), (1, "u"), (2, "v")):
    zs = {k: ((q[i][2] - q[i][0]) / q[i][1], q[i][1]) for k, q in Z.items() if i in q}; z = zs["fit"][0][:, Q]; z = z[np.isfinite(z)]; z = z[np.abs(z) < 12]
    nu, lo, sc = stats.t.fit(z[::20], floc=0); u = np.quantile(np.abs(z), .95); xi, _, be = stats.genpareto.fit(np.abs(z)[np.abs(z) > u][::3] - u, floc=0)
    qt = {"gauss": 2.5758, "student": sc * stats.t.ppf(.995, nu), "gpd": u + be / xi * ((.01 / .05) ** -xi - 1)}; print(f" {c}: Student nu {nu:.1f}, GPD shape {xi:.2f}; 99.5 % point", {k: round(float(v), 2) for k, v in qt.items()})
    for k, (z, s) in zs.items():
        if k == "fit": continue
        pin = lambda x, a: np.maximum(.995 * (x - a), -.005 * (x - a)); L = {n: s * (pin(z, a) + pin(-z, a)) for n, a in qt.items()}; day = clu if k == "rockets" else e["day"]
        out = [100 * np.nanmean(np.where(np.isfinite(z), np.abs(z) > qt[n], np.nan)[:, Q]) for n in ("gauss", "gpd")]
        for n in ("student", "gpd"): line(f"{k} {n}", L[n], L["gauss"], day, "| outside 99 %% band: gauss %.1f %%, gpd %.1f %%" % tuple(out))
