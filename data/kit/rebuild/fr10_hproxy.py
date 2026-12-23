"""FR-10 R3-S1 (a): sensible-heat proxy H_p for thermals where no ERA5 sshf exists (Fixing-realism.md R3-S1).

Predictors are things a flight profile has anywhere: solar elevation, hours since sunrise, day of year, |lat|, the 2 m - 1 km
lapse rate and the 2 m dewpoint depression. Truth: ERA5 sshf (D22, data/raw/era5_sshf/<box>/<year>.nc), land cells
(lsm > 0.5) of the 6 GX boxes, every 3rd hour, up to NCELL cells per box. Forms P1..P5 (see FORMS), fit 1998-2017, chosen
on VAL 2018-21, refit 1998-2021, DEV 2022-23 once. Read-only; prints only. Rule: FINISHING_PLAN FR-10 R3-S1 (a).

    python data/kit/rebuild/fr10_hproxy.py --self-check
    python data/kit/rebuild/fr10_hproxy.py            # full run
"""
import os
import sys
import numpy as np
import xarray as xr
from scipy.stats import spearmanr

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
BOXES = ("lamont", "saltlake", "fairbanks", "hilo", "canaveral", "vandenberg")
G = 9.80665
NCELL, STEP, HMIN = 12, 3, 20.0
FIT, VAL, REFIT, DEV = (1998, 2017), (2018, 2021), (1998, 2021), (2022, 2023)
FEATS = ("sinel", "elev", "hss", "dsin", "dcos", "alat", "lapse", "dd", "rhl")   # rhl: mean RH 0.5-3 km AGL (cloud proxy)


def solar(tt, lat, lon):
    """solar elevation (deg) and hours since sunrise at UTC times tt (datetime64[h]-like), lat/lon in deg."""
    doy = (tt.astype("datetime64[D]") - tt.astype("datetime64[Y]")).astype(int) + 1
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365.0)
    hrs = (tt - tt.astype("datetime64[D]")) / np.timedelta64(1, "h")
    lst = (hrs + lon / 15.0) % 24
    la = np.radians(lat)
    el = np.degrees(np.arcsin(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(np.radians(15.0 * (lst - 12.0)))))
    half = np.degrees(np.arccos(np.clip(-np.tan(la) * np.tan(dec), -1, 1))) / 15.0  # half day length (h)
    hss = np.where(el > 0, lst - (12.0 - half), 0.0)
    return el, np.clip(hss, 0, 24), doy


def features(tt, lat, lon, t2, d2, t1k):
    el, hss, doy = solar(tt, lat, lon)
    ph = 2 * np.pi * doy / 365.25 + (np.pi if lat < 0 else 0.0)        # hemisphere-flipped season
    return dict(sinel=np.maximum(np.sin(np.radians(el)), 0.0), elev=el, hss=hss, dsin=np.sin(ph), dcos=np.cos(ph),
                alat=np.full(len(el), abs(lat)), lapse=(t2 - t1k), dd=t2 - d2)


def t_at(h_lv, t_lv, t2, z=1000.0):
    """T at z m AGL from pressure-level T (n, L) at heights AGL h_lv (n, L), with the 2 m value as the base."""
    out = np.full(len(t2), np.nan)
    for i in range(len(t2)):
        ok = np.isfinite(h_lv[i]) & (h_lv[i] > 2) & np.isfinite(t_lv[i])
        h = np.r_[2.0, h_lv[i][ok]]
        t = np.r_[t2[i], t_lv[i][ok]]
        o = np.argsort(h)
        out[i] = np.interp(z, h[o], t[o], right=np.nan)
    return out


