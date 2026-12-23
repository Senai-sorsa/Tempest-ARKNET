"""Where does the default call lose its shear? Same bench balloons (2022-23, look only): served global model alone, then the default api call, then with fine detail on.
Quantities at 1-18 km on 500 m steps: strongest change of wind, typical (rms) change, and share of balloons above the 95 % limit of the members."""
import sys; sys.path[:0] = [".", "scripts/global"]
import inspect, numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
from tempest_arknet import api
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
H = np.asarray(EG.heights(), float); c, y, _, _ = RB.load(); c = c.reset_index(drop=True); s = c.year.isin([2022, 2023]).to_numpy(); G = np.arange(1000, 18001, 500.); j = [int(np.argmin(abs(H - g))) for g in G]
d = lambda u, v: np.hypot(np.diff(u), np.diff(v)); ga = GA(); rng = np.random.default_rng(1); rows = {}; lim = {}; N = 40
print("api defaults:", {k: getattr(api, k) for k in dir(api) if k.isupper() and isinstance(getattr(api, k), (str, int, float, bool)) and any(q in k for q in ("DEFAULT", "BUNDLE", "SUBGRID", "GLOBAL"))})
files = {t: dict(np.load(f"data/kit/rebuild/{f}.npz")) for t, f in (("bench 'served' file", "gx22h_ssruv"), ("bench recipe", "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap"))}
def add(t, u, v, o):
    a = d(u, v); rows.setdefault(t, []).append([np.median(a.max(-1)), np.sqrt((a**2).mean())]); lim.setdefault(t, []).append(100. * ((a.max(-1) >= o).mean() < .05))
n = 0
for i in rng.permutation(np.flatnonzero(s)):
    if n >= 60: break
    U, V = np.asarray(y["u"][i])[j], np.asarray(y["v"][i])[j]
    if not np.isfinite(U + V).all(): continue
    n += 1; o = d(U, V); rows.setdefault("balloons", []).append([o.max(), np.sqrt((o**2).mean())]); t = pd.Timestamp(c.time_utc[i]).tz_localize(None); e = max(float(c.elev[i]), 0.)
    x = np.asarray(ga.sample(float(c.lat[i]), float(c.lon[i]), t, N, int(i), elevation=e)[0], float); add("global model alone", x[:, :44][:, j], x[:, 44:88][:, j], o.max())
    for tag, z in files.items(): add(tag, np.asarray(z["u"][i], float)[:N][:, j], np.asarray(z["v"][i], float)[:N][:, j], o.max())
    m = api.monte_carlo(api.LaunchSite("s", float(c.lat[i]), float(c.lon[i]), e), str(t), "UTC", n=N, seed=int(i), top_m=e + 18500, step_m=500); A = m.mean.alt_m.to_numpy(float) - e
    add("default api call", *(np.array([np.interp(G, A, r) for r in m.values(k)]) for k in "uv"), o.max())
print(n, "cases, median over cases: strongest change (m/s per 500 m), typical change; share of balloons above the 95 % limit (honest about 5)")
for t, r in rows.items(): print(f"{t:24s}", np.round(np.median(r, 0), 2), round(np.mean(lim[t]), 1) if t in lim else "")
