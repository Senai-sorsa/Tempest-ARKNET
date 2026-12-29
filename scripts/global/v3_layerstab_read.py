"""Share of unstable layers in raw nets by height and belt against balloons (dr.40).

    python scripts/global/v3_layerstab_read.py --base b5_mr16_s100 --arm b5_X --out OUT.json [--need-ri36 .333]

b5 cases 2019-21, layers between neighbouring model heights: Ri < .25 (bulk, N2 from T, no humidity) and lapse > 9.8 K/km, at 1-3, 3-6 and 6-12 km.
Only layers the balloon has count, for the nets too. Each case has equal weight; changes carry a 95 % range over stations (same draws for both nets).
With --need-ri36 F the verdict is PASS when Ri < .25 at 3-6 km falls by at least the share F with its range below 0.
--need "1-3 km=.15,6-12 km=.15" asks the same of any bands. --guards adds, at 1-12 km, the members' shear against the balloons' (rms ratio, u and v; not under .95)
and the share of balloon values outside the members' 5-95 % range (u, v, T, also at 0-1 km; up by .02 at most): a net must not get stable by being too smooth or too narrow.
--swap adds the pairing test (iss.12): Ri < .25 again after each profile gets the shear of another case of the same station and season. Balloons rise strongly;
a net that does not rise has no link between stability and shear, and a fall of its Ri < .25 then comes from the spread of T or of the wind alone.
--guards also prints, without a say in the verdict, the calm-stable-night tie (iss.47): correlation of 10 m wind speed with T(1 km) - T(10 m), members
against their mean, balloon against the base net's mean with station means out, by night (local solar 19-06 h) and day."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
BANDS = {"1-3 km": (1000, 3000), "3-6 km": (3000, 6000), "6-12 km": (6000, 12000)}; BELTS = {"all": (0, 91), "<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}
G, CP = 9.80665, 1004.7


def layers(u, v, T, H):
    """profiles [..., heights] -> (Ri < .25, lapse > 9.8 K/km) per layer as 0 / 1, NaN where a needed number is missing"""
    dz = np.diff(H); dT = np.diff(T, axis=-1) / dz; s2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2
    n2 = G / (.5 * (T[..., 1:] + T[..., :-1])) * (dT + G / CP); ri = (n2 < .25 * s2) | (n2 <= 0)
    return np.where(np.isfinite(n2 + s2), ri, np.nan), np.where(np.isfinite(dT), -dT * 1000 > 9.8, np.nan)


def case_means(x, y, H):
    """per case and band the share of layers, on the layers the balloon has -> [case, band, 2 measures, (net, balloon)]"""
    mid = .5 * (H[1:] + H[:-1]); out = np.full((len(y["T"]), len(BANDS), 2, 2), np.nan)
    obs = layers(y["u"], y["v"], y["T"], H)
    for i in range(len(out)):
        net = layers(*(x[k][i].astype(float) for k in "uvT"), H)
        for b, (lo, hi) in enumerate(BANDS.values()):
            w = (mid >= lo) & (mid < hi) & np.isfinite(obs[0][i])
            if w.any():
                for m in (0, 1):
                    out[i, b, m] = np.nanmean(net[m][:, w]), obs[m][i, w].mean()
    return out


def guards(x, y, H):
    """per band: rms shear of the members over the balloon's (u, v) on the balloon's layers, share of balloon values outside the members' 5-95 % range (u, v, T)"""
    dz = np.diff(H); mid = .5 * (H[1:] + H[:-1]); out = {}
    for band, (lo, hi) in {"0-1 km": (-np.inf, 1000), **BANDS}.items():
        q = (mid >= lo) & (mid < hi); w = (H >= lo) & (H < hi)
        for k in () if lo < 0 else "uv":
            o = np.diff(y[k], axis=-1)[:, q] / dz[q]; f = np.isfinite(o); d = np.diff(x[k].astype(float), axis=-1)[..., q] / dz[q]
            out[f"shear {k} {band}"] = float(np.sqrt((d ** 2).mean(1)[f].mean() / (o[f] ** 2).mean()))
        for k in "uvT":
            o = y[k][:, w]; f = np.isfinite(o); a, b = np.percentile(x[k][..., w].astype(float), [5, 95], axis=1)
            out[f"outside {k} {band}"] = float(((o < a) | (o > b))[f].mean())
    return out


def guards_missed(b, r):
    """a shear ratio under .95 fails only where the base was not already lower; the outside share may rise by .02"""
    return [k for k in r if not (r[k] >= min(.95, b[k]) if k.startswith("shear") else r[k] <= b[k] + .02)]


