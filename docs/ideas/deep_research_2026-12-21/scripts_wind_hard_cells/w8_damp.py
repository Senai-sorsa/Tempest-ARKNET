"""Index damping without any station data: stack members moved by -a (m - m0), m0 = ensemble mean of the same net with the index inputs neutral (w7, seed 100, same noise).
Factor fitted on b5 (2019-21, inside the training years), read on DEV. The response comes from seed 100 only; the stack holds seeds 100-300, so this is an approximation."""
import sys, numpy as np
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
AS = np.round(np.arange(.1, 1.01, .1), 1); O = {}; cells = ("u 1-5", "u 5-12", "v 1-5", "v 5-12"); parts = ("slow", "daily", "both")
for tag in ("b5", "dev"):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); y = wc.bench(tag, tag + "_truth", k); z = np.load(wc.S + f"neutral_{tag}_s100.npz"); assert list(z["case"]) == q.case.astype(str).tolist()
    N = z["O"][..., wc.J]; la = q.lat.to_numpy(); X = wc.bench(tag, wc.STACK[0] if tag == "dev" else "b5_lr4nf4k_msw3a", k); m = X.mean(1); P = {"base": wc.band(wc.fair(X, y))}
    zone = np.select([np.abs(la) < 23.5, np.abs(la) < 60], ["tropics", "mid"], "polar")
    R = {n: N[0] - N[i + 1] for i, n in enumerate(parts)}
    for n in parts:
        for a in AS: P[n, a] = wc.band(wc.fair(X - (a * R[n])[:, None], y))
    O[tag] = P, q.station.astype(str).to_numpy(), zone, q.year.to_numpy()
    # multiple regression of the model error on the two responses: error = y - m; coefficient -1 = the whole response is wrong, 0 = right
    print(tag, "size of the response / rms, m/s", {n: np.sqrt(np.nanmean(R[n] ** 2, (0, 2))).round(2).tolist() for n in parts}); st = np.unique(q.station, return_inverse=True)[1]; rng = np.random.default_rng(0)
    for zz in ("all", "tropics", "mid", "polar"):
        s = []
        for i, v in enumerate("uv"):
            for b, j in wc.BD.items():
                e, r = (y - m)[:, i][:, j], R["both"][:, i][:, j]; f = np.isfinite(e); use = np.ones(len(la), bool) if zz == "all" else zone == zz
                num, den = (np.bincount(st[use], np.where(f, w, 0).sum(1)[use], st.max() + 1) for w in (e * r, r * r)); ix = rng.integers(0, st.max() + 1, (2000, st.max() + 1)); bb = 1 + num[ix].sum(1) / np.maximum(den[ix].sum(1), 1e-9)
                s.append(f"{v} {b} {1 + num.sum() / den.sum():.2f} [{np.percentile(bb, 2.5):.2f},{np.percentile(bb, 97.5):.2f}]")
        print("  true share of the response (1 = right, 0 = none of it real)", f"{zz:8s}", "  ".join(s))
bo = {t: wc.Boot(O[t][1]) for t in O}; P5, PD = O["b5"][0], O["dev"][0]
for c in cells:
    for n in parts:
        cv = [100 * (np.nanmean(P5[n, a][c]) / np.nanmean(P5["base"][c]) - 1) for a in AS]; i = int(np.argmin(cv)); a = AS[i] if cv[i] < 0 else 0
        print(f"{c:7s} {n:6s} b5 best a={a} {bo['b5'].txt(P5[n, a][c], P5['base'][c]) if a else ''} -> DEV {bo['dev'].txt(PD[n, a][c], PD['base'][c]) if a else 'no change'} | DEV curve", " ".join(f"{100 * (np.nanmean(PD[n, b][c]) / np.nanmean(PD['base'][c]) - 1):+.2f}" for b in AS), "| b5 curve", " ".join(f"{x:+.2f}" for x in cv))
print("\nDEV by zone and year, whole index response removed (a = 1; > 0 = the indices help the model) and half removed")
_, s, zone, yr = O["dev"]
for nm, u in [(z, zone == z) for z in ("tropics", "mid", "polar")] + [(str(y), yr == y) for y in (2022, 2023)]:
    B = wc.Boot(s[u]); print(f"{nm:8s}", "  ".join(f"{c} {B.txt(PD['both', 1.0][c][u], PD['base'][c][u])} half {B.txt(PD['both', .5][c][u], PD['base'][c][u])}" for c in cells))
