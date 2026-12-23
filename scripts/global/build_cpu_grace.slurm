#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 03:00:00 -> 'medium'. The original build_cpu.slurm stays as the archive of what ran.
# CPU node, no GPU: (1) re-runs the G2 gates with the tolerance / gap columns from the scores already there,
# (2) builds the G3 data (BUILD_ONLY=1 stops g3.sh before training). Finished steps are kept (results/G3/*.done).
#   sbatch scripts/global/build_cpu.slurm        (check the CPU partition name first: sinfo -s)
#SBATCH --job-name=tempest-cpu
#SBATCH --partition=medium --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
for c in global studt; do
  [ -f results/G2/gate_g2_${c}_s0.csv ] && continue                       # gates already re-run (job 3285097)
  python -W ignore -u -m tempest.scoring.spatial gate-g2 --dir results/G2/lobo_${c}_s0 \
    && cp results/G2/lobo_${c}_s0/gate_g2.csv results/G2/gate_g2_${c}_s0.csv
done
BUILD_ONLY=1 PY=python bash scripts/global/g3.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
