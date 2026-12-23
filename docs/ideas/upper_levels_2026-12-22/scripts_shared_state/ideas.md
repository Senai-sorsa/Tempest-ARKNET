# Ideas for the hidden shared state, 18-80 km (written before any test; 2026-12-22)

New information (N), size of the fault addressed (S), minutes to test (M). Live = needs recent balloons or satellites.

| # | Idea | Which assumption it changes | Live | N | S | M | Rank |
|---|---|---|---|---|---|---|---|
| 1 | **Tiny Kalman filter on the misses.** The net's standardised misses of all other stations, squeezed to 6 joint u/v/T height shapes, are one slowly fading field on the globe (latitude bumps x waves 0-3). Filter it; subtract it. Few balloons -> correction fades to zero by itself. No neural net. | the net's error is noise -> the error is a field with memory | yes | high | high | 60 | 1 |
| 2 | **State net, second version.** Same net, but its extra inputs are the filter's answer at the column's own place and its own doubt, not 12 box means. | state = fixed boxes -> state = answer at the place, with doubt | yes | high | high | 60 | 2 |
| 3 | **Draw the filter's state from its own long-run spread**, once per date, shared by all members' sites, days and heights. Single launch unchanged; campaigns, site pairs and paths become consistent. | members are independent per launch | **no** | medium | high | 20 | 3 |
| 4 | **Carry the state up.** Same filter on the 36-76 km net's misses, from analyses or satellites 10, 20, 30 days old. | upper net only sees its own column | yes | high | high | 50 | 4 |
| 5 | **One state for 0-80 km.** The state filtered from balloons at 19-34 km (and the misses of the 16-18 km part) predicts the misses at 36-76 km; joint covariance, one x. | layers have separate errors | yes / drawn: no | medium | medium | 30 | 5 |
| 6 | Reverse the order: predict the global state first, then ask the single column for what is left. | column first, world second | yes | medium | medium | 90 | 9 |
| 7 | Damped persistence of zonal-mean misses (one number per band). The simplest rival of 1. | - | yes | low | medium | 5 | 6 (as a rival in 1) |
| 8 | Linear step operator with coupling between shapes: tropical wind shear moves down, so shape 1 today is shape 2 in a month. | each shape only fades | yes | medium | medium | 30 | 7 |
| 9 | Regime switch: calm, disturbed, after a warming; each with its own memory and spread. | one spread for all days | partly | medium | medium | 40 | 8 |
| 10 | Set encoder: a net reads the last 30 days' balloons as a set and learns its own state. | hand-made state | yes | high | medium | 240 | 12 |
| 11 | Radio occultation temperature as a further source (2006 on): the south and the oceans have no balloons. | balloons only | yes | high | medium (T, south) | 90 | 10 |
| 12 | Library of past states: choose the 20 past dates whose state looks most like today's and use their misses. No fit at all. | parametric | yes | low | medium | 30 | 11 |
| 13 | Thermal wind: the T state of the north-south gradient gives the u state where no wind is known. | u and T misses separate (partly inside 1) | yes | medium | low | 40 | 13 |
| 14 | State as a known index: the solar cycle, ENSO, volcano years, chosen by date; works for any past date, forecast years ahead. | state must be measured | no (any past date) | low | low | 15 | 14 |
| 15 | Turn it round: the state is the truth and stations have biases (sonde type). A year-long station miss is not air. | all shared error is air | yes | low | low | 30 | 15 |

Chosen: 1, 2, 3, 4 (5 inside 4 if time allows). 7 runs as the simple rival of 1. Before them: cause of the harm south of 50 S.

Fresh evidence: the harm was seen on the 45 comparison stations and the blocks 1991-95 ... 2016-20. New tests use OTHER judged
stations (a random quarter of the 2 degree boxes of the other stations, never used in nets or in the state, nor any station within 1 degree
of them) and SHIFTED blocks (1993-97, 1998-2002, 2003-07, 2008-12, 2013-17, 2018-21 with 1991-92).
