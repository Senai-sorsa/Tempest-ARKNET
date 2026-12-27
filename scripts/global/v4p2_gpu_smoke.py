"""V4 Pass 2: one full-batch training step of each new config on the GPU, with its peak memory (limit 10 GiB). Needs a free GPU; one config at a time,
each in its own process. Checkpoints go to a temporary folder. Missing token stores and grids are replaced (allow_missing_assets), so nothing has to be
built first; an init file that is not there yet is left out.

    python scripts/global/v4p2_gpu_smoke.py [--configs stack_a stack_c] [--rows 60000] [--out peaks.json]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
CONFIGS = ("b5_01_raw1", "b5_01_raw0", "b3_01_p1", "b3_01_full", "stack_a", "stack_b", "stack_c")
SETS = {False: "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz", True: "data/train/rebuild_balloon_ft_uvrhTdb18_ee_tfs_tfd25_ple16_ix_tle2018.npz"}
LIMIT = 10.0


def one(name, data, rows, tmp, steps=1):
    import torch

    from tempest.generator import train
    path = os.path.join(ROOT, "configs", "v4", name + ".toml")
    c = train.load_config(path)
    if not os.path.exists(c["init"]):
        print(f"{c['init']} is not on disk: random start", flush=True)
        train.load_config = lambda p: {**c, "init": "", "init_widen": False}
    sys.argv = ["train", "--data", data or SETS[bool(c.get("no_splice"))], "--out", os.path.join(tmp, name + ".pt"), "--min-year", "1991", "--max-year", "2018",
                "--config", path, "--steps", str(steps), "--eval-every", str(steps), "--seed", "101", "--max-rows", str(rows),
                "--allow-missing-assets"]
    train.main()
    if torch.cuda.is_available():
        print("PEAK", json.dumps(dict(allocated=torch.cuda.max_memory_allocated() / 2 ** 30, reserved=torch.cuda.max_memory_reserved() / 2 ** 30)), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--configs", nargs="*", default=list(CONFIGS), choices=CONFIGS)
    ap.add_argument("--data", help="dataset for every config instead of the one its job uses")
    ap.add_argument("--rows", type=int, default=60_000)
    ap.add_argument("--out")
    ap.add_argument("--one", help=argparse.SUPPRESS)
    ap.add_argument("--tmp", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.one:
        return one(a.one, a.data, a.rows, a.tmp)
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        for n in a.configs:
            r = subprocess.run([sys.executable, "-W", "ignore", "-u", os.path.abspath(__file__), "--one", n, "--tmp", tmp, "--rows", str(a.rows)]
                               + (["--data", a.data] if a.data else []), cwd=os.getcwd(), env={**os.environ, "TEMPEST_RUNINFO": "0"}, capture_output=True, text=True)
            pk = [json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith("PEAK ")]
            ok = r.returncode == 0 and bool(pk) and pk[0]["reserved"] <= LIMIT
            res[n] = dict(ok=ok, exit=r.returncode, **(pk[0] if pk else {}))
            print(n, res[n], flush=True)
            if r.returncode == 0 and not pk:
                print("the step ran, but without a GPU there is no peak to check", flush=True)
            elif not ok:
                print((r.stdout + r.stderr)[-1500:], flush=True)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
    sys.exit(0 if all(v["ok"] for v in res.values()) else 1)


if __name__ == "__main__":
    main()
