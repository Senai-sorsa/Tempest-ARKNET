#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 06:00:00 -> 'medium'. The original g4_build_cpu.slurm stays as the archive of what ran.
# CPU node, no GPU: G4 (version 2) tables, global file + continent / block / kNNDM copies, AOA, balloon pairs / fit /
# cv, EGPD (BUILD_ONLY=1 stops before training). Resumable: finished steps are kept (results/G4/*.done); if it hits
# the 6 h cap, sbatch it again.   sbatch scripts/global/g4_build_cpu.slurm
#SBATCH --job-name=g4-build
#SBATCH --partition=medium --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
[ -f models/global/clim_2deg.npz ] || echo "note: models/global/clim_2deg.npz missing, g4.sh fits it first (two store passes)"
BUILD_ONLY=1 PY=python bash scripts/global/g4.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
