"""Copy of the 19-34 km step trained on 1991-2014 only (same size, loss and inputs as shipped: scripts_strat_18_34/nets.py; pattern of w11), saved in the
StratExt format so that the real run-time class reads it. No judging here except a sanity line on 2015-21 balloons against the shipped net.
Usage: env S34 = folder of s34_rows.npz; l0_net2014.py <cache dir>. Run from the repo root (run.sh changes into this folder, so we go back up)."""
import os, sys, json, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); os.chdir(ROOT)
sys.path.insert(0, "docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34")
from lib import *
from nets import fit
import torch
torch.set_num_threads(2)
out = os.path.join(sys.argv[1], "strat_le2014"); os.makedirs(out, exist_ok=True); assert not os.path.exists(out + "/strat_ext.npz")
tr = np.flatnonzero((M["grp"] == 0) & (M["yr"] <= 2014)); X, Y = xy(tr); t0 = time.time(); p = fit(X, Y, seed=0); print("fit", len(tr), f"{time.time()-t0:.0f}s", flush=True)
c = dict(zip(p.__code__.co_freevars, (q.cell_contents for q in p.__closure__))); L = [m for m in c["net"] if isinstance(m, torch.nn.Linear)]
z = np.load("models/global/strat_v2_fit2021/strat_ext.npz")
np.savez(out + "/strat_ext.npz", depth=len(L) - 1, **{f"W{i}": (m.weight.detach().numpy().T) for i, m in enumerate(L)}, **{f"b{i}": m.bias.detach().numpy() for i, m in enumerate(L)},
         xm=c["xm"], xs=c["xs"], rm=c["rm"], rs=c["rs"], chol=z["chol"])
for f, d in (("manifest.json", {"qbo": True, "train_years": "1991-2014", "note": "CPU copy for the last_week_state test"}), ("gates.json", {"passed": None})): json.dump(d, open(f"{out}/{f}", "w"))
te = np.random.default_rng(0).permutation(np.flatnonzero((M["yr"] >= 2015) & (M["yr"] <= 2021)))[:40000]; X2, Y2 = xy(te); a, b = p(X2); m, s = StratExt(out).predict(X2)
print("run-time class equals torch:", np.abs(a - m).max(), np.abs(b - s).max())
C0, C1 = crps_g(Y2, *EXT.predict(X2)), crps_g(Y2, m, s)
for v in VARS: k = slice(VARS.index(v) * E, VARS.index(v) * E + E); print(v, f"2015-21 balloons CRPS shipped {np.nanmean(C0[:, k]):.3f} copy {np.nanmean(C1[:, k]):.3f}")
