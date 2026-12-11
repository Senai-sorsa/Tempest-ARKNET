#!/bin/bash
# Pack the G-stage results for the trip home (docs/global/RESULTS_FORMAT.md). Login node is fine (tar + sha256 only, no SU).
#   cd $SCRATCH/tempest && . .venv/bin/activate && bash scripts/global/pack_results.sh
# -> pack_<date>/results_<G>_<config>_<date>.tar (+ results_G4_v3_ckpt_<date>.tar), each with MANIFEST.txt and SHA256SUMS inside,
#    and pack_<date>/SHA256SUMS over the tars. Checkpoints (*.pt): only G4_v3's pooled models, the ones the shipped bundle came from.
# Fails (exit 1, nothing written) if any csv / npz holds a 2026 date: such a run is void (RESULTS_FORMAT.md).
set -euo pipefail
cd "${SCRATCH:?}/tempest"
D=$(date +%Y%m%d); OUT=pack_$D; mkdir -p "$OUT"
PYV=$(python -c "import sys, torch; print(sys.version.split()[0], 'torch', torch.__version__, 'cuda', torch.version.cuda)" 2>/dev/null || python -V)

# 2026 check over everything that will be packed (dates written as 2026-MM-DD, or datetime64 / string arrays in 2026)
python - <<'EOF'
import glob, re, sys
import numpy as np
pat, bad = re.compile(r"(?<!\d)2026-\d\d-\d\d"), []
files = glob.glob("results/G*/**/*.csv", recursive=True)
for f in files:
    if pat.search(open(f, errors="ignore").read()):
        bad.append(f)
for f in glob.glob("results/G*/**/*.npz", recursive=True) + glob.glob("models/global/*.npz") + glob.glob("models/global/bundle_v3/*.npz"):
    with np.load(f, allow_pickle=False) as z:
        for k in z.files:
            a = z[k]
            if a.dtype.kind == "M" and (a.astype("datetime64[Y]").astype(int) + 1970 == 2026).any():
                bad.append(f"{f}:{k}")
            elif a.dtype.kind == "U" and a.size and any(pat.search(s) for s in a.ravel()[:100000]):
                bad.append(f"{f}:{k}")
print(f"2026 check: {len(files)} csv + npz files scanned, {len(bad)} with 2026 dates")
if bad:
    print("\n".join(bad)); sys.exit(1)
EOF

pack() {  # pack <stage> <tar name> <paths...>
    local G=$1 name=$2; shift 2
    local cfg=$(ls results/$G/*_s[0-9]*.toml 2>/dev/null | head -1 | xargs -r basename | sed 's/_s[0-9]*\.toml$//')
    local seeds=$(ls results/$G/*_s[0-9]*.toml 2>/dev/null | sed 's/.*_s\([0-9]*\)\.toml$/\1/' | sort -un | tr '\n' ' ')
    local tmp=$(mktemp -d)
    {
        echo "stage: $G"
        echo "config: configs/${cfg:-n/a}.toml   (code: laptop commit 41a01bc + uncommitted G-stage changes, copied up 2026-11-22..30)"
        echo "seeds: ${seeds:-n/a}"
        echo "cluster: TAMU HPRC FASTER (GPU A100 for training, cpu partition for scoring / blend / packaging); wall times: run.log"
        echo "python: $PYV"
        echo "hand changes on the cluster: none beyond the scripts in scripts/global (all copied from the laptop)"
        echo "packed: $(date -u +%FT%TZ)"
    } > "$tmp/MANIFEST.txt"
    if [ "$name" = "${G}_ckpt" ]; then ls "$@"; else find "$@" -type f ! -name '*.pt'; fi 2>/dev/null | sort > "$tmp/list"
    [ -s "$tmp/list" ] || { echo "$G: nothing to pack"; rm -rf "$tmp"; return; }
    xargs -a "$tmp/list" -d '\n' sha256sum > "$tmp/SHA256SUMS"
    local tar="$OUT/results_${name}_${cfg:-none}_$D.tar"
    tar -cf "$tar" -T "$tmp/list" -C "$tmp" MANIFEST.txt SHA256SUMS
    echo "$(du -h "$tar" | cut -f1)  $tar  ($(wc -l < "$tmp/list") files)"
    rm -rf "$tmp"
}

for G in $(ls -d results/G* | xargs -n1 basename); do
    extra=()
    case $G in
        G4|G4_v3) extra=(models/global/*.npz) ;;      # small tables (tropo_clim, koppen, clim_2deg, aoa*, balloon_cov, egpd)
        G5) extra=($(ls -d models/global/onnx/gates.json models/global/bundle 2>/dev/null)) ;;
        G5_v3) extra=(models/global/onnx_v3/gates.json models/global/bundle_v3) ;;
    esac
    ex=(); for p in "${extra[@]}"; do [ -e "$p" ] && ex+=("$p"); done
    pack "$G" "$G" "results/$G" "${ex[@]}"
done
pack G4_v3 G4_v3_ckpt results/G4_v3/pool_*_s*.pt         # the pooled models the bundle was exported from
echo "left out (not the shipped config): $(find results -name '*.pt' ! -path 'results/G4_v3/pool_*' | wc -l) checkpoints, $(find results -name '*.pt' ! -path 'results/G4_v3/pool_*' -print0 | du -ch --files0-from=- 2>/dev/null | tail -1 | cut -f1)"
tar -cf "$OUT/era5_static_$D.tar" data/raw/era5_static && echo "$(du -h "$OUT/era5_static_$D.tar" | cut -f1)  era5_static (the global runtime's statics)"
(cd "$OUT" && sha256sum *.tar > SHA256SUMS)
du -sh "$OUT"; echo "PACK DONE: $SCRATCH/tempest/$OUT"
