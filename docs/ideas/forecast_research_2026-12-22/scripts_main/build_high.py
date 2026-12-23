"""Shared sample for the forecast research: one month of HRES at all its valid times, 10 leads, 400 points, with ERA5 and the served nets' output.
python build_high.py YYYYMM OUTDIR. build_cube.py with one change, the points: every balloon station on ground >= 1.5 km (grid) within 150 m of the grid ground,
without the held stations and the locked places.
err = fc - obs, mu and sd = raw output of the modeF_v2_full nets (no balloon layers: the truth here is ERA5)."""
import os, sys, numpy as np, onnxruntime as ort
from tempest.geo import global_store as gs, points as gp, holdout as ho
from tempest.ingest.igra_to_heights import load as igra
from tempest.forecast import modeF_global as mf
from tempest.profiles.to_heights import PROFILE
ym, out = sys.argv[1:3]
assert "201601" <= ym <= "202212"
pts = gs.points(gs.STORE)
idx = gp.select(pts, None)
with np.load(gs.HRES + "/points.npz") as d:
    held = set(d["held_igra"].tolist()); st = np.array([(s != "") and (s not in held) for s in d["igra"].tolist()])
idx = np.array([i for i in idx if st[i]])
h = gs.hres(ym, gs.HRES); m, oro = mf.hres_month(h, pts, True)
idx = idx[(oro[idx] >= 1500) & ~ho.locked_mask(pts["lat"][idx], pts["lon"][idx])]
with np.load(gs.HRES + "/points.npz") as d: ig = d["igra"]
def near(i):
    f = f"data/igra_heights/{ig[i]}.npz"
    if not os.path.exists(f): return False
    el = igra(f)["elev"]; return len(el) > 0 and abs(float(el[-1]) - float(oro[i])) <= 150
p = np.array([i for i in np.sort(idx) if near(i)]); print(len(p), "stations", ig[p].tolist())
name = ym[:4] + "-" + ym[4:]
e = gs.month(name, gs.STORE, clip_rh=False)
B = "models/global/modeF_v2_full/"
t = np.load(B + "tables.npz"); xm, xs, ys = t["xm"], t["xs"], t["ys"]
o = ort.SessionOptions(); o.intra_op_num_threads = 4
S = [ort.InferenceSession(B + f, o, providers=["CPUExecutionProvider"]) for f in ("corrector.onnx", "corrector_m1.onnx")]
D = mf.D; R = {k: [] for k in ("err", "mu", "sd", "lead_h", "vi")}; V, O = [], []
valid = np.asarray(h["valid"], "datetime64[h]"); ev = np.asarray(e["valid_time"], "datetime64[h]")
for vt in np.unique(valid):
    j = np.flatnonzero(ev == vt)
    if not len(j): continue
    ob, _ = gs.profiles(e, pts, p, t=slice(j[0], j[0] + 1), oro_m=oro[p]); ob = np.concatenate([ob[v][0] for v in PROFILE], -1).astype(np.float32)
    ii = np.flatnonzero(valid == vt); ii = ii[np.argsort(h["lead_h"][ii])][1::2]
    for i in ii:
        fc, _ = gs.profiles(m, pts, p, t=slice(i, i + 1), oro_m=oro[p]); fc = np.concatenate([fc[v][0] for v in PROFILE], -1).astype(np.float32)
        L = int(h["lead_h"][i])
        r = dict(fc=fc, lat=pts["lat"][p], lon=pts["lon"][p], oro=oro[p], valid=np.full(len(p), vt), lead_h=np.full(len(p), L))
        x = ((mf.inputs(r) - xm) / xs).astype(np.float32); q = [s.run(None, {"x": x})[0] for s in S]
        mus = np.stack([a[:, :D] * ys for a in q]); sds = np.stack([np.exp(np.clip(a[:, D:], -7, 5)) * ys for a in q])
        R["err"].append((fc - ob).astype(np.float16)); R["mu"].append(mus.mean(0).astype(np.float16))
        R["sd"].append(np.sqrt((sds ** 2).mean(0) + mus.var(0)).astype(np.float16)); R["lead_h"].append(L); R["vi"].append(len(V))
    V.append(vt); O.append(ob)
np.savez(f"{out}/cube_{ym}.npz", obs=np.stack(O), valid=np.array(V), lat=pts["lat"][p], lon=pts["lon"][p], oro=oro[p], point=p, **{k: np.stack(v) if k in ("err", "mu", "sd") else np.array(v) for k, v in R.items()})
print(ym, np.stack(R["err"]).shape, flush=True)
