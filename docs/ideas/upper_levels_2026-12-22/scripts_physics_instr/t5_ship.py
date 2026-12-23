"""Which v weight and tide setting per latitude zone, and is the tide gain added to the spread table of rocket_wind.py or shared with it?
Rocketsondes 1969-88, v, 36-70 km. Mean = w * F1a + (1 - w) * (layer + h * tide); w 0..1 step .25, h 0, .5, 1. MERRA-2 tide 1991-2021.
CHOICE on ODD years, each arm with its own constant spread (odd-year rms per level), stations weigh the same.
Best = lowest CRPS; SHIP = smallest w, then smallest h, within 0.5 % of the best (least new dependence). Both are judged on EVEN years.
Then the spread table A of rocket_wind.py (MERRA-2 errors 2016-21, latitude zone x season), refitted for each mean; no rocket enters it.
RULE (before the run): SHIP passes in a zone if, with table A, it beats table A alone (w 0, no tide) on even years with CI < 0 and at >= 80 % of
stations with >= 100 soundings. The tide gain counts as ADDED if with table A it keeps >= 80 % of its size with constant spread, else SHARED."""
from rk import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_main"))
import rocket_wind as rw
from rocket_wind import run, arm, table, cell, load, join, pick
d = rw.rockets(); assert 6 < np.median(d["X"][:, 4, 8]) < 7
o = run(d, 2)["v"]; y = d["Y"][:, 1]
tr = pick(join(load("saber", 2016, 2021), load("mls", 2016, 2021)), 5); ot = run(tr, 1)["v"]; tr["month"] = tr["month"].astype(int); yt = tr["X"][:, 2, uf.OUT_K].astype(float)
f, _ = tide("V")
def tid(x):
    W = np.nan_to_num(f(x["month"].astype(int), x["lat"].astype(float), (x["hour"].astype(float) + x["lon"].astype(float) / 15) % 24)); return W[:, uf.OUT_K] - W[:, uf.K34][:, None] * np.exp(-(ZG - ZG[0]) / 30e3)
Td, Tt = tid(d), tid(tr); cd = cell(d)
clu = np.unique(np.char.add(np.char.add(d["st"].astype(str), "_"), (d["year"] * 12 + d["month"]).astype(str)), return_inverse=True)[1]
q = bi(36, 70); odd = d["year"] % 2 == 1; aL = np.abs(d["lat"]); st = d["st"].astype(str)
AR = [(w, h) for w in (0, .25, .5, .75, 1) for h in ((0, .5, 1) if w < 1 else (0,))]
M = {a: arm(o, a[0])[0] + a[1] * (1 - a[0]) * Td for a in AR}; TA = {a: table(tr, (yt - arm(ot, a[0])[0] - a[1] * (1 - a[0]) * Tt) ** 2)[0][cd] for a in AR}
sv = arm(o, 0); cr = lambda m, s, g: np.where(np.isfinite(y[g]), crps_g(y[g], m[g], s[g]), np.nan)
print("rockets", len(y), "MERRA-2 rows for table A", len(yt), "| table A rms spread by band, no tide / tide:", " / ".join(" ".join("%.1f" % np.sqrt((TA[a][:, bi(*B)] ** 2).mean()) for B in BANDS) for a in ((0, 0), (0, 1))))
ship = {}
def report(zn, g, arms):
    S = [x for x in np.unique(st[g]) if (st[g] == x).sum() >= 100]
    def line(nm, C, R):
        P, Q = np.nanmean(C[:, q], 1), np.nanmean(R[:, q], 1); nb = sum(np.nanmean(P[st[g] == x]) < np.nanmean(Q[st[g] == x]) for x in S)
        print(f"    {nm:44s} %6.2f [%6.2f, %6.2f]" % boot_ratio(P, Q, clu[g]), "|", " ".join("%6.1f" % (100 * np.nanmean(C[:, bi(*B)]) / np.nanmean(R[:, bi(*B)]) - 100) for B in BANDS), f"| stations {nb}/{len(S)}", flush=True)
        return 100 * np.nanmean(P) / np.nanmean(Q) - 100
    mix = lambda D, a: D[a] if isinstance(a, tuple) else np.select([(ZN == k)[:, None] for k in a], [D[a[k]] for k in a])
    con = {}
    for nm, a in arms.items():
        m = mix(M, a); s = np.zeros_like(m)
        for k in np.unique(ZN[g]): s[ZN == k] = np.sqrt(np.nanmean((m - y)[(ZN == k) & odd] ** 2, 0))
        con[nm] = (cr(m, s, g), cr(m, mix(TA, a), g))
    sC = cr(*sv, g); b = arms.keys().__iter__().__next__()
    line("table A alone vs served", con[b][1], sC)
    for nm in list(arms)[1:]:
        x = line(f"{nm}, constant spread, vs same without", con[nm][0], con[b][0]); z = line(f"{nm}, table A, vs table A alone", con[nm][1], con[b][1])
        if nm.startswith("tide"): print(f"      share of the tide gain kept with table A: {z / x:.2f} -> {'ADDED' if z / x >= .8 else 'SHARED'}")
        line(f"{nm}, table A, vs served", con[nm][1], sC)
ZN = np.digitize(aL, [15, 30, 50]); names = ("<15", "15-30", "30-50", ">=50")
for k, zn in enumerate(names):
    z = ZN == k; e = z & odd; sc = {}
    for a, m in M.items():
        P = np.nanmean(cr(m, np.broadcast_to(np.sqrt(np.nanmean((m - y)[e] ** 2, 0)), m.shape), e)[:, q], 1); sc[a] = np.mean([np.nanmean(P[st[e] == x]) for x in np.unique(st[e]) if (st[e] == x).sum() >= 50])
    b = min(sc, key=sc.get); s = next(a for a in AR if sc[a] <= 1.005 * sc[b]); ship[k] = (b, s)
    print(f"\n|lat| {zn}: odd n {e.sum()} even n {(z & ~odd).sum()} | odd-year CRPS vs w0 h0:", " ".join(f"({a[0]:g},{a[1]:g}) {100 * sc[a] / sc[(0, 0)] - 100:.1f}" for a in AR), f"| best {b} SHIP {s}")
    report(zn, z & ~odd, {"none": (0, 0), "tide only (0,1)": (0, 1), "(.25,1)": (.25, 1), f"SHIP {s}": s, f"best {b}": b})
print("\nALL |lat| >= 15, even years, settings per zone")
report("all", (ZN > 0) & ~odd, {"none": (0, 0), "tide only (0,1)": (0, 1), "(.25,1)": (.25, 1), "SHIP per zone": {k: ship[k][1] for k in ship}, "best per zone": {k: ship[k][0] for k in ship}})
