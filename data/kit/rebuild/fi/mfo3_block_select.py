"""0og MFO3 (2026-12-12): blocked version of the MFO2 winner's-curse check (fi/mfo2_split_select.py, unchanged). Random case
halves can flatter the pick when cases from one station or one month are correlated, so the halves here are whole BLOCKS:
  station  the 78 cases' stations split in half (all cases of a station on one side)
  month    the 12 calendar months of 2023 split 6 / 6 (all cases of a month on one side)
  lat      latitude bands (<-30, -30..0, 0..30, 30..60, >60) split at random, at least one band per side
Same candidates, same full stack and scores as MFO2; 2,000 splits per kind.
Rule (set before the run): for EACH kind, PASS when the A-pick out-of-half score is < 0 in >= 90 % of splits AND
mf2r_rec_ens2's half-B score is < 0 in >= 90 % of splits, and the optimism (out-of-half minus in-half, % points) is under 0.5 pt;
LEAN when the lowest share is in [75, 90) %; FAIL otherwise. Overall = the worst kind.
Read-only, CPU.   python -E fi/mfo3_block_select.py ROOT"""
import glob
import os
import sys

R = sys.argv[1]
sys.argv = [sys.argv[0], R]
sys.path[:0] = [os.path.join(R, "data", "kit", "rebuild")]
os.environ.setdefault("GX_TOP", "750")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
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
    cs = c.iloc[ii].reset_index(drop=True)
    keys = {"station": cs.station.to_numpy(str), "month": pd.to_datetime(cs.time_utc).dt.month.to_numpy(),
            "lat": np.digitize(cs.lat.to_numpy(float), [-30, 0, 30, 60])}
    worst = "PASS"
    for kind, key in keys.items():
        v = run_kind(kind, key, S, ref)
        worst = max(worst, v, key=["PASS", "LEAN", "FAIL"].index)
    print(f"\nRULE overall {worst} (worst of station / month / lat)")


def run_kind(kind, key, S, ref):
    ub = np.unique(key)
    rng = np.random.default_rng(2026)
    picks, outB, inA, recB = [], [], [], []
    for _ in range(2000):
        A = rng.permutation(ub)[: max(1, len(ub) // 2)]
        ra, rb = np.flatnonzero(np.isin(key, A)), np.flatnonzero(~np.isin(key, A))
        if len(ra) == 0 or len(rb) == 0:
            continue
        sa = {n: score(x, ref, ra) for n, x in S.items()}
        best = min(sa, key=sa.get)
        picks.append(best); inA.append(sa[best]); outB.append(score(S[best], ref, rb))
        if "mf2r_rec_ens2" in S:
            recB.append(score(S["mf2r_rec_ens2"], ref, rb))
    outB, inA, recB = np.array(outB), np.array(inA), np.array(recB)
    u, k = np.unique(picks, return_counts=True)
    print(f"\n[{kind}] {len(ub)} blocks, {len(outB)} splits; pick frequency on half A: "
          + ", ".join(f"{a} {b / len(picks):.0%}" for a, b in sorted(zip(u, k), key=lambda t: -t[1])[:6]))
    opt = float(np.mean(outB - inA))   # > 0 = the in-half score flatters the pick
    print(f"[{kind}] A-pick: in-half {inA.mean():+.2f} %, out-of-half {outB.mean():+.2f} % [{np.percentile(outB, 2.5):+.2f}, "
          f"{np.percentile(outB, 97.5):+.2f}]; optimism {opt:+.2f} pt; share out-of-half < 0: {np.mean(outB < 0):.1%}")
    print(f"[{kind}] mf2r_rec_ens2 on half B: {recB.mean():+.2f} % [{np.percentile(recB, 2.5):+.2f}, {np.percentile(recB, 97.5):+.2f}]; "
          f"share < 0: {np.mean(recB < 0):.1%}")
    lo = min(np.mean(outB < 0), np.mean(recB < 0))
    v = "PASS" if lo >= 0.9 and opt < 0.5 else "LEAN" if lo >= 0.75 else "FAIL"
    print(f"[{kind}] RULE {v}", flush=True)
    return v

if __name__ == "__main__":
    main()
