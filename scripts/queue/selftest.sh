# Self-check for scripts/queue/lib.sh. Run from the repo root: bash scripts/queue/selftest.sh. Runs no python and touches no real log.
T=$(mktemp -d); L=$T/chain.log G=$T R=$T P=true
source scripts/queue/lib.sh
mem() { :; }; gpucool() { :; }
fail() { echo "queue selftest FAIL: $*"; exit 1; }
qrun $T/x.log "echo hi; exit 3"; [ $? = 3 ] || fail "qrun rc"; grep -q hi $T/x.log || fail "qrun log"
meanswap m1 a b && fail "missing output must return 1"
grep -q "m1 FAILED meanswap rc=0 secs=.* log=$T/msw_m1.log" $L || fail "failed line"
: > $T/m1.npz; meanswap m1 a b || fail "existing output must be skipped"
echo "DONE x PASS" > $T/score_s1.log; score s1 base arm; grep -q "s1 scored(cached): DONE x PASS" $L || fail "cached score line"
n=$(wc -l < $L); Q_DRY=1 train gxs_foo >/dev/null; Q_DRY=1 bench gxs_foo b5 >/dev/null
[ "$(wc -l < $L)" = "$n" ] || fail "dry run wrote to chain.log"
idea no-such-idea-zz 2>/dev/null && fail "unknown idea id accepted"
id1=$(head -1 docs/ideas/ideas.jsonl | sed 's/.*"id": "\([^"]*\)".*/\1/')
idea "$id1" || fail "known idea id refused"; [ "$TEMPEST_IDEA" = "$id1" ] || fail "TEMPEST_IDEA not exported"
qlog "tagged"; tail -1 $L | grep -q "idea=$id1$" || fail "chain.log line without idea="
idea ""; [ -z "${TEMPEST_IDEA:-}" ] || fail "idea \"\" must clear the tag"
echo "queue selftest ok"
