"""Native rocket levels (no 1 km grid): spacing, and D(dz) from pairs of reported levels. Usage: w3_native.py <data dir> <out.npz>
Reader rules as scripts_main/rocket_parse.py (year >= 1960, wind <= 250 m/s, questionable layers left out). Saves long arrays: flight, sensor code, z, u, v, T."""
import glob, os, sys
import numpy as np
D, OUT = sys.argv[1:3]
def num(s):
    try: return float(s.replace("&", "+"))
    except ValueError: return np.nan
F, SW, ST, Z, U, V, T, KY = [], [], [], [], [], [], [], []; n = 0
for f in sorted(glob.glob(os.path.join(D, "D39*"))):
    G = {}
    for l in open(f, encoding="latin1"):
        l = l.rstrip("\n").ljust(80); G.setdefault(l[:15], []).append(l)
    for k, L in G.items():
        if not (k[5:7].isdigit() and k[5:7] >= "60"): continue
        h = ["", ""]; q = []
        for l in L:
            c = l[78:80]
            if c == "00": h = [l[19:22], l[22:25]]
            if c in ("00", "01", "02", "03", "04", "05"):
                for a, w in ((35, 0), (43, 1)):
                    t, b = num(l[a:a + 4]), num(l[a + 4:a + 8])
                    if t > 0 and b >= 0: q.append((w, b / 10, t / 10))
        a = np.array([(num(l[15:20]) / 100, num(l[20:23]), num(l[23:26]), num(l[45:49])) for l in L if l[78:80] == "30"])
        if len(a) < 10: continue
        z, d, s, t = a.T; bad = (d > 360) | (s > 250); d = np.deg2rad(np.where(bad, np.nan, d)); t = np.where((t < -150) | (t > 60), np.nan, t + 273.15); u, v = -s * np.sin(d), -s * np.cos(d)
        for w, b, e in q:
            m = (z >= b) & (z <= e)
            if w: t[m] = np.nan
            else: u[m] = v[m] = np.nan
        o = np.argsort(z); F.append(np.full(len(z), n)); SW.append(h[0]); ST.append(h[1]); KY.append(k[:5]); n += 1
        for A, x in ((Z, z), (U, u), (V, v), (T, t)): A.append(x[o].astype("f4"))
F, Z, U, V, T = (np.concatenate(x) for x in (F, Z, U, V, T)); SW, ST, KY = map(np.array, (SW, ST, KY))
np.savez_compressed(OUT, f=F, z=Z, u=U, v=V, T=T, wsen=SW, tsen=ST, sta=KY); print("flights", n, "levels", len(F))
E_ = [.05, .15, .25, .4, .6, .8, 1.2, 1.7, 2.4, 3.4]
for nm, g in (("031", SW == "031"), ("60x", np.isin(SW, ["600", "601"])), ("1xx", np.char.startswith(SW, "10")), ("051", SW == "051")):
    m0 = g[F]; print("==", nm, g.sum(), "| D^0.5 of wind (mean of u, v; m/s) by step bin (km):", list(zip(E_[:-1], E_[1:])))
    for a in range(22, 74, 6):
        m = m0 & (Z >= a) & (Z < a + 6) & np.isfinite(U); z, u, v, f = Z[m], U[m], V[m], F[m]; dz1 = np.diff(z)[np.diff(f) == 0]; s = [[] for _ in E_[1:]]
        if len(z) < 2000: continue
        for lag in range(1, 40):
            if lag >= len(z): break
            q = f[lag:] == f[:-lag]; dz = (z[lag:] - z[:-lag])[q]; d2 = ((u[lag:] - u[:-lag])[q] ** 2 + (v[lag:] - v[:-lag])[q] ** 2) / 2; j = np.digitize(dz, E_) - 1
            for b in range(len(s)): s[b].append(d2[j == b])
            if (dz < E_[-1]).sum() < 50: break
        r = []
        for x in s:
            x = np.concatenate(x); r.append(np.sqrt(np.mean(x[x <= np.quantile(x, .998)])) if len(x) > 200 else np.nan)
        print(f"{a}-{a+6}: spacing 25/50/75 % {np.quantile(dz1,[.25,.5,.75]).round(2)} km | " + " ".join(f"{x:5.2f}" for x in r))
