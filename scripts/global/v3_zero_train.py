"""V3 s1.90d (2026-12-18, Gemini pre-Grace plan): training-free recipe checks. Never overwrites an output (new names only).
  soup   A B W OUT   models/rebuild/OUT.pt: each member i's float weights = W * A_i + (1 - W) * B_i (same init / data / normalisation asserted)
  hybrid A B OUT     data/kit/rebuild/OUT.npz: member j = w(z) A_j + (1 - w(z)) B_j, w = 1 below 11 km, 0 above 14 km, linear between (bench npz names)
  pool   A B C OUT   data/kit/rebuild/OUT.npz: 100 members drawn 34 / 33 / 33 from three seed benches (fixed rng)
  --test             self-check only
Usage (repo root): python scripts/global/v3_zero_train.py soup gxs_stkC_s100 gxs_lr4_s100 0.5 gxs_soup50_s100"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

KIT = os.path.join(ROOT, "data", "kit", "rebuild")
MOD = os.path.join(ROOT, "models", "rebuild")


def soup_state(sa, sb, w):
    """two state dicts -> averaged copy (float tensors mixed, other tensors must match)."""
    assert sa.keys() == sb.keys()
    out = {}
    for k in sa:
        a, b = sa[k], sb[k]
        assert a.shape == b.shape, k
        out[k] = (w * a + (1 - w) * b).to(a.dtype) if a.is_floating_point() else a.clone()
        if not a.is_floating_point():
            assert (a == b).all(), k
    return out


def same(x, y):
    """recursive equality for the checkpoint's metadata (norm arrays, names, cfg)."""
    if isinstance(x, dict):
        return isinstance(y, dict) and x.keys() == y.keys() and all(same(x[k], y[k]) for k in x)
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(same(a, b) for a, b in zip(x, y))
    if hasattr(x, "shape"):
        return np.array_equal(np.asarray(x), np.asarray(y))
    return x == y


def soup(a, b, w, out):
    import torch
    f = os.path.join(MOD, out + ".pt"); assert not os.path.exists(f), f"{f} exists (new name needed)"
    A = torch.load(os.path.join(MOD, a + ".pt"), map_location="cpu", weights_only=False)
    B = torch.load(os.path.join(MOD, b + ".pt"), map_location="cpu", weights_only=False)
    assert len(A["members"]) == len(B["members"])
    mem = []
    for ma, mb in zip(A["members"], B["members"]):
        for k in ("norm", "n_cond", "n_out", "cond_names", "target_names", "linear_cols", "rh_target", "model_kw"):
            assert same(ma[k], mb[k]), f"members differ in {k}: no soup"
        m = dict(ma); m["state"] = soup_state(ma["state"], mb["state"], w); m["soup"] = dict(a=a, b=b, w=w)
        mem.append(m)
    torch.save(dict(members=mem), f)
    print(f"wrote {f}: {w} x {a} + {1 - w:g} x {b}, {len(mem)} members")


def hyb_w(H, z0=11000.0, z1=14000.0):
    return np.clip((z1 - H) / (z1 - z0), 0.0, 1.0)


def load(n):
    z = np.load(os.path.join(KIT, n + ".npz")); return {k: z[k] for k in z.files}


def hybrid(a, b, out):
    # shortcut: member j of A and B are unrelated draws, so the 11-14 km blend shrinks spread there; upgrade = rank-matched members if it matters
    import earthgram_global as EG
    f = os.path.join(KIT, out + ".npz"); assert not os.path.exists(f), f"{f} exists (new name needed)"
    A, B = load(a), load(b); assert list(A["case"]) == list(B["case"])
    w = hyb_w(EG.heights())
    np.savez_compressed(f, case=A["case"], **{v: (w * A[v] + (1 - w) * B[v]).astype(A[v].dtype) for v in ("u", "v", "T")})
    print(f"wrote {f}: {a} below 11 km, {b} above 14 km")


def pool_idx(n_mem, rng):
    return [np.sort(rng.choice(n_mem, k, replace=False)) for k in (34, 33, 33)]


def pool(a, b, c, out):
    f = os.path.join(KIT, out + ".npz"); assert not os.path.exists(f), f"{f} exists (new name needed)"
    S = [load(n) for n in (a, b, c)]
    assert all(list(s["case"]) == list(S[0]["case"]) for s in S)
    ix = pool_idx(S[0]["u"].shape[1], np.random.default_rng(0))
    np.savez_compressed(f, case=S[0]["case"], **{v: np.concatenate([s[v][:, i] for s, i in zip(S, ix)], axis=1) for v in ("u", "v", "T")})
    print(f"wrote {f}: 34 / 33 / 33 members of {a} / {b} / {c}")


def test():
    import torch
    sa = {"w": torch.ones(3), "i": torch.tensor([1, 2])}; sb = {"w": torch.zeros(3), "i": torch.tensor([1, 2])}
    s = soup_state(sa, sb, 0.7); assert torch.allclose(s["w"], torch.full((3,), 0.7)) and (s["i"] == sa["i"]).all()
    try:
        soup_state(sa, {"w": torch.zeros(3), "i": torch.tensor([1, 3])}, 0.5); raise SystemExit("int mismatch not caught")
    except AssertionError:
        pass
    H = np.array([10.0, 11000.0, 12500.0, 14000.0, 18000.0]); assert np.allclose(hyb_w(H), [1, 1, 0.5, 0, 0])
    ix = pool_idx(100, np.random.default_rng(0)); assert [len(i) for i in ix] == [34, 33, 33] and all(len(set(i)) == len(i) for i in ix)
    assert same({"a": np.arange(3), "b": [1, "x"]}, {"a": np.arange(3), "b": [1, "x"]}) and not same({"a": np.arange(3)}, {"a": np.arange(1, 4)})
    print("v3_zero_train selftest ok")


if __name__ == "__main__":
    test()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "--test"
    if cmd == "soup":
        soup(sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5])
    elif cmd == "hybrid":
        hybrid(*sys.argv[2:5])
    elif cmd == "pool":
        pool(*sys.argv[2:6])
