"""CMP Mode F (forecast mode) comparison on the RK2 2023 DEV case-leads (234 = 78 cases x 24 / 120 / 240 h), read-only, CPU.
Arms (all from saved files, nothing fitted):
  V2      models/global/modeF_v2 net (final_combo/mf_mf2r_rec_ens2) + rep_bias, sd (+) rep_sd + s150 / T10e / GX1 (the shipped stack)
  V2base  same net, base only (no layers)
  V1      shipped v1 net (final_combo/mf_shipped) + rep_bias / rep_sd (the V1 ship: base only)
  V1full  v1 net + the V2 layers (layers vs net ablation)
  GFS     GFS deterministic + rep_bias, sd = rep_sd only (what the net adds over "NWP + representativeness")
  UFm/UFn Earth-GRAM 2026 UseForecast = GFS mean, MERRA-2 / NCEP mode (rk2/gram26_uf, cmp/gram26n_uf)
  G26m    Earth-GRAM 2026 climate, MERRA-2 (dev_gram26m); G26n NCEP (cmp/cmp_gram26n, mapped by case) if it exists
  clim    station balloons 1991-2020 (dev_clim)
  V2net / V1net  the bundles as GlobalForecast serves them (api.FORECAST_BUNDLE): fc + mu + sd z, no rep_bias / rep_sd, no layers
--year 2024 (opt-in): nets from data/kit/cmp/mf_fc_2024.npz (cmp_modef_fc.py), GRAM-UF from cmp/gram26{m|n}_uf_2024.npz.
Layers / normals as data/kit/rebuild/stack_modef.py (same rng 11 draws in every model arm). GRAM is reported as ratios only.
--posthoc (opt-in): adds V2g24 (V2 with layers off at 24 h) and V2rsd (served net + rep_sd only); default arms unchanged.
  python scripts/global/cmp_modef.py ROOT [--base UFm] [--year 2023|2024] [--posthoc]"""
import os, sys
R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [R, os.path.join(R, "scripts", "global"), os.path.join(R, "data", "kit", "rebuild")]
import numpy as np
import stack_modef as SM           # build / s150 / router, as in the 0if stack gate
import rebuild_bench as RB
K = "data/kit/rebuild/"; H = SM.H; V = SM.V
BANDS = {**SM.BANDS, "all": (0, 18001)}
BASE = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "UFm"
YEAR = int(sys.argv[sys.argv.index("--year") + 1]) if "--year" in sys.argv else 2023
assert YEAR in (2023, 2024), YEAR


def fair_crps(x, y):
    """x (n, M, L), y (n, L) -> (n, L) fair CRPS, NaN where y is missing or any member is (as rk2_score, plus the NaN guard)."""
    m = x.shape[1]
    a = np.mean(np.abs(x - y[:, None]), 1)
    xs = np.sort(x, 1); k = np.arange(1, m + 1)[None, :, None]
    out = a - np.sum((2 * k - m - 1) * xs, 1) / (m * (m - 1))
    return np.where(np.isfinite(y) & np.isfinite(x).all(1), out, np.nan)


