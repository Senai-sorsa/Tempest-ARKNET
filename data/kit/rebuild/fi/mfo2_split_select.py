"""0oe MFO2 (2026-12-12): winner's-curse check of the block C pick. Every Mode F variant net that was judged in the final stack
(data/kit/rebuild/final_combo/mf_*.npz, the fresh-seed mfo1_* files excluded) is put through the same full stack as
stack_modef.py (GX_TOP 750, same normals, same layers) on RK2 2023 (78 cases x 3 leads). Score per variant = mean over the
36 lead x var x band cells of % fair CRPS vs the shipped net. Then, over 2,000 random splits of the 78 CASES into halves
A / B: pick the best variant on A, read its score on B. Optimism = mean(A - B) of the picked score.
Rule (set before the run):
  PASS  the out-of-half score of the A-pick is < 0 (better than shipped) in >= 90 % of splits, AND mf2r_rec_ens2's own
        B-half score is < 0 in >= 90 % of splits.
  LEAN  either share in [75, 90) %.
  FAIL  otherwise: the pick's edge is mostly selection.
Read-only, CPU.   python -E fi/mfo2_split_select.py ROOT"""
import glob
import os
import sys

R = sys.argv[1]
sys.argv = [sys.argv[0], R]
sys.path[:0] = [os.path.join(R, "data", "kit", "rebuild")]
os.environ.setdefault("GX_TOP", "750")
import numpy as np  # noqa: E402
import stack_modef as SM  # noqa: E402  (chdirs to ROOT)

F = SM.K + "final_combo/"


def cell_scores(path, ctx):
    fg = np.load(path)
    if not (np.array_equal(fg["idx"], ctx["idx"]) and np.array_equal(fg["lead"], ctx["lead"]) and np.allclose(fg["fc"], ctx["fc"])):
        return None
    mu0 = fg["fc"] + fg["mu"] + ctx["b"][None]
    sd0 = np.sqrt(fg["sd"] ** 2 + ctx["rep"][None] ** 2)
    d = SM.build(mu0, sd0, ctx["z"], ctx["lead"], ctx["clm"], SM.LAYERS, ctx["s"], ctx["tp"])
    out = np.full((len(ctx["idx"]), 36), np.nan)   # per case-lead row, per cell (only that row's lead is filled)
    j = 0
    for L in (24, 120, 240):
        sel = ctx["lead"] == L
        for v in SM.V:
            sc = np.where(np.isfinite(ctx["yy"][v]), SM.crps_fair(d[v], np.nan_to_num(ctx["yy"][v])), np.nan)
            for lo, hi in SM.BANDS.values():
                k = (SM.H >= lo) & (SM.H < hi)
                out[sel, j] = np.nanmean(sc[sel][:, k], 1)
                j += 1
    return out


def score(var, ref, rows):
    """% change vs ref, mean over the 36 cells, on the given case-lead rows."""
    p, q = var[rows], ref[rows]
    ok = np.isfinite(p) & np.isfinite(q)
    return float(np.mean([100 * (p[ok[:, c], c].mean() / q[ok[:, c], c].mean() - 1) for c in range(36)]))


def selftest():
    r = np.random.default_rng(0)
    ref = np.abs(r.normal(size=(30, 36))) + 1
    assert abs(score(ref, ref, np.arange(30))) < 1e-12 and abs(score(ref * 0.9, ref, np.arange(30)) + 10) < 1e-9
    print("selftest ok")


def main():
    selftest()
    fg = np.load(F + "mf_shipped.npz")
    c, y, _, cl = SM.RB.load()
    ii = fg["idx"].astype(int)
    lead = fg["lead"].astype(float)
    assert set(c.year.to_numpy()[ii]) == {2023}
    pz = np.load(SM.K + "rk2/br10e_params.npz")
    ctx = dict(idx=fg["idx"], lead=lead, fc=fg["fc"], s=SM.s150(), tp={"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]},
               rep=np.load(SM.K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1),
               b=np.load(SM.K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1),
               z=np.random.default_rng(11).standard_normal((len(ii), 100, fg["mu"].shape[1])),
               clm={v: cl[v][ii] for v in SM.V}, yy={v: y[v][ii] for v in SM.V})
    ref = cell_scores(F + "mf_shipped.npz", ctx)
    names = sorted(os.path.basename(f)[3:-4] for f in glob.glob(F + "mf_*.npz"))
    names = [n for n in names if n != "shipped" and not n.startswith("mfo1_")]
    S = {}
    for n in names:
        x = cell_scores(F + f"mf_{n}.npz", ctx)
        if x is None:
            print(f"  {n}: other rows, skipped")
            continue
        S[n] = x
        print(f"  {n:28s} all 78 cases: {score(x, ref, np.arange(len(ii))):+.2f} % (mean of 36 cells vs shipped)", flush=True)
    case = ii
    uc = np.unique(case)
    rng = np.random.default_rng(2026)
    picks, outB, inA, recB = [], [], [], []
    for _ in range(2000):
        A = rng.permutation(uc)[: len(uc) // 2]
        ra, rb = np.flatnonzero(np.isin(case, A)), np.flatnonzero(~np.isin(case, A))
        sa = {n: score(x, ref, ra) for n, x in S.items()}
        best = min(sa, key=sa.get)
        picks.append(best); inA.append(sa[best]); outB.append(score(S[best], ref, rb))
        if "mf2r_rec_ens2" in S:
            recB.append(score(S["mf2r_rec_ens2"], ref, rb))
    outB, inA, recB = np.array(outB), np.array(inA), np.array(recB)
    u, k = np.unique(picks, return_counts=True)
    print("\npick frequency on half A: " + ", ".join(f"{a} {b / len(picks):.0%}" for a, b in sorted(zip(u, k), key=lambda t: -t[1])[:8]))
    print(f"A-pick score: in-half {inA.mean():+.2f} %, out-of-half {outB.mean():+.2f} % [{np.percentile(outB, 2.5):+.2f}, {np.percentile(outB, 97.5):+.2f}]; "
          f"optimism {np.mean(inA - outB):+.2f} pt; share out-of-half < 0: {np.mean(outB < 0):.1%}")
    if len(recB):
        print(f"mf2r_rec_ens2 on half B: {recB.mean():+.2f} % [{np.percentile(recB, 2.5):+.2f}, {np.percentile(recB, 97.5):+.2f}]; share < 0: {np.mean(recB < 0):.1%}")
    a, b = np.mean(outB < 0), (np.mean(recB < 0) if len(recB) else 0.0)
    v = "PASS" if min(a, b) >= 0.9 else "LEAN" if min(a, b) >= 0.75 else "FAIL"
    print(f"RULE {v} (A-pick out-of-half better share {a:.1%}, rec_ens2 half-B better share {b:.1%})")


if __name__ == "__main__":
    main()
