"""Coherence step 4 (Plan B, 2026-12-11), cheap vertical check: does the generator's own vertical structure (raw GX22k members, no
balloon members, no mean shrink: nothing reorders or swaps whole profiles) tie the shipped stack (GX22k + RV1 V3 + CM1c)?
DEV 2022-23, seeds 100 and 200 (the D1 seed and its check seed). Read-only, CPU; the shipped stack has no Schaake step, so "no
shuffle" = drop the two post-steps that bring station balloon structure (V3 shrink, CM1c whole-launch members).

Cells judged: shear CRPS (ushear_0_1, vshear_0_1), variogram (vario u / v / T), tw speed tails (tw spd>q90 per band) and a
0-1 km bulk-shear tail added here (tw shr>q90 0-1: |wind(1 km) - wind(10 m)|, station q90 threshold, same chaining as tails()).
PASS (tie, set before the run): every judged cell within +-0.3 pt of the stack, or its CI covers 0, on both seeds.
If it ties, the network's own vertical structure is enough; if not, the shear tail is written up as a calibration item
(MODEF_IDEAS F3 Student-t head; I12 / I12b).

  python -W ignore data/kit/rebuild/coh_step4_raw.py > data/kit/rebuild/coh_step4_raw.log
"""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import stack_cm1c as SC

J1 = int(np.argmin(abs(RE.H - 1000)))


def shear_tail(x, y, sel, st, q=0.9):
    xs = np.hypot(x["u"][sel][..., J1] - x["u"][sel][..., 0], x["v"][sel][..., J1] - x["v"][sel][..., 0])
    ys = np.hypot(y["u"][sel][:, J1] - y["u"][sel][:, 0], y["v"][sel][:, J1] - y["v"][sel][:, 0])
    thr = np.full(ys.shape, np.nan); s_ = st[sel]
    for k in np.unique(s_):
        m = s_ == k; thr[m] = np.nanquantile(ys[m], q)
    return EG.crps(np.maximum(xs, thr[:, None])[..., None], np.maximum(ys, thr)[:, None])[:, 0]


def judged(met):
    return met in ("ushear_0_1", "vshear_0_1") or met.startswith("vario") or met.startswith("tw spd>q90")


def main():
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy(); ok_all = True
    t = np.hypot(*np.random.default_rng(0).normal(size=(2, 7)))   # self-check: an ensemble equal to the truth scores 0
    assert np.allclose(EG.crps(np.repeat(t[:, None, None], 12, 1), t[:, None])[:, 0], 0)
    for G in ("gx22k_tfade3_s100", "gx22k_tfade3_s200"):
        cands = {"stack": SC.with_cm1c(G, c, cl), "raw": RB.load_model(G, c)}
        RE.report(f"coh step 4: raw {G} vs shipped stack, DEV 2022-23", cands, y, dev, st, base="stack", tw=True)
        rng = np.random.default_rng(3); fails = []
        sc = {k: {**RE.scores(e, y, dev), **RE.tails(e, y, dev, st), "tw shr>q90 0-1": shear_tail(e, y, dev, st)} for k, e in cands.items()}
        for met in sc["stack"]:
            if not (judged(met) or met == "tw shr>q90 0-1"):
                continue
            b0 = np.nanmean(sc["stack"][met]); m, lo, hi = EG.boot(sc["raw"][met] - sc["stack"][met], st[dev], rng)
            tie = abs(m / b0) <= 0.003 or lo <= 0 <= hi
            print(f"  {met:>18s}  raw vs stack {m / b0:+.2%}  CI [{lo / b0:+.2%}, {hi / b0:+.2%}]  {'tie' if tie else 'NOT tie'}")
            if not tie:
                fails.append(met)
        print(f"{G}: {'TIE' if not fails else 'NO TIE: ' + ', '.join(fails)}", flush=True)
        ok_all &= not fails
    print(f"verdict (both seeds): {'PASS (tie)' if ok_all else 'FAIL (no tie)'}")


if __name__ == "__main__":
    main()
