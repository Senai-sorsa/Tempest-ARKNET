p = "temp_hard_cells.md"
s = open(p, encoding="utf-8").read()
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a)
    s = s.replace(a, b)
r("-0.35 one to three km above it", "-0.35 at 1.5-3 km above it")
r("both acted above about 1 km only.", "both used 1500 m, so they act fully only above 1500 m and fade to nothing at 500 m.")
r("yet the code's tropical zone reaches 30 deg.", "yet the code's tropical zone reaches 30 deg. Shrinking the members' T spread by 10 % at 10-1000 m gains 0.78 % [0.18, 1.50] below 23.5 deg (7 stations, 2019-21) and loses 0.21 % [-0.14, +0.52] at 23.5-30.")
i = s.index("**3. Report T 5-12 km"); j = s.index("## Killed ideas")
s = s[:i] + """**3. If `depart_scale_low` (verify_bugs fix D) is run, stop it at 23.5 deg, not 30.**
- Change: a separate latitude edge for `depart_scale_low` in `depart_tables` (`tempest/generator/train.py`); needs a small code change.
- Mechanism: the over-spread is only in the inner tropics; the outer half of the zone is already right.
- Expected: T 10-1000 m -0.5 to -0.8 % below 23.5 deg (measured by shrinking members; a trained gain is guessed). T 5-12 km unchanged.
- Pass rule, two seeds: T 0-1 km below 23.5 deg better with CI below 0; no gate cell FAIL. Refuted if the spread / error there stays above 1.2.
- Cost: one fine-tune per seed. Most at risk: tropical T 0-1 km spread at 10 m, where the ratio is already 1.08. Only 7 stations support it. Closest: fix D itself.

**4. Report T 5-12 km against the tuned reference (no model change).**
- Change: add fair CRPS against climatology plus trend, by zone, to the report. This shows 30-60 deg as the weak zone, which the pooled figure hides.
- No gain in the score. Refuted if the zone ranking changes between 2019-21 and DEV (2019-21 by zone not checked).

**None of these moves T 5-12 km.** I recommend closing iss.05 for post-hoc corrections. What has moved it before is training (learning rate, departure scale, steps).

""" + s[j:]
open(p, "w", encoding="utf-8", newline="\n").write(s)
