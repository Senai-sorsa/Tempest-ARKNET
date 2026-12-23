"""Factor analysis of the ledger's cell-change matrix (relative changes only). Run from the repo root.
Rows are scaled by seed noise (rms rel of pure-seed pairs), then clustered by lever so repeats do not count as evidence."""
import json, re, sys
from collections import defaultdict
import numpy as np
L = [json.loads(l) for l in open("docs/results/evidence/ledger.jsonl", encoding="utf-8")]
full = max((list(r["cells"]) for r in L), key=len)
order = ([f"crps {v} {b}" for v in "uvT" for b in ("0-1 km", "1-5 km", "5-12 km", "12-18 km")]
         + [f"tw {n} {b}" for n in ("spd>q90", "T>q90", "T<q10") for b in ("0-1 km", "1-5 km", "5-12 km", "12-18 km")]
         + ["vario u", "vario v", "vario T"] + [f"bwind {v} {k}" for v in "uv" for k in ("low", "high")]
         + ["jetmax_5_16", "minT_5_18", "ushear_0_1", "vshear_0_1"])
assert set(order) == set(full), set(full) ^ set(order)
sh = [c.replace(" km", "").replace("crps ", "").replace("tw ", "tw:") for c in order]
def vec(r): return np.array([100 * r["cells"][c][0] if c in r["cells"] else np.nan for c in order])
def key(r):
    if r["kind"] == "post":
        s = r["variant"][len(r["config"]):] if r["variant"].startswith(r["config"] or "~") else r["variant"].split(r["config"] or "~")[-1]
        b = r["base"].split(r["config"])[-1] if r["config"] and r["config"] in r["base"] else ""
        return f"{s}|vs|{b}"
    return ";".join(f"{k}={json.dumps(v[1])[:40]}<-{json.dumps(v[0])[:25]}" for k, v in sorted(r["config_diff"].items()) if k not in {"seed","eval_every","keep_last","patience","val_rows"})
K = {}
for k in ("seed", "training", "post", "data", "arch"):
    R = [r for r in L if r["kind"] == k and len(r["cells"]) == 35]
    X = np.array([vec(r) for r in R]); ok = np.isfinite(X).all(1) & (np.abs(X).max(1) < 15) & (np.abs(X).max(1) > 1e-6)
    K[k] = ([r for r, o in zip(R, ok) if o], X[ok]); print(k, "full rows", len(R), "kept", ok.sum(), "|max|>=15:", int((np.abs(X).max(1) >= 15).sum()))
sd = np.sqrt((K["seed"][1] ** 2).mean(0)); print("seed rms %:", dict(zip(sh, sd.round(2))))
def clusters(k):
    R, X = K[k]; g = defaultdict(list)
    for r, x in zip(R, X): g[key(r)].append(x / sd)
    return list(g), np.array([np.mean(v, 0) for v in g.values()]), np.array([len(v) for v in g.values()])
def pca(Z, lab, nm, q=5):
    # unit-length rows (direction only) so that a few huge arms do not define the axes; no centring: zero change is the origin
    U = Z / np.linalg.norm(Z, axis=1, keepdims=True)
    e, V = np.linalg.eigh(U.T @ U / len(U)); e, V = e[::-1], V[:, ::-1]
    rng = np.random.default_rng(0); null = []
    for _ in range(200):
        P = np.column_stack([rng.permutation(Z[:, j]) * rng.choice([-1, 1], len(Z)) for j in range(Z.shape[1])]); P /= np.linalg.norm(P, axis=1, keepdims=True)
        null.append(np.linalg.eigvalsh(P.T @ P / len(P))[::-1])
    p95 = np.quantile(null, .95, 0); nsig = int(np.argmin(e > p95)) if (e <= p95).any() else len(e)
    print(f"\n== {nm}: {len(Z)} clusters; share % {(100*e[:8]).round(1)}; null95 {(100*p95[:8]).round(1)}; n significant {nsig}; participation ratio {1/np.sum(e**2):.1f}")
    for i in range(q):
        v = V[:, i]; v = v * np.sign(v.sum() or 1); o = np.argsort(v)
        print(f" F{i+1}  + " + ", ".join(f"{sh[j]} {v[j]:+.2f}" for j in o[::-1][:8]) + "\n      - " + ", ".join(f"{sh[j]} {v[j]:+.2f}" for j in o[:8] if v[j] < -.05))
        s = U @ v; t = np.argsort(s); print("      arms-: " + " || ".join(f"{lab[j][:70]} {s[j]:+.2f}" for j in t[:4]) + "\n      arms+: " + " || ".join(f"{lab[j][:70]} {s[j]:+.2f}" for j in t[::-1][:4]))
    return e, V, U
if __name__ == "__main__":
    out = {}
    for k in ("training", "post"):
        lab, Z, n = clusters(k); print(k, "clusters", len(Z), "of rows", n.sum(), "largest", sorted(zip(n, lab))[::-1][:6]); out[k] = (lab, Z, n) + pca(Z, lab, k)
    lab, Z, n = [f"seed{i}" for i in range(len(K['seed'][1]))], K["seed"][1] / sd, None; out["seed"] = (lab, Z, n) + pca(Z, lab, "seed", 3)
    Vt, Vp, Vs = (out[k][4] for k in ("training", "post", "seed"))
    for a, b, A, B in (("training", "post", Vt, Vp), ("training", "seed", Vt, Vs)):
        print(f"subspace overlap top5 {a}/{b}: cos", np.linalg.svd(A[:, :5].T @ B[:, :5])[1].round(2), "(random 5-in-35 ~", np.median([np.linalg.svd(np.linalg.qr(np.random.default_rng(i).normal(size=(35,5)))[0].T @ B[:, :5])[1] for i in range(200)], 0).round(2), ")")
    for k in ("training", "post"):
        U = out[k][5]; C = np.corrcoef(out[k][1].T) if False else (lambda S: S / np.sqrt(np.outer(np.diag(S), np.diag(S))))(U.T @ U)
        ii, jj = np.triu_indices(35, 1); c = C[ii, jj]; o = np.argsort(c)
        print(f"\n{k}: uncentred corr, most positive: " + "; ".join(f"{sh[ii[t]]}~{sh[jj[t]]} {c[t]:.2f}" for t in o[::-1][:22]))
        print(f"{k}: most negative: " + "; ".join(f"{sh[ii[t]]}~{sh[jj[t]]} {c[t]:.2f}" for t in o[:16]))
        R2 = [1 - 1 / np.linalg.inv(C + 0.05 * np.eye(35))[j, j] / 1.05 for j in range(35)]; print("R2 from other cells (ridge .05):", {sh[j]: round(R2[j], 2) for j in np.argsort(R2)[::-1]})
