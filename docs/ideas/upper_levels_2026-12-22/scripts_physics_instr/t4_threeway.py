"""Ideas 7 + 30: which instrument to believe for T? SABER, MLS and four lidar sites, no reanalysis in the loop.
Lidar night means 2002-2021 (day files of the satellites only, every ~10 days); satellite profiles within 4 deg lat, 12 deg lon, 3 h of the lidar start.
All on geometric height, satellite MLS heights = geopotential -> geometric; second pass: lidar and SABER smoothed to MLS width (Gaussian FWHM 8 km below 50, 10 to 65, 13 above).
RULE (before the run): an instrument WINS a height if at >= 3 of 4 sites its mean difference to lidar is within +-1.5 K or the day CI covers 0, and the
other's is not. The dispute is SETTLED if the same one wins at >= 4 of 6 heights in 40-66 km. Lidar needs >= 15 nights per site and height.
Pair spread also gives each one's own random error (three-way): var(S) = cov(S - M, S - L) etc."""
from rk import *
import glob, importlib.util
sys.path.insert(0, "scripts/global")
J = importlib.util.module_from_spec(sp := importlib.util.spec_from_file_location("jj", "scripts/global/f1a_mls_judge.py")); sp.loader.exec_module(J); E = J.E
H = np.arange(36, 79, 1.0); SH = [38, 42, 46, 50, 54, 58, 62, 66, 70, 74]
L = np.load("data/raw/ndacc_lidar_T.npz", allow_pickle=False); print({k: (L[k].shape, L[k].dtype.str) for k in L.files})
site = L["site"].astype(str); tm = L["prof_start"] if L["prof_start"].dtype.kind == "M" else L["time"]; print("time sample", tm[:2], "sites", np.unique(site))
tm = tm.astype("M8[s]"); la = L["lat"].astype(float); lo = L["lon"].astype(float)
h = np.char.find(np.char.lower(site), "hohen") >= 0; la[h], lo[h] = 47.8, 11.0; lo = (lo + 180) % 360 - 180
yr = tm.astype("M8[Y]").astype(int) + 1970; keep = (yr >= 2002) & (yr <= 2021) & np.isfinite(la)
zm, TK = L["z_m"], L["T_K"]; idx = np.flatnonzero(keep); day = tm.astype("M8[D]")
def prof(i):
    z = (zm if zm.ndim == 1 else zm[i]).astype(float) / 1e3; T = TK[i].astype(float); o = np.isfinite(z) & np.isfinite(T) & (T > 130) & (T < 340)
    if o.sum() < 8: return np.full(H.size, np.nan)
    z, T = z[o], T[o]; j = np.argsort(z); return np.interp(H, z[j], T[j], left=np.nan, right=np.nan)
have = {k: {os.path.basename(p)[:-4] for p in glob.glob(f"data/raw/sat_d8/{k}/*.npz")} for k in ("saber", "mls")}
by = {}
for i in idx:
    for off in (0, 1):                                       # a night may touch the next UTC day file
        dd = day[i] + off; y = str(dd)[:4]; key = "%s_%03d" % (y, (dd - np.datetime64(y + "-01-01")).astype(int) + 1); by.setdefault(key, []).append(i)
got = {}; cl = {}
for key in sorted(by):
    if int(key[:4]) > 2021: continue
    for kind in ("saber", "mls"):
        if key not in have[kind]: continue
        with np.load(f"data/raw/sat_d8/{kind}/{key}.npz", allow_pickle=False) as s:
            if "T" not in s.files: continue
            q = {k: s[k] for k in s.files}
        one = lambda a: (a if a.ndim == 1 else a[:, 35]).astype(float)
        sla = one(q["lat"]); slo = (one(q["lon"]) + 180) % 360 - 180; base = np.datetime64(key[:4] + "-01-01", "s") + (int(key[5:]) - 1) * np.timedelta64(86400, "s")
        if kind == "saber": sec = one(q["sec"]); sec = sec / 1000 if np.nanmax(sec) > 1e5 else sec; ts = np.nan_to_num(sec); good = np.isfinite(sec)
        else: ts = (q["time_tai93"] - (base - np.datetime64("1993-01-01", "s")).astype(float)); good = E.screen(q)
        for i in by[key]:
            dt = np.abs(ts - (tm[i] - base).astype(float) - 5400) / 3600                 # lidar nights last hours: centre 1.5 h after start
            w = good & (abs(sla - la[i]) < 4) & (abs((slo - lo[i] + 180) % 360 - 180) < 12) & (dt < 3)
            for j in np.flatnonzero(w):
                if kind == "saber": o = np.isfinite(q["T"][j]); p = np.interp(H, q["z_km"][o].astype(float), q["T"][j][o].astype(float), left=np.nan, right=np.nan) if o.sum() > 20 else None
                else: p = J.mls_on_gph(uf.geometric(q["gph_m"][j].astype(float)), q["T"][j].astype(float), q["T_prec"][j], z=H * 1e3)
                if p is not None: got.setdefault((i, kind), []).append(p)
