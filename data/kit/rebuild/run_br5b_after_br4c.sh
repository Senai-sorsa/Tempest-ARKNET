cd /c/Users/Senai/Tempest-ARKNET
# BR5b waits for BR4c to finish training (BR2 retry takes the other slot), then its own slot guard.
until grep -q -E "BR4c (trained|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done
sleep 120
bash data/kit/rebuild/run_br5b_ri01.sh
