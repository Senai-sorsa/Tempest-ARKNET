"""TR5 (final investigation, 2026-12-12): TR2 showed the V3 k / CM1c fit is partly region-specific (LORO costs 0.5-1.2 pt).
Would a REGION-RESOLVED fit (V3 k and CM1c w fit on region R's B5 2021 stations only, applied to R) beat the pooled fit?
That is the form a global G setup could use, since IGRA stations cover every region. Read-only, CPU, DEV 2022-23 scores,
fits on B5 2021 only.
RULE (set before running): region-resolved fit PASSES if, on this seed, across all 4 regions x all metrics, 0 cells are worse
than the pooled fit by > 0.3 pt of base with CI > 0, and >= 3 cells are better by >= 0.3 pt with CI < 0. Adopted as a G-setup
candidate only if both seeds (s100, s200) PASS; otherwise the pooled fit stays, and the lesson is: the fit set must cover all regions.
    python -E data/kit/rebuild/fi/tr5_region_fit.py [G]"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "data", "kit", "rebuild", "fi")]
import tr1_region as T
from tr1_region import EG, RB, RE


def main():
    G = sys.argv[1] if len(sys.argv) > 1 else "gx22k_tfade3_s100"
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st, rg = c.station.to_numpy(), T.region(c.lat.to_numpy())
    a, b = T.arm(G, c, cl, keep=None), T.arm(G, c, cl)
    assert all(np.array_equal(a[0][v], b[0][v], equal_nan=True) for v in T.V); print("selfcheck ok (keep=None == pooled)")
    cands = {"base": RB.load_model("ra78h_tz1k", c), "full": T.full(G, c, cl)[0]}
    for R in T.AREA:
        cands[f"in_{R}"], w = T.full(G, c, cl, keep=R); print(f"  in-region {R}: CM1c joint w {w:.2f}")
    sc = {k: RE.scores(e, y, dev) for k, e in cands.items()}
    s_dev, r_dev = st[dev], rg[dev]; rng = np.random.default_rng(5)
    worse, better = [], []
    print(f"\n### TR5  G = {G}: in-region fit minus pooled fit (% of base; [95 % station-bootstrap CI])")
    for R in T.AREA:
        k = r_dev == R; print(f"\n== {R}: {k.sum()} cases, {len(np.unique(s_dev[k]))} stations")
        for met in sc["base"]:
            b0 = np.nanmean(sc["base"][met][k])
            m, lo, hi = EG.boot(sc[f"in_{R}"][met][k] - sc["full"][met][k], s_dev[k], rng); m, lo, hi = m / b0, lo / b0, hi / b0
            fl = ""
            if m > 0.003 and lo > 0:
                worse.append(f"{R} {met} {m:+.2%}"); fl = " WORSE"
            if m <= -0.003 and hi < 0:
                better.append(f"{R} {met} {m:+.2%}"); fl = " better"
            print(f"  {met:22s} {m:+.2%} [{lo:+.2%},{hi:+.2%}]{fl}")
    ok = not worse and len(better) >= 3
    print(f"\nworse: {worse or 'none'}\nbetter: {better or 'none'}\nTR5 RULE {'PASS' if ok else 'FAIL'} (this seed)")


if __name__ == "__main__":
    main()
