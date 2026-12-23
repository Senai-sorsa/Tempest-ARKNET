"""V3 s2.03: static INT8 (tempest.export_onnx.quantise_static, opt-in) of the shipped bundle_v3 generator vs its FP32 graph on DEV.

The bundle ships the dynamic INT8 graph only, so the FP32 graph is re-exported from the bundle's checkpoint
(pool_generator_global_v3_s0.pt, G4_v3 pack copy) into data/kit/v3/<tag>_onnx/ and checked against the served INT8 on the
same rows. Static calibration rows: b5 cases (2019-21, <= fit) through GlobalAtmosphere.cond, 8 noise draws each.
DEV: rebuild-bench dev cases of 2022-23 only (2024 rows skipped, never read), the full GlobalAtmosphere.sample path
(calibration + blend) with ga.sess swapped per graph, seed = case index (same noise for every graph). CRPS of u, v, T at the
44 bench heights vs IGRA truth, per variable and band; pass rule (plan row): |relative CRPS change vs FP32| <= 0.5 % per
variable. Also logs the ONNX opset and whether Asinh (physics review) appears and runs.

    python scripts/global/v3_s203_static_int8.py [--tag s203] [--limit N] [--selfcheck]
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import earthgram_global as EG  # noqa: E402

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "s203"
LIMIT = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 0
SELF = "--selfcheck" in sys.argv
CKPT = "data/pack_home/x/results_G4_v3_ckpt_generator_global_v3_20261130/results/G4_v3/pool_generator_global_v3_s0.pt"
BUNDLE = "models/global/bundle_v3"
RB = "data/kit/rebuild"
ODIR = os.path.join("data/kit/v3", TAG + "_onnx")
LOG = os.path.join("data/kit/v3", TAG + ".log")
GATE = 0.005
BANDS = {"0-1km": (0, 1000), "1-5km": (1000, 5000), "5-12km": (5000, 12000), "12-18km": (12000, 18001)}


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def rel(a, b):
    return float(a / b - 1.0)


def selfcheck():
    assert rel(1.004, 1.0) < GATE and rel(1.006, 1.0) > GATE
    yr = pd.to_datetime(pd.Series(["2022-01-01", "2024-06-01", "2023-12-31"])).dt.year.to_numpy()
    assert list(np.flatnonzero(np.isin(yr, (2022, 2023)))) == [0, 2]   # 2024 rows dropped
    H = EG.heights()
    m = {k: (H >= lo) & (H < hi) for k, (lo, hi) in BANDS.items()}
    assert sum(int(v.sum()) for v in m.values()) == len(H)               # bands cover every height once
    print("selfcheck ok")


def main():
    if SELF:
        return selfcheck()
    import onnx
    import torch
    from tempest import export_onnx as E
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.runtime.onnx import session
    from tempest.scoring.score import physical_names
    if os.path.exists(LOG):
        raise SystemExit(f"{LOG} exists: never overwritten, pick another --tag")
    os.makedirs(ODIR, exist_ok=True)
    ga = GlobalAtmosphere(BUNDLE)
    served = ga.sess
    f32 = os.path.join(ODIR, "generator_fp32.onnx")
    w = None
    if not os.path.exists(f32):
        w, f32 = E.export(torch.load(CKPT, map_location="cpu", weights_only=True), ODIR, len(ga.names))
    m32 = onnx.load(f32)
    ops = sorted({n.op_type for n in m32.graph.node})
    log(f"fp32 graph: opset {[(o.domain or 'ai.onnx', o.version) for o in m32.opset_import]}, Asinh {'Asinh' in ops}, ops {ops}")

    # calibration rows: b5 cases (2019-21)
    b5 = pd.read_csv(os.path.join(RB, "b5_cases.csv"))
    assert pd.to_datetime(b5.time_utc).dt.year.max() <= 2021
    rng = np.random.default_rng(0)
    pick = b5.iloc[np.sort(rng.choice(len(b5), 256, replace=False))]
    conds = []
    for r in pick.itertuples():
        t = pd.Timestamp(r.time_utc)
        drv, _ = ga.drivers(t, 8, rng)
        conds.append(ga.cond(r.lat, r.lon, t, drv)[0])
    c = np.concatenate(conds)
    e, x = ga.noise(len(c), rng)
    c = np.concatenate([c, c[np.arange(-len(c) % ga.K) % len(c)]])
    e, x = (np.concatenate([a, a[np.arange(-len(a) % ga.K) % len(a)]]) for a in (e, x))
    feed = {"cond": c, "eps": e, "chi": x}
    s8 = os.path.join(ODIR, "generator_int8_static.onnx")
    if not os.path.exists(s8):
        s8 = E.quantise_static(f32, ODIR, feed)
    sess = {"fp32": session(f32), "int8_dyn": served, "int8_static": session(s8)}
    # same model? fp32 export vs served dynamic INT8 on the calibration rows
    probe = {k: v[:2048] for k, v in feed.items()}
    o = {k: s.run(None, probe)[0] for k, s in sess.items()}
    sd = o["fp32"].reshape(-1, ga.K, o["fp32"].shape[1]).std(1).mean(0) + 1e-6
    for k in ("int8_dyn", "int8_static"):
        d = np.abs(o[k] - o["fp32"]) / sd
        log(f"{k} vs fp32 on b5 rows: |diff|/member-sd median {np.median(d):.4f} p99 {np.quantile(d, 0.99):.4f}")
    assert np.median(np.abs(o["int8_dyn"] - o["fp32"]) / sd) < 0.1, "re-exported FP32 graph is not the served model"
    for k, s in sess.items():
        one = {q: v[:100] for q, v in feed.items()}
        s.run(None, one)
        t0 = time.perf_counter()
        for _ in range(20):
            s.run(None, one)
        mb = os.path.getsize({"fp32": f32, "int8_dyn": os.path.join(BUNDLE, "generator_int8.onnx"), "int8_static": s8}[k]) / 1e6
        log(f"{k}: {mb:.1f} MB, {(time.perf_counter() - t0) / 20 * 1000:.2f} ms / 100 rows")
    # batch dependence: 200 rows alone vs inside a 2048-row call
    for k in ("int8_dyn", "int8_static"):
        a = sess[k].run(None, {q: v[:200] for q, v in probe.items()})[0]
        log(f"{k}: rows bit-identical 200-row call vs 2048-row call: {np.mean(np.all(a == o[k][:200], 1)) * 100:.1f} %")

    # DEV 2022-23
    cases = pd.read_csv(os.path.join(RB, "dev_cases.csv"))
    yr = pd.to_datetime(cases.time_utc).dt.year.to_numpy()
    keep = np.flatnonzero(np.isin(yr, (2022, 2023)))
    if LIMIT:
        keep = keep[:LIMIT]
    zt = np.load(os.path.join(RB, "dev_truth.npz"))
    assert list(zt["case"]) == cases.case.tolist()
    H = EG.heights()
    names = physical_names()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    y = {v: zt[v][keep].astype(float) for v in EG.VARS}
    ens = {k: {v: np.empty((len(keep), EG.M, len(H))) for v in EG.VARS} for k in sess}
    t0 = time.time()
    for j, i in enumerate(keep):
        r = cases.iloc[i]
        for k, s in sess.items():
            ga.sess = s
            xx, _ = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=int(i), elevation=float(r.elev))
            for v in EG.VARS:
                ens[k][v][j] = xx[:EG.M, col[v]]
        if j % 100 == 0:
            log(f"{j}/{len(keep)} {time.time() - t0:.0f} s")
    ga.sess = served
    out, ok = {}, True
    for v in EG.VARS:
        cr = {k: EG.crps(ens[k][v], y[v]) for k in sess}            # (n, D)
        base = np.nanmean(cr["fp32"])
        for k in ("int8_dyn", "int8_static"):
            rv = rel(np.nanmean(cr[k]), base)
            bands = {b: rel(np.nanmean(cr[k][:, (H >= lo) & (H < hi)]), np.nanmean(cr["fp32"][:, (H >= lo) & (H < hi)])) for b, (lo, hi) in BANDS.items()}
            out[f"{k}_{v}"] = dict(rel=rv, bands=bands)
            log(f"{k} {v}: CRPS fp32 {base:.4f} rel {rv * 100:+.3f} %  " + "  ".join(f"{b} {q * 100:+.3f} %" for b, q in bands.items()))
            if k == "int8_static":
                ok &= abs(rv) <= GATE
    res = dict(cases=int(len(keep)), gate=GATE, asinh="Asinh" in ops, out=out, verdict="PASS" if ok else "FAIL")
    with open(os.path.join("data/kit/v3", TAG + ".json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    log(f"RESULT s2.03 static INT8 vs FP32 on DEV ({len(keep)} cases): {res['verdict']}")


if __name__ == "__main__":
    main()
