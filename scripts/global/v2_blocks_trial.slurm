#!/bin/bash
# Capped GPU trial for version 2: trains / calibrates / scores ONLY block folds 0 and 4 (the two worst v1 folds) with
# the local-climatology inputs, then stops. Needs scripts/global/v2_build_cpu.slurm done first. Steps are kept, so a
# full v2 run later skips them. ~25 min expected, hard cap 40 min (~100 SU max).   sbatch scripts/global/v2_blocks_trial.slurm
#SBATCH --job-name=v2-trial --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=00:40:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
[ -f data/train/g3_v2_na_blocks.npz ] || { echo "no v2 data: run scripts/global/v2_build_cpu.slurm first" >&2; exit 1; }
CLIM=models/global/clim_2deg.npz BLOCKS_ONLY=1 FOLDS="${FOLDS:-0 4}" PY=python bash scripts/global/g3.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
