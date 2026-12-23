"""Item 1a. seedvar.py (scripts_lit_training_grace) reviewed and widened. Table rows <= 2021 only, CPU. Usage: s1_seedvar.py OUT.npz
Changes against the original: station-block bootstrap (was rows; done in s1b); also the 4000-step recipe on the 8k and the 16k base, and the
two bases themselves; ensemble means are saved outside the repo.
Member k of every seed starts from base member k; the 4 base members have different initial weights and batch orders (train.py:1170,1231),
so they are 4 independent base draws. Two noise halves make every product unbiased by sampling noise."""
import sys, numpy as np, torch, time
from tempest.generator.train import load_npz, HEIGHTS
from tempest.generator.sample import Sampler
torch.set_num_threads(4); t0 = time.time(); OUT = sys.argv[1]
N, M = 1500, 96
d = load_npz("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
yr = np.asarray(d["year"]); assert yr.max() <= 2021, yr.max()
ix = np.sort(np.random.default_rng(0).choice(len(yr), N, replace=False))
c = np.asarray(d["cond"][ix], np.float32); H = np.asarray(HEIGHTS); nh = len(H)
phys = lambda x: np.stack([np.cumsum(x[..., v*nh:(v+1)*nh], -1) for v in range(3)], -2)
y = phys(np.asarray(d["target"][ix], np.float64)); yr = yr[ix]; d = None
@torch.inference_mode()
def means(name):
    o = []
    for k, (mo, n) in enumerate(Sampler(f"models/rebuild/{name}.pt", "cpu").members):
        x = torch.as_tensor(c[:, :len(n["cm"])]); h = []
        for a in range(2):
            torch.manual_seed(1000 * a + 7)
            r = torch.cat([mo((q - n["cm"]) / n["cs"], M).float().mean(1) for q in x.split(250)])
            h.append(phys((r * n["ts"] + n["tm"]).double().numpy()).astype(np.float32))
        o.append(h)
    print(name, f"{time.time()-t0:.0f} s", flush=True); return np.array(o)
SETS = {"lr4nf": [f"gxs_lr4nf_s{s}" for s in (100,200,300,400,500)], "k4": [f"gxs_lr4nf4k_s{s}" for s in (100,200,300)],
        "k4b16": [f"gxs_lr4nf4kb16_s{s}" for s in (100,200,300)], "base8": ["i5e_base"], "base16": ["i5e_base16k"]}
P = {k: np.stack([means(n) for n in v]) for k, v in SETS.items()}
np.savez(OUT, y=y.astype(np.float32), yr=yr, lat=c[:, 0], lon=c[:, 1], **P)
print("saved", {k: v.shape for k, v in P.items()})
