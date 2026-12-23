cd /c/Users/Senai/Tempest-ARKNET
# GX22c8b (row 0ol, 2026-12-12): C8 variant b = c8 heights for u/v targets only (c8/build_c8b.py), T etc. from the le table.
# Rule in configs/rebuild/gx22c8b_s100.toml header (set before). Base table already built (c8/build_c8b.log).
L=data/kit/rebuild/chain_GX22c8b.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
K=data/kit/rebuild/c8
D=data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle_c8bp.npz
Z=data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz
free() { powershell -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)"; }
ram() { until [ "$(free | tr -d '\r')" -gt $1 ]; do sleep 60; done; }
echo "start $(date +%H:%M)" >> $L
ram 6000; test -e $D || eval CUDA_VISIBLE_DEVICES=-1 $P -u scripts/global/rebase_overlay.py data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz data/train/rebuild_balloon_ft_uvrhT1kdb_c8b.npz $D > $K/build_rebase_c8b.log 2>&1
test -e $D || { echo "failed: rebase $(date +%H:%M)" >> $L; exit 1; }
echo "data ready $(date +%H:%M)" >> $L
for s in 100 200; do
a=gx22c8b_s$s
until [ "$(free | tr -d '\r')" -gt 6000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 78 ] && [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d '\r ')" -lt 8000 ]; do sleep 60; done
echo "$a train start $(date +%H:%M)" >> $L
test -e models/rebuild/$a.pt || eval $P -u -m tempest.generator.train --data $D --out models/rebuild/$a.pt --max-year 2021 --min-year 1991 --config configs/rebuild/gx22c8b_s$s.toml > data/kit/rebuild/train_$a.log 2>&1
test -e models/rebuild/$a.pt || { echo "failed: train $a $(date +%H:%M)" >> $L; exit 1; }
echo "$a trained $(date +%H:%M)" >> $L
ram 4000; test -e data/kit/rebuild/$a.npz || eval CUDA_VISIBLE_DEVICES=-1 nice env $P -u scripts/global/rebuild_bench.py model --pt models/rebuild/$a.pt --raw --ix-fill0 --ztrop $Z --model-out $a > data/kit/rebuild/bench_$a.log 2>&1
test -e data/kit/rebuild/$a.npz || { echo "failed: bench $a $(date +%H:%M)" >> $L; exit 1; }
ram 4000; for t in c8 cur; do eval CUDA_VISIBLE_DEVICES=-1 TRUTH=data/kit/rebuild/dev_truth_$t.npz ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s$s $a > data/kit/rebuild/exp_GX22c8b_s${s}_$t.log 2>&1; done
eval CUDA_VISIBLE_DEVICES=-1 ALLDEV=1 $P $K/dev_vs_truth.py gx22le_s$s $a > data/kit/rebuild/exp_GX22c8b_s${s}_g0.log 2>&1
echo "$a scored $(date +%H:%M)" >> $L
done
echo "GX22c8b all scored $(date +%H:%M)" >> $L
