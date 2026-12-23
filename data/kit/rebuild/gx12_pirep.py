"""GX12b: does the icing-risk proxy (tempest.profiles.thermo.icing_flags: -20..0 C with RH_liq >= 85 %) tell PIREP icing
from PIREP no-icing better than temperature alone? Truth = PIREP icing statements (D30, 2022-23 = DEV only);
predictor = the nearest real sounding (data/igra_heights, US + Canada, rows 2022-23 only), so this checks the flag
definition, not the generator (the DEV bench has no RH members). Rule in MASTER_PLAN 0fd.
    python data/kit/rebuild/gx12_pirep.py [--selftest]
Match: PIREP within 100 km of the launch site, valid time within -2 h .. +1 h of the nominal 00/12 UTC (releases go up
~1 h early), height 300 m - 9 km above the launch site (FL is feet MSL). Positive = any icing intensity (trace and up);
negative = NEG / NEGATIVE / NONE / NO. Skill = Peirce (POD - POFD); CI = station-block bootstrap (2000)."""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.getcwd())
from tempest.ingest.igra_to_heights import load
from tempest.profiles.thermo import icing_flags

NEG = {"NEG", "NEGATIVE", "NONE", "NO", "NIL"}


def label(s):
    """ICING text -> 1 icing, 0 explicit none, -1 no statement / unreadable."""
    if not isinstance(s, str) or s.strip() in ("", "None"): return -1
    w = s.strip().upper().split()[0]
    if w in NEG: return 0
    return 1 if any(w.startswith(k) for k in ("TR", "LGT", "LT", "LIGHT", "MOD", "MDT", "SEV", "HVY", "HEAVY", "EXTRM")) else -1


def sev(s):
    """GX12c: 2 if the report reaches moderate or worse anywhere in the text (e.g. LGT-MOD), 1 light/trace only, else label()."""
    y = label(s)
    if y != 1: return y
    return 2 if any(k in s.upper() for k in ("MOD", "MDT", "SEV", "HVY", "HEAVY", "EXTRM")) else 1


def read_pireps():
    rows = []
    for f in sorted(glob.glob("data/raw/pirep/202[23]-*.csv")):   # DEV years only
        for line in open(f, encoding="utf-8", errors="replace").read().splitlines()[1:]:
            a = line.split(",", 3); b = a[-1].rsplit(",", 7)              # REPORT text may hold commas
            if len(a) < 4 or len(b) < 8: continue
            rows.append((a[0], b[1], b[5], b[6], b[7]))
    d = pd.DataFrame(rows, columns=["valid", "icing", "fl", "lat", "lon"])
    d["y"] = d.icing.map(label); d["sev"] = d.icing.map(sev); d = d[d.y >= 0]
    for k in ("fl", "lat", "lon"): d[k] = pd.to_numeric(d[k], errors="coerce")
    d["t"] = pd.to_datetime(d.valid, format="%Y%m%d%H%M", errors="coerce")
    d = d.dropna(subset=["fl", "lat", "lon", "t"]); d = d[d.t.dt.year.isin([2022, 2023])]
    return d.reset_index(drop=True)


def km(la1, lo1, la2, lo2):
    p = np.pi / 180; a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def match(P):
    out = []
    for f in sorted(glob.glob("data/igra_heights/USM*.npz") + glob.glob("data/igra_heights/CAM*.npz")):
        s = load(f); t = s["time"].astype("datetime64[h]"); yr = t.astype("datetime64[Y]").astype(int) + 1970
        k = np.flatnonzero((yr >= 2022) & (yr <= 2023) & np.isin(t.astype(int) % 24, [0, 12]))   # DEV rows only
        if not len(k): continue
        la, lo, el = float(np.nanmedian(s["lat"][k])), float(np.nanmedian(s["lon"][k])), float(np.nanmedian(s["elev"][k]))
        near = P[km(la, lo, P.lat.to_numpy(), P.lon.to_numpy()) <= 100]
        if not len(near): continue
        tt = pd.to_datetime(t[k].astype(str)); idx = pd.Series(np.arange(len(k)), index=tt)
        H = s["heights"]
        for r in near.itertuples():
            nom = (r.t + pd.Timedelta(hours=2)).floor("12h")     # nominal launch in [t-1h, t+2h]
            if not (-2 <= (r.t - nom).total_seconds() / 3600 <= 1) or nom not in idx.index: continue
            i = k[int(idx[nom] if np.ndim(idx[nom]) == 0 else idx[nom].iloc[0])]
            z = r.fl * 0.3048 - el
            if not 300 <= z <= 9000: continue
            T, RH = s["T"][i], s["RH"][i]; ok = np.isfinite(T) & np.isfinite(RH)
            if ok.sum() < 5 or z < H[ok][0] or z > H[ok][-1]: continue
            out.append((os.path.basename(f)[:11], r.t.year, r.y, np.interp(z, H[ok], T[ok]), np.interp(z, H[ok], RH[ok]), z, r.sev, sat_depth(H[ok], T[ok], RH[ok], z)))
    return pd.DataFrame(out, columns=["st", "year", "y", "T", "RH", "z", "sev", "sdep"])


