"""V3 s1.51 seed mixture: pool the members of two seed models into one ensemble (same M, alternate members from each,
so every trained member block of both seeds stays represented) and score on DEV 2022-23 against each seed alone.
Usage (repo root): python scripts/global/v3_seed_mix.py A B [--test]   (data/kit/rebuild/<name>.npz from rebuild_bench model)
Cells: u, v, T CRPS in the 4 EG bands; cov90 = share of truth inside the members' 5-95 % range.
Rule (s1.51): every-band mean CRPS of the mixture with station-block CI below 0 on the primary cells vs both seeds,
cov90 not worse, no cell worse by more than 0.5 %."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np


def mix(a, b):
    """(n, M, L) x2 -> (n, M, L): even members from a, odd from b."""
    assert a.shape == b.shape
    out = a.copy(); out[:, 1::2] = b[:, 1::2]
    return out


def cov90(e, y):
    lo, hi = np.nanpercentile(e, 5, 1), np.nanpercentile(e, 95, 1)
    ok = np.isfinite(y) & np.isfinite(lo)
    return float(((y >= lo) & (y <= hi))[ok].mean())


def selftest():
    a = np.zeros((2, 4, 3)); b = np.ones((2, 4, 3))
    m = mix(a, b)
    assert (m[:, 0::2] == 0).all() and (m[:, 1::2] == 1).all()
    e = np.linspace(0, 1, 101)[None, :, None].repeat(2, 0)
    assert abs(cov90(e, np.array([[0.5], [0.99]])) - 0.5) < 1e-12
    print("v3_seed_mix selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 3:
        return
    import rebuild_bench as RB, earthgram_global as EG
    A, B = sys.argv[1:3]
    H = EG.heights()
    c, y, _, _ = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]
    ea, eb = RB.load_model(A, c), RB.load_model(B, c)
    rng = np.random.default_rng(5)
    worst, wins = {A: 0.0, B: 0.0}, {A: 0, B: 0}
    print(f"seed mixture {A} + {B} on DEV 2022-23, n = {dev.sum()}")
    for v in EG.VARS:
        yv = y[v][dev]; xa, xb = ea[v][dev], eb[v][dev]; xm = mix(xa, xb)
        ca, cb, cm = EG.crps(xa, yv), EG.crps(xb, yv), EG.crps(xm, yv)
        print(f"  cov90 {v}: mix {cov90(xm, yv):.3f}  {A} {cov90(xa, yv):.3f}  {B} {cov90(xb, yv):.3f}")
        for name, lo, hi in EG.BANDS:
            j = (H >= lo) & (H < hi)
            m_, a_, b_ = (np.nanmean(x[:, j], 1) for x in (cm, ca, cb))
            line = f"  crps {v} {name:8s} mix {np.nanmean(m_):.4f}"
            for k, s in ((A, a_), (B, b_)):
                mu, l, h = EG.boot(m_ - s, st, rng)
                rel = mu / np.nanmean(s)
                worst[k] = max(worst[k], rel); wins[k] += h < 0
                line += f" | vs {k} {rel:+.2%} [{l / np.nanmean(s):+.2%}, {h / np.nanmean(s):+.2%}]"
            print(line)
    for k in (A, B):
        print(f"RESULT vs {k}: cells with CI below 0 {wins[k]}/12, worst cell {worst[k]:+.2%}")


if __name__ == "__main__":
    main()
