#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 00:30:00 -> 'short'. The original g5_v3_cpu.slurm stays as the archive of what ran.
# CPU node, no GPU: G5 version 3 packaging (V3=1 scripts/global/g5.sh) -> models/global/onnx_v3, models/global/bundle_v3,
# results/G5_v3. Needs onnx in the venv (uv pip install onnx onnxruntime onnxconverter-common).   sbatch scripts/global/g5_v3_cpu.slurm
#SBATCH --job-name=g5-v3
#SBATCH --partition=short --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=32G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
unset ALLOW_LOCAL
echo "host $(hostname)  start $(date)"
V3=1 PY=python bash scripts/global/g5.sh
rc=$?; echo "exit $rc  end $(date)"; exit $rc
