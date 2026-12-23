"""Where does the 12-18 km spread hole enter? rmse/spread per level on DEV 2022-23 (look only)."""
from slope import *
_, t = load("dev", "dev_truth"); K = (H >= 10000)
print("H", (H[K] / 1000).tolist())
for n in sys.argv[1:]:
    try: _, m = load("dev", n)
    except Exception as ex: print(n, repr(ex)[:80]); continue
    for v in V:
        e2 = (t[v] - m[v].mean(1)) ** 2; s2 = np.where(np.isfinite(e2), m[v].var(1, ddof=1) * 1.01, np.nan)
        print(f"{n[:24]:24s} {v}", " ".join(f"{x:.2f}" for x in np.sqrt(np.nanmean(e2, 0) / np.nanmean(s2, 0))[K]), f"| mean rmse {np.sqrt(np.nanmean(e2, 0))[K].mean():.3f}", flush=True)
