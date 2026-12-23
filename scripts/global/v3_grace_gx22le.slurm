#!/bin/bash
# V3 s1.61 / g.04: GX22le recipe (s1.48 winner) on one Grace A100, 2 seeds as array tasks 0-1. The user submits:
#   sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_gx22le.slurm
# CFG0 / CFG1 (seed configs) and DATA come from frozen_v3.json (s1.64); the defaults below are the pre-s1.48 GX22le pair.
# A time limit costs at most CKPT steps: SIGUSR1 at T-300 s saves a resume checkpoint; resubmit the same command to continue.
#SBATCH --job-name=v3-gx22le
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=12:00:00
#SBATCH --array=0-1
#SBATCH --signal=USR1@300
#SBATCH --output=logs/%x-%A_%a.out
set -uo pipefail
cd "$SCRATCH/tempest" && . .venv/bin/activate || exit 1
export PYTHONPATH=. PIP_NO_INDEX=1 HF_HUB_OFFLINE=1 PYTHONHASHSEED=0 TEMPEST_LOAD_RAM=1
export XDG_CACHE_HOME="$SCRATCH/.cache" MPLCONFIGDIR="$SCRATCH/.cache/mpl"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK NUMEXPR_NUM_THREADS=$SLURM_CPUS_PER_TASK
export NVIDIA_TF32_OVERRIDE=0 CUBLAS_WORKSPACE_CONFIG=:4096:8
DATA=${DATA:-data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz}
CFG0=${CFG0:-configs/rebuild/gx22le_s100.toml}
CFG1=${CFG1:-configs/rebuild/gx22le_s200.toml}
CKPT=${CKPT:-500}
# s1.65: AMP=--no-amp trains fp32 (only if the smoke says bf16 and fp32 differ by more than 1e-3)
AMP=${AMP:-}
T=${SLURM_ARRAY_TASK_ID:-0}
[ "$T" = 0 ] && CFG=$CFG0 || CFG=$CFG1
OUT=runs/v3_grace/$(basename "$CFG" .toml).pt
for f in "$DATA" "$CFG"; do [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }; done
mkdir -p runs/v3_grace logs
# a finished model is never overwritten; a .resume file next to it means: continue
[ -f "$OUT" ] && [ ! -f "$OUT.resume" ] && { echo "$OUT exists and is finished: new tag needed" >&2; exit 1; }
# sbatch copies the login shell env (2026-11: stray overrides cut runs short), so every effective value goes in the log
echo "host $(hostname)  task $T  start $(date)  DATA=$DATA  CFG=$CFG  CKPT=$CKPT  AMP=[$AMP]  OUT=$OUT"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
# srun forwards the USR1 to python (train.py saves a resume checkpoint on it)
# shellcheck disable=SC2086   # AMP is empty by default on purpose
srun python -u -m tempest.generator.train --data "$DATA" --out "$OUT" --config "$CFG" \
     --max-year 2021 --min-year 1991 --resume auto --ckpt-every "$CKPT" $AMP
rc=$?; echo "exit $rc  end $(date)"; exit $rc
