#!/bin/bash
# V3 s1.65 / handoff section 5: RTX 5070 vs A100 parity smoke (10k rows, 50 steps, fp32 then bf16) before g.04. The user submits:
#   sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_smoke.slurm
# Then the last log lines say PARITY PASS or PARITY FAIL against V3_GRACE_PARITY_s1_63.txt. Submit g.04 only on PASS.
#SBATCH --job-name=v3-smoke
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=00:30:00
#SBATCH --signal=USR1@300
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd "$SCRATCH/tempest" && . .venv/bin/activate || exit 1
export PYTHONPATH=. PIP_NO_INDEX=1 HF_HUB_OFFLINE=1 PYTHONHASHSEED=0 TEMPEST_LOAD_RAM=1
export XDG_CACHE_HOME="$SCRATCH/.cache" MPLCONFIGDIR="$SCRATCH/.cache/mpl"
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK NUMEXPR_NUM_THREADS=$SLURM_CPUS_PER_TASK
export NVIDIA_TF32_OVERRIDE=0 CUBLAS_WORKSPACE_CONFIG=:4096:8
DATA=${DATA:-data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz}
CFG=${CFG:-configs/rebuild/gx22le_s100.toml}
TAG=smoke_${SLURM_JOB_ID:-local}
for f in "$DATA" "$CFG"; do [ -f "$f" ] || { echo "missing $f" >&2; exit 1; }; done
mkdir -p runs/v3_grace logs
echo "host $(hostname)  start $(date)  DATA=$DATA  CFG=$CFG  (env overrides from the login shell show here)"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
rc=0
for P in fp32 bf16; do
  [ "$P" = fp32 ] && AMP=--no-amp || AMP=
  # shellcheck disable=SC2086   # AMP is empty for bf16 on purpose
  srun python -u -m tempest.generator.train --data "$DATA" --out "runs/v3_grace/${TAG}_$P.pt" --config "$CFG" \
       --max-year 2021 --min-year 1991 --max-rows 10000 --steps 50 --eval-every 1 $AMP 2>&1 | tee "logs/${TAG}_$P.log"
  [ "${PIPESTATUS[0]}" = 0 ] || rc=1
done
python scripts/global/v3_check_payload.py parity "logs/${TAG}_fp32.log" "logs/${TAG}_bf16.log" || rc=1
echo "exit $rc  end $(date)"; exit $rc
