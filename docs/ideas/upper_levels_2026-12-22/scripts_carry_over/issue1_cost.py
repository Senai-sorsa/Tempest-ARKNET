"""Part 1a. How much of the CRPS at 19-34 km is lost because the top comes from the model? Scorecard, no pass rule except this label:
"carry-over" = excess of chain over CLIMTOP (real same-season <= 2018 station tops through the same extension). Oracle - chain is NOT a fault: it is knowing today's balloon.
ORACLE = balloon's own top; CLIM = real station columns read directly at each height. Usage: issue1_cost.py b5|dev a|b|c"""
from co import *
nm, s = sys.argv[1:3]; c, X, top, ot, oe, B = cases(nm, s); st = c.station.to_numpy(); n = len(c); M = 100; F = big("fit", True); K = clim_cols(c, F); ok = np.isfinite(K[:, 0, 0, 0]); print(nm, s, "cases", n, "with climatology", ok.sum())
S = {"chain": ext(c, top, 11), "oracle": ext(c, {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}, 11)}
kt = {v: np.where(np.isfinite(K[:, :, i, 6:9]), K[:, :, i, 6:9], 0).astype(float) for i, v in enumerate(VARS)}; S["climtop"] = ext(c, kt, 11); S["clim"] = {v: K[:, :, i, 9:].astype(float) for i, v in enumerate(VARS)}
def crn(t, o):   # members may miss at high levels for clim: use finite ones
    r = np.full(o.shape, np.nan)
    if np.isfinite(t).all(): return cr(t, o)
    for i, j in np.argwhere(np.isfinite(o)):
        x = t[i, :, j]; x = x[np.isfinite(x)]
        if len(x) >= 30: r[i, j] = cr(x[None, :, None], o[i:i + 1, j:j + 1])[0, 0]
    return r
P = {k: {v: np.where(ok[:, None], crn(S[k][v], oe[v]), np.nan) for v in VARS} for k in S}; ch = boots(st)
doy = pd.DatetimeIndex(c.t).dayofyear.to_numpy(); q = SE.qbo_at(TAB, c.t.to_numpy()); mon = pd.DatetimeIndex(c.t).month.to_numpy(); warm = np.where(c.lat > 0, np.isin(mon, range(4, 10)), ~np.isin(mon, range(4, 10)))
ALL = np.ones(n, bool); lb = lat_band(c.lat)
G = {"all": ALL, **{BN[b]: lb == b for b in range(3)}, "50-90 cold half": (lb == 2) & ~warm, "50-90 warm half": (lb == 2) & warm, "0-25 QBO30 east": (lb == 0) & (q[:, 0] < 0), "0-25 QBO30 west": (lb == 0) & (q[:, 0] >= 0)}
print("\nper height: CRPS chain | oracle/chain | climtop/chain | clim/chain (%), chain bias, clim bias, spread/rmse")
for v in VARS:
    for j, z in enumerate(ZE):
        e = S["chain"][v][:, :, j]; o = oe[v][:, j]; e2 = np.nanmean(S["clim"][v][:, :, j], 1)
        print(f"{v} {z:.0f} n {np.isfinite(P['chain'][v][:, j]).sum():4d}  {np.nanmean(P['chain'][v][:, j]):5.2f} | " + " | ".join(ch(P[k][v][:, j], P["chain"][v][:, j]) for k in ("oracle", "climtop", "clim")) + f"  bias {np.nanmean(e.mean(1) - o):+.2f} {np.nanmean(e2 - o):+.2f}  s/r {np.sqrt(np.nanmean(e.var(1, ddof=1)[np.isfinite(o)])) / np.sqrt(np.nanmean((e.mean(1) - o) ** 2)):.2f}")
print("\nby group and band: chain CRPS | climtop | clim | oracle vs chain %, chain bias")
for g, m in G.items():
    for v in VARS:
        for b, (a, d) in {"19-22": (19, 22), "23-26": (23, 26), "27-30": (27, 30), "32-34": (32, 34)}.items():
            k = (ZE >= a) & (ZE <= d); f = lambda x: np.nanmean(np.where(m[:, None], x[:, k], np.nan), 1)
            Q = {w: f(P[w][v]) for w in S}; print(f"{g:16s} {v} {b} n {np.isfinite(Q['chain']).sum():4d} {np.nanmean(Q['chain']):5.2f} | " + " | ".join(ch(Q[w], Q["chain"]) for w in ("climtop", "clim", "oracle")) + f"  bias {np.nanmean((S['chain'][v].mean(1) - oe[v])[m][:, k]):+.2f}")
