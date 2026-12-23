cd /c/Users/Senai/Tempest-ARKNET
# V3 s1.84: sweep round 2 on the recipe candidate gxs_stkC. After s1.83 and with no chain running, swap in the GXS_BASE-capable chain (parked so the running chain's file was not edited under it), then screen vs gxs_stkC.
busy() { ps -ef | grep -v grep | grep -q "v3_gxs_chain.sh"; }
until grep -q "^anchor2 scored" data/kit/v3/gxs/chain.log && ! busy; do sleep 120; done
# GXS_BASE chain committed 2026-12-18 (s1.85); no copy needed
echo "sweep3 start (chain now has GXS_BASE) $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
GXS_BASE=gxs_stkC bash scripts/global/v3_gxs_chain.sh cmem8 cdp55 cspec02 cder05 csht2 cwd0 cwd3 cx8k
echo "sweep3 done $(date '+%m-%d %H:%M')" >> data/kit/v3/gxs/chain.log
