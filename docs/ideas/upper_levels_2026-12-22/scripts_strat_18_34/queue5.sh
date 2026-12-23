#!/bin/bash
# light checks first, then the comparison tables once both long queues have ended
D=docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34
PRIO=1 bash $D/run.sh e8_space.py > $D/e8_space.log 2>&1
while ps -ef | grep -v grep | grep -qE "strat_18_34/queue[12]\.sh"; do sleep 15; done
bash $D/run.sh e7_ship.py > $D/e7_ship.log 2>&1; bash $D/run.sh scores.py > $D/scores.log 2>&1
