"""Tail-cell score ratio, our stack / the reference model, with gate thresholds and with 2019-21 thresholds. Ratios only. CPU, prints only."""
import sys
sys.argv = [sys.argv[0], "a"]
s = open(__file__.replace("tail_ratio", "tail_threshold"), encoding="utf-8").read(); s = s.split('acc = np.zeros')[0] + "src = " + s.split("\nsrc = ")[1].split("\nal = {")[0]
exec(s.replace("tail_threshold", "tail_ratio"))
q = np.load(B + "dev_gram.npz"); assert list(q["case"]) == kc; ref = {v: q[v][kd].astype(float) for v in RE.V}
print("members", X["u"].shape[1], ref["u"].shape[1]); T = {o: (tail(X, o), tail(ref, o)) for o in (True, False)}
rt = lambda a, b: (lambda m: a[m].sum() / b[m].sum())(np.isfinite(a) & np.isfinite(b))
print("cell                 gate thresholds   2019-21 thresholds")
for k in T[True][0]: print(f"{k:22s} {rt(T[True][0][k], T[True][1][k]):.3f}   {rt(T[False][0][k], T[False][1][k]):.3f}")
