cd /c/Users/Senai/Tempest-ARKNET; D=docs/ideas/deep_research_2026-12-21/scripts_open_checks; N=${1:-200000}; T=${2:-ridge3}
free_mb() { powershell -NoProfile -Command "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)" | tr -d '\r'; }
for s in cell region year; do
  until [ "$(free_mb)" -gt 4300 ]; do sleep 20; done      # 2 GB floor + this job
  bash $D/run.sh s245_ridge.py ${T}_$s.log $N $s > /dev/null; tail -1 $D/${T}_$s.log
done
