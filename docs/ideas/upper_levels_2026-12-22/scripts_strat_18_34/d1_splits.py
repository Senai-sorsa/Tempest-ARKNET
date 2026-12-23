"""Part 1a: bias, spread and tails of strat_v2_fit2021 given the balloon's own 16-18 km, by split. No fitting. Years <= 2021.
Rows: grp 2 = comparison stations 1991-2021 (stations never trained on), grp 1 = other stations 2021 (year not trained on). DEV (grp 3) printed only as a look.
FLAG RULE (written before the run): a cell is an issue if |bias| > 1.5 m/s (u, v) or > 0.8 K (T) with the station-bootstrap interval clear of 0 on its own side, or cov90 outside 0.85-0.95, or the 1 % / 99 % tail holds > 2.5 % of the balloons, with n >= 300."""
from lib import *
def table(i, splits, title):
    X, Y = xy(i); mu, sd = EXT.predict(X); z = (Y - mu) / sd; r = Y - mu; st = M["st"][i]
    print(f"\n#### {title}: {len(i)} soundings, {len(set(st))} stations\nsplit | var band | n | bias [ci] | rmse/sd | cov90 | <q01 % | >q99 % | flag")
    for nm, m in splits(i).items():
        for v in VARS:
            for b in BAND:
                c = cols(v, b); rr = r[m][:, c]; zz = z[m][:, c]; ok = np.isfinite(zz); n = int(ok.any(1).sum())
                if n < 300: continue
                e = np.nanmean(rr[ok.any(1)], 1); a, lo, hi = boot(e, st[m][ok.any(1)]); q = zz[ok]; cv = np.mean(np.abs(q) < 1.645); t1, t9 = 100 * np.mean(q < -2.326), 100 * np.mean(q > 2.326); L = .8 if v == "T" else 1.5
                f = ("B" if abs(a) > L and lo * hi > 0 else "") + ("C" if not .85 <= cv <= .95 else "") + ("L" if t1 > 2.5 else "") + ("H" if t9 > 2.5 else "")
                if f or nm in ("all", "tropics 15S-15N"): print(f"{nm:26s} {v} {b} | {n:6d} | {a:+.2f} [{lo:+.2f}, {hi:+.2f}] | {np.sqrt(np.mean(q**2)):.2f} | {cv:.3f} | {t1:.1f} | {t9:.1f} | {f}")
    sys.stdout.flush()
def sp(i):
    la, mo, q = M["lat"][i], M["mo"][i], M["qbo"][i, 0]; tr = np.abs(la) <= 15; el = solar_el(i); ds = dssw(i); top = np.stack([np.isfinite(get("T", i, [int(np.flatnonzero(H == h)[0])])[:, 0]) for h in (26000, 30000, 34000)], 1)
    S = {"all": np.ones(len(i), bool)}
    for a, b in ((-91, -60), (-60, -30), (-30, -15), (-15, 15), (15, 30), (30, 60), (60, 91)): S["tropics 15S-15N" if a == -15 else f"lat {a}..{b}"] = (la > a) & (la <= b)
    for nm, ms in (("DJF", (12, 1, 2)), ("MAM", (3, 4, 5)), ("JJA", (6, 7, 8)), ("SON", (9, 10, 11))):
        s = np.isin(mo, ms); S[f"{nm} north of 45"] = s & (la > 45); S[f"{nm} 15..45 N"] = s & (la > 15) & (la <= 45); S[f"{nm} 15..60 S"] = s & (la < -15) & (la > -60); S[f"{nm} south of 60"] = s & (la <= -60)
    for a, b in ((-99, -20), (-20, -8), (-8, 0), (0, 8), (8, 99)): S[f"tropics qbo30 {a}..{b}"] = tr & (q > a) & (q <= b)
    for a, b in ((-60, -45), (-30, -15), (-15, 0), (0, 15), (15, 30)): S[f"warming days {a}..{b} N of 50"] = (la > 50) & (ds >= a) & (ds < b)
    S["winter N of 50, no warming"] = (la > 50) & np.isin(mo, (12, 1, 2)) & (np.abs(ds) > 45)
    for a, b in ((-91, -6), (-6, 10), (10, 30), (30, 50), (50, 91)): S[f"sun {a}..{b}"] = (el > a) & (el <= b)
    S["burst < 26 km"], S["burst 26-30"], S["burst 30-34"], S["burst > 34"] = ~top[:, 0], top[:, 0] & ~top[:, 1], top[:, 1] & ~top[:, 2], top[:, 2]
    return S
g = M["grp"]; table(np.flatnonzero(g == 2), sp, "grp 2, comparison stations 1991-2021"); table(np.flatnonzero(g == 1), sp, "grp 1, other stations 2021")
i = np.flatnonzero(g == 3); table(i, lambda i: {"all": np.ones(len(i), bool), **{str(y): M["yr"][i] == y for y in (2022, 2023)}}, "DEV look")
