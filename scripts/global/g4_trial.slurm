#!/bin/bash
# Capped GPU trial for G4: trains / calibrates / scores ONLY block fold(s) FOLDS (default 0) of the global v2 file, then
# stops; measures the per-fold time before the ~30-model full run. Needs scripts/global/g4_build_cpu.slurm done first.
# Steps are kept, so the full run skips them. ~15 min expected per fold, cap 40 min (~100 SU max).
#   sbatch scripts/global/g4_trial.slurm      other folds:  sbatch --export="ALL,FOLDS=1 2" --time=01:00:00 ...
#SBATCH --job-name=g4-trial --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=00:40:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)  folds [${FOLDS:-0}]"
[ -f results/G4/regroup_block.done ] && [ -f results/G4/egpd_check.done ] || { echo "G4 data not built: run scripts/global/g4_build_cpu.slurm first" >&2; exit 1; }
BLOCKS_ONLY=1 FOLDS="${FOLDS:-0}" PY=python bash scripts/global/g4.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
