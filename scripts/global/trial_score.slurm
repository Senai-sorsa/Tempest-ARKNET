#!/bin/bash
# Capped speed trial for the in-RAM scoring fix (score.py loads cond/year/target instead of memmap row reads).
# Re-scores ONE finished G2 step (pooled model, Hilo box) into results/trial/, never touching results/G2,
# then compares its headline with the G2 one. Hard cap 40 min (~100 SU max).
#   sbatch scripts/global/trial_score.slurm
#SBATCH --job-name=gtrial --account=142699975011
#SBATCH --partition=gpu --gres=gpu:a100:1 --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=00:40:00
#SBATCH --output=logs/%x-%j.out
set -u
cd "$SLURM_SUBMIT_DIR" || exit 1
PY=${PY:-.venv/bin/python}; export PYTHONPATH=.
T=global_s0; B=hilo
D=data/train/g2_${B}_ztrop.npz; [ -f "$D" ] || D=data/train/g2_${B}_dpd.npz
mkdir -p results/trial
cp results/G2/pool_$T.pt results/trial/pool_${B}_$T.pt || exit 1
cp results/G2/pool_$T.calib2021.npz results/trial/pool_${B}_$T.calib2021.npz || exit 1
echo "data $D  (the G2 run took 1 h 52 min for this step)"
time $PY -W ignore -u -m tempest.scoring.score --model results/trial/pool_${B}_$T.pt --data "$D" \
  --m 199 --first-test-year 2024 --last-test-year 2025 --calib results/trial/pool_${B}_$T.calib2021.npz --tail \
  > results/trial/score.log 2>&1
rc=$?; tail -3 results/trial/score.log
for f in headline.csv tail.csv; do
  a=results/G2/pool_${B}_${T}_cal2021_fair_$f; b=results/trial/pool_${B}_${T}_cal2021_fair_$f
  cmp -s "$a" "$b" && echo "SAME $f" || { echo "DIFF $f (GPU sampling can move the last digits):"; diff "$a" "$b" | head -6; }
done
exit $rc
