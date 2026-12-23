p="docs/ideas/forecast_research_2026-12-22/scripts_math_probability/a_martingale.py"
s=open(p,encoding="utf-8").read()
def rep(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
# missing cases counted as 'not covered' before
rep("cov = [np.nanmean(np.abs(rev[..., s]) < 1.645 * t[..., s]) for t in (s1, s0, s2)]",
    "ok = np.isfinite(rev[..., s] + s1[..., s]); cov = [np.mean((np.abs(rev[..., s]) < 1.645 * t[..., s])[ok]) for t in (s1, s0, s2)]")
# test 4: places without a net output are left out (they made the quantile nan, so the dull rule never waited)
rep("""ev = B["obs"][..., lv] > thr
""", """ev = B["obs"][..., lv] > thr
good = np.isfinite(B["r"][..., lv]).all((0, 1, 3)) & np.isfinite(B["sd"][..., lv]).all((0, 1, 3)) & np.isfinite(thr).all(1); print("places used", int(good.sum()))
ev = ev[:, good]; thr = thr[good]
""")
for a in ('m5, s5 = ','m2, s2 = '):
    i=s.index(a); j=s.index("\n",i); line=s[i:j]
    s=s[:i]+line.replace("[..., lv]","[..., lv][:, good]")+s[j:]
open(p,"w",encoding="utf-8",newline="\n").write(s)
