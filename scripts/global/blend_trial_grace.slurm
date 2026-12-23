#!/bin/bash
# Grace copy (V3 s1.60 / H-B1): Grace has no 'cpu' partition; walltime 01:30:00 -> 'short'. The original blend_trial.slurm stays as the archive of what ran.
# Climatology blend outside the AOA (GLOBAL_PLAN §7 idea 3), CPU only, over the existing v3 fold models (no training).
# Per fold: AOA of the fold model's training rows -> score --blend-dump (same rows / seed as the G4 score, stops before
# writing any score file) -> $BLEND_DIR/<fold>.npz; then the station-excluding fit (fold_skill.csv, curve.npz) and the
# bias/spread diag (diag.csv) -> $BLEND_DIR (default results/G4_v3/blend). AOA files are reused from results/G4_v3/blend.
# Diag rerun: trial BLEND_DIR=results/G4_v3/blend_v2 BLEND_FOLDS=koppen:4 sbatch --time=00:20:00 scripts/global/blend_trial.slurm
# Trial (default): koppen:4 cont:6 cont:7. All 13 Koppen + continent folds:
#   BLEND_FOLDS="koppen:0 koppen:1 koppen:2 koppen:3 koppen:4 cont:0 cont:1 cont:2 cont:3 cont:4 cont:5 cont:6 cont:7" sbatch --time=05:00:00 scripts/global/blend_trial.slurm
# Resumable: folds with a dump are skipped. Cap 1.5 h (~27 SU max at ~18 SU/h).
#SBATCH --job-name=blend
#SBATCH --partition=short --nodes=1 --ntasks=1 --cpus-per-task=16 --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=logs/%x-%j.out
set -uo pipefail
cd $SCRATCH/tempest && . .venv/bin/activate
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONPATH=.
FOLDS_=${BLEND_FOLDS:-koppen:4 cont:6 cont:7}
OUT=results/G4_v3; B=${BLEND_DIR:-$OUT/blend}; A=$OUT/blend; D4=data/train/g4_v3; N=generator_global_v3; CLIM=models/global/clim_2deg.npz
mkdir -p $B $A
echo "host $(hostname)  start $(date)  folds [$FOLDS_]"
dumps=()
for kf in $FOLDS_; do
  K=${kf%%:*}; f=${kf##*:}
  case $K in koppen) TR=${D4}_global.npz;; cont) TR=${D4}_continent.npz;; *) echo "unknown kind $K" >&2; exit 1;; esac
  M=$OUT/${K}${f}_${N}_s0.pt
  for p in $M ${M%.pt}.calib2021.npz ${D4}_${K}_fold$f.npz $TR $CLIM; do [ -f $p ] || { echo "missing $p" >&2; exit 1; }; done
  dumps+=($B/$K$f.npz)
  [ -f $B/$K$f.npz ] && { echo "$K$f: dump exists, skipped"; continue; }
  [ -f $A/aoa_$K$f.npz ] || python -W ignore -u -m tempest.scoring.clim_blend aoa --data $TR --fold $f --out $A/aoa_$K$f.npz || exit 1
  python -W ignore -u -m tempest.scoring.score --model $M --data ${D4}_${K}_fold$f.npz --m 199 --first-test-year 2024 --last-test-year 2025 \
    --calib ${M%.pt}.calib2021.npz --device cpu --blend-dump $B/$K$f.npz --blend-aoa $A/aoa_$K$f.npz --clim-table $CLIM || exit 1
  echo "$K$f done $(date)"
done
rc=0; [ ${#dumps[@]} -gt 1 ] && { python -W ignore -u -m tempest.scoring.clim_blend fit --dumps "${dumps[@]}" --out $B || rc=1; }  # the fit needs other folds
python -W ignore -u -m tempest.scoring.clim_blend diag --dumps "${dumps[@]}" --out $B || rc=1
echo "exit $rc  end $(date)"; exit $rc
