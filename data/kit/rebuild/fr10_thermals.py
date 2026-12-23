"""FR-10 R3-S1 (b): thermals sigma_w profile shape vs Cloudnet Doppler-lidar w, per z/zi bin (rule in FINISHING_PLAN FR-10).

Variants (choose on 2022, judge 2023; DEV-only choice, disclosed):
  v0 Lenschow / mean 10-min sd     v1 Lenschow / hourly total sd     v2 Sorbjan / total
  v3 Lenschow / total minus noise floor (median total sd at 1.1-1.6 zi, removed in quadrature)
  v4 Sorbjan / total minus floor
w* = 0 when the sun is down (night gate), so no night thermals over land.
PASS (2023, day H > 50, zi > 300 m, Hyytiala + Juelich pooled): median pred/obs in [0.8, 1.25] in every bin,
Spearman > 0.3, night w* > 0 share 0. Payerne, Granada, Mindelo reported only. Read-only on data."""
import glob, sys, tempfile, zipfile
import numpy as np, xarray as xr
from scipy.stats import spearmanr
sys.path.insert(0, "scripts/global")
from tempest.output import thermals as th
from dp9_thermals_check import solar_elev

ALT = dict(granada=680, hyytiala=181, juelich=111, mindelo=13, payerne=491)
FLAT = ("hyytiala", "juelich")
BINS = ((0.2, 0.35), (0.35, 0.5), (0.5, 0.65), (0.65, 0.8))
HMIN, ZIMIN = 50.0, 300.0
VARIANTS = ("v0", "v1", "v2", "v3", "v4")


def sorbjan(z, zi, ws):
    r = np.clip(np.asarray(z, float) / zi, 0, 1)
    return 1.08 * ws * r ** (1 / 3) * (1 - r) ** (1 / 3)


def era5(site, year, tmp):
    out = {}
    for f in sorted(glob.glob(f"data/raw/era5_sshf/cn_{site}/{year}_h*.nc")):
        d = f"{tmp}/{site}_{year}_{f[-5:-3]}"
        with zipfile.ZipFile(f) as z:
            z.extractall(d)
        for g in glob.glob(f"{d}/*.nc"):
            ds = xr.open_dataset(g)
            for v in ds.data_vars:
                if v in ("sshf", "blh"):
                    out.setdefault(v, []).append(ds[v])
    return {k: xr.concat(v, "valid_time").sortby("valid_time") for k, v in out.items()}


def rows(site, year, tmp):
    """-> list of dicts per (hour): pred profiles per variant per bin and obs per bin; plus night counts."""
    files = sorted(glob.glob(f"data/raw/cloudnet/w10/{site}/{year}*.npz"))
    e = era5(site, year, tmp) if files else {}
    if not e:
        return [], (0, 0)
    d0 = np.load(files[0]); lat, lon = float(d0["lat"]), float(d0["lon"])
    pt = lambda a: a.sel(latitude=lat, longitude=lon, method="nearest")
    h = th.sensible_heat_up(pt(e["sshf"]).values)
    zi = pt(e["blh"]).reindex(valid_time=e["sshf"].valid_time).values
    tv = e["sshf"].valid_time.values.astype("M8[h]")
    elev = solar_elev(tv - np.timedelta64(30, "m"), lat, lon)       # sun at mid-hour of the accumulation
    ws_all = np.where(elev > 0, th.w_star(h, zi, 290.0, 1.15), 0.0)
    night = elev <= 0
    nightc = (int(night.sum()), int((ws_all[night] > 0).sum()))
    hrs = dict(zip(tv, range(len(tv))))
    out = []
    for f in files:
        d = np.load(f)
        z = d["height"] - ALT[site]
        t = d["time"].astype("M8[h]")
        for hh in np.unique(t):
            i = hrs.get(hh + np.timedelta64(1, "h"))   # accumulation ending hh+1 covers hh..hh+1
            if i is None or not (h[i] > HMIN and zi[i] > ZIMIN and elev[i] > 0):
                continue
            m = t == hh
            good = d["n"][m] >= 20
            sd = np.where(good, d["w_sd"][m], np.nan)
            wm = np.where(good, d["w_mean"][m], np.nan)
            if np.isfinite(sd).sum(0).max() < 3:
                continue
            with np.errstate(all="ignore"):
                n_ok = np.isfinite(sd).sum(0)
                sd10 = np.where(n_ok >= 3, np.nanmean(sd, 0), np.nan)
                tot = np.where(n_ok >= 3, np.sqrt(np.nanmean(sd ** 2, 0) + np.nanvar(wm, 0)), np.nan)
            fz = (z > 1.1 * zi[i]) & (z < 1.6 * zi[i]) & np.isfinite(tot)
            floor = float(np.median(tot[fz])) if fz.sum() >= 2 else np.nan
            ws = ws_all[i]
            rec = dict(site=site, year=year, P={}, O={})
            ok = True
            for b, (lo, hi) in enumerate(BINS):
                band = (z > lo * zi[i]) & (z < hi * zi[i])
                if band.sum() < 1 or not np.isfinite(tot[band]).any():
                    ok = False; break
                zb = z[band]
                pl = float(th.sigma_w(zb, zi[i], ws).mean()); ps = float(sorbjan(zb, zi[i], ws).mean())
                o10 = float(np.nanmean(sd10[band])); ot = float(np.nanmean(tot[band]))
                ofl = float(np.sqrt(max(ot ** 2 - floor ** 2, 0))) if np.isfinite(floor) else np.nan
                rec["P"][b] = dict(v0=pl, v1=pl, v2=ps, v3=pl, v4=ps)
                rec["O"][b] = dict(v0=o10, v1=ot, v2=ot, v3=ofl, v4=ofl)
            if ok:
                out.append(rec)
    return out, nightc


