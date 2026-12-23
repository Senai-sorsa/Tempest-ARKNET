"""GX20 build-check (freeze-held, no shipping): INT8 export of the rebuild model, per-tensor vs per-channel, 2021 rows (fit file has no DEV rows).
Rule (0ek, set before the run): a variant passes if |CRPS rel change| mean-abs <= 0.3 % and shear q99.9 change <= 1 % vs FP32."""
import json, os, sys
import numpy as np, torch
from tempest import export_onnx as E
from tempest.generator.train import load_npz

model, data, out = sys.argv[1], sys.argv[2], sys.argv[3]
d = load_npz(data)
yr = np.asarray(d["year"])
idx = np.flatnonzero(yr == 2021)   # fit file stops at 2021 (no DEV rows); INT8 vs FP32 is relative, 2021 = T15 selection year, lock-safe
assert len(idx) and yr[idx].max() <= 2021
idx = np.sort(np.random.default_rng(0).choice(idx, min(2000, len(idx)), replace=False))
ck = torch.load(model, map_location="cpu", weights_only=True)
w, f32 = E.export(ck, out, d["cond"].shape[1])
from onnxruntime.quantization import QuantType, quantize_dynamic
res = {}
for name, pc in (("tensor", False), ("channel", True)):
    i8 = os.path.join(out, f"generator_int8_{name}.onnx")
    quantize_dynamic(f32, i8, weight_type=QuantType.QInt8, per_channel=pc, nodes_to_exclude=E._last_products(f32))
    r = E.gates({"fp32": f32, "int8": i8}, w, d["cond"][idx], d["target"][idx], 100, threads=4)
    keep = {k: r[k] for k in ("int8_crps_rel", "int8_crps_rel_abs", "int8_crps_rel_worst_col", "int8_tail_rel", "int8_mb") if k in r}
    keep["pass"] = abs(r["int8_crps_rel_abs"]) <= 0.003 and abs(r["int8_tail_rel"]) <= 0.01
    res[name] = keep
    print(name, json.dumps(keep), flush=True)
json.dump(res, open(os.path.join(out, "gx20.json"), "w"), indent=1)
print("GX20 done", flush=True)
