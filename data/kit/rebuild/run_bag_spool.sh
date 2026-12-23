# Bag-mode variant spool (2026-12-11 16:4x). Replaces run_bag_queue2.sh (its sourced helpers lacked the judge path $J) and runs after
# run_bag_queue.sh logs "queue done". One Mode F train/judge at a time, CPU only, same guards (GPU < 70 C, free RAM >= 4 GB, 3 min cooldown).
# Work list: spool/queue.txt, lines  IDEA|tag|seed|flags|rule  (rule = house | c2 | b4 | ms1, applied by q_rules.py as set in the headers of
# run_bag_queue2.sh (FD = CON-24), run_C2.sh, run_B4.sh, run_stack_MS1.sh). Finished lines go to spool/done.txt.
# Anyone (a checkup session, a person) may APPEND lines to spool/queue.txt while this runs; never edit this script while it runs.
# Policy (set before, the user's rules: FAIL -> next variant up to 10 per idea, else close with the reason):
#   PASS of a seed-0 arm   -> append its seed-1 twin (<tag>_s1); twin PASS = CONFIRMED (a proposal for the user, never a default flip).
#   FAIL                   -> next unused line of that idea in spool/ladders.txt if `q_rules.py potential` says POTENTIAL or the idea has
#                             had < 2 spool arms; else close the idea. Ladder exhausted or 10 arms -> close as a known limit.
#   Seeded at start: FD (CON-24) always; MS1 / C2 / B4 only if run_bag_queue.sh found no PASS for them.
# Ends after 2 h with nothing to run, or when spool/STOP exists. Verdicts in queue_bag_2026-12-11.log, lines "spool ...".
cd /c/Users/Senai/Tempest-ARKNET
R=data/kit/rebuild
S=$R/spool
Q=$R/queue_bag_2026-12-11.log
J='C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/judge_ab.py'
until grep -q "queue done" $Q; do sleep 120; done
source <(sed -n '/^PY=/,/^rule()/p' $R/run_bag_queue.sh | grep -v "^( while\|^TH=")
( while true; do echo "$(date +%H:%M) gpu $(gpu) C ram $(ram)/10 GB" >> $R/thermal_bag_2026-12-11.log; sleep 300; done ) &
TH=$!
log "queue2 done (replaced by run_bag_spool.sh; CON-24 runs inside the spool as idea FD)"
log "spool start"
touch $S/queue.txt $S/done.txt

next_variant() {   # append the next unused ladder line of idea $1
  local idea=$1 n line l t
  n=$(grep -c "^$idea|" $S/queue.txt)
  [ "$n" -ge 10 ] && { log "spool $idea: 10 arms reached -> close as a known limit"; return 1; }
  line=""
  while IFS= read -r l; do
    t=$(echo "$l" | cut -d'|' -f2)
    grep -q "^$idea|$t|" $S/queue.txt || { line=$l; break; }
  done < <(grep "^$idea|" $S/ladders.txt)
  [ -n "$line" ] && { echo "$line" >> $S/queue.txt; log "spool add $line"; return 0; }
  log "spool $idea: ladder exhausted -> close as a known limit (write the reason in the 4 places)"; return 1
}

run_item() {
  local idea tag seed flags rk arg pot n
  IFS='|' read -r idea tag seed flags rk <<< "$1"
  log "spool run $idea $tag seed $seed: $flags ($rk)"
  if [ "$idea" = B4 ]; then guard; bash $R/run_B4.sh $tag $seed $flags; else tj $tag $seed $flags || { log "spool $tag failed to run"; return; }; fi
  if [ "$rk" = ms1 ]; then for b in _b1a _c1c; do $PY -W ignore $J $b $tag > $R/judge_G${tag}_vs$b.log 2>&1; done; fi
  [ "$rk" = house ] && arg=$R/judge_G$tag.log || arg=$tag
  if rule $rk $arg; then
    case $tag in
      *_s1) log "spool $idea $tag: twin PASS -> CONFIRMED (proposal for the user; no default flip)";;
      *) echo "$idea|${tag}_s1|1|$flags|$rk" >> $S/queue.txt; log "spool $idea $tag PASS -> twin ${tag}_s1 queued";;
    esac
  else
    case $tag in
      *_s1) log "spool $idea $tag: twin FAIL -> not confirmed (seed noise); close the idea";;
      *) pot=$($PY -E -P $R/q_rules.py potential $rk $arg 2>&1 | tail -1); log "spool $pot"
         n=$(grep -v "_s1|" $S/queue.txt | grep -c "^$idea|")
         case "$pot" in POTENTIAL*) next_variant $idea;; *) [ "$n" -lt 2 ] && next_variant $idea || log "spool $idea: no potential -> close";; esac;;
    esac
  fi
}

# seed the ideas
grep -q "^FD|" $S/queue.txt || next_variant FD
grep -q "PASS ms1" $Q || next_variant MS1
grep -q "C2 both arms FAIL" $Q && next_variant C2
grep -q "B4 both arms FAIL" $Q && next_variant B4

idle=0
while [ ! -e $S/STOP ]; do
  line=""
  while IFS= read -r l; do [ -n "$l" ] && ! grep -qxF "$l" $S/done.txt && { line=$l; break; }; done < $S/queue.txt
  if [ -z "$line" ]; then idle=$((idle+1)); [ $idle -ge 24 ] && break; sleep 300; continue; fi
  idle=0
  run_item "$line"
  echo "$line" >> $S/done.txt
done
log "spool done"
kill $TH 2>/dev/null
