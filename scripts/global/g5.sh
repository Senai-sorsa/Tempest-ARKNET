#!/bin/bash
# G5 packaging (docs/plans/GLOBAL_PLAN.md G5). Never G6 (scripts/final_test_global.sh, run once, not from here).
# Usage: scripts/global/g5.sh [MODEL]          default: the first pooled G4 model results/G4/pool_*.pt
#   (1) ONNX export of the generator: FP32 + dynamic INT8 (+ FP16 when onnxconverter-common is installed)
#   (2) gates (tempest.export_onnx): INT8 vs FP32 CRPS within 0.3 %, 99.9th shear within 1 %, 100 samples < 250 ms on
#       4 threads, INT8 graph < 75 MB -> models/global/onnx/gates.json
#   (3) bundle: INT8 graph + spread calibration + climatology + Koppen + AOA + EGPD + balloon correction + tropopause
#       tables copied to models/global/bundle, total < 75 MB -> results/G5/bundle.csv
# Needs: uv pip install onnx onnxruntime onnxconverter-common
# Version 3: V3=1 takes results/G4_v3/pool_*.pt with its data (g4_v3_global.npz), aoa_v3.npz and the climatology blend rule
#   (results/G4_v3/blend_v2/curve.npz: per-band floor / end on DI / thr, tempest.scoring.clim_blend); outputs go to
#   results/G5_v3, models/global/onnx_v3, models/global/bundle_v3 (version 2 paths untouched).
V=${V3:+_v3}; G=G5$V; . "$(dirname "$0")/g_common.sh"
M=${1:-$(ls results/G4$V/pool_*_s*.pt 2>/dev/null | head -1)}
[ -z "$M" ] && [ -n "${DRY:-}" ] && M=results/G4$V/pool_generator_global${V}_s0.pt     # dry run before G4: G4's default name
[ -n "$M" ] && { [ -f "$M" ] || [ -n "${DRY:-}" ]; } || { echo "no G4 model (run scripts/global/g4.sh first, or pass MODEL)" >&2; exit 1; }
[ -n "${DRY:-}" ] || $PY -c "import onnx, onnxruntime" || { echo "missing onnx / onnxruntime: uv pip install onnx onnxruntime onnxconverter-common" >&2; exit 1; }
ONNX=models/global/onnx$V; B=models/global/bundle$V
EXTRA=""; [ -n "$V" ] && EXTRA=results/G4_v3/blend_v2/curve.npz   # the blend rule ships with the v3 bundle
step export $PY -W ignore -u -m tempest.export_onnx --model "$M" --data data/train/g4${V}_global.npz --out $ONNX --first-year 2022 --last-year 2023   # V3 s1.01: gate rows on DEV 2022-23 (2024 was locked; export_onnx refused it)
step bundle $PY -c "
import json, os, shutil, sys, zipfile
m, onnx_dir, b, out, aoa = sys.argv[1:6]
parts = [os.path.join(onnx_dir, 'generator_int8.onnx'), os.path.join(onnx_dir, 'gates.json'), m[:-3] + '.calib2021.npz'] + \
        ['models/global/' + f for f in ('clim_2deg.npz', 'koppen.npz', aoa, 'egpd.npz', 'balloon_cov.npz', 'tropo_clim.npz')] + sys.argv[6:]
miss = [p for p in parts if not os.path.exists(p)]
if miss:
    sys.exit('bundle: missing ' + ', '.join(miss))
os.makedirs(b, exist_ok=True)
for p in parts:
    d = os.path.join(b, os.path.basename(p))
    if p.endswith('.npz'):                     # deflate the bundled copy (np.load reads it the same); sources untouched
        with zipfile.ZipFile(p) as zi, zipfile.ZipFile(d, 'w', zipfile.ZIP_DEFLATED) as zo:
            for i in zi.infolist():
                zo.writestr(i.filename, zi.read(i.filename))
    else:
        shutil.copy2(p, d)
rows = [(os.path.basename(p), os.path.getsize(os.path.join(b, os.path.basename(p))) / 1e6) for p in parts]
tot = sum(s for _, s in rows)
gates = json.load(open(os.path.join(onnx_dir, 'gates.json')))
with open(out, 'w') as fh:
    fh.write('file,mb\n' + ''.join(f'{n},{s:.2f}\n' for n, s in rows) + f'TOTAL,{tot:.2f}\n')
ok = tot < 75 and gates.get('pass_all')
print(f'bundle {tot:.1f} MB (< 75), export gates {\"PASS\" if gates.get(\"pass_all\") else \"FAIL\"}: G5', 'PASS' if ok else 'FAIL')
" "$M" $ONNX $B $OUT/bundle.csv aoa$V.npz $EXTRA
log "G5 finished for $M; bundle in $B, sizes in $OUT/bundle.csv; return $OUT + $ONNX/gates.json (docs/global/RESULTS_FORMAT.md)"
