# V3 F1a variant spool (2026-12-16), the V3 copy of data/kit/rebuild/run_bag_spool.sh. CPU only, one F1a train at a time.
# Work list: spool/queue.txt, lines  IDEA|tag|base_tag|flags   (base_tag = the f1a JSON the arm is judged against).
# Rule: scripts/global/f1a_rule.py (set before any use; 9 cells, noise 1.5 %; PASS = >= 2 better and 0 worse).
# Policy:  PASS of a seed-0 arm -> append its seed-1 twin <tag>_s1 (same flags + --seed 1, same base).
#          FAIL + POTENTIAL      -> next unused line of that idea in spool/ladders.txt; ladder exhausted or 10 arms -> close.
# Guards: free RAM >= 4 GB before each start, 2 min cooldown, nice. Anyone may APPEND to queue.txt while it runs.
# Ends after 2 h with nothing to run, or when spool/STOP exists. Verdicts: spool/verdicts.log. Finished lines: spool/done.txt.
cd /c/Users/Senai/Tempest-ARKNET
S=data/kit/v3/spool
F=data/kit/v3/f1a
PY=.venv/Scripts/python.exe
V=$S/verdicts.log
log() { echo "$(date '+%m-%d %H:%M') $*" >> $V; }
ram() { powershell -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)" | tr -d '\r'; }
touch $S/queue.txt $S/done.txt $S/ladders.txt

next_variant() {
  local idea=$1 n l t line=""
  n=$(grep -c "^$idea|" $S/queue.txt)
  [ "$n" -ge 10 ] && { log "$idea: 10 arms -> close as a known limit"; return; }
  while IFS= read -r l; do t=$(echo "$l" | cut -d'|' -f2); grep -q "^$idea|$t|" $S/queue.txt || { line=$l; break; }; done < <(grep "^$idea|" $S/ladders.txt)
  [ -n "$line" ] && { echo "$line" >> $S/queue.txt; log "add $line"; } || log "$idea: ladder exhausted -> close (write the reason in the 4 places)"
}

run_item() {
  local idea tag base flags v
  IFS='|' read -r idea tag base flags <<< "$1"
  until [ "$(ram)" -ge 4 ]; do sleep 120; done
  log "run $idea $tag vs $base: $flags"
  if [ ! -e $F/$tag.json ]; then
    PYTHONPATH=. OMP_NUM_THREADS=6 nice $PY -W ignore -u scripts/global/f1a_train.py --tag $tag --threads 6 $flags > $F/$tag.log 2>&1
  fi
  [ -e $F/$tag.json ] || { log "$tag failed to run (see $F/$tag.log)"; return; }
  v=$($PY -E -P scripts/global/f1a_rule.py $F/$tag.json $F/$base.json)
  log "$idea $tag vs $base: $v"
  case "$v" in
    PASS*) case $tag in *_s1) log "$idea $tag: twin PASS -> CONFIRMED";; *) echo "$idea|${tag}_s1|$base|$flags --seed 1" >> $S/queue.txt; log "twin ${tag}_s1 queued";; esac;;
    *POTENTIAL) case $tag in *_s1) log "$idea $tag: twin FAIL -> not confirmed";; *) next_variant $idea;; esac;;
    *) log "$idea $tag: no potential";;
  esac
  sleep 120
}

log "spool start"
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
