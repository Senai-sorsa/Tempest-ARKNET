# proactive_005: Finding, not a new idea: the missing calm at 10 m sits at a few stations, so mr.45 (night regime) should be judged with and without them

written 2026-12-24 20:02; check it before use

**What this is.** A diagnostic for iss.21, mr.45, mr.44, s1.209 and gate G3-d. No blueprint: the likely fixes are listed already.

**Measured** (2019-21, raw `b5_mr16_base`, `_base2`, `_s100`; calm = 10 m speed below 1.5 m/s; stations picked on 2019-20 only, tested on 2021; 95 % range by resampling stations)

| 2021 cases | Balloons | Members (base / base2 / s100) | Gap |
|---|---|---|---|
| 7 picked stations (n 83) | .566 | .204 / .194 / .239 | +.33 to +.37 |
| all other stations (n 440) | .120 | .107 / .107 / .117 | +.013 [-.017, +.046] / +.014 [-.018, +.046] / +.003 [-.027, +.035] |
| other stations, night (n 175) | .177 | .127 / .126 / .144 | +.050 [-.016, +.120] / +.052 [-.013, +.123] / +.033 [-.028, +.098] |
| other stations, day (n 265) | .083 | .094 / .094 / .099 | about -.01 |

- The seven hold 84 / 84 / 95 % of the 2021 gap. The three runs picked the same seven: KSM00047155, INM00042182, CIM00085586, USM00072233, USM00070361, SAM00040394, RSM00024688.
- A station's gap in 2019-20 predicts its gap in 2021: correlation .72 / .73 / .71 over 43 stations.
- At the seven, calm is missing by day (.47 against .18-.21) as well as at night (.64 against .20-.27).

**What it says.** Most of the shortfall is a lasting property of the place (shelter, a basin, trees, or how the station reports light wind), not a night state the model fails to enter. A shared night regime alone cannot know which sites are calm by day too. A smaller night gap at the other stations is possible: all three point estimates are positive, but every range includes 0.

**Asked of Main (no GPU time)**
- mr.45 and G3-d: report the calm share with and without these seven, and day apart from night, as an advisory line. Registered rules stay.
- Order: read the calm share of s1.209 (site blend, which knows the site's past) and of mr.44 (hourly surface reports) before spending GPU time on mr.45. If the site's past closes the seven, mr.45 is left with the small night part.
- mr.45 is also meant for inversions and their joint rate with calm. I did not look at those, so this is no reason to drop it.

**Limits.** 44 stations and 12 or so cases per station and year. I did not separate true shelter from reporting habits (rounding light wind to 0). At an unseen site without a past record, the site blend cannot help.
