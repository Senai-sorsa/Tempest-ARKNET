cd /c/Users/Senai/Tempest-ARKNET
# BR2 retry (13:3x): the first run died of CUDA OOM at 13:32 when BR13c (Mode F train, defaults to cuda) made a 3rd GPU job. Wait for BR5 to finish scoring, keep the failed log, rerun behind the slot guard.
until grep -q -E "BR5 (scored|failed)" data/kit/rebuild/chain_H.log; do sleep 60; done
[ -e data/kit/rebuild/train_br2_bridge_oom1332.log ] || mv data/kit/rebuild/train_br2_bridge.log data/kit/rebuild/train_br2_bridge_oom1332.log
bash data/kit/rebuild/run_br2_bridge.sh
