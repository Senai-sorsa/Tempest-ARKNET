"""V3 s1.49 gap table: for each open physics row, the DEV 2022-23 model-vs-truth gap of its target metric next to the
seed-to-seed spread of the same metric (rebuild bench, 44 stations, 44-level grid, members pooled).
Usage (repo root): python scripts/global/v3_gap_table.py [--pair A B ...] [--test]
  base model e0_mini; seed pairs (same config, different seed) default e8_i8b/e8_i8b_s1, plus e9_smr/e9_smr_s1 when present.
Metrics (truth = IGRA dev_truth):
  s1.40 inv    share T(200 m) - T(10 m) > 0                      s1.40 bias  mean T 10-1000 m, K
  s1.43 lapse  mean -dT/dz over 5-9 km, K/km                       s1.44 ri    share of layers with Ri < 0.25 at 1.5-16 km
headroom = |gap| >= 2 x spread (spread = max abs pair difference). Writes data/kit/v3/e0/gap_table_s1_49.json (new tag only)."""
import json, os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
from v3_bl_score import p_hydro

G = 9.80665
OUT = os.path.join("data", "kit", "v3", "e0", "gap_table_s1_49.json")


def ri_share(z, T, u, v, lo=1500.0, hi=16000.0):
    """(..., L) -> share of layers (mid-height in [lo, hi]) with bulk layer Ri < 0.25 (dry theta, hydrostatic p)."""
    th = T * (1e5 / p_hydro(z, T)) ** 0.2857
    dz = np.diff(z)
    n2 = G / (0.5 * (th[..., 1:] + th[..., :-1])) * np.diff(th, axis=-1) / dz
    s2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2
    zm = 0.5 * (z[1:] + z[:-1]); j = (zm >= lo) & (zm <= hi)
    ri = n2[..., j] / np.maximum(s2[..., j], 1e-12)
    ok = np.isfinite(ri)
    return float((ri[ok] < 0.25).mean())


def metrics(z, T, u, v):
    """(n, [M,] L) arrays -> dict of the four target metrics, members pooled."""
    i10, i200 = int(np.flatnonzero(z == 10)[0]), int(np.flatnonzero(z == 200)[0])
    jb = (z >= 10) & (z <= 1000)
    j5, j9 = int(np.argmin(abs(z - 5000))), int(np.argmin(abs(z - 9000)))
    return {"inv": float(np.nanmean(T[..., i200] - T[..., i10] > 0)),
            "bias_T_10_1000": float(np.nanmean(T[..., jb])),
            "lapse_5_9": float(np.nanmean(-(T[..., j9] - T[..., j5]) / ((z[j9] - z[j5]) / 1000))),
            "ri_lt025": ri_share(z, T, u, v)}


def table(m_truth, m_base, pairs):
    rows = {}
    for k in m_truth:
        gap = m_base[k] - m_truth[k]
        spread = max(abs(a[k] - b[k]) for a, b in pairs)
        rows[k] = {"truth": m_truth[k], "base": m_base[k], "gap": gap, "spread": spread,
                   "headroom": bool(abs(gap) >= 2 * spread)}
    return rows


def selftest():
    z = np.array([10.0, 200, 1000, 2000, 5000, 9000, 12000, 16000])
    T = 290 - 0.0065 * (z - 10)
    m = metrics(z, T[None], np.zeros((1, 8)), np.zeros((1, 8)))
    assert m["inv"] == 0.0 and abs(m["lapse_5_9"] - 6.5) < 1e-9, m
    assert m["ri_lt025"] == 0.0   # stable, calm -> Ri huge
    u = np.linspace(0, 2000, 8)[None]   # strong shear -> Ri < 0.25 aloft
    assert ri_share(z, T[None], u, np.zeros((1, 8))) > 0.5
    t = table({"a": 1.0}, {"a": 1.5}, [({"a": 0.0}, {"a": 0.1})])
    assert t["a"]["headroom"] and abs(t["a"]["gap"] - 0.5) < 1e-12
    t = table({"a": 1.0}, {"a": 1.1}, [({"a": 0.0}, {"a": 0.1})])
    assert not t["a"]["headroom"]
    print("v3_gap_table selftest ok")


def main():
    selftest()
    if "--test" in sys.argv:
        return
    import rebuild_bench as RB, earthgram_global as EG
    pairs = [("e8_i8b", "e8_i8b_s1")]
    if os.path.exists(os.path.join(RB.OUT, "e9_smr_s1.npz")):
        pairs.append(("e9_smr", "e9_smr_s1"))
    if "--pair" in sys.argv:
        a = sys.argv[sys.argv.index("--pair") + 1:]
        pairs = list(zip(a[::2], a[1::2]))
    if os.path.exists(OUT):
        sys.exit(f"{OUT} exists; refusing to overwrite")
    H = EG.heights()
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()
    mt = metrics(H, y["T"][dev], y["u"][dev], y["v"][dev])
    m = {}
    for k in {"e0_mini", *[p for q in pairs for p in q]}:
        e = RB.load_model(k, c)
        m[k] = metrics(H, e["T"][dev], e["u"][dev], e["v"][dev])
        print(k, {a: round(b, 4) for a, b in m[k].items()})
    rows = table(mt, m["e0_mini"], [(m[a], m[b]) for a, b in pairs])
    print(f"DEV cases {dev.sum()}, pairs {pairs}")
    for k, r in rows.items():
        print(f"{k:16s} truth {r['truth']:.4f} e0_mini {r['base']:.4f} gap {r['gap']:+.4f} spread {r['spread']:.4f} headroom {r['headroom']}")
    json.dump({"pairs": pairs, "models": m, "truth": mt, "rows": rows, "n_dev": int(dev.sum())}, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
