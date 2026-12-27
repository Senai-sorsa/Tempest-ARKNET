"""V3 mr.05: does every present training config still load and train, bit for bit as before the layout guard?

  python scripts/global/v3_mr05_configs.py --steps 10 --max-rows 20000 --out data/kit/v3/mr05.json
  python scripts/global/v3_mr05_configs.py --only "mr16_*,mr42_*,mr84_*,q7_*" --out ...    # the 89 configs of plan 2.12.10
  python scripts/global/v3_mr05_configs.py --smoke

Each config trains --steps steps with batch 256 and 1 member on --max-rows rows (1991-2018, spread evenly over the table), through the same _main
as a real run, once with the working code and once with tempest/generator/train.py of commit REF (before the guard, op_mask and site_effect). The
two sets of weights must be equal. A config that uses an option REF does not have can only be checked for a finite result ("new option").
The input table of a config: the one whose columns match its trained checkpoint, else its init, else the current table of its kind. It must also hold
the arrays the config trains on (obs_era5 for obs_op, the depart_skip_array); with no such table on disk the config is listed as missing.
Files a queue job has yet to build (STAND) are replaced by today's file of the same layout and the config is marked "stand-in". A config that
names any other absent file is listed as missing: not run, not counted as passed. PASS = no config fails or differs. Nothing is kept but the json."""
import argparse
import collections
import fnmatch
import glob
import importlib.util
import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import time
import traceback

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import numpy as np
import torch

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "..")]
from tempest.generator import train as T

REF = "6102637c"                      # last commit before the mr.05 guard
TR, MD = "data/train/", "models/rebuild/"
BAL = TR + "rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"
BASE = TR + "rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz"
STAND = {MD + "mr16_base.pt": MD + "i5e_base.pt", MD + "mr16_lso_base.pt": MD + "i5e_base.pt", MD + "mr42_base16k.pt": MD + "i5e_base.pt",
         MD + "mr84_base_nd16.pt": "toy:16", MD + "mr84_base_nd64.pt": "toy:64",
         **{TR + f"depart_bank_le2018{a}.npz": TR + "depart_bank.npz" for a in ("", "_lso", "_lso_site", "_siteT")},
         **{TR + f"depart_bank_le2018_ftop{a}.npz": TR + "depart_bank_ftop.npz" for a in ("", "_lso", "_site", "_lso_site")}}
SMOKE = "i5e_base,gxs_lr4nf4k_s100,mr16_s100,q7_c1c2_s100,q7_nd16_s100"
Y0, Y1 = 1991, 2018


def paths_in(cfg):
    """Every file a config names (string values that look like a data or model path)."""
    return {k: v for k, v in cfg.items() if isinstance(v, str) and v.endswith((".pt", ".npz", ".npy", ".json"))}


def columns(path):
    with np.load(path) as z:
        return tuple(map(str, z["cond_names"])) if "cond_names" in z.files else None


def arrays(path):
    return set(T._load(path))          # through the trainer's loader: an overlay table takes the rest of its arrays from its base


def arrays_needed(cfg):
    """Row arrays a config cannot train without, besides the input columns."""
    return ({"obs_era5"} if cfg.get("obs_op") else set()) | ({cfg["depart_skip_array"]} if cfg.get("depart_skip_array") else set())


def net_columns(path):
    c = torch.load(path, map_location="cpu", weights_only=False)
    return tuple(map(str, (c.get("cond_names") or c.get("members", [c])[0].get("cond_names") or ()))) or None


