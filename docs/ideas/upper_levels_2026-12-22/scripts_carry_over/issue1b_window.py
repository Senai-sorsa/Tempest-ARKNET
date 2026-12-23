"""Check on issue1: is the climatology baseline weak only because its +-30 day window blurs the season? Windows 5/10/15/30, years 1991-2018 or last 12.
Label: if clim (any window) comes within 3 % of the chain at 50-90 lat, the chain has no real-day skill there. b5 seed a. Usage: issue1b_window.py b5|dev"""
from co import *
nm = sys.argv[1]; c, X, top, ot, oe, B = cases(nm, "a"); st = c.station.to_numpy(); F = big("fit", True); lb = lat_band(c.lat); ch = boots(st)
def crn(t, o):
    r = np.full(o.shape, np.nan)
    for i, j in np.argwhere(np.isfinite(o)):
        x = t[i, :, j]; x = x[np.isfinite(x)]
        if len(x) >= 25: r[i, j] = cr(x[None, :, None], o[i:i + 1, j:j + 1])[0, 0]
    return r
S = ext(c, top, 11); P0 = {v: cr(S[v], oe[v]) for v in VARS}; T0 = {v: cr(top[v], ot[v]) for v in VARS}
for win, y0 in ((5, 1991), (10, 1991), (15, 1991), (30, 1991), (15, 2007)):
    m = pd.DatetimeIndex(F["t"]).year >= y0; K = clim_cols(c, {k: F[k][m] for k in ("A", "t", "s")}, win=win)
    for i, v in enumerate(VARS):
        P = crn(K[:, :, i, 9:].astype(float), oe[v]); T = crn(K[:, :, i, 6:9].astype(float), ot[v])
        for b in range(3):
            q = lb == b; print(win, y0, v, BN[b], "16-18", ch(T[q].mean(1), T0[v][q].mean(1)) if 0 else boots(st[q])(np.nanmean(T[q], 1), np.where(np.isfinite(T[q]).all(1), T0[v][q].mean(1), np.nan)), *[f"{h}:" + boots(st[q])(np.nanmean(P[q][:, k], 1), np.nanmean(np.where(np.isfinite(P[q][:, k]), P0[v][q][:, k], np.nan), 1)) for h, k in (("19-22", slice(0, 4)), ("23-26", slice(4, 8)), ("27-30", slice(8, 12)))])
