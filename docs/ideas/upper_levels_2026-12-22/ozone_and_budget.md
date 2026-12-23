# Ozone step 2004 and what is left of the temperature error (offline, CPU)

**Ozone (closed).** MERRA-2 ozone changed in 2004 when the new instrument came in: +10 to +18 % at 18-20 km and -3 to -5 % at 30-34 km in the tropics. It hardly matters for the upper model: with a late-years ozone climatology the T CRPS on SABER changes by -0.01 % [-0.06, +0.03]; with the ozone of the day -0.19 % [-0.32, -0.06]. Rule set before: at least 1 %. Scripts `o3step.py`, `o3use.py`.

**Error budget.** `budget.py`, SABER 2016-21, after the s1.177 curve. A measurement, no pass rule. Share of the T error variance, in %:

| height | error, K | small-scale + noise | large waves of the day | whole latitude belt that day | fixed, seasonal |
|---|---|---|---|---|---|
| 36-46 km | 3.9 | 21 | 73 | 2 | 4 |
| 46-56 km | 5.3 | 14 | 75 | 5 | 5 |
| 56-66 km | 6.2 | 22 | 61 | 6 | 11 |
| 66-77 km | 8.9 | 28 | 59 | 6 | 7 |

- Most of what is left is the large waves of that day. An any-date output can only get their size right; a live or forecast output could get the waves themselves.
- Summer, 50-90 deg: the fixed part is 14-28 %. That is a plain seasonal mistake and can be removed.
- Limits: SABER looks at one pole at a time (60-day turns), so high latitudes are sampled unevenly; pairs closer than 600 km can still differ by some real wave signal, which then counts as small-scale.
