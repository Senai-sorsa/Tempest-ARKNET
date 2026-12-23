"""Scores of idea 4 (rule in s4_up.py): judged columns (a random quarter, own date never used), year blocks left out, interval from resampled years.
Rival "zon": the mean miss of the date L steps before in 15 degree latitude bands, times one fitted number per output (other blocks).
SABER / MLS: T of 2016-2021 from the block-5 net and filter, state from the MERRA-2 misses 10, 20, 30 days before.
Idea 5 (added before its first run): one state for the whole column. The balloon state of 18-34 km (kf files, balloons up to 1 day before the date) at the column's place, 12 outputs
 (u, v, T at 22, 26, 30, 34 km) x 6 latitude bumps -> the 8 upper shapes by ridge on the other blocks. RULE: PASS = u 36-76 km at least 2 % better than the base, interval below 0, no zone x variable worse by 1 %."""
from s4b_up_kf import *
from lib import boot
d = load(); f_ = blk(d["year"]); Y = d["X"][:, :3][:, :, ft.OUT_K].reshape(-1, W); lat, lon = d["lat"].astype(float), d["lon"].astype(float); t = step_of(d); T = 36 * 31; mu, sd = np.zeros_like(Y), np.zeros_like(Y)
for f in range(6): q = np.load(os.path.join(SS, f"up_{f}.npz")); mu[f_ == f], sd[f_ == f] = q["mu"], q["sd"]
r = np.clip((Y - mu) / sd, -6, 6).astype("f4"); F = [np.load(os.path.join(SS, f"upkf_{f}.npz")) for f in range(6)]; j = np.concatenate([q["j"] for q in F]); fj = f_[j]; yj, lt, mo = d["year"][j].astype(int), lat[j], d["month"][j]; cb = crps_g(Y[j], mu[j], sd[j]); H = np.arange(36, 77, 2)
ZN = {"all": lt > -99, "S of 50 S": lt < -50, "50-15 S": (lt >= -50) & (lt < -15), "tropics": np.abs(lt) < 15, "15-50 N": (lt >= 15) & (lt < 50), "N of 50 N": lt >= 50, "N of 50 N, Nov-Mar": (lt >= 50) & np.isin(mo, (10, 11, 0, 1, 2)), "all, 2005 on": yj >= 2005}
BD = [(36, 46), (48, 56), (58, 66), (68, 76)]; VN = "TUV"
def cell(c, b, m, o, y=None): y = yj if y is None else y; return boot(np.nansum((c - b)[m][:, o], 1), y[m], np.nansum(b[m][:, o], 1))
def table(n, C):
    print(f"\n== {n}: CRPS change against base, %, [95 % interval]; delays 10, 20, 30 days")
    for zn, m in ZN.items():
        for a, v in enumerate(VN): print(f"{zn:20s} {v} 36-76 ", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(c, cb, m, np.arange(21 * a, 21 * a + 21)) for c in C), " | first delay by band", " ".join("%+.1f" % cell(C[0], cb, m, 21 * a + np.flatnonzero((H >= p) & (H <= q)))[0] for p, q in BD))
    print("U by block:", " ".join(f"{100 * (np.nansum(C[0][fj == f][:, 21:42]) / np.nansum(cb[fj == f][:, 21:42]) - 1):+.1f}" for f in range(6)), flush=True)
print("judged columns", len(j), "| base 90 % band holds T U V", [round(float(np.mean(np.abs(((Y - mu) / sd)[j][:, 21 * a:21 * a + 21]) < 1.645)), 3) for a in range(3)])
P = [np.zeros((len(j), 3, W), "f4") for _ in range(2)]; O = 0
for f, q in enumerate(F):
    w = fj == f; print(f"block {f}: shapes hold {np.trace(q['V'].T @ q['V']):.0f}, inflation {q['infl']}")
    for l in range(3): P[0][w, l], P[1][w, l] = apply(mu[j[w]], sd[j[w]], q["V"], q["m"][:, l], q["e"][:, l])
