cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# User 2026-12-04 23:40: no new parallel jobs for 1 h (cool-down). Starts the H5d and AUD-E5 chains after that (they keep their own order and gates).
sleep 3900
echo "cool-down over, H5d / AUD-E5 chains started $(date +%H:%M)" >> data/kit/rebuild/chain_H.log
nohup bash scripts/global/rebuild_chain_h5d.sh > data/kit/rebuild/chain_h5d.out 2>&1 &
nohup bash scripts/global/rebuild_chain_aude5.sh > data/kit/rebuild/chain_aude5.out 2>&1 &