def sat_depth(H, T, RH, z, half=1500.0):
    """GX12d v2: metres of saturated (T-Td <= 2 K) -15..0 C air within z +- half; a liquid-water-path stand-in."""
    Tk = T + (273.15 if np.nanmedian(T) < 100 else 0)
    w = (Tk >= 258.15) & (Tk <= 273.15) & (Tk - dewpoint(Tk, RH) <= 2) & (np.abs(H - z) <= half)
    dz = np.gradient(H) if len(H) > 1 else np.ones(1)
    return float((dz * w).sum())


def es_liq(Tk):
    t = Tk - 273.15; return 6.112 * np.exp(17.62 * t / (243.12 + t))


def rh_over_ice(Tk, rh):
    """RH over liquid (%) -> RH over ice (%), Magnus (WMO 2008) forms."""
    t = Tk - 273.15; return rh * es_liq(Tk) / (6.112 * np.exp(22.46 * t / (272.62 + t)))


def dewpoint(Tk, rh):
    g = np.log(np.maximum(rh, 1e-3) / 100) + 17.62 * (Tk - 273.15) / (243.12 + Tk - 273.15); return 273.15 + 243.12 * g / (17.62 - g)


def pss(y, f):
    y, f = np.asarray(y, bool), np.asarray(f, bool)
    return f[y].mean() - f[~y].mean() if y.any() and (~y).any() else np.nan


def boot(m, fa, fb, B=2000, seed=0):
    st = m.st.to_numpy(); us = np.unique(st); g = {u: np.flatnonzero(st == u) for u in us}; r = np.random.default_rng(seed)
    a, b = [], []
    for _ in range(B):
        i = np.concatenate([g[u] for u in r.choice(us, len(us))]); y = m.y.to_numpy()[i]
        a.append(pss(y, fa[i])); b.append(pss(y, fa[i]) - pss(y, fb[i]))
    return np.nanpercentile(a, [2.5, 97.5]), np.nanpercentile(b, [2.5, 97.5])


def selftest():
    assert [label(x) for x in ("LGT RIME", "NEG", "None", "TRACE-LGT", "MOD CLR", "UNKN", None, "NEGATIVE")] == [1, 0, -1, 1, 1, -1, -1, 0]
    assert [sev(x) for x in ("LGT RIME", "LGT-MOD MXD", "MOD CLR", "NEG", "TRACE")] == [1, 2, 2, 0, 1]
    Hs = np.arange(0, 5001, 250.0)
    assert sat_depth(Hs, np.full(Hs.size, -5.0), np.full(Hs.size, 100.0), 2500) == 250 * 13
    assert sat_depth(Hs, np.full(Hs.size, -5.0), np.full(Hs.size, 50.0), 2500) == 0
    assert abs(km(0, 0, 0, 1) - 111.2) < 0.2
    assert pss([1, 1, 0, 0], [1, 0, 0, 0]) == 0.5
    m = pd.DataFrame({"st": list("aabbcc") * 50, "y": [1, 0] * 150})
    ci, d = boot(m, m.y.to_numpy() == 1, np.zeros(300, bool), B=50); assert ci[0] == 1 and d[0] == 1
    assert abs(rh_over_ice(np.array(258.15), 100 * 1.65 / 1.91) - 100) < 1.5   # -15 C: es_ice 1.65 hPa, es_liq 1.91 hPa
    assert abs(dewpoint(np.array(280.0), 100.0) - 280) < 1e-6 and abs(dewpoint(np.array(293.15), 50.0) - 282.45) < 0.3
    print("selftest ok")


