#!/usr/bin/env bash
# Queue one experiment as a detached, chained step that survives usage limits, closed sessions and lost wakeups.
# Guide: ExpirmentationGuide.md (repo root).
#
# usage: bash scripts/queue/enqueue.sh NAME AFTER TAG OUT 'COMMAND'
#   NAME     step name, e.g. laneE_t23 (chain.log gets "NAME start", "NAME done")
#   AFTER    step to wait for ("AFTER done" in chain.log), or - to start now
#   TAG      short id, e.g. s1200: full pytest goes to $U/pytest_TAG_v1.log, verdict line "TAG ..." to chain.log
#   OUT      result stem, e.g. data/kit/v3/upper/laneE/s1200_judge_v1: if OUT.json exists the command is skipped
#            (a rerun never overwrites a result: use a new _vN). The command writes OUT.json; stdout goes to OUT.log
#   COMMAND  one bash string, run from the repo root under nice -n 19, e.g.
#            '.venv/Scripts/python.exe -W ignore scripts/global/x_judge.py $OUT'   ($OUT is exported)
# env: PYTEST=0 skips the full pytest (only for steps without code changes), GREP (default "verdict") picks the
#      line copied to chain.log, QDIR / UDIR move chain.log / the pytest logs (for a dry test), WAIT_H (default 20) hours to wait for AFTER, THREADS (default 8).
# Gates (from the rulebook §4): C: must keep 16 GB free, else STOP line. Everything is appended to chain.log.
set -u
if [ "${1:-}" != "--run" ]; then
  [ $# -eq 5 ] || { sed -n 4,18p "$0"; exit 2; }
  cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
  G=${QDIR:-data/kit/v3/gxs}; mkdir -p "$G" "$(dirname "$4")"
  grep -q "^$1 start" "$G/chain.log" 2>/dev/null && { echo "enqueue: $1 already started (see $G/chain.log)"; exit 1; }
  echo "$1 start $(date '+%m-%d %H:%M') (waits ${2}) tag=$3 out=$4" >> "$G/chain.log"
  nohup bash "$0" --run "$@" > "$G/$1.out" 2>&1 < /dev/null &
  echo "enqueue: $1 detached as PID $! (log $G/$1.out)"
  exit 0
fi
shift
NAME=$1; AFTER=$2; TAG=$3; OUT=$4; CMD=$5
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
T=${THREADS:-8}
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES--1} PYTHONPATH=. PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=$T MKL_NUM_THREADS=$T OUT
G=${QDIR:-data/kit/v3/gxs}; U=${UDIR:-data/kit/v3/upper/laneE}; C=$G/chain.log; now() { date '+%m-%d %H:%M'; }
if [ "$AFTER" != "-" ]; then
  for i in $(seq 1 $(( ${WAIT_H:-20} * 60 ))); do grep -q "^$AFTER done" $C && break; sleep 60; done
  grep -q "^$AFTER done" $C || { echo "$NAME STOP: $AFTER not done after ${WAIT_H:-20} h $(now)" >> $C; exit 1; }
fi
[ "$(df -k /c | tail -1 | awk '{print $4}')" -gt 16000000 ] || { echo "$NAME STOP disk C: < 16 GB free $(now)" >> $C; exit 1; }
P=$U/pytest_${TAG}_v1.log
if [ "${PYTEST:-1}" = 1 ] && [ ! -e "$P" ]; then
  mkdir -p $U; echo "pytest $TAG start $(now) log=$P" >> $C; t0=$(date +%s)
  OMP_NUM_THREADS=16 MKL_NUM_THREADS=16 OPENBLAS_NUM_THREADS=16 nice -n 19 .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests > $P 2>&1
  echo "pytest $TAG rc=$? secs=$(( $(date +%s) - t0 )) $(tail -1 $P) $(now)" >> $C
fi
if [ -e "$OUT.json" ]; then
  echo "$TAG skip: $OUT.json exists $(now)" >> $C
else
  echo "$TAG run start $(now) log=$OUT.log" >> $C; t0=$(date +%s)
  nice -n 19 bash -c "$CMD" > "$OUT.log" 2>&1
  echo "$TAG rc=$? secs=$(( $(date +%s) - t0 )) $(grep -a "${GREP:-verdict}" "$OUT.log" | tail -1 | cut -c1-300) $(now)" >> $C
fi
echo "$NAME done $(now)" >> $C
