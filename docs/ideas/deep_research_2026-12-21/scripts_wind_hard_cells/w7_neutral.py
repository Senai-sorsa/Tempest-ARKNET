"""Index damping: ensemble means of the frozen fine-tunes with the index inputs set to neutral (their average over 1995-2018 on the same date and hour), same noise.
usage: w7_neutral.py <tag dev|b5> <seed> <limit or 0> ; CPU inference only, writes whc/neutral_<tag>_s<seed>.npz (scratch), no training, no gate."""
import os, sys, time
sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, torch
torch.set_num_threads(4); assert not torch.cuda.is_available()
import rebuild_bench as RB, earthgram_global as EG
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.generator.sample import Sampler
from tempest.scoring.score import physical_names
from tempest.ingest import indices as IX
from tempest.ingest.vortex import TABLES, lookup, parse
tag, seed, lim = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); S = os.environ["WHC_SCRATCH"] + "/"
c = pd.read_csv(RB.case_files(tag)[0]); c = c[c.year.isin([2022, 2023] if tag == "dev" else [2019, 2020, 2021])]; rows = c.index.to_numpy(); c = c.reset_index(drop=True)   # year mask before anything is sampled
ga = GlobalAtmosphere(RB.ROOT + "/models/global/bundle_v3"); ga.ztab = dict(np.load(os.environ["ZT"])); smp, set_case = RB.pt_raw(ga, c, f"models/rebuild/gxs_lr4nf4k_s{seed}.pt"); ga.cal = None; ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)
N = list(smp.cond_names); print(len(N), "inputs", N, flush=True)
base = lambda n: n[:-3] if n.endswith("_nl") else n
slow = [n for n in N if base(n) in ("oni", "wwv", "qbo30", "qbo50")]; ext = [n for n in N[len(ga.names):] if not base(n).startswith(("sol_", "ple_", "cw_", "of_", "ofx_", "cc_", "st_", "tf", "ss_", "sty_", "i8b_", "eesc", "ohl")) and base(n) not in ga.names]
trend = [n for n in N if base(n) in ("year", "eesc")]; print("slow", slow, "\ndaily / vortex", ext, "\ntrend", trend, flush=True)
tab = IX.load().loc["1995":"2018"]; mm = tab.groupby(tab.index.month).mean(); vt = {base(n): TABLES[parse(base(n))[0]]() for n in ext}; cond = {}; orig = Sampler.__call__


def patched(self, x, *a, **k):
    x = np.array(x)
    for j, v in cond.items(): x[:, j] = v
    return orig(self, x, *a, **k)


Sampler.__call__ = patched; names = physical_names(); col = [[names.index(f"{v}_{int(h)}") for h in EG.heights()] for v in "uv"]; L = len(c) if not lim else lim; V = ("full", "neutral slow", "neutral daily", "neutral both"); O = np.full((len(V), L, 2, len(col[0])), np.nan, np.float32); t0 = time.time()
saved = np.load(f"data/kit/rebuild/{'b5_' if tag == 'b5' else ''}gxs_lr4nf4k_s{seed}.npz"); sv = np.stack([saved[v][rows[:L]].mean(1) for v in "uv"], 1)
for i, r in enumerate(c.head(L).itertuples()):
    set_case(i, r); t = pd.Timestamp(r.time_utc); ty = [t.replace(year=y, day=min(t.day, 28)) for y in range(1995, 2019)]
    ns = {N.index(n): mm.loc[t.month, base(n)] for n in slow}; nd = {N.index(n): float(np.nanmean(lookup(base(n), [r.lat] * len(ty), ty, vt[base(n)]))) for n in ext}
    for q, w in enumerate(({}, ns, nd, {**ns, **nd})):
        cond.clear(); cond.update(w); x, _ = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=int(rows[i]), elevation=float(r.elev)); O[q, i] = x[:EG.M][:, col].mean(0)
    if i in (0, 20) or i % 300 == 0: print(i, round(time.time() - t0, 1), "s", flush=True)
sdv = np.stack([saved[v][rows[:L]].std(1) for v in "uv"], 1); z = (O[0] - sv) / (sdv * np.sqrt(2 / EG.M)); print("gap to the saved GPU bench in units of two independent 100-member draws (1 = only the noise differs): rms", np.sqrt(np.nanmean(z ** 2, (0, 2))).round(3), "mean", np.nanmean(z, (0, 2)).round(3))
print("against the saved bench: mean |difference of ensemble means| m/s", np.nanmean(np.abs(O[0] - sv)).round(4), "max", np.nanmax(np.abs(O[0] - sv)).round(3))
for q, n in enumerate(V[1:], 1): print(n, "rms change of the mean, u v, m/s, 1-12 km", np.sqrt(np.nanmean((O[q] - O[0])[..., (EG.heights() >= 1000) & (EG.heights() < 12000)] ** 2, (0, 2))).round(3))
if not lim: np.savez(S + f"neutral_{tag}_s{seed}.npz", O=O, V=np.array(V), case=c.case.to_numpy(str)); print("saved", round(time.time() - t0), "s")
