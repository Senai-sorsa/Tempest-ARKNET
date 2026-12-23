"""Varimax factors (columns also scaled by their rms) + the fine-tune 'dose' profile + off-front arms. Repo root."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io, contextlib, numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from factors import *
def varimax(P, it=200):
    R = np.eye(P.shape[1])
    for _ in range(it):
        B = P @ R; u, s, vt = np.linalg.svd(P.T @ (B ** 3 - B * (B ** 2).mean(0))); R = u @ vt
    return P @ R
for k, q in (("training", 6), ("post", 5)):
    with contextlib.redirect_stdout(io.StringIO()): lab, Z, n = clusters(k)
    Z = np.clip(Z, -8, 8); W = Z / np.sqrt((Z ** 2).mean(0)); W = W / np.linalg.norm(W, axis=1, keepdims=True)
    e, V = np.linalg.eigh(W.T @ W / len(W)); e, V = e[::-1], V[:, ::-1]
    print(f"\n== {k} varimax q={q}: total share {100*e[:q].sum():.0f}%  eig {(100*e[:8]).round(1)}")
    F = varimax(V[:, :q] * np.sqrt(e[:q])); F = F[:, np.argsort(-(F ** 2).sum(0))]
    for i in range(q):
        v = F[:, i] / np.linalg.norm(F[:, i]); v = v * np.sign(v[np.argmax(abs(v))]); o = np.argsort(-abs(v))
        s = W @ v; t = np.argsort(s)
        print(f" V{i+1} {100*(F[:,i]**2).sum():.0f}%: " + ", ".join(f"{sh[j]} {v[j]:+.2f}" for j in o[:11]))
        print("    imp: " + " || ".join(f"{lab[j][:62]} {s[j]:+.2f}" for j in t[:4]) + "\n    dmg: " + " || ".join(f"{lab[j][:62]} {s[j]:+.2f}" for j in t[::-1][:4]))
print("\n== dose arms (rel %, only lr/steps differ)")
print(" " * 46 + " ".join(f"{s[-9:]:>9}" for s in sh))
for r in L:
    if r["kind"] == "training" and len(r["cells"]) == 35:
        d = {k for k in r["config_diff"] if k not in {"seed", "eval_every", "keep_last", "patience", "val_rows"}}
        if d <= {"lr", "steps"} and d:
            x = vec(r); print(f"{(r['base']+'>'+r['variant'])[:32]:32} {str({k: r['config_diff'][k][1] for k in d})[:26]:26} " + " ".join(f"{a:+.1f}" for a in x))
print("\n== off-front: arms better in both ends")
lo = [sh.index(s) for s in ("T 0-1", "T 1-5", "v 0-1", "tw:spd>q90 0-1", "tw:spd>q90 5-12", "vshear_0_1")]
hi = [sh.index(s) for s in ("T 12-18", "minT_5_18", "tw:T<q10 12-18", "T 5-12")]
for k in ("training", "post", "data", "arch"):
    R, X = K[k]; Z = X / sd; a, b = Z[:, lo].mean(1), Z[:, hi].mean(1); print(k, "corr low-group vs high-group", np.corrcoef(a, b)[0, 1].round(2), "quadrants (better,better) (b,w) (w,b) (w,w):", [int(((a < 0) == p).__and__((b < 0) == q).sum()) for p, q in ((1, 1), (1, 0), (0, 1), (0, 0))])
    m = np.maximum(a, b); 
    for i in np.argsort(m)[:14]: print(f"  {k} max {m[i]:+.2f} low {a[i]:+.2f} high {b[i]:+.2f} worst {sh[np.argmax(Z[i])]} {X[i].max():+.2f}% gate {(R[i]['gate'] or {}).get('verdict')} {R[i]['base'][:30]} > {R[i]['variant'][:44]} | {key(R[i])[:90] if k!='post' else ''}")
