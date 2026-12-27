"""mr.13: true INT8 export of one seed file, one graph per keep mode (tempest/export_onnx.py fp32_products), each against FP32 on 2021 rows.
Rule (docs/plans/V3_SPRINT_PLAN.md mr.13): CRPS +.3 % or less against FP32, 99.9th percentile shear within 1 %; the smallest keep mode that passes ships.
usage: python scripts/global/v3_mr13_int8.py --model models/rebuild/gxs_lr4nf4k_s100.pt --out models/global/int8_mr13/s100 [--keep legacy,last,head,none] [--rows 2000] [--smoke]
Writes <out>/<keep>/generator_int8.onnx and <out>/mr13.json (never over an old one)."""
import argparse, json, os, sys, time

import numpy as np, torch

sys.path.insert(0, ".")
from tempest import export_onnx as E
from tempest.generator.train import load_npz

DATA = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"


def rows(path, n):
    d = load_npz(path)
    yr = np.asarray(d["year"]); idx = np.flatnonzero(yr == 2021)
    idx = np.sort(np.random.default_rng(0).choice(idx, min(n, len(idx)), replace=False))
    return d["cond"][idx], d["target"][idx]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True); ap.add_argument("--out", required=True); ap.add_argument("--data", default=DATA)
    ap.add_argument("--keep", default="legacy,last,head,none"); ap.add_argument("--rows", type=int, default=2000)
    ap.add_argument("--threads", type=int, default=4); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    dst = os.path.join(a.out, "mr13.json")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: use a new --out")
    torch.set_num_threads(a.threads)
    cond, y = rows(a.data, 100 if a.smoke else a.rows)
    os.makedirs(a.out, exist_ok=True)
    w, f32 = E.export(torch.load(a.model, map_location="cpu", weights_only=True), a.out, cond.shape[1])
    out = {"model": os.path.basename(a.model), "rows": len(cond), "smoke": a.smoke, "fp32_mb": os.path.getsize(f32) / 1e6}
    from onnxruntime.quantization import QuantType, quantize_dynamic
    for k in a.keep.split(","):
        t = time.time(); os.makedirs(os.path.join(a.out, k), exist_ok=True); i8 = os.path.join(a.out, k, "generator_int8.onnx")
        fp = E.fp32_products(f32, k)
        quantize_dynamic(f32, i8, weight_type=QuantType.QInt8, nodes_to_exclude=fp)
        r = E.gates({"fp32": f32, "int8": i8}, w, cond, y, 100, threads=a.threads)
        out[k] = {q: r[q] for q in ("int8_mb", "int8_crps_rel", "int8_crps_rel_abs", "int8_crps_rel_worst_col", "int8_tail_rel", "int8_ms_per_100", "fp32_ms_per_100", "fp32_vs_torch_maxabs")}
        out[k] |= {"products_fp32": len(fp), "pass": bool(r["int8_crps_rel_abs"] <= .003 and abs(r["int8_tail_rel"]) <= .01)}
        print(k, json.dumps(out[k]), f"{time.time() - t:.0f}s", flush=True)
    with open(dst, "w") as fh:
        json.dump(out, fh, indent=1)