def calm_tie(x, y, H, i, n):
    """sums per station (aa, bb, ab) of 10 m speed and T(1 km) - T(10 m): the members' departures from their mean, and the balloon's from the same mean, station means out"""
    lo, hi = int(np.argmin(abs(H - 10))), int(np.argmin(abs(H - 1000))); f = lambda p: (np.hypot(p["u"][..., lo], p["v"][..., lo]).astype(float), (p["T"][..., hi] - p["T"][..., lo]).astype(float))
    (s, g), (o, q) = f(x), f(y); ms, mg = s.mean(1), g.mean(1); add = lambda a, b: np.stack([np.bincount(i, t, n) for t in (a * a, b * b, a * b)])
    d, e = s - ms[:, None], g - mg[:, None]; net = np.stack([np.bincount(i, t.sum(1), n) for t in (d * d, e * e, d * e)])
    o, q = o - ms, q - mg; ok = np.isfinite(o + q); cnt = np.maximum(np.bincount(i[ok], minlength=n), 1); o, q = (np.where(ok, t, 0) for t in (o, q))
    return net, add(*(np.where(ok, t - (np.bincount(i, t, n) / cnt)[i], 0) for t in (o, q)))


def donors(station, month):
    """another case of the same station and season per case (a cycle inside each group), -1 where there is none"""
    out = np.full(len(station), -1); key = np.char.add(np.char.add(station.astype(str), "|"), ((month % 12) // 3).astype(str))
    for k in np.unique(key):
        i = np.flatnonzero(key == k)
        if len(i) > 1:
            out[i] = np.roll(i, -1)
    return out


def swap_means(x, y, H, d):
    """per case and band the share of Ri < .25 with the own and with the donor's shear, on layers both balloons have -> [case, band, (own, swapped), (net, balloon)]"""
    dz = np.diff(H); mid = .5 * (H[1:] + H[:-1]); out = np.full((len(d), len(BANDS), 2, 2), np.nan)

    def parts(p, i):
        u, v, T = (p[k][i].astype(float) for k in "uvT")
        return G / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / dz + G / CP), (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2
    low = lambda n2, s2: (n2 < .25 * s2) | (n2 <= 0)
    for i in np.flatnonzero(d >= 0):
        (n, s), (on, os_) = parts(x, i), parts(y, i); s_, os2 = parts(x, d[i])[1], parts(y, d[i])[1]
        for b, (lo, hi) in enumerate(BANDS.values()):
            w = (mid >= lo) & (mid < hi) & np.isfinite(on + os_ + os2)
            if w.any():
                out[i, b] = [[low(n, s)[:, w].mean(), low(on, os_)[w].mean()], [low(n, s_)[:, w].mean(), low(on, os2)[w].mean()]]
    return out


def main():
    p = argparse.ArgumentParser(); p.add_argument("--base", required=True); p.add_argument("--arm", required=True); p.add_argument("--out", required=True)
    p.add_argument("--need-ri36", type=float); p.add_argument("--need", help="band=share,band=share"); p.add_argument("--guards", action="store_true"); p.add_argument("--swap", action="store_true")
    p.add_argument("--cases", choices=("b5", "b5e"), default="b5", help="b5e = 0x101, 1995-2000, for nets trained with --min-year 2001"); a = p.parse_args()
    need = {k.strip(): float(f) for k, f in (q.split("=") for q in a.need.split(","))} if a.need else {}
    if a.need_ri36 is not None:
        need["3-6 km"] = a.need_ri36
    if set(need) - set(BANDS):
        raise SystemExit(f"unknown band in {need}")
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    form = RB.oni_form([a.base, a.arm])      # D-30: base and arm on the same ONI
    years = SS.CASE_YEARS[a.cases]; fc, ft = RB.case_files(a.cases); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*years).all():
        raise SystemExit(f"{a.cases} cases: truth order or years are not {years[0]}-{years[1]}")
    H = np.asarray(RE.H, float); y = {k: z[k].astype(float) for k in "uvT"}; lat = np.abs(c.lat.to_numpy(float)); st = c.station.to_numpy(str)
    X = list(SS.load([a.base, a.arm], c, np.ones(len(c), bool))); b, r = (case_means(x, y, H) for x in X); R = {}
    for belt, (lo, hi) in BELTS.items():
        for k, band in enumerate(BANDS):
            for m, name in enumerate(("Ri<.25", "lapse>9.8")):
                w = (lat >= lo) & (lat < hi) & np.isfinite(b[:, k, m]).all(1); u, i = np.unique(st[w], return_inverse=True); n = len(u); cnt = np.bincount(i, minlength=n)
                s = np.stack([np.bincount(i, q[w], n) for q in (b[:, k, m, 0], r[:, k, m, 0], b[:, k, m, 1])], 1); pick = np.random.default_rng(3).integers(0, n, (2000, n))
                boot = s[pick].sum(1) / cnt[pick].sum(1)[:, None]; v = s.sum(0) / cnt.sum()
                R[f"{belt} {band} {name}"] = dict(base=float(v[0]), arm=float(v[1]), balloon=float(v[2]), change=[float(v[1] - v[0]), *map(float, np.percentile(boot[:, 1] - boot[:, 0], [2.5, 97.5]))],
                                                  balloon_range=[*map(float, np.percentile(boot[:, 2], [2.5, 97.5]))], cases=int(w.sum()), stations=n)
    for key, q in R.items():
        print(f"{key:26s} per 1000: balloons {1e3 * q['balloon']:.1f} | base {1e3 * q['base']:.1f} -> {1e3 * q['arm']:.1f}, change {1e3 * q['change'][0]:+.1f} [{1e3 * q['change'][1]:+.1f}, {1e3 * q['change'][2]:+.1f}]")
    verdict = "READ"; met = {}
    for band, f in need.items():
        q = R[f"all {band} Ri<.25"]; met[band] = bool(q["arm"] <= q["base"] * (1 - f) and q["change"][2] < 0)
    gb, gr = (guards(x, y, H) for x in X) if a.guards else ({}, {})
    for k in gr:
        print(f"{k:26s} base {gb[k]:.3f} -> arm {gr[k]:.3f}")
    if a.guards:
        missed = guards_missed(gb, gr); met["guards"] = not missed; print("guards missed:", missed)
    calm = {}
    if a.guards:      # report only
        t = pd.to_datetime(c.time_utc); lh = (t.dt.hour + t.dt.minute / 60 + c.lon.to_numpy(float) / 15) % 24; night = ((lh >= 19) | (lh < 6)).to_numpy()
        for name, w in (("night", night), ("day", ~night)):
            u, i = np.unique(st[w], return_inverse=True); n = len(u); k = np.random.default_rng(3).integers(0, n, (2000, n)); cut = lambda p: {v: p[v][w] for v in "uvT"}
            (mb, mo), (mr, _) = (calm_tie(cut(q), cut(y), H, i, n) for q in X); cor = lambda m: m[2] / np.sqrt(m[0] * m[1])
            calm[name] = {j: [float(cor(m.sum(1))), *map(float, np.nanpercentile(cor(m[:, k].sum(-1)), [2.5, 97.5]))] for j, m in (("balloon", mo), ("base", mb), ("arm", mr))}; calm[name]["cases"] = int(w.sum())
            print(f"report only, 10 m speed with T(1 km) - T(10 m), {name} ({w.sum()} cases): " + ", ".join(f"{j} {q[0]:+.2f} [{q[1]:+.2f}, {q[2]:+.2f}]" for j, q in calm[name].items() if j != "cases"))
    swap = {}
    if a.swap:
        d = donors(st, pd.to_datetime(c.time_utc).dt.month.to_numpy()); sb, sr = (swap_means(x, y, H, d) for x in X)
        for k, band in enumerate(BANDS):
            w = np.isfinite(sb[:, k]).all((1, 2)); u, i = np.unique(st[w], return_inverse=True); pick = np.random.default_rng(3).integers(0, len(u), (2000, len(u))); swap[band] = dict(cases=int(w.sum()))
            for name, q in (("balloon", sb[:, k, :, 1]), ("base", sb[:, k, :, 0]), ("arm", sr[:, k, :, 0])):
                s = np.stack([np.bincount(i, q[w, j], len(u)) for j in (0, 1)], 1); o = s[pick].sum(1); r_ = np.percentile(o[:, 1] / np.maximum(o[:, 0], 1e-9) - 1, [2.5, 97.5])
                swap[band][name] = [float(s[:, 1].sum() / max(s[:, 0].sum(), 1e-9) - 1), *map(float, r_)]
            print(f"swapped shear {band}: Ri<.25 " + ", ".join(f"{n} {100 * q[0]:+.0f} % [{100 * q[1]:+.0f}, {100 * q[2]:+.0f}]" for n, q in swap[band].items() if n != "cases"))
    if met:
        verdict = "PASS" if all(met.values()) else "FAIL"
    print(verdict, met)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="dr.40 layer stability", verdict=verdict, base=a.base, arm=a.arm, oni_form=form, need_ri36=a.need_ri36, need=need, met=met, guards=dict(base=gb, arm=gr), years=list(years), shares=R, **({"calm_tie": calm} if a.guards else {}), **({"swap": swap} if a.swap else {})), f, indent=1)


if __name__ == "__main__":
    main()
