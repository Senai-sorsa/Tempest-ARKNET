"""m6_high.py = copy of m3_scratch.py with the state known up to 48 km (a perfect forecast; the GFS is good to about there). Arms: col34, col48 (own column T U V to 48 km), loc48 (col48 + own-latitude waves 1-2 at 18-46 km), far48 (loc48 + the same at 10 and 20 deg N and S). Targets 50-76 km only.
RULE (before the run): loc48 or far48 beats col48 by >= 5 % rms at 50-70 km on MERRA-2 DEV and >= 3 % on SABER DEV, CI below 0. Then the map goes into the forecast-mode chain (row beside s1.173); else the map idea is a proven dead end for T.
Old header: Repair of m2_fit.py (set after its log, before this run): F1a was trained on the same MERRA-2 rows, so its leftovers there hold nothing to learn. Here both nets start from
the relax mean (not from F1a) on MERRA-2 columns 2005-2019 (as F1a T; the first run used 1991-2019 and is not valid: MERRA-2 T is 13-15 K off at 70 km before Aug 2004), stop on 2020-21, same size and seed. Usage: m3_scratch.py <mapdir> <col|map> <seed> <out.npz>;  m3_scratch.py score <out files>
RULE (before the run): map is worth going on with if it beats col by >= 5 % in rms on MERRA-2 DEV 36-70 km AND by >= 3 % on SABER DEV (both arms + own mean offset per level from SABER 2016-21), CI below 0."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import ZO, load, crps_g, boot_ratio, bi, BANDS, np, uf
import torch

if sys.argv[1] == "score":
    R = [dict(np.load(f)) for f in sys.argv[2:]]; G = {}
    for f, r in zip(sys.argv[2:], R): G.setdefault(os.path.basename(f).split("_")[0], []).append(r)
    ok = bi(50, 70)
    for n, day, w in (("MERRA-2 DEV", "md", "mw"), ("SABER DEV", "sd", "sw")):
        e = {a: np.mean([r[n[0].lower() + "p"] for r in v], 0) - v[0][n[0].lower() + "y"] for a, v in G.items()}; e["f1a"] = R[0][n[0].lower() + "f"] - R[0][n[0].lower() + "y"]; dd = R[0][day]; la = R[0][w]
        for q, t in ((la > -1, "all"), (la == 1, "winter >40")):
            print(n, t, "rms K:", {a: [round(float(np.sqrt(np.nanmean(x[q][:, bi(*h)] ** 2))), 2) for h in BANDS] for a, x in e.items()})
            for a, b in [(a, "col48") for a in G if a != "col48"] + [("col34", "f1a")]: r = boot_ratio(np.nanmean(e[a][q][:, ok] ** 2, 1), np.nanmean(e[b][q][:, ok] ** 2, 1), dd[q]); print(f"   {a} vs {b}: rms change % " + " ".join(f"{100 * (np.sqrt(1 + x / 100) - 1):+.1f}" for x in r))
    sys.exit()
torch.set_num_threads(3); torch.manual_seed(0); MD = sys.argv[1]; ARM = sys.argv[2]; SEED = int(sys.argv[3]); torch.manual_seed(SEED); B = uf.load(); CR = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))["curve"]
W, D, Hr, XX, ME = [], [], [], [], []
for y in range(2005, 2024) if ARM == "prep" else [2005]:
    with np.load(os.path.join(MD, f"m_{y}.npz")) as z: W.append(z["wav"][..., :4]); D.append(z["day"]); Hr.append(z["hour"]); XX.append(z["X"]); ME.append(z["meta"]); LA = z["lat"]
W, D, Hr, XX, ME = map(np.concatenate, (W, D, Hr, XX, ME)); mon = D.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12; yrs = D.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
W1L = W.shape[2]; W = np.nan_to_num(W); Z0 = np.stack([W[(mon == m) & (yrs <= 2021)][..., 0].real.mean(0) for m in range(12)]); key = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(D, Hr))}
HI = [int(np.flatnonzero(uf.Z == z * 1000)[0]) for z in range(36, 49, 2)]
def mapin(d):
    i = np.array([key.get((int(a), int(round(b)) % 24), -1) for a, b in zip(d["day"], d["hour"])]); ok = i >= 0; la, lo = d["lat"].astype(float), np.radians(d["lon"].astype(float)); st = LA[1] - LA[0]; out = []
    for o in (-20, -10, 0, 10, 20):
        p = np.clip((la + o - LA[0]) / st, 0, len(LA) - 1.001); j = p.astype(int); f = p - j
        w = W[i, :, :, j] * (1 - f)[:, None, None, None] + W[i, :, :, j + 1] * f[:, None, None, None]           # n, var, lev, wave
        r = w[..., 1:] * np.exp(1j * np.arange(1, 4) * lo[:, None])[:, None, None]; m = d["month"].astype(int)
        zc = Z0[m, :, :, j] * (1 - f)[:, None, None] + Z0[m, :, :, j + 1] * f[:, None, None]
        out += [r.real.reshape(len(la), -1), r.imag.reshape(len(la), -1), (w[..., 0].real - zc)[:, :2].reshape(len(la), -1)]
    return np.concatenate(out, 1).astype(np.float32), ok
def pack(d, truth, curve):
    _, mu, sd = uf.predict(B, d); mu, sd = mu[:, 0].astype(float) + (CR if curve else 0), sd[:, 0].astype(float); C = uf.features(B, d); M, ok = mapin(d); y = truth.astype(float); y = np.where((y > 150) & (y < 330), y, np.nan)
    ok &= np.isfinite(y).sum(1) > 10; return dict(H=np.nan_to_num(d['X'][:, :3][:, :, HI].astype(float)).reshape(len(ok), -1)[ok], C=C[ok], M=M[ok], mu=mu[ok], sd=sd[ok], y=y[ok], rx=relax(d)[ok], day=np.asarray(d["day"])[ok].astype(int), year=np.asarray(d["year"])[ok], lat=d["lat"][ok])
def merra():
    d = {"X": XX.astype(float), "lat": ME[:, 0], "lon": ME[:, 1], "day": ME[:, 2].astype(int), "hour": ME[:, 3]}; t = d["day"].astype("datetime64[D]"); d["month"] = t.astype("datetime64[M]").astype(int) % 12; d["year"] = t.astype("datetime64[Y]").astype(int) + 1970; d["doy"] = (t - t.astype("datetime64[Y]")).astype(int); return pack(d, d["X"][:, 0, uf.OUT_K], False)
def sab(a, b): d = load("saber", a, b); d["hour"] = d["hour"].astype(float); d["month"] = d["month"].astype(int); return pack(d, d["y"], True)
def relax(d):
    q = dict(d); return uf.predict(B, q)[0][:, 0].astype(float)
t0 = time.time(); PF = os.path.join(MD, "prep_%s.npy")                      # prepared inputs, built once and shared by all runs
if ARM == "prep":
    for n, d in (("MR", merra()), ("SF", sab(2016, 2021)), ("SD", sab(2022, 2023))):
        for k, v in d.items(): np.save(PF % f"{n}_{k}", v.astype(np.float32) if v.dtype == np.float64 else v)
    print("prepared", round(time.time() - t0), "s"); sys.exit()
W = None
MR, SF, SD = ({k: np.load(PF % f"{n}_{k}", mmap_mode="r") for k in ("H", "C", "M", "mu", "sd", "y", "rx", "day", "year", "lat")} for n in ("MR", "SF", "SD")); sub = lambda d, q: {k: v[q] for k, v in d.items()}
MF, MDv = sub(MR, (MR["year"] <= 2021) & (MR["year"] >= 2005)), sub(MR, MR["year"] >= 2022); print("rows merra fit", len(MF["y"]), "saber fit", len(SF["y"]), "saber dev", len(SD["y"]), "map inputs", SF["M"].shape[1], round(time.time() - t0), "s", flush=True)
nm = {k: (MF[k].mean(0), MF[k].std(0) + 1e-6) for k in "CMH"}; ysd = np.nanstd(MF["y"] - MF["rx"], 0)
i5 = np.arange(SF["M"].shape[1]).reshape(5, -1); nb = i5.shape[1]; NL = W1L; nw = (nb - 2 * NL) // 2; w12 = np.arange(nw).reshape(-1, 3)[:, :2].ravel(); L1 = np.r_[w12, nw + w12, np.arange(nb - 2 * NL, nb)]
def inp(d):
    n = {k: ((d[k] - nm[k][0]) / nm[k][1]).clip(-6, 6) for k in "CMH"}; p = [n["C"]]
    if ARM != "col34": p.append(n["H"])
    if ARM == "loc48": p.append(n["M"][:, i5[2][L1]])
    if ARM == "far48": p.append(n["M"][:, i5[:, L1].ravel()])
    return torch.tensor(np.concatenate(p, 1), dtype=torch.float32)
x, r = inp(MF), torch.nan_to_num(torch.tensor((MF["y"] - MF["rx"]) / ysd, dtype=torch.float32)); g = torch.tensor(np.isfinite(MF["y"]) & (ZO >= 50000)); vy = MF["year"] >= 2020; tr, va = np.where(~vy)[0], np.where(vy)[0]
net = torch.nn.Sequential(torch.nn.Linear(x.shape[1], 256), torch.nn.SiLU(), torch.nn.Dropout(.1), torch.nn.Linear(256, 256), torch.nn.SiLU(), torch.nn.Dropout(.1), torch.nn.Linear(256, 21)); EP = 16; ns = len(tr) // 512
opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=.05); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=EP * ns); rng = np.random.default_rng(SEED); best = (9e9, None)
for e in range(EP):
    net.train(); o = rng.permutation(tr)
    for i in range(ns): q = o[i * 512:(i + 1) * 512]; opt.zero_grad(); ((net(x[q]) - r[q]) ** 2 * g[q]).sum().div(g[q].sum()).backward(); opt.step(); sch.step()
    net.eval()
    with torch.no_grad(): v = float(((net(x[va]) - r[va]) ** 2 * g[va]).sum() / g[va].sum()); tl = float(((net(x[tr[:8000]]) - r[tr[:8000]]) ** 2 * g[tr[:8000]]).sum() / g[tr[:8000]].sum())
    if v < best[0]: best = (v, {k: t.clone() for k, t in net.state_dict().items()})
    print(ARM, e, "train", round(tl, 4), "val", round(v, 4), round(time.time() - t0), "s", flush=True)
net.load_state_dict(best[1])
def P(d):
    with torch.no_grad(): return net(inp(d)).numpy() * ysd + d["rx"]
off = np.nanmean(SF["y"] - P(SF), 0)
def wn(d): mo = d["day"].astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12; return ((abs(d["lat"]) > 40) & np.isin((mo + 6 * (d["lat"] < 0)) % 12, [10, 11, 0, 1, 2, 3])).astype(int)
print("F1a rms fit rows vs DEV rows", np.nanstd(MF["y"] - MF["mu"], 0)[::5].round(2), np.nanstd(MDv["y"] - MDv["mu"], 0)[::5].round(2))
np.savez(sys.argv[4], mp=P(MDv), my=MDv["y"], mf=MDv["mu"], md=MDv["day"], mw=wn(MDv), sp=P(SD) + off, sy=SD["y"], sf=SD["mu"], sd=SD["day"], sw=wn(SD))
