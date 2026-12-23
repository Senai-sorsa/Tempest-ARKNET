"""Second half of o3step.py: does the ozone step matter for F1a? Usage: o3use.py <folder with o3step.npz>   (rule in o3step.py)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import load, predict, crps_g, boot_ratio, uf, np, ZO
k = np.load(os.path.join(sys.argv[1], "o3step.npz")); d = load("saber", 2016, 2021); n = len(d["lat"]); i = np.random.default_rng(0).choice(n, min(n, 40000), False); i.sort(); d = {a: (v[i] if len(np.atleast_1d(v)) == n else v) for a, v in d.items()}
B = uf.load(); m, lt = d["month"].astype(int), d["lat"].astype(float); IN = uf.IN_K; la = B["o3_lat"]; lo = B["o3_lon"]; a = np.abs(lt[:, None] - la).argmin(1); b = np.abs((lo - d["lon"][:, None] + 180) % 360 - 180).argmin(1)
hi = ((d["hour"] % 24 >= 6) & (d["hour"] % 24 < 18)).astype(int); live = B["o3"][m, hi, :, a * lo.size + b].astype(float); X0 = d["X"].astype(np.float32)
E_, L_ = k["early"], k["late"]; mid = .5 * (E_ + L_); jj = np.abs(lt[:, None] - k["la"]).argmin(1); fac = lambda R: np.nan_to_num((R / mid)[m, jj], nan=1.)
def run(o3): X = X0.copy(); X[:, 3, IN] = o3; return predict(dict(d, X=X))[1:]
Y = d["y"]; lv = (ZO >= 36e3) & (ZO <= 70e3); out = {}
for nm, o in (("live climatology", live), ("analysis O3 (as in training)", X0[:, 3, IN]), ("late-era climatology", live * fac(L_)), ("early-era climatology", live * fac(E_))):
    mu, sd = run(o); c = crps_g(Y, mu[:, 0], sd[:, 0]); out[nm] = (np.where(np.isfinite(Y), c, np.nan), mu)
c0, m0 = out["live climatology"]
for nm, (c, mu) in out.items():
    if nm[:4] == "live": continue
    ok = np.isfinite(c + c0) & lv; r = boot_ratio(np.where(ok, c, 0).sum(1), np.where(ok, c0, 0).sum(1), d["day"]); print(f"{nm:30s} T CRPS 36-70 km vs live {r[0]:+.2f} % [{r[1]:+.2f}, {r[2]:+.2f}]  rms change of T mean {np.sqrt(np.mean((mu - m0)[:, 0][:, lv] ** 2)):.2f} K, u {np.sqrt(np.mean((mu - m0)[:, 1][:, lv] ** 2)):.2f} m/s")
