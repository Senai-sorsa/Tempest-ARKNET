#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 00:10:00 -> 'short'. The original ga_smoke.slurm stays as the archive of what ran.
# CPU node: end-to-end smoke run of the global query runtime (tempest/output/global_atmosphere.py) on bundle_v3.
# Inside-AOA place with observed drivers, Antarctic place with forecast drivers, n = 300 (two blocks + padding).
#   sbatch scripts/global/ga_smoke.slurm   -> logs/ga-smoke-<id>.out, results/G5_v3/ga_smoke_*.npz
#SBATCH --job-name=ga-smoke
#SBATCH --partition=short --nodes=1 --ntasks=1 --cpus-per-task=4 --mem=16G
#SBATCH --time=00:10:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
unset ALLOW_LOCAL
echo "host $(hostname)  start $(date)"
python - <<'EOF'
import json, time
import numpy as np
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.scoring.score import physical_names
names = physical_names()
t0 = time.time(); ga = GlobalAtmosphere("models/global/bundle_v3"); print(f"load {time.time() - t0:.1f} s")
ok = True
for tag, lat, lon, when, n in [("kansas", 38.5, -98.0, "2024-07-15 18:00", 199),
                               ("antarctic", -75.0, 0.0, "2027-01-15 12:00", 199),
                               ("twoblocks", 30.6, -96.3, "2025-03-01 06:00", 300)]:
    t0 = time.time(); x, info = ga.sample(lat, lon, when, n, seed=1)
    good = x.shape == (n, len(names)) and np.isfinite(x).all()
    ok &= bool(good)
    print(f"\n== {tag}: {time.time() - t0:.1f} s  shape {x.shape}  finite {np.isfinite(x).all()}")
    print(json.dumps(info))
    for c in ("t2m", "sp", "rh2m"):
        if c in names:
            v = x[:, names.index(c)]; print(f"  {c:5s} p5 {np.percentile(v, 5):9.2f}  p50 {np.median(v):9.2f}  p95 {np.percentile(v, 95):9.2f}")
    np.savez(f"results/G5_v3/ga_smoke_{tag}.npz", samples=x, names=np.array(names), info=json.dumps(info))
print("\nSMOKE", "PASS" if ok else "FAIL")
EOF
rc=$?; echo "exit $rc  end $(date)"; exit $rc
