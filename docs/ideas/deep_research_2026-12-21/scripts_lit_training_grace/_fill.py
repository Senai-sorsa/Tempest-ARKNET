import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
s = s.replace("SEEDVAR_LINE", "**Unfinished:** `seedvar.py`, which measures how large the base part is, was written but never ran (the RAM lock was busy, then the session was cut short). Point 2 is read in the code; its size is unmeasured. Run it before spending GPU time on I1.")
s = s.replace("SEEDVAR_BLOCK\n\n", "")
s = s.replace("SEEDVAR_SIZE", "All crps cells, a guess of 0.1-0.4 %; unmeasured until `seedvar.py` runs. If the base share of the variance is near zero, drop this idea.")
s = s.replace("(`ess`, `curves`, `scores`, `seedvar`)", "(`ess`, `curves`, `scores` ran; `seedvar` did not)")
s = s.replace("but the teacher loader takes one checkpoint, so it needs", "but it takes one teacher path, so it probably needs (loader not checked)")
s = re.sub(r"\n\n(?=(\||- |#|\d\. ))", "\n", s) if False else s
open(p, "w", encoding="utf-8", newline="\n").write(s)