def selfcheck():
    r = np.random.default_rng(0); x = r.standard_normal((3, 400, 2)); y = np.zeros((3, 2))
    pair = np.mean(np.abs(x[:, :, None] - x[:, None]), (1, 2)) * 400 / 399
    assert np.allclose(fair_crps(x, y), np.mean(np.abs(x - y[:, None]), 1) - 0.5 * pair)
    y[0, 0] = np.nan; x[1, 5, 1] = np.nan; c = fair_crps(x, y)
    assert np.isnan(c[0, 0]) and np.isnan(c[1, 1]) and np.isfinite(c[2]).all()
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    if YEAR == 2023:
        f2 = dict(np.load(K + "final_combo/mf_mf2r_rec_ens2.npz")); f1 = dict(np.load(K + "final_combo/mf_shipped.npz"))
    else:
        z_ = np.load(f"data/kit/cmp/mf_fc_{YEAR}.npz"); com = {k: z_[k] for k in ("idx", "lead", "fc")}
        f1 = dict(com, mu=z_["mu1"], sd=z_["sd1"]); f2 = dict(com, mu=z_["mu2"], sd=z_["sd2"])
    ii = f2["idx"].astype(int); lead = f2["lead"].astype(float); n = len(ii)
    assert np.array_equal(f1["idx"], f2["idx"]) and np.array_equal(f1["lead"], f2["lead"]) and np.allclose(f1["fc"], f2["fc"])
    assert set(c.year.to_numpy()[ii]) == {YEAR}
    rep = np.load(K + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1)
    rb = np.load(K + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
    pz = np.load(K + "rk2/br10e_params.npz"); assert np.allclose(pz["heights"], H)
    tp = {"c": pz["A_Tonly_c"], "d": pz["A_Tonly_d"]}; s = SM.s150()
    z = np.random.default_rng(11).standard_normal((n, 100, f2["mu"].shape[1]))
    clm = {v: cl[v][ii] for v in V}; yy = {v: y[v][ii] for v in V}
    ms = lambda f: (f["fc"] + f["mu"] + rb[None], np.sqrt(f["sd"] ** 2 + rep[None] ** 2))
    arms = {"V2": SM.build(*ms(f2), z, lead, clm, SM.LAYERS, s, tp), "V2base": SM.build(*ms(f2), z, lead, clm, (), s, tp),
            "V1": SM.build(*ms(f1), z, lead, clm, (), s, tp), "V1full": SM.build(*ms(f1), z, lead, clm, SM.LAYERS, s, tp),
            "V2net": SM.build(f2["fc"] + f2["mu"], f2["sd"], z, lead, clm, (), s, tp), "V1net": SM.build(f1["fc"] + f1["mu"], f1["sd"], z, lead, clm, (), s, tp),
            "GFS": SM.build(f2["fc"] + rb[None], np.broadcast_to(rep[None], f2["fc"].shape), z, lead, clm, (), s, tp), "clim": clm}
    if "--posthoc" in sys.argv:   # post hoc (opt-in, labelled so in the log): candidate fixes found in the first CMP run
        g24 = (lead == 24)[:, None, None]
        arms["V2g24"] = {v: np.where(g24, arms["V2base"][v], arms["V2"][v]) for v in V}          # layers off at 24 h only
        arms["V2rsd"] = SM.build(f2["fc"] + f2["mu"], np.sqrt(f2["sd"] ** 2 + rep[None] ** 2), z, lead, clm, (), s, tp)  # served + rep_sd only
        print("POST HOC arms: V2g24 (V2, layers off at 24 h), V2rsd (served net + rep_sd, no rep_bias, no layers)")
    key = {(int(i), int(l)): j for j, (i, l) in enumerate(zip(ii, lead))}
    for name, f in ((("UFm", K + "rk2/gram26_uf.npz"), ("UFn", "data/kit/cmp/gram26n_uf.npz")) if YEAR == 2023 else
                    (("UFm", f"data/kit/cmp/gram26m_uf_{YEAR}.npz"), ("UFn", f"data/kit/cmp/gram26n_uf_{YEAR}.npz"))):
        if os.path.exists(f):
            g = np.load(f); gk = {(int(i), int(l)): j for j, (i, l) in enumerate(zip(g["idx"], g["lead"]))}
            assert set(gk) == set(key), f"{f}: case-leads differ"
            o = np.array([gk[k] for k in zip(ii.tolist(), lead.astype(int).tolist())]); arms[name] = {v: g[v][o].astype(float) for v in V}
    if YEAR == 2023:
        g = np.load(K + "dev_gram26m.npz"); assert (g["case"][ii] == c.case.to_numpy()[ii]).all(); arms["G26m"] = {v: g[v][ii].astype(float) for v in V}
    for name, f in (("G26m", "data/kit/cmp/cmp_gram26m.npz"), ("G26n", "data/kit/cmp/cmp_gram26n.npz")):
        if name not in arms and os.path.exists(f):
            g = np.load(f); pos = {k: j for j, k in enumerate(g["case"].astype(str))}
            o = np.array([pos[k] for k in c.case.to_numpy(str)[ii]]); arms[name] = {v: g[v][o].astype(float) for v in V}
    assert BASE in arms, f"base {BASE} not loaded"
    print(f"case-leads {n}, leads {sorted(set(lead.astype(int)))}, arms {list(arms)}, base {BASE}")
    sc = {a: {v: fair_crps(d[v], yy[v]) for v in V} for a, d in arms.items()}
    boot = [np.random.default_rng(5 + j).integers(0, n, n) for j in range(400)]

    def ratio(a, sel, v, bn):
        k = (H >= BANDS[bn][0]) & (H < BANDS[bn][1])
        ok = sel & np.all([np.isfinite(sc[x][v][:, k]).any(1) for x in arms], 0)
        p, q = np.nanmean(sc[a][v][:, k], 1), np.nanmean(sc[BASE][v][:, k], 1)
        est = 100 * (p[ok].mean() / q[ok].mean() - 1)
        bs = [100 * (p[j][ok[j]].mean() / q[j][ok[j]].mean() - 1) for j in boot]
        lo, hi = np.percentile(bs, [2.5, 97.5])
        return f"{est:+6.1f}{'*' if hi < 0 else '!' if lo > 0 else ' '}"

    print(f"\n== fair CRPS % vs {BASE} (* CI < 0 better, ! CI > 0 worse; 400 case-lead bootstraps)")
    for L in (None, 24, 120, 240):
        sel = np.ones(n, bool) if L is None else lead == L
        print(f"\n-- lead {'all' if L is None else f'{L} h'} (n {sel.sum()})")
        print(f"  {'arm':7s} " + " ".join(f"{v + bn:>9s}" for v in V for bn in BANDS))
        for a in arms:
            if a != BASE:
                print(f"  {a:7s} " + " ".join(f"{ratio(a, sel, v, bn):>9s}" for v in V for bn in BANDS))
    print("\n== miss5-95 (truth outside members' 5-95 %; ideal 0.10), bias (ensemble mean - obs, m/s or K; GRAM withheld), spread/skill (ideal 1), all levels 0-18 km")
    for L in (24, 120, 240):
        sel = lead == L; print(f"-- {L} h")
        for a, d in arms.items():
            row = []
            for v in V:
                x = d[v][sel]; t = yy[v][sel]; ok = np.isfinite(t) & np.isfinite(x).all(1)
                q5, q95 = np.percentile(x, [5, 95], axis=1); miss = ((t < q5) | (t > q95))[ok].mean()
                mu = x.mean(1); bias = (mu - t)[ok].mean(); rmse = np.sqrt(((mu - t)[ok] ** 2).mean()); spr = np.sqrt((x.var(1, ddof=1))[ok].mean())
                row.append(f"{v} miss {miss:.3f} ss {spr / rmse:.2f} bias {'GRAM' if a.startswith(('UF', 'G2')) else f'{bias:+.2f}'}")
            print(f"  {a:7s} " + " | ".join(row))
    print("\n(GRAM rows: bias withheld, ratios only)")


if __name__ == "__main__":
    main()
