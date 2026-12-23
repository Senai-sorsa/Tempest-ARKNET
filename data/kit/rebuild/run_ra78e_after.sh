cd /c/Users/Senai/Tempest-ARKNET
# RA78e launcher (05:4x): let the BUFR1 A/B chain take its GPU slot first (avoids a 3-job race), then RA78e's own slot gate.
timeout 3600 bash -c 'until grep -qE "bufrA (train start|build failed|train failed)" data/kit/rebuild/chain_H.log; do sleep 30; done'
sleep 120
bash data/kit/rebuild/run_ra78e.sh
