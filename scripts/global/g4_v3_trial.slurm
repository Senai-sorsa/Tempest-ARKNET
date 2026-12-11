#!/bin/bash
# Capped GPU trial for G4 version 3: trains / calibrates / scores ONLY the worst v2 folds (Koppen E polar, Antarctica,
# ocean, South America) plus block fold 0 as a control, then stops. Needs g4_v3_build_cpu.slurm done first. Steps are
# kept, so a full v3 run later skips them. ~55 min expected, hard cap 1 h 15 min (~180 SU max).
#   sbatch scripts/global/g4_v3_trial.slurm
#SBATCH --job-name=v3-trial --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=01:15:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
for f in regroup_block regroup_continent aoa; do
  [ -f results/G4_v3/$f.done ] || { echo "no results/G4_v3/$f.done: run scripts/global/g4_v3_build_cpu.slurm first" >&2; exit 1; }
done
V3=1 ONLY="${ONLY:-koppen:4 cont:6 cont:7 cont:1 block:0}" PY=python bash scripts/global/g4.sh configs/generator_global_v3.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
