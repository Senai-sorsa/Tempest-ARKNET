"""C2, the one repair of test C plus the Youden question: is the ln p offset near 34 km real air error or instrument error?
(1) Youden pairs, 2016-21 only: SABER and MLS rows of the same day within 3 deg, 12 deg lon, 3 h. Both residuals (instrument minus our column fed
with MERRA-2 at 34 km, each with its own latitude x season table taken off) share the error of OUR column, not the instrument noise:
cov = our error variance (MERRA-2 has used MLS, which pulls cov DOWN), rest = instrument.
(2) Test C repeated on DEV 2022-23 with imperfect 34 km knots (ln p error sd 0, 0.5, 1, 2 %, member spread honest) and the extra offset at the
size of (a) SABER total (1.10 %) and (b) the shared part from (1). PASS of the offset: mass 36-76 km CRPS >= 5 % better than without, CI < 0,
on SABER and MLS, at knot error 0.5 and 1 %, level density not worse than +0.5 %, coverage nearer 0.90. Gaussian CRPS."""
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import ZO, lnrho, crps_g, boot_ratio, bi, BANDS, np
from e1_correct import Ridge, prep, sel
rng = np.random.default_rng(5)
S, M = prep("saber", 2016, 2021), prep("mls", 2016, 2021); S, M = sel(S, S["ok"]), sel(M, M["ok"])
Y = lambda d: np.concatenate([d["y"] - d["mu"], 100 * d["r"]], 1)
RS, RM = Ridge(S["Fb"], Y(S), .01), Ridge(M["Fb"], Y(M), .01); eS, eM = Y(S) - RS(S["Fb"]), Y(M) - RM(M["Fb"])
ut = lambda d: d["day"] * 24. + (d["lst"] - d["lon"] / 15) % 24
uS, uM = ut(S), ut(M); I, J = [], []
for day in np.unique(S["day"]):
    a, b = np.flatnonzero(S["day"] == day), np.flatnonzero(M["day"] == day)
    if len(b): g = (abs(S["lat"][a][:, None] - M["lat"][b]) <= 3) & (abs((S["lon"][a][:, None] - M["lon"][b] + 180) % 360 - 180) <= 12) & (abs(uS[a][:, None] - uM[b]) <= 3); i, j = np.nonzero(g); I += list(a[i]); J += list(b[j])
I, J = np.array(I), np.array(J); A, B = eS[I], eM[J]; dy = S["day"][I]; print("pairs", len(I), "on", len(np.unique(dy)), "days")
print("level km             ", " ".join("%5d" % (z / 1e3) for z in ZO[::2]))
for nm, o in (("T K", 0), ("ln density %", 21)):
    a, b = A[:, o:o + 21], B[:, o:o + 21]; cv = (a * b).mean(0) - a.mean(0) * b.mean(0); sg = lambda v: np.sign(v) * np.sqrt(abs(v))
    print(f"{nm:13s} SABER   ", " ".join("%5.2f" % v for v in a.std(0)[::2])); print(f"{nm:13s} MLS     ", " ".join("%5.2f" % v for v in b.std(0)[::2])); print(f"{nm:13s} shared  ", " ".join("%5.2f" % v for v in sg(cv)[::2]))
lo = bi(36, 44); p, q = A[:, 21:][:, lo].mean(1), B[:, 21:][:, lo].mean(1); u, k = np.unique(dy, return_inverse=True); f = lambda w: np.average(p * q, weights=w) - np.average(p, weights=w) * np.average(q, weights=w)
bt = [f(np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[k] + 1e-9) for _ in range(500)]; sh = f(np.ones(len(p))); print("layer mean ln density 36-44 km: SABER sd %.2f, MLS sd %.2f, shared variance %.3f [%.3f, %.3f] -> shared sd %.2f %%, correlation %.2f" % (p.std(), q.std(), sh, *np.percentile(bt, [2.5, 97.5]), np.sqrt(max(sh, 0)), np.corrcoef(p, q)[0, 1]))
off = {"total 1.10": 1.10, "shared": np.sqrt(max(sh, 0))}
L6 = np.linalg.cholesky(np.exp(-.5 * ((ZO[:, None] - ZO) / 6e3) ** 2) + 1e-6 * np.eye(21)); kT = np.sqrt((((S["y"] - S["mu"] - RS(S["Fb"])[:, :21]) / S["sd"]) ** 2).mean(0))
mass = lambda r: 100 * np.log((np.exp(r / 100) * np.r_[.5, np.ones(19), .5]).sum(-1))
for kind, R in (("saber", RS), ("mls", RM)):
    d = prep(kind, 2022, 2023); d = sel(d, d["ok"]); n = len(d["y"]); h0 = 100 * lnrho(d["T34"], d["lp"], d["mu"]); m0 = h0 + R(d["Fb"])[:, 21:]; H = np.stack([100 * lnrho(d["T34"], d["lp"], d["mu"] + kT * d["sd"] * (rng.standard_normal((n, 21)) @ L6.T)) - h0 for _ in range(30)]); y = 100 * d["lr"]; ym = mass(y)
    sr, mm = H.std(0), mass(m0 + H); s_m, m_m = mm.std(0), mm.mean(0)
    for ke in (0, .5, 1, 2):
        er = ke * rng.standard_normal(n); g = lambda s, o: np.sqrt(s ** 2 + ke ** 2 + o ** 2)
        b1, b2 = crps_g(y, m0 + er[:, None], g(sr, 0)).mean(1), crps_g(ym, m_m + er, g(s_m, 0)); cov = lambda o: np.mean(abs(ym - m_m - er) < 1.645 * g(s_m, o)); t = "DEV %-5s own table, knot error %.1f %%: cover90 mass %.2f |" % (kind, ke, cov(0))
        for nm, o in off.items(): t += " +%s: mass %.1f [%.1f, %.1f] density %.1f [%.1f, %.1f] cover %.2f |" % (nm, *boot_ratio(crps_g(ym, m_m + er, g(s_m, o)), b2, d["day"]), *boot_ratio(crps_g(y, m0 + er[:, None], g(sr, o)).mean(1), b1, d["day"]), cov(o))
        print(t)
