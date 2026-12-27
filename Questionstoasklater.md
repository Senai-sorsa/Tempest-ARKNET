# Questions to ask later

Triaged 2026-12-25 on the user's order. Only questions that still need the user and are not settled by `docs/plans/DECISIONS_FOR_USER.md` or by the V4 plan stay here. The full old text (2026-12-01 to 2026-12-12) is kept in `archive/docs/Questionstoasklater_2026-12-01_to_12-12.md`. New questions about V3 / V4 go into `DECISIONS_FOR_USER.md`; smaller ones may be added here.

Needs an account or contact with other people:

1. **Cloudnet data faults.** May the fault be reported to ACTRIS Cloudnet? In 2022-23 the Leipzig lidar winds are turned by about 180 deg, Eriswil by about 85 deg, and Sodankyla speeds are about a tenth of the neighbour's above 300 m. *Default: no report; the three sites stay out of our scores.*
2. **ARM Doppler lidar, vertical stare** (Southern Great Plains, `sgpdlprofwstats4newsC1`, 2016-21, small). It needs an order on the user's ARM account. It would fit a terrain gate and a noise floor for thermals on years up to 2021. *Default: not ordered; the thermals formula stays opt-in.*
3. **Tower and sodar data from the DOE Wind Data Hub** (TTU SWiFT 200 m tower, A2e / WFIP sodars) need the user's login. They check wind shear at 10-100 m. *Default: wait; the Tall Tower data (D-20) come first and may make this needless.*

Choices about how Tempest is used:

4. **Forecast source in real time:** GFS, GEFS or ECMWF open data? A forecast net must run on the source it was trained on (a mismatch cost up to 39 % in T at short leads). The weights of the forecast mix should be fitted on the same source. *Default: GEFS; matters only when forecast mode is worked on again.*
5. **Live MJO index.** The BoM file ends on 2024-02-24, so a net with MJO inputs has no live value after it. NOAA's OMI is on disk through 2025 but is another index. *Default: no change while all scoring is on 2023 or earlier; settle it before a live release.*

Choices about judging and inputs:

6. **Humidity above 12 km: GRUAN or IGRA as truth?** They disagreed on the sign for the same change (about 5 % better against one, 5 to 16 % worse against the other). *Default: GRUAN decides where it was already scored; its raw files stay locked.*
7. **Three-month ONI mean.** The centred mean holds one month that a live user would not have yet. The option `oni_lag` removes it. *Answered 2026-12-26: on for future clean and V4 scoring and for live release (`oni_complete`, D-30); the centred form only beside it for comparison with older cards.*

Left out because they are settled, done or replaced: ship and freeze questions of 2026-12-06 to 12-12, download questions already answered, stopped jobs, radio occultation (D-12), IAGOS (D-16), the faulty 10 m wind report (now a rule for all splits), the night-time low-level wind bias (V4 boundary-layer work) and the QBO profile (indices 30 / 50 hPa in use).
