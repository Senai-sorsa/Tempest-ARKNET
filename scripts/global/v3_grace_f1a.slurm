#!/bin/bash
# V3 s1.61 / g.05: F1a (18-80 km, CPU only) on a Grace CPU node. The user submits:
#   sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_f1a.slurm
# FLAGS (the s1.46 recipe) and the cache path come from frozen_v3.json (s1.64); the default is the current served recipe.
# F1a has no resume: an epoch run is ~12 min on 8 laptop cores, so 'medium' with 4 h is ample.
#SBATCH --job-name=v3-f1a
#SBATCH --partition=medium --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=04:00:00
#SBATCH --signal=USR1@300
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd "$SCRATCH/tempest" && . .venv/bin/activate || exit 1
export PYTHONPATH=. PIP_NO_INDEX=1 HF_HUB_OFFLINE=1 PYTHONHASHSEED=0
export XDG_CACHE_HOME="$SCRATCH/.cache" MPLCONFIGDIR="$SCRATCH/.cache/mpl"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK NUMEXPR_NUM_THREADS=$SLURM_CPUS_PER_TASK
CACHE=${CACHE:-data/kit/v3/f1a/cache_f16_s1_31}
FLAGS=${FLAGS:---train 1991 2019 --check 2020 2021 --t-from 2005 --t-from-uv-above 60000 --time-feat lst --seed 0}
TAG=${TAG:-f1a_grace_${SLURM_JOB_ID:-local}}
[ -d "$CACHE" ] || { echo "missing $CACHE" >&2; exit 1; }
mkdir -p logs
echo "host $(hostname)  tag $TAG  start $(date)  CACHE=$CACHE  FLAGS=[$FLAGS]"
# shellcheck disable=SC2086   # FLAGS is a word list on purpose
python -u scripts/global/f1a_train.py --cache "$CACHE" --threads "$SLURM_CPUS_PER_TASK" --tag "$TAG" $FLAGS
rc=$?; echo "exit $rc  end $(date)"; exit $rc
