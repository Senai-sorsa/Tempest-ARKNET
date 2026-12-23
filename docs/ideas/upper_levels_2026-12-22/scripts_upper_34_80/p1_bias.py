"""Part 1a. F1a (perfect MERRA-2 18-34 km input, shipped bundle v1) and MERRA-2 itself against SABER, MLS and lidar.
Scorecard, no pass rule. Rows: fit years 2016-21 and DEV 2022-23 (look only) printed apart.
Issue flag set before the run: |bias| > 1.5 K with the same sign against at least two of the three instruments, or
z-score sd (error / own sd) outside 0.85-1.15 against SABER.  Density: hydrostatic from MERRA-2 ln p at 34 km."""
from common import *
from common import ZO, load, predict, lnrho, boot_day, crps_g, bi, BANDS, np, uf

SEAS = {"DJF": (11, 0, 1), "MAM": (2, 3, 4), "JJA": (5, 6, 7), "SON": (8, 9, 10)}
LATS = [(-82, -60), (-60, -30), (-30, 30), (30, 60), (60, 82)]
f1 = lambda a: " ".join(f"{x:6.1f}" for x in a)
S = slice(1, None, 2)                                              # print 38, 42, ... 74
print("levels km", " ".join(f"{z / 1000:6.0f}" for z in ZO[S]))
for per in ((2016, 2021), (2022, 2023)):
    for src in ("saber", "mls", "lidar"):
        d = load(src, *per)
        rx, mu, sd = predict(d)
        mu, sd, m2, y = mu[:, 0], sd[:, 0], d["X"][:, 0, uf.OUT_K].astype(float), d["y"]
        if src == "lidar":
            y = np.where((y > 150) & (y < 320), y, np.nan)
        w = np.cos(np.deg2rad(d["lat"])) if 0 else np.ones(len(y))
        e = mu - y
        print(f"\n== {src} {per} n {len(y)}")
        print("net - truth  ", f1(np.nanmean(e, 0)[S]))
        print("M2  - truth  ", f1(np.nanmean(m2 - y, 0)[S]))
        print("sd net error ", f1(np.nanstd(e, 0)[S]))
        print("sd M2 error  ", f1(np.nanstd(m2 - y, 0)[S]))
        print("own sd       ", f1(np.sqrt(np.nanmean(sd ** 2, 0))[S]))
        zc = e / sd
        print("z sd         ", " ".join(f"{x:6.2f}" for x in np.nanstd(zc, 0)[S]))
        print("cover 90     ", " ".join(f"{x:6.2f}" for x in np.nanmean(np.where(np.isfinite(y), np.abs(zc) < 1.645, np.nan), 0)[S]))
        print("CRPS net     ", " ".join(f"{x:6.2f}" for x in np.nanmean(crps_g(y, mu, sd), 0)[S]))
        if src != "lidar":
            r = 100 * (lnrho(d["X"][:, 0, uf.K34].astype(float), d["X"][:, 4, uf.K34].astype(float), mu) - d["lr"])
            r34 = 100 * (d["X"][:, 4, uf.K34] - np.log(287.05287 * d["X"][:, 0, uf.K34]) - d["lnrho"][:, 0])
            print("rho net-truth %", f1(np.nanmean(r, 0)[S]), " at 34 km %.1f" % np.nanmean(r34))
            print("rho err sd %  ", f1(np.nanstd(r, 0)[S]))
            print("bias by latitude (rows) and band 36-46 / 48-56 / 58-66 / 68-76, seasons DJF MAM JJA SON; M2 bias in brackets")
            for a, b in LATS:
                k = (d["lat"] >= a) & (d["lat"] < b)
                row = []
                for s, ms in SEAS.items():
                    q = k & np.isin(d["month"], ms)
                    row.append(" ".join(f"{np.nanmean(e[q][:, bi(*B)]):5.1f}({np.nanmean((m2 - y)[q][:, bi(*B)]):5.1f})" for B in BANDS))
                print(f"  {a:4d}..{b:3d} ", " | ".join(row))
            print("z sd by latitude, same layout")
            for a, b in LATS:
                k = (d["lat"] >= a) & (d["lat"] < b)
                print(f"  {a:4d}..{b:3d} ", " | ".join(" ".join(f"{np.nanstd(zc[k & np.isin(d['month'], ms)][:, bi(*B)]):4.2f}" for B in BANDS) for ms in SEAS.values()))
        else:
            for s in ("36-46", "48-56", "58-66", "68-76"):
                a, b = map(int, s.split("-"))
                print("  bias", s, "%.2f [%.2f, %.2f]" % boot_day(np.nanmean(e[:, bi(a, b)], 1), d["day"]))
