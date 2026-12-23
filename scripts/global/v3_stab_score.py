"""V3 s1.44 (2026-12-18): static-stability metrics of raw bench models vs truth on DEV 2022-23: share of theta-decreasing
layers by band, layer Ri < 0.25 share (1.5-16 km) and the inversion share (v3_gap_table.metrics).
Usage: PYTHONPATH=. python scripts/global/v3_stab_score.py NAME [NAME ...]   (--test: self-check only)."""
import sys

import numpy as np

sys.path[:0] = ["scripts/global"]
from v3_bl_score import p_hydro                  # noqa: E402
from v3_gap_table import metrics, ri_share       # noqa: E402

BANDS = [(0, 1500), (1500, 5000), (5000, 12000), (12000, 16000), (1500, 16000)]


def unstable(z, T):
    """(..., L) -> {band: share of finite layers with theta[k+1] <= theta[k]} (layer by mid-height)."""
    d = np.diff(T * (1e5 / p_hydro(z, T)) ** 0.2857, axis=-1)
    zm = 0.5 * (z[1:] + z[:-1])
    out = {}
    for lo, hi in BANDS:
        x = d[..., (zm >= lo) & (zm < hi)]
        x = x[np.isfinite(x)]
        out[f"{lo / 1e3:g}-{hi / 1e3:g}km"] = float((x <= 0).mean()) if x.size else float("nan")
    return out


def selftest():
    z = np.array([10.0, 1000, 2000, 3000, 6000])
    T = 290.0 - 0.0065 * z
    assert all(v == 0 or np.isnan(v) for v in unstable(z, T[None]).values())
    T[3] = T[2] - 20.0                                              # 2-3 km superadiabatic
    s = unstable(z, T[None])
    assert abs(s["1.5-5km"] - 1 / 3) < 1e-12 and s["0-1.5km"] == 0
    print("v3_stab_score selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import rebuild_bench as RB, earthgram_global as EG
    H = EG.heights()
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy()
    rows = [("truth", {k: y[k][dev] for k in EG.VARS})] + [(n, {k: x[dev] for k, x in RB.load_model(n, c).items()}) for n in sys.argv[1:]]
    for name, e in rows:
        u = unstable(H, e["T"])
        m = metrics(H, e["T"], e["u"], e["v"])
        print(f"{name:14s} " + "  ".join(f"{k} {v:.4f}" for k, v in u.items())
              + f"  Ri<0.25 {ri_share(H, e['T'], e['u'], e['v']):.4f}  inv {m['inv']:.3f}")


if __name__ == "__main__":
    main()
