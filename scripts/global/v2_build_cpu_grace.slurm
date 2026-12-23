#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 03:00:00 -> 'medium'. The original v2_build_cpu.slurm stays as the archive of what ran.
# CPU node, no GPU: version 2 (local-climatology inputs) data for G3. Fits models/global/clim_2deg.npz (<= 2023, two
# passes over the store) and builds data/train/g3_v2_* (BUILD_ONLY=1 stops before training). Resumable: finished steps
# are kept (results/G3_v2/*.done); if it hits the 3 h cap, sbatch it again.   sbatch scripts/global/v2_build_cpu.slurm
#SBATCH --job-name=v2-build
#SBATCH --partition=medium --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
CLIM=models/global/clim_2deg.npz BUILD_ONLY=1 PY=python bash scripts/global/g3.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
