"""Links between heights for the 19-34 km sampler (tempest/output/strat_ext.py), chosen by place, season and the run's own spread.
links(ext, X, sd) -> (n, 42, 42) correlation matrices = sum_k w_k(x) C_k; w from a small net on the sampler's inputs and log spreads. numpy only.
sample(...) = StratExt.sample with these links in place of the one matrix; means, spreads, seed and the drawn normals are the same. Bundle strat_links.npz: fit 2012-2019,
even stations (x3_mix.py, SAVE=...)."""
import os
import numpy as np
from tempest.output import strat_ext as se
def load(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "strat_links.npz")): return dict(np.load(path))
def links(b, X, sd):
    ne = len(se.EXT_M); f = np.c_[X, np.log(sd.reshape(-1, 3, ne)[:, :, [2, 7, ne - 1]]).reshape(len(sd), -1)]
    w = se.silu(((f - b["fm"]) / b["fs"]) @ b["W0"].T + b["b0"]) @ b["W1"].T + b["b1"]; w = np.exp(w - w.max(1, keepdims=True)); w /= w.sum(1, keepdims=True)
    return np.einsum("nk,kij->nij", w, b["C"])
def sample(ext, b, lat, lon, when_utc, elev_m, top, qbo, seed=0):
    X = se.features(lat, lon, when_utc, elev_m, top, qbo); mu, sd = ext.predict(X); e = np.random.default_rng(seed).standard_normal(mu.shape); ne = len(se.EXT_M); y = np.empty_like(mu)
    for i in range(0, len(mu), 4096): j = slice(i, i + 4096); y[j] = mu[j] + sd[j] * np.einsum("nij,nj->ni", np.linalg.cholesky(links(b, X[j], sd[j])), e[j])
    return {v: top[v][:, -1:] + y[:, i * ne:(i + 1) * ne] for i, v in enumerate(se.VARS)}
