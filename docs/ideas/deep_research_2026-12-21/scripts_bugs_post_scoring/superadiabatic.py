"""CPU diagnostic: share of layers steeper than 10.5 K/km per layer, members vs sonde, DEV 2022-23. Nothing fitted or written."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd, earthgram_global as EG, rebuild_bench as RB
H = EG.heights(); c = pd.read_csv(RB.CASES); dv = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()); K = RB.OUT
T = lambda f: np.load(os.path.join(K, f + ".npz"))["T"][dv].astype(np.float32)
y = T("dev_truth"); g = lambda a: (a[..., :-1] - a[..., 1:]) / np.diff(H) * 1000
A = {n: g(T(n)) for n in ("gxs_lr4nf4k_s100", "lr4nf4k_msw3a", "lr4nf4k_msw3a_lqm70s50_sshigh_uv")}; gy = g(y)
print("layer(m)      sonde  " + "  ".join(n[-12:] for n in A) + "   sd(lapse) sonde / member (K/km)")
for l in range(len(H) - 1):
    if H[l + 1] <= 3000 or l % 6 == 0:
        ok = np.isfinite(gy[:, l]); print(f"{H[l]:6.0f}-{H[l+1]:6.0f} {np.mean(gy[ok, l] > 10.5):.3f}  " + "  ".join(f"{np.mean(a[ok][..., l] > 10.5):12.3f}" for a in A.values()) + f"   {np.nanstd(gy[:, l]):.2f} / {A['gxs_lr4nf4k_s100'][ok][..., l].std():.2f}")
