# Source this before launching a job from Git Bash: pins THIS shell (and so everything it starts) to 16 logical CPUs at
# BelowNormal priority. The user's cap is 16 of 20 (mask 65535; user 2026-11-13, was 12); there is no background limiter loop any more.
_winpid=$(cat /proc/$$/winpid 2>/dev/null)
[ -n "$_winpid" ] && powershell -NoProfile -c "\$p = Get-Process -Id $_winpid; \$p.ProcessorAffinity = [IntPtr]65535; \$p.PriorityClass = 'BelowNormal'" >/dev/null 2>&1
export OMP_NUM_THREADS=16
# V3 s1.11: cap_threads N sets all four BLAS / OpenMP thread caps at once (use in new chains and the Grace templates).
# Not called here on purpose: OpenBLAS, MKL and numexpr fall back to OMP_NUM_THREADS when their own variable is unset,
# so the existing per-command OMP_NUM_THREADS=4/6/8 caps keep working; exporting the other three at 16 would override them.
cap_threads() { export OMP_NUM_THREADS=$1 MKL_NUM_THREADS=$1 OPENBLAS_NUM_THREADS=$1 NUMEXPR_NUM_THREADS=$1; }
