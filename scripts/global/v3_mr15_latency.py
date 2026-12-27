"""mr.15: run time and bundle size of the 3-seed recipe (12 networks) on the served 0-80 km call.
Rule (docs/plans/V3_SPRINT_PLAN.md mr.15): P95 <= 250 ms, 4 threads, warm, M = 100, 50 runs, the networks batched (one K = 12 graph)
and in turn (three K = 4 graphs); bundle < 75,000,000 bytes.
The timed call is tempest_arknet.api.profile(top 80 km, n = 100), as v3_s205_ship_gate.py. Only the network step is swapped: the
12 networks run on 2021 training rows of their own input list (the shipped input table is for bundle_v3's shorter list) and the
three seeds' mean / deviation swap is done on their output; the values passed on are bundle_v3's, so the scores mean nothing here.
Rows: 'm100' = 100 members per seed (the rule); 'm199' = whole calibration blocks per seed, what sample() draws today.
Not timed, because they are not in the served code yet: the lapse map and the AOA table for the longer input list.
usage: python scripts/global/v3_mr15_latency.py --int8 models/global/int8_mr13 [--keep none] [--clim <packed table>] --out <new.json> [--runs 50] [--smoke]
Builds <int8>/k12_<keep>/generator_int8.onnx once if missing. Run it with nothing else on the machine."""
import argparse, json, os, sys

for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = "4"                                   # before numpy / onnxruntime load
import numpy as np  # noqa: E402

sys.path[:0] = [".", "scripts/global"]
SEEDS = (100, 200, 300)


def k12(root, keep, model):
    """The three seed files' members in one graph -> its INT8 path."""
    d = os.path.join(root, f"k12_{keep}"); f = os.path.join(d, "generator_int8.onnx")
    if not os.path.exists(f):
        import torch
        from tempest import export_onnx as E
        ck = [torch.load(model.format(s), map_location="cpu", weights_only=True) for s in SEEDS]
        one = dict(ck[0], members=[m for c in ck for m in c["members"]])
        os.makedirs(d, exist_ok=True)
        _, f32 = E.export(one, d, rows(1).shape[1])
        f = E.quantise(f32, d, keep)
    return f


def mem():
    """(working set, its peak) of this process in MB; (nan, peak) off Windows."""
    if os.name != "nt":
        import resource
        return float("nan"), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3
    import ctypes
    from ctypes import wintypes as W

    class C(ctypes.Structure):
        _fields_ = [("cb", W.DWORD), ("faults", W.DWORD)] + [(k, ctypes.c_size_t) for k in ("peak", "now", "a", "b", "c", "d", "e", "f")]
    c = C(); c.cb = ctypes.sizeof(C)
    k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = W.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [W.HANDLE, ctypes.POINTER(C), W.DWORD]
    if not k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb):
        return float("nan"), float("nan")
    return c.now / 1e6, c.peak / 1e6


def rows(n):
    import v3_mr13_int8 as I8
    c = I8.rows(I8.DATA, 600)[0]
    return np.asarray(c, np.float32)[np.arange(n) % len(c)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--int8", required=True); ap.add_argument("--keep", default="none"); ap.add_argument("--clim", default="")
    ap.add_argument("--model", default="models/rebuild/gxs_lr4nf4k_s{}.pt")
    ap.add_argument("--out", required=True); ap.add_argument("--runs", type=int, default=50); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: use a new --out")
    f12 = k12(a.int8, a.keep, a.model)
    cond = rows(600)
    sys.argv = sys.argv[:1] + ["--nolog"]                  # the gate module reads argv when it loads
    import pandas as pd
    import tempest_arknet as ta
    import v3_s205_ship_gate as G
    from tempest.runtime.onnx import session
    from tempest_arknet import api
    runs = 5 if a.smoke else a.runs
    seed_files = [os.path.join(a.int8, f"s{s}", a.keep, "generator_int8.onnx") for s in SEEDS]
    one, three = session(f12, 4), [session(f, 4) for f in seed_files]
    shapes = {i.name: i.shape for i in one.get_inputs()}
    rng = np.random.default_rng(0)
    draw = lambda n: {"cond": cond[:n], "eps": rng.standard_normal((n, shapes["eps"][1])).astype(np.float32),  # noqa: E731
                      "chi": rng.chisquare(5.0, (n, shapes["chi"][1])).astype(np.float32)}
    site, when = ta.LaunchSite("probe", -25.0, 135.0, 300.0), pd.Timestamp("2023-07-01 12:00", tz="UTC")
    call = lambda k: api.profile(site, when, top_m=80000, n=100, seed=k)  # noqa: E731
    call(0)
    ga = api._global_runtime(api.GLOBAL_BUNDLE); raw0 = ga.raw
    keep = {}

    def swapped(how, per_seed):
        def raw(c, r, noise=None):
            if len(c) not in keep:
                keep[len(c)] = raw0(c, np.random.default_rng(0), noise)
            m = -(-per_seed // 4) * 4
            if how == "batched":
                x = one.run(None, draw(3 * m))[0].reshape(-1, 3, 4, 179).transpose(1, 0, 2, 3).reshape(3, m, 179)   # row i -> member i % 12
            else:
                x = np.stack([s.run(None, draw(m))[0] for s in three])
            x[0] += x.mean((0, 1)) - x[0].mean(0)          # 3-seed mean, seed 100's deviations
            return keep[len(c)].copy()
        return raw

    out = dict(smoke=a.smoke, keep=a.keep, runs=runs, threads=4, p95_ms={}, median_ms={}, rss_mb={})
    arms = {"served (4 networks)": raw0} | {f"12 networks {h}, m{m}": swapped(h, m) for m in (100, 199) for h in ("batched", "in turn")}
    for name, fn in arms.items():
        for reorder in (False, True):
            ga.raw, api.GLOBAL_REORDER = fn, reorder
            k = name + (" + reorder" if reorder else "")
            p, m = G.p95_ms(call, runs)
            out["p95_ms"][k], out["median_ms"][k], out["rss_mb"][k] = round(p, 1), round(m, 1), round(mem()[0])
            print(f"{k}: P95 {p:.1f} ms, median {m:.1f} ms", flush=True)
    out["peak_mb"] = round(mem()[1])
    b = api.GLOBAL_BUNDLE
    rest = G.bundle_bytes(b) - sum(os.path.getsize(os.path.join(b, f)) for f in ("generator_int8.onnx", "clim_2deg.npz"))
    clim = a.clim or os.path.join(b, "clim_2deg.npz")
    parts = dict(rest=rest, clim=os.path.getsize(clim), three_graphs=sum(map(os.path.getsize, seed_files)), one_graph=os.path.getsize(f12),
                 reorder_bank=os.path.getsize(api.GLOBAL_REORDER_BANK))
    out["bytes"] = parts | {"total_in_turn": rest + parts["clim"] + parts["three_graphs"] + parts["reorder_bank"],
                            "total_batched": rest + parts["clim"] + parts["one_graph"] + parts["reorder_bank"]}
    rule = {k: v for k, v in out["p95_ms"].items() if "m100" in k}
    out["pass_ms"], out["pass_bytes"] = max(rule.values()) <= G.MAX_MS, max(out["bytes"]["total_in_turn"], out["bytes"]["total_batched"]) < G.MAX_BYTES
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("mr.15 smoke:" if a.smoke else "mr.15 verdict:", json.dumps({k: out[k] for k in ("peak_mb", "bytes", "pass_ms", "pass_bytes")}))


if __name__ == "__main__":
    main()
