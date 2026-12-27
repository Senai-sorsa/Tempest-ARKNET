# Shared queue functions for V3 job scripts (R1/L6, 2026-12-21). It replaces the mem/bench/train/score helpers copied into each gemq*.sh.
# Use:  source scripts/queue/lib.sh   (from the repo root), then call train/bench/score/meanswap/waitfor/done_mark.
# Tag jobs with the idea they test:  idea <id>  (an id from docs/ideas/ideas.jsonl). Later jobs carry TEMPEST_IDEA into their run
# records, chain.log lines end with idea=<id>, and ledger_build links the pairs to the idea. `idea ""` clears the tag.
# What it adds to the old helpers: every chain.log line carries rc=, secs= and log=; Q_DRY=1 prints the commands without running them.
# The old gemq*.sh scripts stay as they are. Outputs are never overwritten: a step whose output exists is skipped.
cd "$(dirname "${BASH_SOURCE[0]}")/../.." || exit 1   # the repo root, wherever the clone is
L=${L:-data/kit/v3/gxs/chain.log}; G=${G:-data/kit/v3/gxs}; R=${R:-data/kit/rebuild}
P=${P:-"PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python -W ignore"}
D=${D:-data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz}
Z=${Z:-data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz}
: "${E_TARGETS:=crps u 0-1 km,crps u 1-5 km,crps u 5-12 km,crps u 12-18 km,crps v 0-1 km,crps v 1-5 km,crps v 5-12 km,crps v 12-18 km,crps T 0-1 km,crps T 1-5 km,crps T 5-12 km,crps T 12-18 km,vario u,vario v,vario T}"
export E_TARGETS

idea() {  # idea <id>[,<id>]: every id must already be in docs/ideas/ideas.jsonl, so a typo cannot start an untraceable tag
  local i; for i in ${1//,/ }; do grep -q "\"id\": \"$i\"" docs/ideas/ideas.jsonl || { echo "idea: unknown id '$i' (add it to docs/ideas/ideas.jsonl first)" >&2; return 1; }; done
  if [ -n "$1" ]; then export TEMPEST_IDEA=$1; else unset TEMPEST_IDEA; fi; }
qlog() { local s="$* $(date "+%m-%d %H:%M")${TEMPEST_IDEA:+ idea=$TEMPEST_IDEA}"; if [ "${Q_DRY:-0}" = 1 ]; then echo "DRY log: $s"; else echo "$s" >> $L; fi; }   # one chain.log line
# qrun <log> <cmd...>: run the command (through eval, so $P expands) with output to <log>; print the rc. Under Q_DRY=1, only print.
qrun() { local log=$1; shift
  if [ "${Q_DRY:-0}" = 1 ]; then echo "DRY: $* > $log"; return 0; fi
  local t0=$SECONDS; ( eval "$@" ) > "$log" 2>&1; local rc=$?
  Q_SECS=$((SECONDS - t0)); return $rc; }
mem() { [ "${Q_DRY:-0}" = 1 ] && return 0; until [ "$(grep -i memfree /proc/meminfo | awk '{print $2}')" -gt $1 ]; do sleep 60; done; }
gpucool() { [ "${Q_DRY:-0}" = 1 ] && return 0; until [ "$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader | cut -d. -f1)" -lt 80 ]; do sleep 60; done; }
waitfor() { [ "${Q_DRY:-0}" = 1 ] && return 0; until grep -q "^$1" $L; do sleep 60; done; }   # waitfor "gemq50b done"
done_mark() { qlog "$1 done"; }

train() {  # $1 config / model name; extra args go to train.py
  local n=$1; shift; local log=$G/train_$n.log
  test -e models/rebuild/$n.pt && return 0
  mem 6000000; gpucool; qlog "$n train start"
  qrun $log $P -u -m tempest.generator.train --data $D --out models/rebuild/$n.pt --max-year 2021 --min-year 1991 --config configs/rebuild/$n.toml "$@"
  local rc=$?; [ "${Q_DRY:-0}" = 1 ] && return 0
  if test -e models/rebuild/$n.pt; then qlog "$n train ok rc=$rc secs=$Q_SECS log=$log"; else qlog "$n FAILED train rc=$rc secs=$Q_SECS log=$log"; return 1; fi
}
bench() {  # $1 model name, $2 tag (dev|b5)
  local o=$1 t=""; [ "$2" = b5 ] && { o=b5_$1; t="--tag b5"; }; local log=$G/bench_$o.log
  test -e $R/$o.npz && return 0
  mem 4000000
  qrun $log $P -u scripts/global/rebuild_bench.py model $t --pt models/rebuild/$1.pt --raw --ix-fill0 --ztrop $Z --model-out $o
  local rc=$?; [ "${Q_DRY:-0}" = 1 ] && return 0
  if test -e $R/$o.npz; then qlog "$o bench ok rc=$rc secs=$Q_SECS log=$log"; else qlog "$o FAILED bench rc=$rc secs=$Q_SECS log=$log"; return 1; fi
}
meanswap() {  # $1 out name, $2 deviation-source model, $3.. other seeds
  local m=$1; shift; local log=$G/msw_$m.log
  test -e $R/$m.npz && return 0
  qrun $log $P scripts/global/v3_pool_recal.py meanswap "$@" $m
  local rc=$?; [ "${Q_DRY:-0}" = 1 ] && return 0
  if test -e $R/$m.npz; then qlog "$m meanswap ok rc=$rc secs=$Q_SECS log=$log"; else qlog "$m FAILED meanswap rc=$rc secs=$Q_SECS log=$log"; return 1; fi
}
score() {  # $1 log name, $2 base, $3.. arms (env E_WORSE_ALL / E_TARGETS as v3_e_score reads them)
  local n=$1 b=$2; shift 2; local f=$G/score_$n.log
  test -e $f && { qlog "$n scored(cached): $(grep '^DONE' $f | tr '\n' ' ') log=$f"; return 0; }
  qrun $f $P scripts/global/v3_e_score.py $b "$@"
  local rc=$?; [ "${Q_DRY:-0}" = 1 ] && return 0
  qlog "$n scored: $(grep '^DONE' $f | tr '\n' ' ') rc=$rc secs=$Q_SECS log=$f"
}
dual() {  # $1 log name, $2.. BASE=ARM, one pair per seed: single-seed veto and seed-mean verdicts side by side, then the seed card. Report only.
  local n=$1; shift; local f=$G/dual_$n.log
  test -e $f && { qlog "$n dual(cached): $(grep '^SHADOW thresholds' $f | tr '\n' ' ') log=$f"; return 0; }
  qrun $f $P scripts/global/v3_verdicts.py "$@"
  local rc=$?; [ "${Q_DRY:-0}" = 1 ] && return 0
  qlog "$n dual: $(grep '^SHADOW thresholds' $f | tr '\n' ' ') rc=$rc secs=$Q_SECS log=$f"
  local a=(); for p in "$@"; do a+=("${p#*=}"); done
  [ ${#a[@]} -gt 1 ] && { $P scripts/global/v3_shadow_card.py --seeds "${a[@]}" >> $f 2>&1 || qlog "$n seed card failed (report only) log=$f"; }
  return 0
}
