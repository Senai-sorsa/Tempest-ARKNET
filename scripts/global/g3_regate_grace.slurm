#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 00:30:00 -> 'short'. The original g3_regate.slurm stays as the archive of what ran.
# CPU node, no GPU: re-runs ONLY the G3 seam steps (now model minus ERA5 truth, so geography cancels) and the gate
# (adds the Mode F tolerance row). Every other G3 step is kept (results/G3/*.done). Old seam files kept as *_v1.
# Hard cap 30 min x 8 cores (~5 SU max).   sbatch scripts/global/g3_regate.slurm
#SBATCH --job-name=g3-regate
#SBATCH --partition=short --nodes=1 --ntasks=1 --cpus-per-task=8 --mem=32G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
echo "host $(hostname)  start $(date)"
for t in w nm; do
  for e in csv done log; do [ -f results/G3/seam_$t.$e ] && mv results/G3/seam_$t.$e results/G3/seam_${t}_v1.$e; done
done
cp -n results/G3/gate_g3.csv results/G3/gate_g3_v1.csv
PY=python bash scripts/global/g3.sh configs/generator_global_studt.toml "0 100"
rc=$?; echo "exit $rc  end $(date)"; exit $rc