def toy_table(path, n, where):
    """n rows of 1991-2018 spread over the table, every row-wise array cut alike; row pairs keep only the pairs inside the cut."""
    d = T._load(path)
    N = len(d["year"])
    ok = np.flatnonzero((np.asarray(d["year"]) >= Y0) & (np.asarray(d["year"]) <= Y1))
    r = ok[np.unique(np.linspace(0, len(ok) - 1, n).astype(int))]
    if "pairs" in d:                                                   # half the rows come as whole pairs, else no pair would survive the cut
        p = np.asarray(d["pairs"])
        p = p[np.isin(p, ok).all(1)]
        r = np.unique(np.r_[r[::2], p[np.unique(np.linspace(0, len(p) - 1, max(n // 4, 1)).astype(int))].ravel()]) if len(p) else r
    out = {k: (np.asarray(v[r]) if getattr(v, "ndim", 0) and len(v) == N and k != "pairs" else np.asarray(v)) for k, v in d.items()}
    if "pairs" in d:
        q = np.asarray(d["pairs"])
        k = np.isin(q, r).all(1)
        out["pairs"] = np.searchsorted(r, q[k]).astype(q.dtype)
        if "pair_dt" in d:
            out["pair_dt"] = np.asarray(d["pair_dt"])[k]
    np.savez(where, **out)
    return r, N


def fit(mod, cfg, data, out):
    a = argparse.Namespace(data=data, out=out, max_year=Y1, min_year=Y0, exclude_group=[], exclude_points=None, point_stride=1, hour_cycle=1, max_rows=None,
                           val_points=None, resume=None, ckpt_every=0)
    mod._main(a, json.loads(json.dumps(cfg)))
    c = torch.load(out, map_location="cpu", weights_only=False)
    s = c.get("members", [c])[0]["state"]       # one member is saved without the list
    if not all(torch.isfinite(v).all() for v in s.values() if v.is_floating_point()):
        raise ValueError("weights are not finite")
    return s


def init_worker(ref, tmp, steps, tables):
    global R, TMP, STEPS, TABLES
    torch.set_num_threads(1)
    s = importlib.util.spec_from_file_location("tempest.generator.train_ref", ref)
    R = importlib.util.module_from_spec(s)
    s.loader.exec_module(R)
    TMP, STEPS, TABLES = tmp, steps, tables
    sys.stdout = open(os.devnull, "w")


def one(name):
    t0 = time.time()
    r = dict(config=name)
    try:
        cfg = T.load_config(f"configs/rebuild/{name}.toml")
        used, gone = {}, []
        for k, p in paths_in(cfg).items():
            if os.path.exists(p):
                continue
            s = STAND.get(p)
            s = f"{TMP}/toy_nd{s[4:]}.pt" if s and s.startswith("toy:") else s
            if s and os.path.exists(s):
                cfg[k] = used[k] = s
            else:
                gone.append(p)
        if gone:
            return dict(r, state="missing", why=", ".join(gone))
        if used:
            r["stand_in"] = {k: os.path.basename(v) for k, v in used.items()}
        ck = f"{MD}{name}.pt"
        kind = BAL if cfg.get("init") else BASE
        want = net_columns(ck) if os.path.exists(ck) else None
        if want is None and cfg.get("init") and not cfg.get("init_widen"):
            want = net_columns(cfg["init"])
        order = [kind] + [p for p in TABLES if p != kind]              # the current table of the kind first, then any other with those columns
        good = [p for p in order if want is None or TABLES[p]["columns"] == want]
        lack = arrays_needed(cfg)
        if good and lack:
            good = [p for p in good if lack <= TABLES[p]["arrays"]]
            if not good:
                return dict(r, state="missing", why=f"no table on disk has {', '.join(sorted(lack))} and the input columns of its checkpoint")
        if not good:
            return dict(r, state="missing", why=f"no table on disk has the {len(want)} input columns of its checkpoint")
        same_kind = [p for p in good if ("balloon" in p) == bool(cfg.get("init"))]
        t = TABLES[(same_kind or good)[0]]
        r["table"] = os.path.basename((same_kind or good)[0])
        if not os.path.exists(t["toy"]):
            return dict(r, state="missing", why=f"no toy cut of {r['table']}")
        cfg.update(steps=STEPS, eval_every=max(1, STEPS // 2), batch=min(256, cfg.get("batch", 256)), val_rows=512, members=1)
        w = cfg.get("row_weight_file")
        if w:
            x = np.load(w)
            if len(x) != t["n"]:
                return dict(r, state="missing", why=f"{w} belongs to a table of {len(x)} rows, not {r['table']}")
            cfg["row_weight_file"] = f"{TMP}/{name}_w.npy"
            np.save(cfg["row_weight_file"], x[np.load(t["toy"] + ".rows.npy")])
        base = {k: v for k, v in cfg.items() if k in T.DEFAULTS and k not in R.DEFAULTS and v != T.DEFAULTS[k]}
        err = {}
        for tag, mod in (("now", T), ("ref", R)):
            if tag == "ref" and base:
                continue
            try:
                err[tag] = fit(mod, cfg, t["toy"], f"{TMP}/{name}_{tag}.pt")
            except (Exception, SystemExit) as e:
                err[tag] = f"{type(e).__name__}: {str(e)[:200]}"
                r[tag + "_trace"] = traceback.format_exc()[-400:]
        a, b = err["now"], err.get("ref")
        if isinstance(a, str):
            r.update(state="fails", why=a + ("" if b is None else "; the old code too" if isinstance(b, str) else "; the old code trains"))
        elif base:
            r.update(state="new option", why=", ".join(sorted(base)))
        elif isinstance(b, str):
            r.update(state="differs", why="only the old code fails: " + b)
        else:
            eq = a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)
            r.update(state="same" if eq else "differs", why="")
    except (Exception, SystemExit) as e:
        r.update(state="fails", why=f"{type(e).__name__}: {str(e)[:200]}", now_trace=traceback.format_exc()[-400:])
    finally:
        for tag in ("now", "ref"):                                     # weights are only compared; keep the scratch folder small
            p = f"{TMP}/{name}_{tag}.pt"
            if os.path.exists(p):
                open(p, "wb").close()
    return dict(r, seconds=round(time.time() - t0, 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--max-rows", type=int, default=20000)
    ap.add_argument("--only", default="*", help="comma list of config name patterns")
    ap.add_argument("--jobs", type=int, default=4, help="worker processes, one thread each")
    ap.add_argument("--out", required=True)
    ap.add_argument("--smoke", action="store_true", help=f"only {SMOKE}, 2 steps, 4,000 rows")
    a = ap.parse_args()
    if a.smoke:
        a.only, a.steps, a.max_rows = SMOKE, 2, 4000
    t0 = time.time()
    names = sorted(os.path.basename(f)[:-5] for f in glob.glob("configs/rebuild/*.toml"))
    names = [n for n in names if any(fnmatch.fnmatch(n, p) for p in a.only.split(","))]
    if not names:
        raise SystemExit(f"no config matches {a.only}")
    with tempfile.TemporaryDirectory(prefix="mr05_", ignore_cleanup_errors=True) as tmp:
        tmp = tmp.replace("\\", "/")
        ref = f"{tmp}/train_ref.py"
        open(ref, "wb").write(subprocess.run(["git", "show", f"{REF}:tempest/generator/train.py"], capture_output=True, check=True).stdout)
        tables = {}
        cands = [BAL, BASE] if a.smoke else [BAL, BASE] + sorted(p for p in (q.replace("\\", "/") for q in glob.glob(TR + "rebuild_*.npz")) if p not in (BAL, BASE) and "_tle2018" not in p)
        for p in cands:
            tables[p] = dict(columns=columns(p), arrays=arrays(p), toy=f"{tmp}/{os.path.basename(p)}", n=0)
        need = {STAND[p][4:] for n in names for p in paths_in(T.load_config(f"configs/rebuild/{n}.toml")).values() if not os.path.exists(p) and STAND.get(p, "").startswith("toy:")}
        for p, t in tables.items():
            rows, t["n"] = toy_table(p, a.max_rows, t["toy"])
            np.save(t["toy"] + ".rows.npy", rows)
        print(f"{len(names)} configs, {len(tables)} tables cut to {a.max_rows:,} rows in {time.time() - t0:.0f} s", flush=True)
        with mp.get_context("spawn").Pool(a.jobs, init_worker, (ref, tmp, a.steps, tables)) as pool:
            pool.starmap(toy_base, [(int(n), tables[BASE]["toy"]) for n in sorted(need)])
            res = []
            for r in pool.imap_unordered(one, names):
                res.append(r)
                if r["state"] not in ("same", "new option"):
                    print(f"{r['config']}: {r['state']}: {r['why']}", flush=True)
                if len(res) % 50 == 0:
                    print(f"{len(res)} of {len(names)}, {time.time() - t0:.0f} s", flush=True)
    res.sort(key=lambda r: r["config"])
    n = collections.Counter(r["state"] for r in res)
    bad = [r["config"] for r in res if r["state"] in ("fails", "differs")]
    miss = [r["config"] for r in res if r["state"] == "missing"]
    si = sum("stand_in" in r for r in res)
    why = (f"{n['same']} of {len(res)} configs train {a.steps} steps bit for bit as commit {REF}; {n['new option']} use new options and train finite; "
           f"{si} ran on stand-in inputs; {len(miss)} missing inputs; {n['fails']} fail; {n['differs']} differ")
    out = dict(row="mr.05", rule="every present config loads and trains, bit for bit as before the guard; configs with missing files are listed", smoke=a.smoke,
               verdict="FAIL" if bad else "PASS", why=why, counts=dict(n), failing=bad, missing=miss, ref=REF, steps=a.steps, rows=a.max_rows, configs=res,
               seconds=round(time.time() - t0))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"DONE mr.05 {out['verdict']}: {why}; {out['seconds']} s")


def toy_base(nd, data):
    """A base net with nd noise numbers, a few steps old: the stand-in init of the mr.84 noise-size arms."""
    cfg = T.load_config(f"configs/rebuild/mr84_base_nd{nd}.toml")
    cfg.update(steps=2, eval_every=1, batch=256, val_rows=512, members=1, depart_bank=cfg["depart_bank"] if os.path.exists(cfg["depart_bank"]) else TR + "depart_bank.npz")
    fit(T, cfg, data, f"{TMP}/toy_nd{nd}.pt")


if __name__ == "__main__":
    main()