W = np.stack([np.exp(-0.5 * ((H - c) / ((8 if c < 50 else 10 if c < 65 else 13) / 2.355)) ** 2) for c in H])
def smooth(a): o = np.isfinite(a); n = o @ W.T; r = np.where(o, a, 0) @ W.T / np.maximum(n, 1e-9); return np.where(o & (n > 0.7 * W.sum(1)), r, np.nan)
rows = {}
for (i, kind), v in got.items(): rows.setdefault((site[i], str(day[i])), {}).setdefault(kind, []).append(np.nanmean(v, 0)); rows[(site[i], str(day[i]))].setdefault("lidar", {})[i] = prof(i)
K = sorted(rows); nanr = np.full(H.size, np.nan)
A = {k: np.stack([(np.nanmean(rows[r][k], 0) if k != "lidar" else np.nanmean(list(rows[r][k].values()), 0)) if k in rows[r] else nanr for r in K]) for k in ("saber", "mls", "lidar")}; ST = np.array([r[0] for r in K])
print("nights", {s: ((ST == s).sum(), int((np.isfinite(A["saber"][ST == s, 14])).sum()), int(np.isfinite(A["mls"][ST == s, 14]).sum())) for s in np.unique(ST)}, "(all, with SABER, with MLS)")
rng = np.random.default_rng(0); hi = [int(x - 36) for x in SH]
for nm, f in (("raw", lambda a: a), ("smoothed to MLS width", smooth)):
    B = {k: (f(v) if k != "mls" else v) for k, v in A.items()}; win = {}
    print("\n" + nm + ", mean difference K at km", SH)
    for a, b in (("saber", "lidar"), ("mls", "lidar"), ("saber", "mls")):
        for s in list(np.unique(ST)) + ["all"]:
            D = (B[a] - B[b])[(ST == s) | (s == "all")][:, hi]; out = []
            for j, x in enumerate(D.T):
                x = x[np.isfinite(x)]
                if len(x) < 15: out.append("     -     "); continue
                m = x.mean(); ci = np.percentile([rng.choice(x, len(x)).mean() for _ in range(300)], [2.5, 97.5]); out.append("%5.1f+-%3.1f " % (m, (ci[1] - ci[0]) / 2)); win.setdefault((a, b, j), []).append(abs(m) <= 1.5 or ci[0] <= 0 <= ci[1]) if s != "all" else None
            print(f"  {a:5s}-{b:5s} {s:18s}", " ".join(out))
    print("  sites agreeing with lidar, SABER:", [(sum(win.get(("saber", "lidar", j), [])), len(win.get(("saber", "lidar", j), []))) for j in range(len(SH))], "MLS:", [(sum(win.get(("mls", "lidar", j), [])), len(win.get(("mls", "lidar", j), []))) for j in range(len(SH))])
    S, M, Q = (B[k][:, hi] for k in ("saber", "mls", "lidar")); o = np.isfinite(S) & np.isfinite(M) & np.isfinite(Q); c = lambda x, y, w: ((x - x[w].mean()) * (y - y[w].mean()))[w].mean()
    print("  own random error K (three-way) n", o.sum(0).tolist())
    for k, (a, b, c_) in dict(saber=(S, M, Q), mls=(M, S, Q), lidar=(Q, S, M)).items(): print(f"    {k:6s}", " ".join("%5.1f" % np.sign(v := c(a[:, j] - b[:, j], a[:, j] - c_[:, j], o[:, j])) .__mul__(abs(v) ** .5) if o[:, j].sum() > 14 else "    -" for j in range(len(SH))))