def main():
    selftest()
    cache = "data/kit/rebuild/gx12_pirep_match" + ("_sev2" if "--sev3" in sys.argv else "_sev" if ("--mog" in sys.argv or "--sev2" in sys.argv) else "") + ".csv"
    if os.path.exists(cache): m = pd.read_csv(cache)
    else:
        P = read_pireps(); print(f"PIREPs 2022-23 with an icing statement: {len(P)} ({P.y.mean():.2f} icing)")
        m = match(P); m.to_csv(cache, index=False)
    print(f"matched to a 00/12 UTC sounding: {len(m)} at {m.st.nunique()} stations ({m.y.mean():.2f} icing)\n")
    Tk, RH = m["T"].to_numpy() + (273.15 if np.nanmedian(m["T"]) < 100 else 0), m["RH"].to_numpy()
    tonly = (Tk >= 253.15) & (Tk <= 273.15)
    arms = {"proxy": icing_flags(Tk, RH)[1]}
    if "--v2" in sys.argv:   # GX12b v2: thresholds from physics, not tuned on DEV
        arms = {"rhice100": tonly & (rh_over_ice(Tk, RH) >= 100), "tdd4": tonly & (Tk - dewpoint(Tk, RH) <= 4)}
    if "--sev2" in sys.argv:   # GX12d: MOG vs light-only, physics-chosen severity flag (T -10..0 C, T-Td <= 2 K), not tuned
        k = m.sev.to_numpy() >= 1; m = m[k].reset_index(drop=True); m["y"] = (m.sev == 2).astype(int)
        Tk, RH = Tk[k], RH[k]; tonly = tonly[k]
        arms = {"sev2": (Tk >= 263.15) & (Tk <= 273.15) & (Tk - dewpoint(Tk, RH) <= 2)}
        tonly = np.zeros(len(m), bool)   # baseline: no skill (Peirce 0)
    if "--sev3" in sys.argv:   # GX12d v2: saturated cold-layer depth >= 1000 m (fixed a priori), MOG vs light-only
        k = m.sev.to_numpy() >= 1; m = m[k].reset_index(drop=True); m["y"] = (m.sev == 2).astype(int)
        arms = {"sdep1000": m.sdep.to_numpy() >= 1000}; tonly = np.zeros(len(m), bool)
        print("report only: MOG fraction by sdep bin", [(lo, round(float(m.y[(m.sdep >= lo) & (m.sdep < hi)].mean()), 3),
              int(((m.sdep >= lo) & (m.sdep < hi)).sum())) for lo, hi in [(0, 1), (1, 500), (500, 1000), (1000, 2000), (2000, 1e9)]])
    if "--mog" in sys.argv:   # GX12c: moderate-or-worse vs explicit NEG; light-only reports dropped
        sv = m.sev.to_numpy(); print("sev counts NEG/light/MOG:", [(sv == k).sum() for k in (0, 1, 2)])
        for an, f in {"tdd4": tonly & (Tk - dewpoint(Tk, RH) <= 4), "proxy": icing_flags(Tk, RH)[1]}.items():
            print(f"  {an} POD light {f[sv == 1].mean():.3f}  POD MOG {f[sv == 2].mean():.3f}  POFD {f[sv == 0].mean():.3f}")
        k = sv != 1; m = m[k].reset_index(drop=True); m["y"] = (m.sev == 2).astype(int); Tk, RH, tonly = Tk[k], RH[k], tonly[k]
        arms = {"tdd4_mog": tonly & (Tk - dewpoint(Tk, RH) <= 4)}
    for an, prox in arms.items():
        print(f"== {an}")
        for name, msk in [("all", np.ones(len(m), bool)), ("2022", m.year.to_numpy() == 2022), ("2023", m.year.to_numpy() == 2023)]:
            s = m[msk].reset_index(drop=True); a, b = prox[msk], tonly[msk]
            ci, dci = boot(s, a, b)
            print(f"{name:5s} n {len(s):6d}  {an} PSS {pss(s.y, a):+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}] (POD {a[s.y == 1].mean():.2f} POFD {a[s.y == 0].mean():.2f})"
                  f"  T-only PSS {pss(s.y, b):+.3f}  diff {pss(s.y, a) - pss(s.y, b):+.3f} [{dci[0]:+.3f},{dci[1]:+.3f}]")
        print("  by height band (arm/T-only):", "  ".join(f"{lo}-{hi} {pss(m.y[q], prox[q]):+.3f}/{pss(m.y[q], tonly[q]):+.3f}"
              for lo, hi in [(300, 1500), (1500, 3000), (3000, 5000), (5000, 9000)] for q in [((m.z >= lo) & (m.z < hi)).to_numpy()]))
    if "--sev3" in sys.argv: return
    print("\nreport only (not tuned, DEV): proxy PSS by RH threshold")
    for th in (70, 80, 85, 90, 95, 98):
        print(f"  rh_ice {th}: PSS {pss(m.y, icing_flags(Tk, RH, rh_ice=th)[1]):+.3f}")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()
