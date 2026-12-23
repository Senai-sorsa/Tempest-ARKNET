#!/usr/bin/env bash
# Keeps the listed queue steps alive without any agent: a listed step that is not done and has no live shell (killed, STOP
# line, reboot) is started again under the same name; its waiters go on when it is done. Guide: docs/plans/QUEUE_AGENT_NOTES.md
#
# usage: bash scripts/queue/keep.sh          start the keeper, detached (run this once after a reboot)
#        bash scripts/queue/keep.sh report   one line per step: state and verdict (also kept in $QDIR/queue_results.txt)
# Steps: scripts/queue/jobs.txt, read again on every pass: NAME|ENV|AFTER|TAG|OUT|COMMAND (as enqueue.sh; AFTER = script: COMMAND is a
# whole launcher). env: QDIR, JOBS, KEEP_S (seconds between passes, default 600).
# A step that ran and crashed is "done" for the chain and is NOT run again: the report says NO RESULT, an agent has to look.
set -u
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
G=${QDIR:-data/kit/v3/gxs}; C=$G/chain.log; J=${JOBS:-scripts/queue/jobs.txt}; PF=$G/keep.pid
now() { date '+%m-%d %H:%M'; }
jobs_() { grep -vE '^(#|[[:space:]]*$)' "$J" | tr -d '\r'; }
live() { grep -qE -- "(--run $1 |/$1\.sh)" <<< "$PS"; }
isdone() { grep -q "^$1 done" "$C"; }
report() {
  PS=$(ps -ef); echo "queue results $(now)"
  while IFS='|' read -r n env after tag out cmd; do
    if isdone "$n"; then [ -e "$out.json" ] && s=done || s="NO RESULT (crashed, read $out.log)"
    elif live "$n"; then s=waiting; [ -e "$out.log" ] && s=running
    else s="not running (keeper starts it again)"; fi
    v=$(grep -a verdict "$out.log" 2>/dev/null | tail -1 | cut -c1-260)
    echo "$n | $s | ${v:--} | $out.json"
  done < <(jobs_)
}
case "${1:-}" in
  report) report; exit 0;;
  --loop) ;;
  "") p=$(cat "$PF" 2>/dev/null)
      [ -n "$p" ] && ps -ef | awk -v p="$p" '$2==p' | grep -q "keep.sh --loop" && { echo "keeper already runs (pid $p)"; exit 0; }
      nohup bash "$0" --loop >> "$G/keep.out" 2>&1 < /dev/null &
      echo "keeper started, log $G/keep.out"; exit 0;;
  *) sed -n 2,11p "$0"; exit 2;;
esac
echo $$ > "$PF"; echo "keeper start $(now)"; gone=" "
while :; do
  PS=$(ps -ef); left=0; next=" "
  if grep -q "keep.sh --loop" <<< "$PS"; then                         # process list is readable
    while IFS='|' read -r n env after tag out cmd <&3; do
      isdone "$n" && continue
      left=1; live "$n" && continue
      case "$gone" in *" $n "*) ;; *) next="$next$n "; continue;; esac   # must be missing on two passes in a row
      [ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "$n waits: C: < 16 GB free $(now)"; next="$next$n "; continue; }
      [ -e "$out.log" ] && [ ! -e "$out.json" ] && mv -n "$out.log" "$out.log.interrupted_$(date +%m%d_%H%M%S)"
      echo "$n start $(now) (again, by keep.sh; waits $after) tag=$tag out=$out" | tee -a "$C"
      if [ "$after" = script ]; then env $env nohup bash "$cmd" > "$G/$n.keep_$(date +%m%d_%H%M%S).out" 2>&1 < /dev/null &
      else env $env nohup bash scripts/queue/enqueue.sh --run "$n" "$after" "$tag" "$out" "$cmd" > "$G/$n.keep_$(date +%m%d_%H%M%S).out" 2>&1 < /dev/null 3<&- & fi
    done 3< <(jobs_)
  fi
  gone=$next; report > "$G/queue_results.txt.tmp" && mv -f "$G/queue_results.txt.tmp" "$G/queue_results.txt"
  [ $left = 0 ] && { echo "keeper: every listed step is done $(now)"; exit 0; }
  sleep "${KEEP_S:-600}"
done
