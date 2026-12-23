cd /c/Users/Senai/Tempest-ARKNET
# BR5 waits for BR1c to finish (max 2 heavy jobs), then runs its own runner (slot guard inside).
until grep -q -E "BR1c (scored|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done
bash data/kit/rebuild/run_br5_ri.sh
