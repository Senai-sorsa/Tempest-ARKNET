"""rmse / spread, rmse and spread at every level >= 8 km, for several models on the same truth."""
from slope import *
for split, names in (("dev", ["t59p_balloon_wbank_t17s500", *sys.argv[1:], "gxs_lr4nf4k_s100", "gxs_lr4nf4k_s200", "gxs_lr4nf4k_s300"]), ("b5", ["b5_t59p_b5f", "b5_gxs_lr4nf4k_s100", "b5_gxs_lr4nf4k_s200"])):
    _, t = load(split, split + "_truth"); K = H >= 8000
    print(split, "H", H[K].astype(int))
    for n in names:
        try: _, m = load(split, n)
        except Exception as ex: print(n, repr(ex)[:80]); continue
        for v in V:
            e2 = (t[v] - m[v].mean(1)) ** 2; s2 = np.where(np.isfinite(e2), m[v].var(1, ddof=1) * 1.01, np.nan)
            e, s = np.sqrt(np.nanmean(e2, 0)), np.sqrt(np.nanmean(s2, 0))
            print(f"{n[:22]:22s} {v} ratio", np.round((e / s)[K], 2), "| rmse", np.round(e[K], 1), "| sd", np.round(s[K], 1), flush=True)
