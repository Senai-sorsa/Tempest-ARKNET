"""Per score log of a training-dose arm: % change vs its named baseline."""
import glob, re, os
want = ["crps u 0-1","crps u 1-5","crps u 12-18","crps v 0-1","crps T 0-1","crps T 1-5","crps T 5-12","crps T 12-18","tw T<q10 0-1"]
for f in sorted(glob.glob("data/kit/v3/gxs/score*.log")):
    if not re.search(r"lr\d|x2|x4|b8k|b16|b12|m8|mf8|ema|w768|cx8k|soup|pool|msw|stkA|ctl", f): continue
    t = open(f, encoding="utf-8", errors="replace").read(); m = re.search(r"### V3 E: (\S+) vs (\S+)", t)
    if not m: continue
    r = {k: (x.group(1) if (x := re.search(re.escape(k) + r" km\s+[\d.]+\s+([+-][\d.]+)%", t)) else "") for k in want}
    e = re.search(r"^DONE \S+ (\w+)", t, re.M)
    print(f"{m[1][:30]:30s} vs {m[2][:26]:26s} " + " ".join(f"{r[k]:>5s}" for k in want), e[1] if e else "")
