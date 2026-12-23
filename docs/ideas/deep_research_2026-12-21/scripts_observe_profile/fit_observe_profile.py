"""Fits observe_profile.npz (corr: D km, tau h, c0 per cell; K; g) for update_on_soundings, with the functions of the patched copy itself.
Fit: b5 cases 2019-21 only. Judge: DEV 2022-23 (looked at, never fitted), station's fold left out of K and g. Members: lr4nf4k_msw3a (NOT the default StackAtmosphere bundle).
One coefficient set for all uses: rows pooled over the 9 situations in SIT. corr is chosen on all fit stations (36 numbers, no fold), K and g by fold.
RULE set before the run (DEV): own 24 h mean9 <= -10 %; new place 12+24 h mean9 <= -15 %; in every situation no cell of 12 worse (CI > 0) and cover90 0.86-0.94. Miss = the patch stays a draft.
Last line: the public function end to end on raw own balloons 24 h old, reference = the case's own members, final coefficients (stations seen in the fit, years not)."""
import sys, importlib.util
S = "docs/ideas/deep_research_2026-12-21/"; tag = sys.argv[1] if len(sys.argv) > 1 else ""
src = open(S + "scripts_main/many_balloons.py", encoding="utf-8").read().split("def krige(")[0].replace("8 * len", "4 * len").replace("8 * il", "4 * il").replace("g == 8", "g == 4"); exec(src)
sp = importlib.util.spec_from_file_location("sa_patched", S + f"scripts_observe_profile/work{tag}/tempest/output/stack_atmosphere.py"); SA = importlib.util.module_from_spec(sp); sp.loader.exec_module(SA)
def sit(lags, own, first=False, only=None, top=None):
    v, ok, pos, nr = gather(lags, own); v = np.where(np.repeat(ok, [len(i) for i in CL.values()], 2), v, np.nan)      # CL runs u, v, T from the ground up = column order
    d = dist(pos[..., 0], pos[..., 1], cla[:, None], clo[:, None]); d[~ok.any(2)] = 9e3; v[d > 1500] = np.nan
    if only == "own": v[d > 20] = np.nan
    if first: v[:, 1:] = np.nan
    if top: v[:, :, np.tile(H >= top, 3)] = np.nan
    return v, d, dist(pos[:, :, None, 0], pos[:, :, None, 1], pos[:, None, :, 0], pos[:, None, :, 1]), pos[..., 2], np.where(np.isfinite(v).any(2), d, 9e3).min(1)
assert np.array_equal(np.concatenate(list(CL.values())), np.arange(3 * NH))
SIT = {"own 12 h": ((12,), True, True, "own"), "own 24 h": ((24,), True, True, "own"), "own 48 h": ((48,), True, True, "own"), "own 12 h, 0-5 km only": ((12,), True, True, "own", 5000), "nearest other 24 h": ((24,), False, True), "new place 0 h": ((0,), False),
       "new place 12+24 h": ((12, 24), False), "new place 24+48 h": ((24, 48), False), "own + others 12+24 h": ((12, 24), True)}
G = {k: sit(*a) for k, a in SIT.items()}; print("situations built", round(time.time() - t0), "s", flush=True); tr = ~isj; O = np.isfinite(T); Y0 = np.nan_to_num(T); corr = np.zeros((12, 3))
for k, ix in enumerate(CL.values()):
    best = None
    for Dl in (500, 800, 1200, 1800):
        for tau in (40, 80, 160):
            for c0 in (.8, .95):
                e = 0.
                for v, d, dd, ag, nr in G.values():
                    q = tr & (nr < 9e3); z = v[q][:, :, ix]; w, _ = SA._krige(np.isfinite(z).mean(2) > .5, d[q], dd[q], ag[q], Dl, tau, c0); e += (((Y0[q][:, ix] - np.einsum("ns,nsh->nh", w, np.nan_to_num(z))) ** 2) * O[q][:, ix]).sum()
                if best is None or e < best[0]: best = e, (Dl, tau, c0)
    corr[k] = best[1]
print("D/tau/c0", " ".join(f"{c}:{int(a)}/{int(b)}/{g}" for c, (a, b, g) in zip(CL, corr)), round(time.time() - t0), "s", flush=True)
one = dict(corr=corr, K=np.eye(3 * NH), g=np.ones(3 * NH)); ZV = {}
for k, (v, d, dd, ag, nr) in G.items():
    z, f = SA._profile_gain(v, d, dd, ag, one, H); ZV[k] = z, 1 - f ** 2, nr < 9e3                      # with g = 1: 1 - f^2 = 1 - V (floor .05)
