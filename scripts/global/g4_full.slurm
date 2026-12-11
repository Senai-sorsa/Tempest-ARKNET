#!/bin/bash
# Full G4 run (version 2): pooled seeds 0 / 100, 28 held-out fold models (Koppen 5, continent 8, block 5, kNNDM 10),
# rotate check, gate -> results/G4/gate_g4.csv. Needs g4_build_cpu.slurm done; block fold 0 from g4_trial.slurm is
# kept. Trial: ~10 min per fold -> ~5-5.5 h expected, cap 7 h (~1,000 SU max). Resumable: if it hits the cap, sbatch
# it again and finished steps are skipped.   sbatch scripts/global/g4_full.slurm
#SBATCH --job-name=g4-full --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=07:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
[ -f results/G4/egpd_check.done ] || { echo "G4 data not built: run scripts/global/g4_build_cpu.slurm first" >&2; exit 1; }
PY=python bash scripts/global/g4.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
