"""Can the station x season signal in the SPREAD (headroom.py, 0-1 km) be used? Empirical Bayes: per station and band, g = kernel mean (day of year, sd 30 days) of q = log|r| over b5 cases <= 2021,
minus the pooled mean, shrunk by n_eff / (n_eff + s2/t2), t2 = share of var(q) found by same-station pairs inside b5 (nothing fitted on DEV). Members: x' = mean + (x - mean) exp(shrunk g).
Also MEAN: the same for r (station x season shift, in member-sd units), and BOTH. Fair CRPS, station bootstrap, DEV 2022-23, known stations only.
RULE set first: worth a gate if a 0-1 km cell gains >= 1 % with CI < 0 on a, b and c and no cell loses > 0.3 % with CI > 0; else closed."""
from headroom import *
def fair(x, y): m = x.shape[1]; s = np.sort(x, 1); return np.where(np.isfinite(y), np.abs(x - y[:, None]).mean(1) - np.einsum("nml,m->nl", s, 2 * np.arange(1, m + 1) - m - 1.) / (m * (m - 1)), np.nan)
for r_ in ("abc" if __name__ == "__main__" else ""):
    cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
    a, b = meta(cf), meta(cd); sd = cd.station.to_numpy(); dy = np.abs(b["y"][:, None] - a["y"][None]); dy = np.minimum(dy, 365 - dy); w = np.exp(-.5 * (dy / 30) ** 2) * (b["st"][:, None] == a["st"][None])
    K = (a["st"][:, None] == a["st"][None]) & (np.abs(a["d"][:, None] - a["d"][None]) > 45); K &= (lambda q: np.minimum(q, 365 - q) <= 30)(np.abs(a["y"][:, None] - a["y"][None]))
    def eb(q):
        q = q - np.nanmean(q); rho = max(share(q[:, None], q[:, None], K, a["st"], a["st"], 2)[0] / 100, 0); ok = np.isfinite(q); W_ = w * ok; n = W_.sum(1); ne = n ** 2 / np.maximum((W_ ** 2).sum(1), 1e-9)
        return (W_ @ np.nan_to_num(q)) / np.maximum(n, 1e-9) * ne * rho / (1 + (ne - 1) * rho), rho
    for v in RE.V:
        m, s = X[v].mean(1, keepdims=True), X[v].std(1, ddof=1, keepdims=True); rf = (yf[v] - xf[v].mean(1)) / xf[v].std(1, ddof=1)
        for bn, j in BD.items():
            r = rf[:, j]; g, r1 = eb(np.nanmean(np.log(np.abs(r) + .05), 1)); d, r2 = eb(np.nanmean(r, 1)); x, y = X[v][..., j], Y[v][:, j]; F0 = np.nanmean(fair(x, y), 1); mm, ss = m[..., j], s[..., j]; e = np.exp(g)[:, None, None]; dd = d[:, None, None] * ss
            o = []
            for q in (mm + (x - mm) * e, x + dd, mm + dd + (x - mm) * e): p = 100 / np.nanmean(F0); o.append("%+.2f [%+.2f,%+.2f]" % tuple(p * k for k in EG.boot(np.nanmean(fair(q, y), 1) - F0, sd, np.random.default_rng(3))))
            print(r_, f"{v} {bn:9s} share q {100*r1:4.1f} % r {100*r2:4.1f} %  SCALE {o[0]:24s} MEAN {o[1]:24s} BOTH {o[2]}", flush=True)
