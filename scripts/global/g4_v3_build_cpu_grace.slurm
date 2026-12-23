#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 06:00:00 -> 'medium'. The original g4_v3_build_cpu.slurm stays as the archive of what ran.
# CPU node, no GPU: G4 version 3 data (build_global --clim-sfc) -> data/train/g4_v3_* and models/global/aoa_v3.npz.
# Reuses models/global/{koppen,tropo_clim,clim_2deg}.npz. Resumable (results/G4_v3/*.done).   sbatch scripts/global/g4_v3_build_cpu.slurm
#SBATCH --job-name=v3-build
#SBATCH --partition=medium --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
[ -f models/global/clim_2deg.npz ] || { echo "no models/global/clim_2deg.npz (run plain G4 first)" >&2; exit 1; }
V3=1 BUILD_ONLY=1 PY=python bash scripts/global/g4.sh configs/generator_global_v3.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
