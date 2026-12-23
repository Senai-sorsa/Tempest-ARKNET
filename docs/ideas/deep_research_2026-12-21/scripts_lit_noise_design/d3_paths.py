"""D3: which noise path makes the fine vertical modes heavy-tailed? One trained checkpoint, CPU inference, conditioning rows <= 2021 only.
Within-case kurtosis and variance by vertical DCT mode when a noise path is changed at sampling time."""
import sys, zipfile, struct
import numpy as np, torch
from scipy.fft import dct
from tempest.generator.sample import Sampler
torch.manual_seed(0); rng = np.random.default_rng(0)
ck = sys.argv[1] if len(sys.argv) > 1 else "models/rebuild/gxs_lr4nf4k_s100.pt"


def mm(path, name):                        # memory map of an uncompressed npz entry
    with zipfile.ZipFile(path) as z:
        i = z.getinfo(name + ".npy"); assert i.compress_type == 0
        with open(path, "rb") as f:
            f.seek(i.header_offset + 26); a, b = struct.unpack("<HH", f.read(4)); f.seek(i.header_offset + 30 + a + b)
            v = np.lib.format.read_magic(f); sh, fo, dt = getattr(np.lib.format, "read_array_header_%d_%d" % v)(f); off = f.tell()
    return np.memmap(path, dtype=dt, mode="r", offset=off, shape=sh, order="F" if fo else "C")


C = mm("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz", "cond")
yr = np.asarray(mm("data/train/rebuild_balloon_ft_uvrhT1kdb.npz", "year"))
ix = np.sort(rng.choice(np.flatnonzero(yr <= 2021), 200, replace=False))
c = torch.tensor(np.asarray(C[ix], np.float32)); assert np.isfinite(c.numpy()).all()
S = Sampler(ck, device="cpu"); m = 512; model, n = S.members[0]
B = len(c); x = (c - n["cm"]) / n["cs"]
eps = torch.randn(B * m, 32); nt = model.noise_t; chi = torch.distributions.Chi2(float(nt["nu"])).sample((B * m, nt["dims"]))
sc, sh = dct, 38
gauss_chi = torch.full_like(chi, float(nt["nu"]) - 2)   # makes t = eps exactly (unit variance Gaussian)


def run(eps, chi, tail=True):
    w = model.tail.weight.data.clone(); b = model.tail.bias.data.clone() if model.tail.bias is not None else None
    if not tail:
        model.tail.weight.data.zero_()
        if b is not None: model.tail.bias.data.zero_()
    with torch.inference_mode():
        y = model(x, m, eps=eps, chi=chi) * n["ts"]
    model.tail.weight.data.copy_(w)
    if b is not None: model.tail.bias.data.copy_(b)
    p = torch.stack([y[..., i * 44:(i + 1) * 44].cumsum(-1)[..., :sh] for i in range(3)], 2)   # B m 3 38
    return (p - p.mean(1, keepdim=True)).numpy()


base = run(eps, chi); sd = base.std(1, keepdims=True)
bins = [(0, 1), (1, 4), (4, 8), (8, 16), (16, 38)]
def show(tag, d):
    f = dct(d / sd, norm="ortho", axis=-1); v = (f**2).mean(1); k = (f**4).mean(1) / v**2 - 3
    print(f"{tag:30s}", *[f"{'uvT'[i]}: " + " ".join(f"{(v[:, i, a:b] ).mean():5.2f}/{np.median(k[:, i, a:b]):5.2f}" for a, b in bins) for i in range(3)], sep=" | ")
print("var / median excess kurtosis for DCT modes", bins, "profile order assumed u,v,T")
show("as trained", base)
show("t dims Gaussian", run(eps, gauss_chi))
show("tail head off", run(eps, chi, False))
show("tail head off, t Gaussian", run(eps, gauss_chi, False))
e0 = eps.clone(); e0[:, :4] = 0; show("dims 0-3 zero", run(e0, chi))
e1 = eps.clone(); e1[:, 4:8] = 0; show("dims 4-7 zero", run(e1, chi))
e2 = eps.clone(); e2[:, 8:] = 0; show("dims 8-31 zero", run(e2, chi))
t = eps[:, :8] / torch.sqrt(chi / nt["nu"]) * np.sqrt((nt["nu"] - 2) / nt["nu"])
print("P(|t|>clip) per dim", float((t.abs() > nt.get("clip", 8)).float().mean()), "any of 4 head dims", float((t[:, :4].abs() > nt.get("clip", 8)).any(1).float().mean()))