def learn(i):
    Z = np.concatenate([z[i & h] for z, _, h in ZV.values()]); I = np.concatenate([a[i & h] for _, a, h in ZV.values()]); y, o, g = (np.concatenate([a[i & h] for _, _, h in ZV.values()]) for a in (Y0, O, cs)); bk = np.unique(g, return_inverse=True)[1] % 5; best = None
    for l in (.003, .01, .03, .1, .3, 1.):
        e = np.empty_like(y, float)
        for b in range(5): h = bk != b; e[~h] = y[~h] - Z[~h] @ np.linalg.solve(Z[h].T @ Z[h] + l * h.sum() * np.eye(3 * NH), Z[h].T @ y[h])
        s_ = (e ** 2 * o).sum()
        if best is None or s_ < best[0]: best = s_, l, e
    _, l, e = best; K = np.linalg.solve(Z.T @ Z + l * len(Z) * np.eye(3 * NH), Z.T @ y)
    g_ = (I * (1 - e ** 2) * o).sum(0) / (I ** 2 * o).sum(0); return dict(corr=corr, K=K.astype(np.float32), g=np.clip(g_, 0, 1.2).astype(np.float32)), l, len(Z)
cf_ = {f: learn(tr & (fold != f)) for f in range(4)}; print("lam by fold", [c[1] for c in cf_.values()], round(time.time() - t0), "s", flush=True)
def show(lab, new, jj):
    c = crps(new, Y[jj]); y = Y[jj]; a, b = np.percentile(new, [5, 95], 1); cv = np.where(np.isfinite(y), (y >= a) & (y <= b), np.nan); rr = np.where(np.isfinite(c), ref[jj], np.nan); R = {k: boot(np.nanmean(c[:, i], 1), np.nanmean(rr[:, i], 1), cs[jj]) for k, i in CL.items()}; cc = [np.nanmean(cv[:, i]) for i in CL.values()]
    print(f"{lab:24s} n {len(jj):4d} st {len(np.unique(cs[jj])):2d} mean9 {np.mean([R[k][0] for k in UP]):+.1f} worse {sum(r[1] > 0 for r in R.values())} cover {min(cc):.2f}-{max(cc):.2f} | " + " ".join("%+.1f[%+.1f,%+.1f]%.2f" % (*r, q) for r, q in zip(R.values(), cc)), flush=True)
print("cells", " ".join(CL), "| DEV 2022-23, change % [CI] cover90")
cv0 = [np.nanmean(np.where(np.isfinite(Y[isj][:, i]), (Y[isj][:, i] >= np.percentile(X[isj][:, :, i], 5, 1)) & (Y[isj][:, i] <= np.percentile(X[isj][:, :, i], 95, 1)), np.nan)) for i in CL.values()]; print("cover90 before the update", np.round(cv0, 2))
def judge(lab, k, mask=True):
    v, d, dd, ag, nr = G[k]; jj = np.flatnonzero(isj & (nr < 9e3) & mask); new = np.full(X[jj].shape, np.nan, np.float32)
    for f in range(4): w = fold[jj] == f; n = jj[w]; p, r = SA._profile_gain(v[n], d[n], dd[n], ag[n], cf_[f][0], H); new[w] = m[n][:, None] + s[n][:, None] * (p[:, None] + r[:, None] * E[n])
    show(lab, new, jj)
for k in SIT: judge(k, k)
nr = G["new place 12+24 h"][4]
for lb, q in (("  nearest < 400 km", nr < 400), ("  400-800 km", (nr >= 400) & (nr < 800)), ("  800-1500 km", nr >= 800)): judge(lb, "new place 12+24 h", q)
co, l, n = learn(tr); print("final fit rows", n, "lam", l, "g", np.round([co["g"][i].mean() for i in CL.values()], 2))
with open(S + f"scripts_observe_profile/observe_profile{tag}.npz", "xb") as h: np.savez_compressed(h, heights_m=H, fit_years=np.array([2019, 2021]), **co)
jj, snd = [], []
for n in np.flatnonzero(isj):
    q = [q for q in Q if ig[q] == cs[n]]
    if not q: continue
    with np.load(f"data/igra_heights/{cs[n]}.npz") as d:
        t = d["time"].astype("datetime64[h]"); j = np.flatnonzero(t == KEY[24][n])
        if not len(j) or t[j[0]] >= np.datetime64("2024-01-01"): continue
        w = [np.where(d[v][j[0], :NH] == -32768, np.nan, d[v][j[0], :NH] / 10.) for v in "uvT"]
    if np.isfinite(w).mean() > .3: jj.append(n); snd.append(dict(heights_m=H, u=w[0], v=w[1], T=w[2], time_utc=str(KEY[24][n]), lat=cla[n], lon=clo[n]))
jj = np.array(jj); new = SA.update_on_soundings({v: X[jj][:, :, k * NH:(k + 1) * NH] for k, v in enumerate("uvT")}, snd, C.iloc[jj], H, co); show("public function, own 24", np.concatenate([new[v] for v in "uvT"], 2), jj); print(round(time.time() - t0), "s")
