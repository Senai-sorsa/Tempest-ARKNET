p="docs/ideas/forecast_research_2026-12-22/math_probability.md"
s=open(p,encoding="utf-8").read()
def rep(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
rep("| the set is convex in T at fixed heights; truth is inside it nearly always | each member moves closer to the truth in squared column distance (test C) |",
    "| the set is convex, but **truth is outside it in 16 % of the layers below 1 km** (measured, `c_cone_pilot.log`) | members do move closer to the truth, but they also move closer to each other, and a proper score charges for that (test C: no gain) |")
rep("| yes | cutting off (redrawing) is the right form in theory; nearly every column would be rejected at long lead, so projection (11) is the cheap stand-in |",
    "| not below 1 km, where the reanalysis itself is unstable in 16 % of layers | cutting off (redrawing) is the right form in theory; projection (11) is the cheap stand-in and it failed |")
open(p,"w",encoding="utf-8",newline="\n").write(s)