def load_box(box, years):
    g = os.path.join(ROOT, "data", "raw", f"era5_g2_{box}")
    zt = xr.open_zarr(f"{g}/t.zarr")
    lsm = zt.lsm.values if "lsm" in zt else xr.open_zarr(f"{g}/t2m.zarr").lsm.values
    zs = zt.z_sfc.values / G
    lats, lons = zt.latitude.values, zt.longitude.values
    land = np.argwhere(lsm > 0.5)
    rng = np.random.default_rng(BOXES.index(box))
    if len(land) > NCELL:
        land = land[np.sort(rng.choice(len(land), NCELL, replace=False))]
    rows = []
    for y in range(years[0], years[1] + 1):
        f = os.path.join(ROOT, "data", "raw", "era5_sshf", box, f"{y}.nc")
        if not os.path.exists(f):
            continue
        s = xr.open_dataset(f).sshf
        assert np.allclose(s.latitude.values, lats) and np.allclose(s.longitude.values % 360, lons % 360), box
        sl = slice(f"{y}-01-01", f"{y}-12-31T23")
        tt_all = s.valid_time.values.astype("datetime64[h]")
        pick = np.arange(0, len(tt_all), STEP)
        tt = tt_all[pick]
        H = -s.values[pick] / 3600.0                                  # accum over the hour ending at tt -> W/m2, up positive
        def grab(name, var):
            a = xr.open_zarr(f"{g}/{name}.zarr")[var].sel(valid_time=sl)
            return a.sel(valid_time=tt.astype("datetime64[ns]")).values
        t2, d2 = grab("t2m", "t2m"), grab("d2m", "d2m")
        tl, zl, rl = grab("t", "t"), grab("z", "z"), grab("r", "r")
        for iy, ix in land:
            hl = zl[:, :, iy, ix] / G - zs[iy, ix]
            t1k = t_at(hl, tl[:, :, iy, ix], t2[:, iy, ix])
            lo = float(lons[ix] - 360 if lons[ix] > 180 else lons[ix])
            ft = features(tt, float(lats[iy]), lo, t2[:, iy, ix], d2[:, iy, ix], t1k)
            low = (hl >= 500) & (hl <= 3000)
            with np.errstate(all="ignore"):
                ft["rhl"] = np.nanmean(np.where(low, rl[:, :, iy, ix], np.nan), 1) / 100.0
            # sun at mid-hour: the accumulation ends at tt
            ft_mid = solar(tt.astype("datetime64[m]") - np.timedelta64(30, "m"), float(lats[iy]), lo)
            ft["elev"] = ft_mid[0]
            ft["sinel"] = np.maximum(np.sin(np.radians(ft_mid[0])), 0.0)
            ft["hss"] = ft_mid[1]
            rows.append(dict(box=np.full(len(tt), BOXES.index(box)), year=np.full(len(tt), y), H=H[:, iy, ix], **ft))
    return {k: np.concatenate([r[k] for r in rows]) for k in rows[0]} if rows else None


def load(years):
    parts = [p for p in (load_box(b, years) for b in BOXES) if p is not None]
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    ok = np.all([np.isfinite(d[k]) for k in ("H",) + FEATS], 0)
    return {k: v[ok] for k, v in d.items()}


def design(d, form):
    s = d["sinel"]
    cols = {"P1": [s],
            "P2": [s, s * d["dd"]],
            "P3": [s, s * d["dd"], s * d["lapse"]],
            "P4": [s, s * d["dd"], s * d["lapse"], s * d["hss"], s * d["alat"], s * d["dcos"], s ** 2],
            "P6": [s, s * d["dd"], s * d["lapse"], s * d["hss"], s * d["alat"], s * d["dcos"], s ** 2,
                   s * d["rhl"], s * d["rhl"] ** 2],
            "P7": [s, s * d["dd"], s * d["lapse"], s * d["hss"], s * d["alat"], s * d["dcos"], s ** 2,
                   s * d["rhl"], s * d["rhl"] ** 2, s * d["dd"] * d["rhl"], s * d["lapse"] * d["rhl"], s ** 2 * d["rhl"]]}[form]
    return np.stack(cols, 1)


