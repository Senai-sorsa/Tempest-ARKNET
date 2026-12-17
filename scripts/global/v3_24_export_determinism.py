"""V3-24 export determinism (V3_FINAL_PLAN sec 4): does a member's output depend on the other rows of the call?

The served graph is dynamic INT8 (onnxruntime quantize_dynamic): activations are quantised with a scale taken from the
min / max of the whole input tensor of each call, so one row's output can change with the batch it rides in. That breaks
bit-for-bit code reuse (V3-20 corridors, V3-22 importance sampling, V3-23 pointwise maps) and makes results depend on
how a caller chunks its work. This bench measures it and compares export routes on the GX20 model (the only FP32 graph
on disk; bundle_v3 ships INT8 only):

  fp32      the FP32 graph
  fp16      onnxconverter-common float16, io kept FP32 (dropped if its output is non-finite: logged)
  d8_t      dynamic INT8 per-tensor (existing, = served route)
  d8_c      dynamic INT8 per-channel (existing)
  s8_t      static INT8 QDQ per-tensor (quantize_static, MatMul / Gemm only, QUInt8 activations / QInt8 weights, last products FP32)
  s8_c      static INT8 QDQ per-channel

Per variant: batch dependence (rows run in calls of 4096 vs 200 vs 4 rows: share of rows bit-identical, max |diff| over
ensemble sd), deviation from FP32 at the same noise (|diff| / ensemble sd, median and p99), CRPS change vs FP32 on the
2021 targets (mean |relative change| over columns, worst column), 200-row latency and 4096-row throughput on 4 threads,
size. Plus (section B) the served bundle_v3 INT8 through GlobalAtmosphere.raw on DEV-time inputs: one 200-row block vs
the same rows in calls of 4 vs the block run together with another place's block.

Rows: 2021 rows of the fit file (no DEV rows in it; a relative check, no locked year), like GX20 (0ek).
Pass rule (set before the run): a variant is deterministic if 100 % of rows are bit-identical across call sizes, accurate
if CRPS mean |rel| <= 0.1 % and worst column <= 0.3 % vs FP32. Recommended export = the fastest variant passing both.

    python scripts/global/v3_24_export_determinism.py <repo> [--tag v3_24_export_determinism] [--selfcheck]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
sys.path.insert(0, ROOT)
os.chdir(ROOT)

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_24_export_determinism"
SELF = "--selfcheck" in sys.argv
OUT = "data/kit/v3"
SRC = "data/kit/rebuild/gx20_onnx"
DATA = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25.npz"
MODEL = "models/rebuild/ra78h_tz1k.pt"
N_COND, M = (24, 8) if SELF else (800, 64)
N_CAL = 64 if SELF else 512
CALLS = (4096, 200, 4)
LOG = os.path.join(OUT, TAG + ("_selfcheck" if SELF else "") + ".log")


def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


def run(sess, feed, chunk):
    n = len(feed["cond"])
    return np.concatenate([sess.run(None, {k: v[i:i + chunk] for k, v in feed.items()})[0] for i in range(0, n, chunk)])


class Reader:
    """CalibrationDataReader over calibration rows: batches of 256 rows with fresh noise."""

    def __init__(self, feed, bs=256):
        self.feed, self.bs, self.i = feed, bs, 0

    def get_next(self):
        if self.i >= len(self.feed["cond"]):
            return None
        out = {k: v[self.i:self.i + self.bs] for k, v in self.feed.items()}
        self.i += self.bs
        return out

    def rewind(self):
        self.i = 0


def make_feed(cond, m, w, rng):
    c = np.repeat(np.asarray(cond, np.float32), m, 0)
    e = rng.standard_normal((len(c), w.noise_dim)).astype(np.float32)
    x = (rng.chisquare(w.nu, (len(c), w.chi_dims)) if w.nu else np.ones((len(c), 1))).astype(np.float32)
    return {"cond": c, "eps": e, "chi": x}


def build_variants(w, cal_feed, vdir):
    import onnx
    from onnxconverter_common import float16
    from onnxruntime.quantization import CalibrationDataReader, QuantFormat, QuantType, quantize_static
    from tempest import export_onnx as E
    f32 = os.path.join(SRC, "generator_fp32.onnx")
    paths = {"fp32": f32, "d8_t": os.path.join(SRC, "generator_int8_tensor.onnx"), "d8_c": os.path.join(SRC, "generator_int8_channel.onnx")}
    os.makedirs(vdir, exist_ok=True)
    p16 = os.path.join(vdir, "generator_fp16c.onnx")
    if not os.path.exists(p16):
        # the plain conversion leaves the model's own Cast(to=float) nodes with a float16-typed output (load error);
        # blocking Cast hangs the converter. Point those casts at float16, as the converted graph around them expects.
        m16 = float16.convert_float_to_float16(onnx.load(f32), keep_io_types=True)
        vi = {v.name: v.type.tensor_type.elem_type for v in m16.graph.value_info}
        for nd in m16.graph.node:
            if nd.op_type == "Cast" and vi.get(nd.output[0]) == onnx.TensorProto.FLOAT16:
                for at in nd.attribute:
                    if at.name == "to" and at.i == onnx.TensorProto.FLOAT:
                        at.i = onnx.TensorProto.FLOAT16
        onnx.save(m16, p16)
    try:
        from tempest.export_onnx import session
        probe = {k: v[:64] for k, v in cal_feed.items()}
        if not np.isfinite(session(p16, 1).run(None, probe)[0]).all():
            raise ValueError("non-finite FP16 output: raw cond has a ~5e13 column (index 10); its FP16 cast overflows before the in-graph normalisation")
        paths["fp16"] = p16
    except Exception as err:   # FP16 is an extra arm: record and go on
        log("fp16 skipped:", str(err)[:300])
    keep = E._last_products(f32)

    class R(Reader, CalibrationDataReader):
        pass

    for name, pc in (("s8_t", False), ("s8_c", True)):   # MatMul / Gemm only, as the dynamic route (all ops incl. norms: CRPS +105 %)
        p = os.path.join(vdir, f"generator_{name}_mm.onnx")
        if not os.path.exists(p):
            quantize_static(f32, p, R(cal_feed), quant_format=QuantFormat.QDQ, activation_type=QuantType.QUInt8,
                            weight_type=QuantType.QInt8, per_channel=pc, nodes_to_exclude=keep, op_types_to_quantize=["MatMul", "Gemm"])
        paths[name] = p
    return paths


def section_a(paths, w, feed, y, n, m):
    from tempest.export_onnx import session
    from tempest.generator.sample import standard_pressure
    from tempest.scoring.score import crps_ensemble
    res, outs = {}, {}
    off = None
    if w.sp_offset is not None:
        j, ec = w.sp_offset
        off = (j, standard_pressure(feed["cond"][::m, ec].astype(np.float64)).astype(np.float32))
    for k, p in paths.items():
        sess = session(p, 4)
        big = run(sess, feed, CALLS[0])
        r = {"mb": os.path.getsize(p) / 1e6}
        sd = big.reshape(n, m, -1).std(1).repeat(m, 0) + 1e-12
        for ch in CALLS[1:]:
            o = run(sess, feed, ch)
            same = np.all(o == big, 1)
            r[f"bitid_{ch}"] = float(same.mean())
            r[f"maxdev_sd_{ch}"] = float((np.abs(o - big) / sd).max())
        outs[k] = big
        s = big.reshape(n, m, -1).copy()
        if off is not None:
            s[..., off[0]] += off[1][:, None]
        r["crps_col"] = np.nanmean(crps_ensemble(s, y), 0)
        one = {q: v[:200] for q, v in feed.items()}
        sess.run(None, one)
        ts = []
        for _ in range(30):
            t = time.perf_counter()
            sess.run(None, one)
            ts.append(time.perf_counter() - t)
        r["ms_200"] = float(np.median(ts) * 1000)
        blk = {q: v[:4096] for q, v in feed.items()}
        t = time.perf_counter()
        for _ in range(3):
            sess.run(None, blk)
        r["rows_per_s"] = float(3 * 4096 / (time.perf_counter() - t))
        res[k] = r
        log(f"{k}: {r['mb']:.1f} MB; bit-identical 200-row {r['bitid_200']:.3f} 4-row {r['bitid_4']:.3f}; "
            f"max dev/sd 200 {r['maxdev_sd_200']:.2e} 4 {r['maxdev_sd_4']:.2e}; {r['ms_200']:.2f} ms / 200 rows, {r['rows_per_s']:.0f} rows/s")
    ref = outs["fp32"]
    sd = ref.reshape(n, m, -1).std(1).repeat(m, 0) + 1e-12
    c0 = res["fp32"]["crps_col"]
    for k, r in res.items():
        d = np.abs(outs[k] - ref) / sd
        r["dev_sd_p50"], r["dev_sd_p99"] = float(np.median(d)), float(np.quantile(d, 0.99))
        with np.errstate(divide="ignore", invalid="ignore"):
            rel = np.where(c0 > 0, r["crps_col"] / np.where(c0 > 0, c0, 1.0) - 1, np.nan)
        r["crps_rel_mean"], r["crps_rel_abs"], r["crps_rel_worst"] = float(np.nanmean(rel)), float(np.nanmean(np.abs(rel))), float(np.nanmax(np.abs(rel)))
        r["det"] = bool(r["bitid_200"] == 1.0 and r["bitid_4"] == 1.0)
        r["acc"] = bool(r["crps_rel_abs"] <= 0.001 and r["crps_rel_worst"] <= 0.003)
        r.pop("crps_col")
        log(f"{k}: vs fp32 dev/sd p50 {r['dev_sd_p50']:.2e} p99 {r['dev_sd_p99']:.2e}; CRPS rel mean {100 * r['crps_rel_mean']:+.4f} % "
            f"|rel| {100 * r['crps_rel_abs']:.4f} % worst {100 * r['crps_rel_worst']:.4f} %; det {r['det']} acc {r['acc']}")
    return res


def section_b():
    """Served bundle_v3 INT8 via GlobalAtmosphere.raw: one 200-row block alone vs calls of 4 vs mixed with another block."""
    import pandas as pd
    from tempest.output.global_atmosphere import GlobalAtmosphere
    atm = GlobalAtmosphere(threads=4)
    places = [(28.5, -80.6, "2022-02-10 12:00"), (34.7, -120.6, "2023-01-15 00:00"), (45.9, 63.3, "2022-07-04 06:00"),
              (5.2, -52.8, "2023-06-20 18:00")][: 2 if SELF else 4]
    blocks = []
    for i, (la, lo, t) in enumerate(places):
        rng = np.random.default_rng([24, i])
        drv, _ = atm.drivers(pd.Timestamp(t), 200, rng)
        c, _ = atm.cond(la, lo, pd.Timestamp(t), drv)
        blocks.append((c, atm.noise(200, rng)))
    res = []
    for i, (c, nz) in enumerate(blocks):
        alone = atm.raw(c, None, nz)
        sd = alone.std(0) + 1e-12
        four = np.concatenate([atm.raw(c[j:j + 4], None, tuple(a[j:j + 4] for a in nz)) for j in range(0, 200, 4)])
        c2, nz2 = blocks[(i + 1) % len(blocks)]
        mix = atm.raw(np.concatenate([c, c2]), None, tuple(np.concatenate([a, b]) for a, b in zip(nz, nz2)))[:200]
        r = {"bitid_4": float(np.all(four == alone, 1).mean()), "bitid_mix": float(np.all(mix == alone, 1).mean()),
             "maxdev_sd_4": float((np.abs(four - alone) / sd).max()), "maxdev_sd_mix": float((np.abs(mix - alone) / sd).max()),
             "p99dev_sd_4": float(np.quantile(np.abs(four - alone) / sd, 0.99)), "p99dev_sd_mix": float(np.quantile(np.abs(mix - alone) / sd, 0.99))}
        res.append(r)
        log(f"served block {i} {places[i]}: bit-identical 4-row {r['bitid_4']:.3f} mixed {r['bitid_mix']:.3f}; dev/sd 4-row p99 {r['p99dev_sd_4']:.2e} "
            f"max {r['maxdev_sd_4']:.2e}; mixed p99 {r['p99dev_sd_mix']:.2e} max {r['maxdev_sd_mix']:.2e}")
    return res


def main():
    import torch
    from tempest import export_onnx as E
    from tempest.generator.train import load_npz
    os.makedirs(OUT, exist_ok=True)
    log(f"V3-24 start: {N_COND} conditions x {M} samples, calibration {N_CAL} x 4, calls {CALLS}")
    d = load_npz(DATA)
    yr = np.asarray(d["year"])
    idx = np.flatnonzero(yr == 2021)
    assert len(idx) and yr[idx].max() <= 2021
    pick = np.random.default_rng(0).choice(idx, N_COND + N_CAL, replace=False)
    ev, ca = np.sort(pick[:N_COND]), np.sort(pick[N_COND:])
    w = E.Wrapped(torch.load(MODEL, map_location="cpu", weights_only=True)).eval()
    assert d["cond"].shape[1] == 86 and M % w.K == 0
    feed = make_feed(d["cond"][ev], M, w, np.random.default_rng(1))
    cal = make_feed(d["cond"][ca], w.K, w, np.random.default_rng(2))
    y = np.asarray(d["target"][ev], np.float32)
    vdir = os.path.join(OUT, TAG + ("_selfcheck" if SELF else "") + "_onnx")
    paths = build_variants(w, cal, vdir)
    log("variants", {k: os.path.basename(v) for k, v in paths.items()})
    a = section_a(paths, w, feed, y, N_COND, M)
    if SELF:
        assert a["fp32"]["crps_rel_abs"] == 0.0 and a["fp32"]["dev_sd_p99"] == 0.0, "fp32 against itself must be exact"
        assert all(np.isfinite(v["crps_rel_abs"]) for v in a.values())
    b = section_b()
    ok = [k for k, r in a.items() if r["det"] and r["acc"]]
    best = max(ok, key=lambda k: a[k]["rows_per_s"]) if ok else None
    res = {"variants": a, "served": b, "pass_det_acc": ok, "recommended": best,
           "rule": "det: 100 % rows bit-identical at 200- and 4-row calls vs 4096; acc: CRPS mean |rel| <= 0.1 %, worst col <= 0.3 % vs fp32"}
    with open(os.path.join(OUT, TAG + ("_selfcheck" if SELF else "") + ".json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    log(f"DONE det+acc {ok}; recommended {best}")
    if SELF:
        log("SELFCHECK OK")


if __name__ == "__main__":
    main()
