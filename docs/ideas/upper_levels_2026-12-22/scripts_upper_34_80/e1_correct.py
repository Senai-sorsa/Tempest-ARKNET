"""Part 2, experiments E1-E6: correct F1a's T with a real instrument (SABER), then score on years and instruments not used.
Fit rows: SABER 2016-21 (ridge strength and blend weights chosen by fitting 2016-19 and scoring 2020-21).
Test rows, look only: DEV 2022-23 SABER, lidar (independent instrument), MLS.
Arms (all keep a Gaussian with a per-level sd factor refitted on 2020-21 with coefficients from 2016-19):
 net      shipped F1a v1, own sd                       netk    same mean, sd factor refitted on SABER
 bias     + latitude x season harmonics (30 terms)     tide    bias + local-time harmonics x latitude (24+12 h)
 student  tide + ridge on the net's own inputs and means (71 + 21 terms)
 analog   tide + mean residual of the 80 nearest past columns in the inputs
 clim     SABER climatology alone (harmonics + tide on T itself)       blend   per-level weight of tide and clim
PASS (set before the run): 36-70 km T CRPS lower than the net with the day-bootstrap CI below 0 on SABER DEV and on lidar DEV,
no 10 km band worse by more than 1 % on either. MLS is reported, not judged (known 3-5 K cold above 50 km).
BREAKTHROUGH: at least 5 % better on both. Density: hydrostatic ln rho error against SABER / MLS, same arms, plus
 direct   ridge straight on the ln rho residual (same terms as student)."""
from common import *
from common import ZO, load, predict, lnrho, crps_g, boot_ratio, bi, BANDS, np, uf
from numpy.polynomial import legendre as leg

BND = uf.load()


