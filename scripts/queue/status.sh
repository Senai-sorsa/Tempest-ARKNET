#!/usr/bin/env bash
# One-call queue check for a wakeup (cheap on tokens). Guide: ExpirmentationGuide.md.
# usage: bash scripts/queue/status.sh [N lines of chain.log, default 12]
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2
C=data/kit/v3/gxs/chain.log
echo "== $(date '+%m-%d %H:%M')  chain.log (last ${1:-12}, verdicts cut to 200 chars)"
tail -n "${1:-12}" $C | cut -c1-200
echo "== steps started but not done"
for s in $(grep -oE '^[A-Za-z0-9_]+ start' $C | awk '{print $1}' | sort -u); do
  grep -q "^$s done" $C || grep -q "^$s STOP" $C || echo "  $s"
done
grep -E 'STOP' $C | tail -3 | sed 's/^/  STOP line: /'
echo "== live queue shells (bash running data/kit/v3/gxs/*.sh or scripts/queue/enqueue.sh)"
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"name='bash.exe'\" | Where-Object { \$_.CommandLine -match 'gxs/.*\.sh|enqueue\.sh --run' } | ForEach-Object { '  ' + \$_.ProcessId + ' ' + (\$_.CommandLine -replace '.*(laneE_t[0-9]+\.sh|enqueue\.sh --run [^ ]+).*','\$1') }" 2>/dev/null
echo "== machine"
powershell -NoProfile -Command "\$o=Get-CimInstance Win32_OperatingSystem; '  RAM free {0:N1} GB' -f (\$o.FreePhysicalMemory/1MB)" 2>/dev/null
df -h /c | tail -1 | awk '{print "  C: free " $4}'
nvidia-smi --query-gpu=temperature.gpu,memory.used,utilization.gpu --format=csv,noheader 2>/dev/null | sed 's/^/  GPU temp, mem, util: /'