CK = [crps_g(Y[j], P[0][:, l], P[1][:, l]) for l in range(3)]; table("filter", CK)
b = np.clip((lat + 90) // 15, 0, 11).astype(int); S, N = np.zeros((T, 12, W)), np.zeros((T, 12)); np.add.at(S, (t, b), np.nan_to_num(r)); np.add.at(N, (t, b), 1); S /= np.maximum(N, 1)[:, :, None]; Cz = []
for l in (1, 2, 3):
    ok = t[j] >= l; x = np.where(ok[:, None], S[np.maximum(t[j] - l, 0), b[j]], 0); m_, s_ = np.zeros_like(cb), np.zeros_like(cb)
    for f in range(6): w = fj == f; o = ~w; k = (r[j][o] * x[o]).sum(0) / (x[o] ** 2).sum(0); m_[w] = mu[j][w] + sd[j][w] * k * x[w]; s_[w] = sd[j][w] * np.sqrt(((r[j][o] - k * x[o]) ** 2).mean(0) / (r[j][o] ** 2).mean(0))
    Cz.append(crps_g(Y[j], m_, s_))
table("rival: zonal miss of the date before", Cz)
q = F[5]; hT = kf.H_(lat, lon).astype("f4")
for kd in ("saber", "mls"):
    p = os.path.join(SS, f"up_{kd}.npz")
    if not os.path.exists(p): continue
    s = np.load(p); dy = s["doy"].astype(int); ts = np.zeros(len(dy), int)
    for y in range(2016, 2022): w = s["year"] == y; u = np.unique(dy[w]); assert len(u) == 36; ts[w] = (y - 1991) * 36 + np.searchsorted(u, dy[w])
    cel = cells(t, lat, lon, project(r, q["V"]), T); m, e = run(cel, (q["A"], q["Q"], q["a"]), int(q["infl"]), ts, kf.H_(s["lat"].astype(float), s["lon"].astype(float)).astype("f4"), T); la = s["lat"]; c0 = crps_g(s["T"], s["mu"][:, :21], s["sd"][:, :21]); print(f"\n== T on {kd} 2016-2021, {len(la)} soundings, CRPS change %, delays 10, 20, 30 days")
    c = []
    for l in range(3): M_, S_ = apply(s["mu"], s["sd"], q["V"], m[:, l], e[:, l]); c.append(crps_g(s["T"], M_[:, :21], S_[:, :21]))
    for zn, w in {"all": la > -99, "S of 50 S": la < -50, "50 S-50 N": np.abs(la) <= 50, "tropics": np.abs(la) < 15, "N of 50 N": la > 50}.items(): print(f"{zn:12s}", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(a, c0, w, np.arange(21), s["year"]) for a in c), "| by band", " ".join("%+.1f" % cell(c[0], c0, w, np.flatnonzero((H >= p1) & (H <= p2)), s["year"])[0] for p1, p2 in BD))
# idea 5
D_ = np.array([(np.datetime64(f"{y}-01-01") + int(o)).astype("datetime64[D]").astype(int) for y, o in zip(d["year"], d["doy"])]) - kf.D0; ob = np.array([a * 14 + h for a in range(3) for h in (3, 7, 11, 13)]); Fe = np.zeros((len(t), 12), "f4"); i, rb, Yb, mb, sb, held, src = kf.load_base(); kb = kf.block(d["year"].astype(int))
for g in range(6):
    z = np.load(os.path.join(SS, f"kf_{g}.npz")); a, e = kf.project(rb[src], z["V"], z["N"]); cel = kf.cells(i[src], a, e, 1); w = kb == g; m, _, _ = kf.run(cel, (z["A"], z["Q"], z["a"]), int(z["infl"]), (D_[w], hT[w])); Fe[w] = m[:, 0] @ z["V"].T[:, ob]
B6 = np.exp(-.5 * ((lat[:, None] - np.arange(-75, 76, 30)) / 18) ** 2).astype("f4"); X = (Fe[:, :, None] * B6[:, None]).reshape(len(t), -1); jt = np.flatnonzero(~np.isin(np.arange(len(t)), j)); m5, s5 = np.zeros_like(cb), np.zeros_like(cb)
for f in range(6):
    o = jt[f_[jt] != f]; w = fj == f; V = F[f]["V"]; z = project(r, V); A = X[o].T @ X[o]; B = np.linalg.solve(A + 1e-2 * np.trace(A) / len(A) * np.eye(len(A)), X[o].T @ z[o]); x = r[o] - (X[o] @ B) @ V.T; m5[w] = mu[j][w] + sd[j][w] * ((X[j][w] @ B) @ V.T); s5[w] = sd[j][w] * np.sqrt((x ** 2).mean(0) / (r[o] ** 2).mean(0))
table("idea 5: balloon state (1 day old) -> upper misses", [crps_g(Y[j], m5, s5)])
