"""T5. Reynolds operator: average the net over the mirror group. Second look = the same column reflected (v -> -v, lat -> -lat, season + 182 days),
the answer reflected back. If the truth is close to mirror-symmetric, averaging over the group can only lower a convex score. No training.
KILL RULE (before the run): 2022, days 1, 5, 10. Go on only if CRPS is >= .5 % better than served in >= 8 of 16 cells at day 5 and no cell on any of the
three days is > .5 % worse (CI > 0). Placebo: the same second look WITHOUT the reflection of v (should be worse than the true mirror)."""
import os
import onnxruntime as ort
from common import *
from fclib import BANDS
from tempest.forecast import modeF_global as mf
B = "models/global/modeF_v2_full/"; o = ort.SessionOptions(); o.intra_op_num_threads = 3
S = [ort.InferenceSession(B + f, o, providers=["CPUExecutionProvider"]) for f in ("corrector.onnx", "corrector_m1.onnx")]
xm, xs, ys = T["xm"], T["xs"], T["ys"]; vv = np.ones(D, np.float32); vv[VAR["v"]] = -1


def net(fc, lat, lon, oro, valid, lead):
    x = ((mf.inputs(dict(fc=fc, lat=lat, lon=lon, oro=oro, valid=valid, lead_h=lead)) - xm) / xs).astype(np.float32); q = [s.run(None, {"x": x})[0] for s in S]
    mu = np.stack([a[:, :D] * ys for a in q]); sd = np.stack([np.exp(np.clip(a[:, D:], -7, 5)) * ys for a in q])
    return mu.mean(0), (sd ** 2).mean(0) + mu.var(0)


P = 400; n = 60
CASES = [(m, t) for m in range(1, 13) for t in range(len(np.load(f"{os.environ['FC']}/cube_2022{m:02d}.npz")["valid"]))]; assert len(CASES) == n
for l in (0, 4, 9):
    out = {k: np.full((n, P, D), np.nan, np.float32) for k in ("served", "mirror", "placebo")}
    tt = -1
    for mon, t in CASES:
        tt += 1
        if t == 0: d = load(2022, [mon])
        fc = (d["obs"][t] + d["err"][t, l]).astype(np.float32); ok = np.isfinite(fc).all(1); r = -d["err"][t, l][ok]; a = [d[k][ok] for k in ("lat", "lon", "oro")]
        vt = np.full(ok.sum(), d["valid"][t].astype("datetime64[h]")); L = np.full(ok.sum(), d["lead_h"][t, l]); fc = fc[ok]
        m0, s0 = net(fc, *a, vt, L)
        if tt == 0: print("day", l + 1, "check against the cube: max |mu diff| / ys", np.abs((m0 - d["mu"][t, l][ok]) / ys).max())
        out["served"][tt][ok] = crps(r - m0, np.sqrt(s0))
        for k, f in (("mirror", vv), ("placebo", np.ones(D, np.float32))):
            m1, s1 = net(fc * f, -a[0], a[1], a[2], vt + np.timedelta64(182 * 24, "h"), L); m1 = m1 * f
            out[k][tt][ok] = crps(r - (m0 + m1) / 2, np.sqrt((s0 + s1) / 2 + (m0 - m1) ** 2 / 4))
    good = bad = 0
    for v, sl in VAR.items():
        for bn, (lo, hi) in BANDS.items():
            m = np.arange(D)[sl][(H >= lo) & (H <= hi)]; g = {k: 100 * np.array(boot(out[k][..., m], out["served"][..., m])) - 100 for k in ("mirror", "placebo")}
            good += g["mirror"][0] <= -.5; bad += (g["mirror"][0] > .5) & (g["mirror"][1] > 0)
            print(f"day {l+1} {v:2s} {bn:5s} mirror %+.2f [%+.2f, %+.2f]" % tuple(g["mirror"]), "placebo %+.2f" % g["placebo"][0])
    print("day", l + 1, "cells >= .5 % better:", good, " > .5 % worse:", bad)
