"""Does the same-day airport correction (tempest_arknet/nearterm.apply_latest_metar) help a good forecast?
Pad = one airport, report = its nearest other airport within 150 km, 1 or 3 h old. Prior = ERA5 at the pad (stand-in for a short forecast).
tool: prior + g (report - prior at PAD), g from obs.effective_gain. twin: prior + g (report - prior at the REPORT's station).
Gains also refitted on 2019-21 per pad/day/night; everything shown is 2022-23. Home region only."""
import sys, numpy as np, pandas as pd, zarr
sys.path.insert(0, ".")
from tempest_weather_v2 import obs as O
from tempest_weather import _core
age = int(sys.argv[1]); E = "data/raw/era5_em"; t = pd.date_range("2019-01-01", "2023-12-31 23:00", freq="h")
z = zarr.open(f"{E}/u10.zarr", mode="r"); a = dict(z["valid_time"].attrs); print(a.get("units"), "lapse", _core.LAPSE)
i0 = int((t[0] - pd.Timestamp(a["units"].split("since")[1].strip())) / pd.Timedelta(1, "h")) - int(z["valid_time"][0]); la, lo = z["latitude"][:], z["longitude"][:]
lo = np.where(lo > 180, lo - 360, lo); G = {k: zarr.open(f"{E}/{k}.zarr", mode="r")[k][i0:i0 + len(t)] for k in ("u10", "v10", "t2m")}; zs = z["z_sfc"][:]
zs = zs / 9.80665 if zs.max() > 6000 else zs
def at(x, p):
    i = np.interp(p[0], la[::-1], np.arange(len(la))[::-1]) if la[0] > la[-1] else np.interp(p[0], la, np.arange(len(la))); j = np.interp(p[1], lo, np.arange(len(lo)))
    i1, j1 = min(int(i), len(la) - 2), min(int(j), len(lo) - 2); f, g = i - i1, j - j1
    return (1-f)*(1-g)*x[..., i1, j1] + f*(1-g)*x[..., i1+1, j1] + (1-f)*g*x[..., i1, j1+1] + f*g*x[..., i1+1, j1+1]
def inside(p): return la.min() <= p[0] <= la.max() and lo.min() <= p[1] <= lo.max()
obs, pri = {}, {}
for s, p in O.STATIONS.items():
    if not inside(p): print("outside the ERA5 box:", s); continue
    d = pd.concat([pd.read_csv(f"data/raw/asos/{s}/{y}.csv", na_values=["M"], low_memory=False) for y in range(2019, 2024)])
    d["valid"] = pd.to_datetime(d.valid); w = pd.to_numeric(d.sknt, errors="coerce") * .514444; r = np.radians(pd.to_numeric(d.drct, errors="coerce").where(w > 0, 0.))
    q = pd.DataFrame(dict(u10=-w * np.sin(r), v10=-w * np.cos(r), t2m=(pd.to_numeric(d.tmpf, errors="coerce") - 32) / 1.8 + 273.15, h=d.valid.dt.round("h"), o=(d.valid - d.valid.dt.round("h")).abs()))
    q = q[q.o <= pd.Timedelta(10, "min")].dropna().sort_values("o").drop_duplicates("h").set_index("h").reindex(t)
    obs[s] = q; pri[s] = {k: at(G[k], p) for k in G}; pri[s]["t2m"] = pri[s]["t2m"] + .0065 * (at(zs, p) - p[2])
rows = []
for s in obs:
    p = O.STATIONS[s]; nb = [x for x in O.nearest(p[0], p[1], k=9) if x[0] != s and x[0] in obs]
    if not nb: continue
    b, km, el = nb[0]; sh = (t.hour + p[1] / 15) % 24; nw = np.array([O.night_weight(h) for h in sh]); g0 = {n: O.effective_gain(age, km, el - p[2], n) for n in np.unique(nw)}; g = np.array([g0[n] for n in nw])
    for k in ("u10", "v10", "t2m"):
        y = obs[s][k].to_numpy(); r = np.roll(obs[b][k].to_numpy(), age); r[:age] = np.nan; pb = np.roll(pri[b][k], age); pa = pri[s][k]; r = r + (.0065 * (el - p[2]) if k == "t2m" else 0); pbz = pb + (.0065 * (el - p[2]) if k == "t2m" else 0)
        for nm, m in (("day", nw == 0), ("night", nw == 1)):
            ok = m & np.isfinite(y + r + pa + pb); f, e = ok & (t.year <= 2021), ok & (t.year >= 2022); c = (y - pa)[f].mean()
            A, B = r - pa, r - pbz; gA, gB = ((y - pa)[f] @ A[f] / (A[f] @ A[f]), (y - pa)[f] @ B[f] / (B[f] @ B[f])); R = lambda x: np.sqrt(np.mean((y - x)[e] ** 2))
            rows.append((s, b, round(km), round(el - p[2]), k, nm, e.sum(), g[m][0], R(pa), R(pa + g * A), R(pa + g * B), gA, gB, R(pa + gB * B)))
o = pd.DataFrame(rows, columns="pad report km dz var part n gain prior tool twin best_g_tool best_g_twin twin_refit".split()); print(o.round(2).to_string())
for c in ("tool", "twin", "twin_refit"): o[c + "_r"] = o[c] / o.prior
print("mean rms error relative to no correction, age", age, "h\n", o.groupby(["var", "part"])[["gain", "best_g_tool", "best_g_twin", "tool_r", "twin_r", "twin_refit_r"]].mean().round(3).to_string())
