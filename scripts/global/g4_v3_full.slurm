#!/bin/bash
# Full G4 run, version 3: pooled seeds 0 / 100, 28 held-out fold models, rotate check, gate -> results/G4_v3/gate_g4.csv.
# Needs g4_v3_build_cpu.slurm done; the 5 trial folds from g4_v3_trial.slurm are kept (skipped). ~10-12 min per fold,
# 23 folds + 2 pooled -> ~4.5-5 h expected, cap 6 h (~870 SU max). Resumable: if it hits the cap, sbatch it again.
#   sbatch scripts/global/g4_v3_full.slurm
#SBATCH --job-name=v3-full --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
unset ONLY BLOCKS_ONLY BUILD_ONLY FOLDS DRY ALLOW_LOCAL   # sbatch copies the login shell's env: a leftover trial switch would cut the full run short
echo "host $(hostname)  start $(date)"
for f in regroup_block regroup_continent regroup_knndm aoa; do
  [ -f results/G4_v3/$f.done ] || { echo "no results/G4_v3/$f.done: run scripts/global/g4_v3_build_cpu.slurm first" >&2; exit 1; }
done
V3=1 PY=python bash scripts/global/g4.sh configs/generator_global_v3.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
