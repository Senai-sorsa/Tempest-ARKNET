"""Does a longer or wider base learn the T see-saw by itself (then no new loss is needed)? Existing base checkpoints on the same 6,144 training rows <= 2021,
K = 16, same noise seed. Members only: corr of 5-10 and 12.5-17 km layer-mean T around the ensemble mean, and column-mean member variance.
READING RULE set before the run (25-55 deg; target -.57, i5e_base -.23): 16k steps at -.40 or below = idea 1 not needed; less than .05 more negative
than the 8k base = more steps do not help and the objective or architecture is the cause; in between = both."""
import numpy as np, torch
from tempest.generator import train as tr
from tempest.generator.model import make_generator
from tempest.profiles.to_heights import HEIGHTS
rng = np.random.default_rng(1); d = tr._load("data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz")
yr = np.asarray(d["year"]); rows = np.sort(rng.choice(np.flatnonzero(yr <= 2021), 6144, replace=False))
C = np.asarray(d["cond"][rows], np.float32); names = list(np.asarray(d["cond_names"])); lat = np.abs(C[:, names.index("lat")].astype(float))
H = np.asarray(HEIGHTS, float); nh = len(H); it = list(tr.PROFILE).index("T"); lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000); K = 16; ref = None
for f in ("i5e_base", "i5e_base_r8k", "i5e_base12k", "i5e_base16k", "i5e_w768_base"):
    mb = torch.load(f"models/rebuild/{f}.pt", map_location="cpu", weights_only=False)["members"][0]; c = mb["cfg"]
    if list(mb["cond_names"]) != names: print(f, "other inputs, skipped"); continue
    ref = ref or c; diff = {k: (ref.get(k), c.get(k)) for k in c if c.get(k) != ref.get(k)}
    m = make_generator(c.get("arch", "mlp"), mb["n_cond"], mb["n_out"], c["noise_dim"], c["width"], c["depth"], linear_cols=mb["linear_cols"], **mb["model_kw"])
    m.load_state_dict(mb["state"]); m.eval(); n = {k: torch.as_tensor(np.asarray(v), dtype=torch.float32) for k, v in mb["norm"].items()}
    X = (torch.tensor(C) - n["cm"]) / n["cs"]; torch.manual_seed(0)
    with torch.no_grad(): M = np.concatenate([(m(X[i:i + 512], K) * n["ts"] + n["tm"])[..., it * nh:(it + 1) * nh].cumsum(-1).numpy() for i in range(0, len(X), 512)])
    E = M - M.mean(1, keepdims=True); o = []
    for a, b in ((0, 91), (0, 25), (25, 55), (55, 91)):
        e = E[(lat >= a) & (lat < b)].reshape(-1, nh); o.append(f"{a}-{min(b, 90)}: {np.corrcoef(e[:, lo].mean(1), e[:, hi].mean(1))[0, 1]:+.3f} col {e.mean(1).var() * K / (K - 1):.2f}")
    print(f"{f:15s}", " | ".join(o)); print("    cfg differences from i5e_base:", str(diff)[:400])
