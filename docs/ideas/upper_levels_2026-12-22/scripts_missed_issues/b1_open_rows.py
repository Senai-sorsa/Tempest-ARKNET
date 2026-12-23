"""Part B: open plan rows s1.124-s1.129 on the recipe members a + strat_v2_fit2021 (CPU). Usage: b1_open_rows.py dev|b5
DEV 2022-23 is only looked at; b5 = 2019-21. Pass rules are the plan's own, fixed before the run:
 s1.124 |mean diff| <= 1 m/s, 0.5 K and spread ratio in [0.85, 1.15] in every season x 30-degree band with >= 3 stations. Two references:
        (i) the balloons of the scored cases themselves; (ii) balloons to 2018 of the same station, day of year, hour (real year-to-year change is then in the difference)
 s1.125 both QBO phases beat station climatology in CRPS; bias sign does not flip with phase, or flips by < 1 m/s
 s1.126 1-99 % coverage >= 0.90 within 10 days of a sudden warming north of 50 N (public dates: 2019-01-02, 2021-01-05, 2023-02-16)
 s1.128 can it be done: pairs of comparison stations 3-12 deg of latitude and <= 10 deg of longitude apart; fewer than 5 pairs = not testable
 s1.129 table of stations by band"""
import sys; sys.path.insert(0, "docs/ideas/upper_levels_2026-12-22/scripts_carry_over")
from co import *; from ua import BD
nm = sys.argv[1]; F = big("fit", True); c, X, tp, ot, oe, B = cases(nm, "a"); st = c.station.to_numpy(); la = c.lat.to_numpy(float); t = pd.DatetimeIndex(c.t)
S = ext(c, tp, 11); K = clim_cols(c, F); O = ext(c, {v: np.repeat(ot[v][:, None], 100, 1) for v in VARS}, 11); ch = boots(st)
print(f"{nm}: {len(c)} cases, {len(np.unique(st))} stations, years {t.year.min()}-{t.year.max()}")
b30 = np.digitize(la, [-60, -30, 0, 30, 60]); BL = ["90S-60S", "60S-30S", "30S-0", "0-30N", "30N-60N", "60N-90N"]; se = t.month.to_numpy() % 12 // 3; SN = ["DJF", "MAM", "JJA", "SON"]
if nm == "dev":
    g = pd.read_csv("data/kit/global_stations.csv"); print("== s1.129 comparison stations per band (all / with cases here):", [(b, int((np.digitize(g.lat, [-60, -30, 0, 30, 60]) == i).sum()), len(np.unique(st[b30 == i]))) for i, b in enumerate(BL)])
    P = [(a.station, b.station) for i, a in g.iterrows() for j, b in g.iterrows() if j > i and 3 <= abs(a.lat - b.lat) <= 12 and abs((a.lon - b.lon + 180) % 360 - 180) <= 10]; print("== s1.128 usable neighbour pairs:", len(P))
print("== s1.124 mean difference and spread ratio; per cell: ref (i) same balloons | (ii) climatology to 2018; '*' = outside the limit")
nf = {}; sure = {}   # sure: outside the mean limit by more than 2 standard errors of the case mean (added after the first run showed 15-30 cases per cell)
for v in VARS:
    lim = .5 if v == "T" else 1.; iv = VARS.index(v)
    for h in (20, 25, 30):
        j = int(np.flatnonzero(ZE == h)[0]); row = []
        for b in range(6):
            for s in range(4):
                m = (b30 == b) & (se == s) & np.isfinite(oe[v][:, j]) & np.isfinite(K[:, 0, iv, 9 + j])
                if len(np.unique(st[m])) < 3 or m.sum() < 20: continue
                k = K[m][:, :, iv, 9 + j]; o = oe[v][m, j]; x = S[v][m][:, :, j]; q = st[m]
                dm = lambda a: a - pd.Series(a).groupby(q).transform("mean").to_numpy()             # spread about the station mean
                sm = np.sqrt(np.mean([dm(x[:, i]).var() for i in range(100)])); so = dm(o).std(); sk = np.sqrt(np.nanmean([np.nanvar(dm(k[:, i])) for i in range(100)]))   # nan-aware: the first run counted every cell with a short climatology balloon as outside
                d1, d2, r1, r2 = x.mean() - o.mean(), x.mean() - np.nanmean(k), sm / so, sm / sk; f1, f2 = abs(d1) > lim or not .85 <= r1 <= 1.15, abs(d2) > lim or not .85 <= r2 <= 1.15
                for key, f in (((v, h, 1), f1), ((v, h, 2), f2)): nf.setdefault(key, []).append(f)
                sure.setdefault((v, h), []).append((abs(d1) - 2 * so / np.sqrt(m.sum()) > lim, abs(d2) - 2 * so / np.sqrt(m.sum()) > lim, r1 < .85, r1 > 1.15))
                row.append(f"{BL[b]} {SN[s]} {d1:+.1f}/{r1:.2f}{'*' if f1 else ''} | {d2:+.1f}/{r2:.2f}{'*' if f2 else ''}")
        print(f" {v} {h} km (n cells {len(row)}): " + " ; ".join(row))
