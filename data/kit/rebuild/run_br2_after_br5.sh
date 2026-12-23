cd /c/Users/Senai/Tempest-ARKNET
# BR2 waits until BR5 has started (one waiter per free slot), then its own slot guard.
until grep -q -E "BR5 (start|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done
sleep 120
bash data/kit/rebuild/run_br2_bridge.sh