class Proxy:
    def __init__(self, form):
        self.form = form

    def fit(self, d):
        day = d["elev"] > 0
        if self.form == "P5":
            import torch                                                # small MLP (sklearn is not installed)
            torch.manual_seed(0)
            X = np.stack([d[k] for k in FEATS], 1)[day].astype(np.float32)
            y = d["H"][day].astype(np.float32)
            self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
            Xt, yt = torch.from_numpy((X - self.mu) / self.sd), torch.from_numpy(y / 100.0)
            self.m = torch.nn.Sequential(torch.nn.Linear(len(FEATS), 64), torch.nn.SiLU(), torch.nn.Linear(64, 64),
                                         torch.nn.SiLU(), torch.nn.Linear(64, 1))
            opt = torch.optim.Adam(self.m.parameters(), 2e-3)
            g = torch.Generator().manual_seed(0)
            for ep in range(4):
                for idx in torch.randperm(len(yt), generator=g).split(4096):
                    opt.zero_grad()
                    loss = ((self.m(Xt[idx])[:, 0] - yt[idx]) ** 2).mean()
                    loss.backward(); opt.step()
        else:
            X = design(d, self.form)[day]
            self.b = np.linalg.lstsq(X, d["H"][day], rcond=None)[0]
        return self

    def __call__(self, d):
        if self.form == "P5":
            import torch
            X = (np.stack([d[k] for k in FEATS], 1).astype(np.float32) - self.mu) / self.sd
            with torch.no_grad():
                p = np.concatenate([self.m(torch.from_numpy(c))[:, 0].numpy() for c in np.array_split(X, max(1, len(X) // 200000))]) * 100.0
        else:
            p = design(d, self.form) @ self.b
        return np.where(d["elev"] > 0, p, 0.0)                         # night gate: no proxy heat flux with the sun down


def score(H, P, elev, box):
    k = (elev > 0) & (H > HMIN)
    r = np.cbrt(np.maximum(P[k], 1.0) / H[k])
    lr = np.log(r)
    out = dict(n=int(k.sum()), med=float(np.median(r)), rho=float(spearmanr(P[k], H[k])[0]),
               rms=float(np.sqrt(np.mean(lr ** 2))), night=float(np.mean(P[elev < 0] > 0)) if (elev < 0).any() else 0.0)
    out["box"] = {BOXES[b]: float(np.median(r[box[k] == b])) for b in np.unique(box[k])}
    return out


def verdict(s):
    return (0.9 <= s["med"] <= 1.1 and all(0.8 <= v <= 1.25 for v in s["box"].values()) and s["rho"] >= 0.75
            and s["rms"] <= 0.25 and s["night"] == 0)


def self_check():
    rng = np.random.default_rng(0)
    n = 20000
    tt = np.datetime64("2010-01-01T00") + rng.integers(0, 8760, n).astype("timedelta64[h]")
    f = features(tt, 36.6, -97.5, 300 + rng.normal(0, 5, n), 290 + rng.normal(0, 5, n), 293 + rng.normal(0, 3, n))
    f["rhl"] = rng.uniform(0.2, 1.0, n)
    f["H"] = 400 * f["sinel"] * (1 + 0.02 * f["dd"])
    f["box"] = np.zeros(n, int)
    for form in ("P2", "P3", "P6"):
        p = Proxy(form).fit(f)
        s = score(f["H"], p(f), f["elev"], f["box"])
        assert abs(s["med"] - 1) < 1e-3 and s["rms"] < 1e-3 and s["night"] == 0, (form, s)
    el, hss, _ = solar(np.array(["2010-06-21T18"], "datetime64[h]"), 36.6, -97.5)   # ~13 local solar: high sun
    assert el[0] > 60 and 5 < hss[0] < 9, (el, hss)
    print("self-check ok")


def main():
    if "--self-check" in sys.argv:
        self_check()
        return
    self_check()
    a = load((FIT[0], VAL[1]))
    fit = (a["year"] <= FIT[1])
    sub = lambda d, k: {kk: v[k] for kk, v in d.items()}
    print(f"rows fit {fit.sum()}  val {(~fit).sum()}  (land cells, every {STEP} h)")
    res = {}
    for form in ("P1", "P2", "P3", "P4", "P6", "P7", "P5"):
        p = Proxy(form).fit(sub(a, fit))
        v = sub(a, ~fit)
        s = score(v["H"], p(v), v["elev"], v["box"])
        res[form] = s
        print(f"VAL {form}: med {s['med']:.3f} rho {s['rho']:.3f} rms {s['rms']:.3f} night {s['night']:.3f} "
              f"box {{{', '.join(f'{k} {x:.2f}' for k, x in s['box'].items())}}} -> {'pass' if verdict(s) else 'fail'}")
    best = min(res, key=lambda f: (not verdict(res[f]), res[f]["rms"]))
    print("chosen on VAL:", best)
    p = Proxy(best).fit(a)
    del a
    d = load(DEV)
    s = score(d["H"], p(d), d["elev"], d["box"])
    print(f"DEV {best}: n {s['n']} med {s['med']:.3f} rho {s['rho']:.3f} rms {s['rms']:.3f} night {s['night']:.3f} "
          f"box {{{', '.join(f'{k} {x:.2f}' for k, x in s['box'].items())}}}")
    if best != "P5":  # MLP has no short coefficient list
        print("coefficients", best, np.round(p.b, 4).tolist())
    print("verdict", "PASS" if verdict(s) else "FAIL")


if __name__ == "__main__":
    main()