print("  cells outside the limit, ref (i) / (ii):", {f"{v}{h}": f"{sum(nf[v, h, 1])}/{len(nf[v, h, 1])} {sum(nf[v, h, 2])}/{len(nf[v, h, 2])}" for v in VARS for h in (20, 25, 30)})
print("  same, mean outside by > 2 s.e. (i), (ii), spread < 0.85, > 1.15:", {f"{v}{h}": np.sum(sure[v, h], 0).tolist() for v in VARS for h in (20, 25, 30)})
print("== s1.125 by QBO 30 hPa phase: bias (chain | with the balloon's own top), CRPS chain vs station climatology")
q30 = SE.qbo_at(TAB, c.t)[:, 0]
def crn(x, o):
    """fair CRPS with missing members left out, at least 20 needed (first run asked for all 100 and gave n/a above 22 km); the chain has 100 members and uses cr (1/m^2 form, up to 1 % larger)"""
    out = np.full(o.shape, np.nan)
    for i, j in np.argwhere(np.isfinite(o) & (np.isfinite(x).sum(1) >= 20)):
        a = np.sort(x[i, np.isfinite(x[i, :, j]), j]); m = len(a); out[i, j] = np.abs(a - o[i, j]).mean() - ((2 * np.arange(1, m + 1) - m - 1) * a).sum() / (m * (m - 1))
    return out
for zn, zm in (("15S-15N", np.abs(la) <= 15), ("outside", np.abs(la) > 15)):
    for v in VARS:
        for b in ("19-22", "23-26", "27-30"):
            z0, z1 = BD[b]; js = np.flatnonzero((EXT_M >= z0) & (EXT_M <= z1)); r = []
            for ph, pm in (("E", q30 < 0), ("W", q30 >= 0)):
                m = zm & pm; e = np.nanmean((S[v].mean(1) - oe[v])[m][:, js]); eo = np.nanmean((O[v].mean(1) - oe[v])[m][:, js]); c1 = np.nanmean(cr(S[v], oe[v])[:, js], 1); kk = K[:, :, VARS.index(v), 9:][:, :, js].astype(float); c2 = np.nanmean(crn(kk, oe[v][:, js]), 1); ok = np.isfinite(c1) & np.isfinite(c2)
                r.append(f"{ph} n {m.sum()} st {len(np.unique(st[m]))} bias {e:+.2f}|{eo:+.2f} crps {ch(np.where(m, c1, np.nan), np.where(m, c2, np.nan))} %")
            print(f" {zn} {v} {b}: " + " || ".join(r))
print("== s1.126 sudden warmings, stations > 50 N, coverage of the 1-99 % range (100 members)")
D = pd.to_datetime(["2019-01-02", "2021-01-05", "2023-02-16"]); dd = np.min([np.abs((t - d).days.to_numpy()) for d in D], 0); win = (la > 50) & np.isin(t.month, [12, 1, 2, 3])
for lab, m in (("within 10 days", win & (dd <= 10)), ("other winter days", win & (dd > 10))):
    r = [f"n {m.sum()} st {len(np.unique(st[m]))}"]
    if m.sum() < 5: print(" ", lab, r[0], "too few"); continue
    for v in VARS:
        for b in ("19-22", "23-26", "27-30", "32-34"):
            z0, z1 = BD[b]; js = np.flatnonzero((EXT_M >= z0) & (EXT_M <= z1)); x, o = S[v][m][:, :, js], oe[v][m][:, js]; lo, hi = np.percentile(x, [1, 99], 1); f = np.isfinite(o); r.append(f"{v} {b} {((o >= lo) & (o <= hi))[f].mean():.2f}")
    print(" ", lab, " ".join(r))
