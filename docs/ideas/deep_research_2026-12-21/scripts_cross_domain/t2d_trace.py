"""Where does the step mismatch enter? Training balloons (<=2021, same months mix), DEV truth, init model, other nu, full stack."""
from common import *
INIT = [os.path.basename(p)[:-4] for p in __import__("glob").glob(os.path.join(KIT, "*i5e*.npz")) if not os.path.basename(p).startswith(("b5","sel"))][:2]; print("init files", INIT)
np.set_printoptions(linewidth=230, precision=2, suppress=True)
S = [0, 5, 10, 15, 20, 25, 28, 30, 33, 36, 37, 38, 39, 40, 41, 42]; print("step base", H[S].astype(int))
ct, y0 = bench("dev_truth"); o = {k: i for i, k in enumerate(ct)}; c0, _ = bench("gxs_lr4nf4k_s100"); ix = np.array([o[k] for k in c0])
def line(t, d):   # d: (n, 43) deviations; robust scale = MAD
    a = np.abs(d); print(f"  {t:34s} med|d|", np.median(a, 0)[S], " rms/med", (np.sqrt((d**2).mean(0)) / np.median(a, 0))[S])
def rough(d): r = np.log((d**2).mean(-1)); return r
for v in "uvT":
    print("==", v); y = y0[v][ix]; ok = np.isfinite(y).all(1); dy = np.diff(y[ok], axis=-1)
    line("truth raw step", dy)
    for n in ["gxs_lr4nf4k_s100", "gxs_lr4nf4knu8_s100", "gxs_lr4nf4knu3_s100", "lr4nf4k_msw3a_lqm70s50_sshigh_uv"] + INIT:
        try: c, x = bench(n)
        except Exception as e: print(n, repr(e)[:80]); continue
        if len(c) != len(c0) or (c != c0).any(): print("  other cases", n); continue
        d = np.diff(x[v][ok], axis=-1); line(n + " raw step", d[:, 0]); dev = d - d.mean(1, keepdims=True); e = dy - d.mean(1)
        lo, hi = slice(8, 29), slice(29, 43)   # 1-11 km, 11-18 km
        for t, q in (("1-11", lo), ("11-18", hi)):
            m, tr = rough(dev[..., q]), rough(e[:, q]); print(f"      {t} km: truth rank of roughness {(tr[:, None] > m).mean():.3f}  within-case sd of log roughness {m.std(1).mean():.2f}; truth residual sd {(tr - m.mean(1)).std():.2f}")
