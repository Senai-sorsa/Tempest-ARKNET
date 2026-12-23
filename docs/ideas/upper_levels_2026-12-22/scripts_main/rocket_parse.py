"""Decode NCDC TD-5850 rocketsondes (d855000, CC BY 4.0) to a 1 km grid. Layout read from the scanned manual td5850.pdf (pages BASIC-1, ROCOB-1/2).
Card 30: alt 16-20 geometric decametres; dir 21-23, speed 24-26; N-S 27-30, E-W 31-34; corrected N-S 35-38, E-W 39-42 (the polar wind is corrected when these are filled);
T 46-49 whole deg C; T correction 50-52; p 53-59 d.ddd(+-&)d hPa. Card 00/01..: questionable layers wind 36-43, thermo 44-51 (units: hundreds of m).
u = -speed sin(dir) (positive from the west). Grid value = linear between levels at most 2.5 km apart, outside questionable layers.
Usage: rocket_parse.py <data dir> <out.npz>"""
import sys, glob, os, numpy as np
D, OUT = sys.argv[1:3]; Z = np.arange(20, 91).astype(float)
LL = {"04202": (76.55, -68.82), "08384": (37.10, -6.73), "47513": (39.03, 141.83), "61902": (-7.98, -14.42), "70192": (65.12, -147.5), "70266": (64.0, -145.73), "70414": (52.72, 174.1),
      "71124": (54.75, -110.05), "71913": (58.73, -93.82), "72269": (32.38, -106.48), "72291": (33.23, -119.42), "72391": (34.12, -119.12), "72402": (37.83, -75.48), "72477": (38.93, -110.07),
      "74794": (28.45, -80.53), "78016": (32.35, -64.65), "78783": (9.33, -79.98), "78801": (9.33, -79.98), "78861": (17.15, -61.78), "82599": (-5.92, -35.17), "87689": (-37.75, -57.42),
      "91162": (22.03, -159.78), "91366": (8.73, 167.73)}   # 47513, 70192, 70414, 78801 are not in the 1970 list: public WMO positions, rounded
def num(s):
    s = s.replace("&", "+").strip()
    try: return float(s)
    except ValueError: return np.nan
def prs(s):
    s = s.replace("&", "+")
    try: return float(s[:5]) * 10 ** float(s[5:7])
    except ValueError: return np.nan
def quest(l):
    r = []
    for a, k in ((35, "w"), (43, "t")):
        t, b = num(l[a:a + 4]), num(l[a + 4:a + 8])
        if np.isfinite(t) and np.isfinite(b) and t > 0: r.append((k, b / 10, t / 10))
    return r
def grid(z, x, bad):
    o = np.full(len(Z), np.nan); m = np.isfinite(x) & np.isfinite(z)
    if m.sum() < 2: return o
    z, i = np.unique(z[m], return_index=True); x = x[m][i]
    if len(z) < 2: return o
    j = np.clip(np.searchsorted(z, Z), 1, len(z) - 1); w = (Z - z[j - 1]) / (z[j] - z[j - 1]); ok = (w >= 0) & (w <= 1) & (z[j] - z[j - 1] <= 2.5)
    o[ok] = (x[j - 1] + w * (x[j] - x[j - 1]))[ok]
    for b, t in bad: o[(Z >= b) & (Z <= t)] = np.nan
    return o
R = {k: [] for k in ("station", "t", "lat", "lon", "wsen", "tsen", "tcor", "U", "V", "T", "LNP")}; drop = 0
for f in sorted(glob.glob(os.path.join(D, "D39*"))):
    S = {}
    for l in open(f, encoding="latin1"):
        l = l.rstrip("\n").ljust(80); S.setdefault(l[:15], []).append(l)
    for k, L in S.items():
        try: t = np.datetime64(f"19{k[5:7]}-{k[7:9]}-{k[9:11]}T{k[11:13]}:{k[13:15]}")
        except ValueError: drop += 1; continue
        if k[5:7] < "60" or np.isnan(num(k[5:15])): drop += 1; continue
        q = []; h = ["", ""]; tc = ""
        for l in L:
            c = l[78:80]
            if c == "00": h = [l[19:22], l[22:25]]; tc = l[33:35]
            if c in ("00", "01", "02", "03", "04", "05"): q += quest(l)
        a = np.array([(num(l[15:20]) / 100, num(l[20:23]), num(l[23:26]), num(l[45:49]), prs(l[52:59])) for l in L if l[78:80] == "30"])
        if len(a) < 3: drop += 1; continue
        z, d, s, T, p = a.T; d = np.where((d > 360) | (s > 250), np.nan, np.deg2rad(d)); T = np.where((T < -150) | (T > 60), np.nan, T + 273.15); p = np.where((p > 0) & (p < 200), p, np.nan)
        bw = [(b, e) for x, b, e in q if x == "w"]; bt = [(b, e) for x, b, e in q if x == "t"]
        for n, v in dict(station=k[:5], t=t, lat=LL[k[:5]][0], lon=LL[k[:5]][1], wsen=h[0], tsen=h[1], tcor=tc, U=grid(z, -s * np.sin(d), bw), V=grid(z, -s * np.cos(d), bw), T=grid(z, T, bt), LNP=grid(z, np.log(p), bt)).items(): R[n].append(v)
R = {k: np.array(v) for k, v in R.items()}; np.savez_compressed(OUT, Z=Z, **{k: (v.astype("f4") if v.dtype == float else v) for k, v in R.items()})
print("soundings", len(R["t"]), "dropped", drop, R["t"].min(), R["t"].max())
for z in (25, 30, 40, 50, 55, 60, 65, 70, 80): i = int(z - 20); print(z, "km  n u", np.isfinite(R["U"][:, i]).sum(), " T", np.isfinite(R["T"][:, i]).sum(), " p", np.isfinite(R["LNP"][:, i]).sum())
import collections; print(collections.Counter(R["wsen"]).most_common(8)); print(collections.Counter(R["tsen"]).most_common(8))
for s in np.unique(R["station"]):
    m = R["station"] == s; mo = R["t"][m].astype("datetime64[M]").astype(int) % 12; w = np.isin(mo, (11, 0, 1)); f = lambda x, i, q: np.nanmean(x[m][q][:, i]) if np.isfinite(x[m][q][:, i]).sum() > 5 else np.nan
    print(s, LL[s], "n", m.sum(), " u50 DJF %.0f JJA %.0f" % (f(R["U"], 30, w), f(R["U"], 30, np.isin(mo, (5, 6, 7)))), " T50 %.0f T60 %.0f" % (f(R["T"], 30, mo >= 0), f(R["T"], 40, mo >= 0)), " p50 %.2f hPa" % np.exp(f(R["LNP"], 30, mo >= 0)))
