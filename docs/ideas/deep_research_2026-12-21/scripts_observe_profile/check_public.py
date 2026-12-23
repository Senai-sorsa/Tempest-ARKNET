"""End to end: update_on_soundings() of the patched copy on raw own balloons 12 / 24 / 48 h old, DEV 2022-23, reference = the case's own members, shipped coefficients (fit 2019-21; same stations, later years).
fit_observe_profile.py stopped at this step (it passed the coefficients without heights_m); its results and the saved file were complete."""
import sys, importlib.util
S = "docs/ideas/deep_research_2026-12-21/"; tag = sys.argv[1] if len(sys.argv) > 1 else ""
src = open(S + "scripts_main/many_balloons.py", encoding="utf-8").read().split("def krige(")[0].replace("8 * len", "4 * len").replace("8 * il", "4 * il").replace("g == 8", "g == 4"); exec(src)
sp = importlib.util.spec_from_file_location("sa_patched", S + f"scripts_observe_profile/work{tag}/tempest/output/stack_atmosphere.py"); SA = importlib.util.module_from_spec(sp); sp.loader.exec_module(SA)
import shutil; w = S + f"scripts_observe_profile/work{tag}/tempest/output/observe_profile.npz"
if not os.path.exists(w): shutil.copy(S + f"scripts_observe_profile/observe_profile{tag}.npz", w)
O = np.isfinite(T)
def show(lab, new, jj):
    c = crps(new, Y[jj]); y = Y[jj]; a, b = np.percentile(new, [5, 95], 1); cv = np.where(np.isfinite(y), (y >= a) & (y <= b), np.nan); rr = np.where(np.isfinite(c), ref[jj], np.nan); R = {k: boot(np.nanmean(c[:, i], 1), np.nanmean(rr[:, i], 1), cs[jj]) for k, i in CL.items()}; cc = [np.nanmean(cv[:, i]) for i in CL.values()]
    print(f"{lab:24s} n {len(jj):4d} st {len(np.unique(cs[jj])):2d} mean9 {np.mean([R[k][0] for k in UP]):+.1f} worse {sum(r[1] > 0 for r in R.values())} cover {min(cc):.2f}-{max(cc):.2f} | " + " ".join("%+.1f[%+.1f,%+.1f]%.2f" % (*r, q) for r, q in zip(R.values(), cc)), flush=True)
print("cells", " ".join(CL), "| change % [CI] cover90")
for LG in (12, 24, 48):
    jj, snd = [], []
    for n in np.flatnonzero(isj):
        q = [q for q in Q if ig[q] == cs[n]]
        if not q: continue
        with np.load(f"data/igra_heights/{cs[n]}.npz") as d:
            t = d["time"].astype("datetime64[h]"); j = np.flatnonzero(t == KEY[LG][n])
            if not len(j) or t[j[0]] >= np.datetime64("2024-01-01"): continue
            w = [np.where(d[v][j[0], :NH] == -32768, np.nan, d[v][j[0], :NH] / 10.) for v in "uvT"]
        if np.isfinite(w).mean() > .3: jj.append(n); snd.append(dict(heights_m=H, u=w[0], v=w[1], T=w[2], time_utc=str(KEY[LG][n]), lat=cla[n], lon=clo[n]))
    jj = np.array(jj); new = SA.update_on_soundings({v: X[jj][:, :, k * NH:(k + 1) * NH] for k, v in enumerate("uvT")}, snd, C.iloc[jj], H); show(f"public function, own {LG}", np.concatenate([new[v] for v in "uvT"], 2), jj);