def judge(recs, v):
    res = {}
    for b in range(len(BINS)):
        P = np.array([r["P"][b][v] for r in recs]); O = np.array([r["O"][b][v] for r in recs])
        k = (P > 0) & (O > 0) & np.isfinite(O)
        res[b] = (int(k.sum()), float(np.median(P[k] / O[k])) if k.any() else np.nan)
    P = np.array([np.mean([r["P"][b][v] for b in range(len(BINS))]) for r in recs])
    O = np.array([np.mean([r["O"][b][v] for b in range(len(BINS))]) for r in recs])
    k = (P > 0) & (O > 0) & np.isfinite(O)
    rho = float(spearmanr(P[k], O[k])[0]) if k.sum() > 5 else np.nan
    return res, rho


def passes(res, rho):
    return all(0.8 <= m <= 1.25 for _, m in res.values()) and rho > 0.3


def cost(res):
    return max(abs(np.log(m)) for _, m in res.values())


def self_check():
    z = np.linspace(0, 1000, 101)
    s = sorbjan(z, 1000.0, 2.0); assert s[0] == 0 and s[-1] == 0 and 0.6 < s.max() / 2 < 0.75   # peak 1.08 * 0.5^(2/3) = 0.68 w*
    rec = [dict(P={b: {"v0": 1.0} for b in range(4)}, O={b: {"v0": 1.0 + 0.01 * j} for b in range(4)}) for j in range(20)]
    for j, r in enumerate(rec):
        for b in range(4):
            r["P"][b]["v0"] = r["O"][b]["v0"]
    res, rho = judge(rec, "v0"); assert passes(res, rho) and abs(rho - 1) < 1e-9
    print("self-check ok")


if __name__ == "__main__":
    self_check()
    allr, nights = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in ALT:
            for y in (2022, 2023):
                r, nc = rows(s, y, tmp); allr[(s, y)] = r; nights[(s, y)] = nc
                print(s, y, "hours", len(r), "night hours / night w*>0", nc, flush=True)
    flat = lambda y: [r for s in FLAT for r in allr[(s, y)]]
    fmt = lambda res: " ".join(f"b{b}:{m:.2f}(n{n})" for b, (n, m) in res.items())
    print("\n2022 choice (flat sites):")
    best = None
    for v in VARIANTS:
        res, rho = judge(flat(2022), v)
        print(f"  {v} rho {rho:.3f} {fmt(res)} cost {cost(res):.3f} pass {passes(res, rho)}")
        key = (not passes(res, rho), cost(res))
        if best is None or key < best[0]:
            best = (key, v)
    v = best[1]; print("chosen", v)
    print("\n2023 judge:")
    for s in ALT:
        if allr[(s, 2023)]:
            res, rho = judge(allr[(s, 2023)], v); print(f"  {s:9s} rho {rho:.3f} {fmt(res)}")
    res, rho = judge(flat(2023), v)
    nightbad = sum(nights[(s, y)][1] for s in ALT for y in (2022, 2023))
    print(f"  FLAT     rho {rho:.3f} {fmt(res)}  night w*>0 {nightbad}")
    for w in VARIANTS:
        r2, rh2 = judge(flat(2023), w); print(f"  (all variants 2023) {w} rho {rh2:.3f} {fmt(r2)}")
    print("FR10-R3S1b", v, "PASS" if passes(res, rho) and nightbad == 0 else "FAIL")
