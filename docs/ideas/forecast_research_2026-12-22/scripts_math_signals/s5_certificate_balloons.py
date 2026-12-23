"""S5. Does the resolution certificate of s4 (chosen on 2021, ERA5 truth) hold against 2022 balloons, which see layers ERA5 smooths away?
Share = 1 - sum (balloon difference - served difference)^2 / sum (balloon difference - climatology difference)^2, climatology as in s4 (2021 ERA5). Same balloon pairs in both sums.
Two tables: E = chosen on ERA5 2021 (s4), O = chosen on 2021 balloons. Interval: resampled valid times (400 draws).
Kill rule (before the run): a table may be offered to users only if at least 90 % of its promised cells (variable x zone x lead) reach .40 against 2022 balloons.
Baseline for O: one table for all zones; O must miss 2022's own answer by fewer steps than it. Cells with fewer than 100 soundings in either year are skipped."""
from sc import *
DS = (1, 2, 4, 6, 8, 12); ZN = ("trop", "mid", "polar"); hit = dict(E=[0, 0], O=[0, 0]); low = dict(E=0, O=0); mz = mb_ = nm = 0; rng = np.random.default_rng(1)
for var in ("T", "u", "v", "RH"):
    A, B, ok, la = prep(var); Z = np.digitize(la, [23.5, 60]); sh, lo, cnt = {}, {}, {}
    for S, y in ((A, 2021), (B, 2022)):
        for q in ("E", "O"):
            tr = S["obs"] if q == "E" else np.load(f"{CD}/bal_{y}_{var}.npy")[:, ok][..., E]
            for z in range(4):
                i = Z == z if z < 3 else Z < 3; cnt[q, y, z] = int(np.isfinite(tr[:, i]).any(-1).sum())
                for n in DS:
                    df = lambda x: x[..., n:] - x[..., :-n]; t_ = df(tr[:, i]); o2 = np.nansum((t_ - df(S["cl"][:, i])) ** 2, (1, 2))
                    w = rng.multinomial(len(o2), np.ones(len(o2)) / len(o2), 400) if y == 2022 else None
                    for l in range(10):
                        r2 = np.nansum((t_ - df(S["s"][:, l][:, i] + S["cl"][:, i])) ** 2, (1, 2)); sh[q, y, z, l, n] = 1 - r2.sum() / o2.sum()
                        if y == 2022: lo[q, z, l, n] = np.quantile(1 - (w @ r2) / (w @ o2), .025)
    thin = lambda q, y, z, l: next((i for i in range(len(DS)) if min(sh[q, y, z, l, n] for n in DS[i:]) >= .5), len(DS))
    lab = lambda i: f"{DS[i]*.5:g}" if i < len(DS) else ">6"
    for z in range(3):
        n1, n2 = cnt["O", 2021, z], cnt["O", 2022, z]
        if min(n1, n2) < 100: print(f"{var} {ZN[z]} skipped, soundings {n1}/{n2}"); continue
        P = {q: [thin(q, 2021, z, l) for l in range(10)] for q in "EO"}; Q = [thin("O", 2021, 3, l) for l in range(10)]; T = [thin("O", 2022, z, l) for l in range(10)]
        for q in "EO":
            for l in range(10):
                if P[q][l] < len(DS): n = DS[P[q][l]]; hit[q][1] += 1; hit[q][0] += sh["O", 2022, z, l, n] >= .4; low[q] += lo["O", z, l, n] >= .4
        mz += sum(abs(a - b) for a, b in zip(P["O"], T)); mb_ += sum(abs(a - b) for a, b in zip(Q, T)); nm += 10
        f = lambda x: " ".join(f"{lab(i):>3s}" for i in x)
        print(f"{var:2s} {ZN[z]:5s} n {n1}/{n2} | ERA5 table {f(P['E'])} | balloon table {f(P['O'])} | balloons 2022 {f(T)}")
        for n in (1, 2, 4, 12): print(f"     share vs 2022 balloons, {n*.5:g} km: " + " ".join(f"{sh['O', 2022, z, l, n]:5.2f}" for l in range(10)) + "  | vs ERA5: " + " ".join(f"{sh['E', 2022, z, l, n]:5.2f}" for l in range(10)))
for q in "EO": print(f"table {q}: promised cells >= .40 against 2022 balloons {hit[q][0]}/{hit[q][1]}; with lower 95 % bound >= .40 {low[q]}")
print(f"mean miss in steps: balloon zone table {mz/nm:.2f}, balloon table without zones {mb_/nm:.2f}")
