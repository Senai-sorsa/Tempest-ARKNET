"""T coupling between low bands and T 12-18 km through the model's history, DEV 2022-23, same cases. 'st' = station-mean residual taken out of the balloons (removes fixed site bias)."""
import sys, os; sys.path[:0] = [".", "scripts/global", os.path.dirname(os.path.abspath(__file__))]
from sounding_update import *
c = pd.read_csv(B + "dev_cases.csv"); k = c.year.isin([2022, 2023]).to_numpy(); g = np.unique(c.station.to_numpy()[k], return_inverse=True)[1]; y = bench("dev_truth", k); hi = J["T", "12-18"]; lo = [("T", "0-1"), ("T", "1-5"), ("T", "5-12")]
co = lambda a, b: (a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()); de = lambda a: a - (np.bincount(g, a) / np.bincount(g))[g]
for f in ["dev_clim", "t1_base", "t37_vortex_am", "t43_am_daily", "i5e_base", "i5f_ft", "ra78h_tz1k", "gx22c_s100", "gx22c", "gx22le_s100", "gxs_stkC_s100", "gxs_lr4nf_s100", "gxs_lr4nf4k_s100", "lr4nf4k_msw3a", "lr4nf4k_msw3a_lqm70s50_sshigh"]:
    if not os.path.exists(B + f + ".npz"): print(f, "missing"); continue
    x = bench(f, k); x = np.where(np.isfinite(x), x, np.nanmean(x, 1)[:, None]); m, d = x.mean(1), x.std(1, ddof=1) + 1e-3; e = (x - m[:, None]) / d[:, None]; t = (y - m) / d; o = []
    for a in lo:
        p, q = (np.nan_to_num(np.nanmean(t[:, j], 1)) for j in (J[a], hi)); o.append("%s members %+.2f balloons %+.2f st %+.2f" % (a[1], co(e[:, :, J[a]].mean(2), e[:, :, hi].mean(2)), co(p, q), co(de(p), de(q))))
    print(f"{f:32s}", " | ".join(o), flush=True)