def terms(d, tide=True):
    x = np.sin(np.deg2rad(d["lat"].astype(float)))
    P = leg.legvander(x, 5)
    a = 2 * np.pi * d["doy"].astype(float) / 365.25
    S = np.stack([np.ones_like(a), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1)
    F = (P[:, :, None] * S[:, None]).reshape(len(x), -1)
    if tide:
        l = 2 * np.pi * d["lst"].astype(float) / 24
        L = np.stack([np.cos(l), np.sin(l), np.cos(2 * l), np.sin(2 * l)], 1)
        F = np.concatenate([F, (P[:, :5, None] * L[:, None]).reshape(len(x), -1)], 1)
    return F


class Ridge:
    def __init__(s, F, Y, lam):
        s.m, s.s = F.mean(0), F.std(0) + 1e-9
        A = (F - s.m) / s.s
        s.b0 = Y.mean(0)
        s.W = np.linalg.solve(A.T @ A + lam * len(F) * np.eye(A.shape[1]), A.T @ (Y - s.b0))

    def __call__(s, F):
        return s.b0 + (F - s.m) / s.s @ s.W


def prep(kind, a, b):
    d = load(kind, a, b)
    _, mu, sd = predict(d)
    d["mu"], d["sd"] = mu[:, 0], sd[:, 0]
    d["T34"], d["lp"] = d["X"][:, 0, uf.K34].astype(float), d["X"][:, 4, uf.K34].astype(float)
    if kind == "lidar":
        d["y"] = np.where((d["y"] > 150) & (d["y"] < 320), d["y"], np.nan)
    d["Fb"], d["Ft"] = terms(d, False), terms(d)
    Fi = uf.features(BND, dict(d, month=d["month"].astype(int), hour=d["hour"].astype(float)))
    Fi = np.clip((Fi - BND["fm"]) / BND["fs"], -5, 5)
    d["Fi"] = Fi
    d["Fs"] = np.concatenate([d["Ft"], Fi, (mu[:, 0] - 240) / 20], 1)
    d["r"] = d["lr"] - lnrho(d["T34"], d["lp"], d["mu"])
    d["ok"] = np.isfinite(d["y"]).all(1) & np.isfinite(d["lr"]).all(1)
    return d


def sel(d, m):
    return {k: v[m] for k, v in d.items()}


def pick(F, Fv, Y, Yv):
    best = min(((np.mean((Ridge(F, Y, l)(Fv) - Yv) ** 2), l) for l in (1e-3, 1e-2, 3e-2, 1e-1, 3e-1, 1.0)))
    return best[1]


def knn(tr, res, te, k=80):
    q = lambda d: np.concatenate([d["Fi"][:, :27] * 0.5, d["Fi"][:, -7:] * 1.5], 1).astype(np.float32)
    A, B = q(tr), q(te)
    o = np.empty((len(B), res.shape[1]))
    a2 = (A ** 2).sum(1)
    for i in range(0, len(B), 500):
        D = a2 - 2 * B[i:i + 500] @ A.T
        j = np.argpartition(D, k, 1)[:, :k]
        o[i:i + 500] = res[j].mean(1) * 0.8
    return o


def means(tr, te, lam):
    """every arm's mean on te, with coefficients from tr."""
    R = tr["y"] - tr["mu"]
    m = {"net": te["mu"], "netk": te["mu"]}
    m["bias"] = te["mu"] + Ridge(tr["Fb"], R, lam["b"])(te["Fb"])
    rt = Ridge(tr["Ft"], R, lam["t"])
    m["tide"] = te["mu"] + rt(te["Ft"])
    m["student"] = te["mu"] + Ridge(tr["Fs"], R, lam["s"])(te["Fs"])
    m["analog"] = m["tide"] + knn(tr, R - rt(tr["Ft"]), te)
    m["clim"] = Ridge(tr["Ft"], tr["y"], lam["c"])(te["Ft"])
    return m


if __name__ == "__main__":
    S = prep("saber", 2016, 2021)
    S = sel(S, S["ok"])
    a, b = sel(S, S["year"] <= 2019), sel(S, S["year"] >= 2020)
    Ra, Rb = a["y"] - a["mu"], b["y"] - b["mu"]
    lam = {"b": pick(a["Fb"], b["Fb"], Ra, Rb), "t": pick(a["Ft"], b["Ft"], Ra, Rb), "s": pick(a["Fs"], b["Fs"], Ra, Rb),
           "c": pick(a["Ft"], b["Ft"], a["y"], b["y"]), "r": pick(a["Fs"], b["Fs"], a["r"] * 100, b["r"] * 100)}
    print("fit rows", len(a["y"]), "choose rows", len(b["y"]), "ridge", lam)
    mb = means(a, b, lam)
    e1, e2 = b["y"] - mb["tide"], b["y"] - mb["clim"]
    w = np.clip(((e2 - e1) * e2).mean(0) / ((e2 - e1) ** 2).mean(0), 0, 1)
    print("blend weight of the net side by level", " ".join(f"{x:.2f}" for x in w))
    mb["blend"] = w * mb["tide"] + (1 - w) * mb["clim"]
    K = {}
    for n_, m in mb.items():
        s0 = np.broadcast_to(np.sqrt(((b["y"] - m) ** 2).mean(0)), m.shape) if n_ in ("clim",) else b["sd"]
        K[n_] = (np.sqrt((((b["y"] - m) / s0) ** 2).mean(0)), n_ == "clim", s0[0])
    K["net"] = (np.ones(21), False, None)
    print("sd factor netk ", " ".join(f"{x:.2f}" for x in K["netk"][0]))
    print("sd factor student", " ".join(f"{x:.2f}" for x in K["student"][0]))
    np.savez(os.path.join(HERE, "e1_fit.npz") if not os.path.exists(os.path.join(HERE, "e1_fit.npz")) else os.path.join(HERE, "e1_fit_again.npz"), k=K["student"][0], w=w)
    dr = Ridge(S["Fs"], S["r"] * 100, lam["r"])
    rs = np.sqrt((((b["r"] * 100) - Ridge(a["Fs"], a["r"] * 100, lam["r"])(b["Fs"])) ** 2).mean(0))
    rsa = {n_: np.sqrt((100 * (b["lr"] - lnrho(b["T34"], b["lp"], m)) ** 2 * 100).mean(0)) for n_, m in mb.items()}
    for kind in ("saber", "lidar", "mls"):
        t = prep(kind, 2022, 2023)
        m = means(S, t, lam)
        m["blend"] = w * m["tide"] + (1 - w) * m["clim"]
        c = {}
        for n_ in m:
            k, own, s0 = K[n_]
            c[n_] = crps_g(t["y"], m[n_], k * (s0 if own else t["sd"]))
        main = bi(36, 70)
        pp = lambda x, q: np.nanmean(np.where(np.isfinite(t["y"][:, q]), x[:, q], np.nan), 1)
        print(f"\n== DEV {kind} n {len(t['y'])}; net CRPS 36-70 km {np.nanmean(pp(c['net'], main)):.3f} K; change % against the net [CI], then bands 36-46 48-56 58-66 68-76")
        for n_ in m:
            if n_ == "net":
                continue
            print(f"  {n_:8s} T {'%6.2f [%6.2f, %6.2f]' % boot_ratio(pp(c[n_], main), pp(c['net'], main), t['day'])} |", " ".join("%6.2f" % boot_ratio(pp(c[n_], bi(*B)), pp(c["net"], bi(*B)), t["day"])[0] for B in BANDS),
                  "| bias", " ".join("%5.2f" % np.nanmean((m[n_] - t["y"])[:, bi(*B)]) for B in BANDS))
        if kind != "lidar":
            base = None
            for n_ in ["netk"] + [x for x in m if x not in ("net", "netk")] + ["direct"]:
                if n_ == "direct":
                    lr = lnrho(t["T34"], t["lp"], t["mu"]) + dr(t["Fs"]) / 100
                    q = crps_g(100 * t["lr"], 100 * lr, rs)
                else:
                    lr = lnrho(t["T34"], t["lp"], m[n_])
                    q = crps_g(100 * t["lr"], 100 * lr, rsa[n_])
                q = np.where(np.isfinite(t["lr"]), q, np.nan)
                if base is None:
                    base = q
                    print("  density CRPS % of the net (sd refitted), bands:", " ".join("%.2f" % np.nanmean(q[:, bi(*B)]) for B in BANDS))
                else:
                    print(f"  {n_:8s} rho {'%6.2f [%6.2f, %6.2f]' % boot_ratio(np.nanmean(q, 1), np.nanmean(base, 1), t['day'])} |", " ".join("%6.2f" % (100 * np.nanmean(q[:, bi(*B)]) / np.nanmean(base[:, bi(*B)]) - 100) for B in BANDS), "| bias %", " ".join("%5.2f" % np.nanmean(100 * (lr - t["lr"])[:, bi(*B)]) for B in BANDS))
