cd /c/Users/Senai/Tempest-ARKNET
# BR4c waits for BR5 to finish training (max 2 heavy jobs: BR2 runs beside it), then its own slot guard.
until grep -q -E "BR5 (trained|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done
bash data/kit/rebuild/run_br4c_attn_full.sh
