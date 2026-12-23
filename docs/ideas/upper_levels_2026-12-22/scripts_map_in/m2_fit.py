"""Does the wave pattern around the whole latitude circle at 18-34 km improve T at 36-70 km over F1a, which sees one column? Usage: m2_fit.py <mapdir>
Live / forecast modes only (needs an analysis or forecast map; an any-date draw has none). F1a mean moved by the s1.177 curve on SABER rows, its sd kept (one factor per level refitted, fit years).
Map inputs at the column: waves 1-3 of T U V ln p at 18 22 26 30 34 km, own latitude and +-10, +-20 deg, turned to the column's longitude (real + imaginary part), plus the
zonal mean of T U at the same places (anomaly from the month's 1991-2021 mean). Small net (one hidden layer, 64) on F1a residuals. Arms:
 col   control: the same net with only F1a's own column inputs (what plain refitting gives)     map   column + map inputs
 truth used to learn: M = MERRA-2 columns 1991-2021;  S = SABER 2016-21;  MS = M first, then S on the rest
Early stop / choice on fit years only (last two fit years held out). Judge SABER DEV 2022-23 (T 36-70 km CRPS).
RULE (before the run): PASS if map beats col of the same training by >= 3 % on SABER DEV with CI below 0, and beats F1a + curve by >= 5 %, no 10 km band worse by over 1 %.
MERRA-2 DEV rows are shown but decide nothing. Lidar has no map days in enough number: shown if n >= 100."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import ZO, load, crps_g, boot_ratio, bi, BANDS, np, uf
import torch
torch.set_num_threads(4); torch.manual_seed(0); MD = sys.argv[1]; B = uf.load(); CR = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))["curve"]
W, D, Hr, XX, ME = [], [], [], [], []
for y in range(1991, 2024):
    with np.load(os.path.join(MD, f"m_{y}.npz")) as z: W.append(z["wav"][..., :4]); D.append(z["day"]); Hr.append(z["hour"]); XX.append(z["X"]); ME.append(z["meta"]); LA = z["lat"]
W, D, Hr, XX, ME = map(np.concatenate, (W, D, Hr, XX, ME)); mon = D.astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12; yrs = D.astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
W = np.nan_to_num(W); Z0 = np.stack([W[(mon == m) & (yrs <= 2021)][..., 0].real.mean(0) for m in range(12)]); key = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(D, Hr))}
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
    ok &= np.isfinite(y).sum(1) > 10; return dict(C=C[ok], M=M[ok], mu=mu[ok], sd=sd[ok], y=y[ok], day=np.asarray(d["day"])[ok].astype(int), year=np.asarray(d["year"])[ok], lat=d["lat"][ok])
def merra():
    d = {"X": XX.astype(float), "lat": ME[:, 0], "lon": ME[:, 1], "day": ME[:, 2].astype(int), "hour": ME[:, 3]}; t = d["day"].astype("datetime64[D]"); d["month"] = t.astype("datetime64[M]").astype(int) % 12; d["year"] = t.astype("datetime64[Y]").astype(int) + 1970; d["doy"] = (t - t.astype("datetime64[Y]")).astype(int); return pack(d, d["X"][:, 0, uf.OUT_K], False)
def sab(a, b): d = load("saber", a, b); d["hour"] = d["hour"].astype(float); d["month"] = d["month"].astype(int); return pack(d, d["y"], True)
t0 = time.time(); MR, SF, SD = merra(), sab(2016, 2021), sab(2022, 2023); sub = lambda d, q: {k: v[q] for k, v in d.items()}
MF, MDv = sub(MR, MR["year"] <= 2021), sub(MR, MR["year"] >= 2022); print("rows merra fit", len(MF["y"]), "saber fit", len(SF["y"]), "saber dev", len(SD["y"]), "map inputs", SF["M"].shape[1], round(time.time() - t0), "s", flush=True)
nm = {k: (MF[k].mean(0), MF[k].std(0) + 1e-6) for k in "CM"}; ysd = np.nanstd(MF["y"] - MF["mu"], 0)
def inp(d, m): return torch.tensor(np.concatenate([(d[k] - nm[k][0]) / nm[k][1] for k in ("CM" if m else "C")], 1).clip(-6, 6), dtype=torch.float32)
def train(d, m, net=None, lr=1e-3, ep=30):
    x, r = inp(d, m), torch.tensor((d["y"] - d["mu"]) / ysd, dtype=torch.float32); g = torch.isfinite(r); r = torch.nan_to_num(r); vy = np.isin(d["year"], [2020, 2021]); tr, va = np.where(~vy)[0], np.where(vy)[0]
    if net is None: net = torch.nn.Sequential(torch.nn.Dropout(.1), torch.nn.Linear(x.shape[1], 64), torch.nn.SiLU(), torch.nn.Dropout(.2), torch.nn.Linear(64, 21)); torch.nn.init.zeros_(net[-1].weight); torch.nn.init.zeros_(net[-1].bias)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=.05); rng = np.random.default_rng(0); best = (9e9, None, 0); L = lambda q: ((net(x[q]) - r[q]) ** 2 * g[q]).sum() / g[q].sum()
    for e in range(ep + 1):
        net.eval()
        with torch.no_grad(): v = float(L(va))
        if v < best[0]: best = (v, {k: t.clone() for k, t in net.state_dict().items()}, e)
        if e - best[2] > 6 or e == ep: break
        net.train()
        for q in np.array_split(rng.permutation(tr), max(len(tr) // 256, 1)): opt.zero_grad(); L(q).backward(); opt.step()
    net.load_state_dict(best[1]); net.eval(); return net, best
def pred(net, d, m):
    with torch.no_grad(): return net(inp(d, m)).numpy() * ysd
from scipy.optimize import minimize_scalar
def ksd(mu, d): return np.array([minimize_scalar(lambda k: np.nanmean(crps_g(d["y"][:, j], mu[:, j], k * d["sd"][:, j])), bounds=(.4, 3), method="bounded").x for j in range(21)])
ok = bi(36, 70); PR = {}
def add(n, fS, fD, fM): v = np.isin(SF["year"], [2020, 2021]) if n != "f1a" else np.ones(len(SF["y"]), bool); k = ksd((SF["mu"] + fS)[v], sub(SF, v)); PR[n] = (crps_g(SD["y"], SD["mu"] + fD, SD["sd"] * k), MDv["y"] - MDv["mu"] - fM)
add("f1a", 0, 0, 0)
for m in (False, True):
    n = "map" if m else "col"; a, b = train(MF, m); print(n, "M: val", round(b[0], 4), "epoch", b[2], round(time.time() - t0), "s", flush=True); add(n + "_M", *(pred(a, d, m) for d in (SF, SD, MDv)))
    c, b = train(SF, m); print(n, "S: val", round(b[0], 4), "epoch", b[2], flush=True); add(n + "_S", *(pred(c, d, m) for d in (SF, SD, MDv)))
    a, b = train(SF, m, a, 3e-4); print(n, "MS: val", round(b[0], 4), "epoch", b[2], flush=True); add(n + "_MS", *(pred(a, d, m) for d in (SF, SD, MDv)))
def line(a, b, q, t):
    x, y = PR[a][0][q], PR[b][0][q]; r = boot_ratio(np.nanmean(x[:, ok], 1), np.nanmean(y[:, ok], 1), SD["day"][q]); bd = [100 * (np.nanmean(x[:, bi(*h)]) / np.nanmean(y[:, bi(*h)]) - 1) for h in BANDS]; print(f"  {t:14s} {a:7s} vs {b:7s} {r[0]:+6.1f} [{r[1]:+.1f}, {r[2]:+.1f}] |" + "".join(f" {v:+6.1f}" for v in bd))
print("\nSABER DEV T CRPS change %, 36-70 km [CI] | 36-46 48-56 58-66 68-76"); mo = SD["day"].astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12; win = (abs(SD["lat"]) > 40) & np.isin((mo + 6 * (SD["lat"] < 0)) % 12, [10, 11, 0, 1, 2, 3])
for t in ("M", "S", "MS"):
    for a, b in ((f"col_{t}", "f1a"), (f"map_{t}", "f1a"), (f"map_{t}", f"col_{t}")): line(a, b, np.ones(len(win), bool), "all")
    line(f"map_{t}", f"col_{t}", win, "winter >40")
print("\nMERRA-2 DEV rms K by band:"); [print(f"  {n:7s}", [round(float(np.sqrt(np.nanmean(v[1][:, bi(*h)] ** 2))), 2) for h in BANDS]) for n, v in PR.items()]; print(round(time.time() - t0), "s")
