#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 00:10:00 -> 'short'. The original io_probe.slurm stays as the archive of what ran.
# CPU-only probe of the slow-scoring cause (scripts/global/io_probe.py): no GPU, 2 cores, 10 min cap (well under 1 SU).
#   sbatch scripts/global/io_probe.slurm            (check the CPU partition name with: sinfo -s)
#SBATCH --job-name=gprobe
#SBATCH --partition=short --nodes=1 --ntasks=1 --cpus-per-task=2 --mem=8G
#SBATCH --time=00:10:00
#SBATCH --output=logs/%x-%j.out
cd "$SLURM_SUBMIT_DIR" || exit 1
D=data/train/g2_hilo_dpd.npz   # the box file G2 scored Hilo on (a _ztrop overlay reads its target from here)
df -hT data/train | tail -1
${PY:-.venv/bin/python} -u scripts/global/io_probe.py "$D" 20000
