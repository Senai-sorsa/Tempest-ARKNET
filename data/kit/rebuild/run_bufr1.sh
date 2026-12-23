cd /c/Users/Senai/Tempest-ARKNET
# BUFR step 1 (2026-12-07 04:5x): pairs A/B from the 185 merged BUFR stations, then scripts/global/rebuild_chain_bufrAB.sh (t59p recipe A/B). nohup bash <file> &
L=data/kit/rebuild/chain_H.log
P="PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"
ram() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
slot() { until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt 8000000 ] && [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 75 ] && [ "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)" -lt 2 ]; do sleep 85; done; }
ram 7000000; echo "BUFR1 pairs start $(date +%H:%M)" >> $L
test -e data/train/balloon_pairs_bufrB.npz || eval $P -u scripts/global/bufr_pairs.py --out-a data/train/balloon_pairs_bufrA.npz --out-b data/train/balloon_pairs_bufrB.npz > data/kit/rebuild/bufr_pairs.log 2>&1
test -e data/train/balloon_pairs_bufrA.npz -a -e data/train/balloon_pairs_bufrB.npz || { echo "BUFR1 failed: pairs $(date +%H:%M)" >> $L; exit 1; }
echo "BUFR1 pairs done $(date +%H:%M)" >> $L
slot; bash scripts/global/rebuild_chain_bufrAB.sh
