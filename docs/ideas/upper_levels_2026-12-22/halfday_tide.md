# 12 h tide above 34 km (s1.171, step 1): FAIL, closed

Question: our tide tables come from 00 and 12 UTC, so they cannot hold a wind that swings twice a day. MERRA-2 monthly means at 8 hours of the day (2016-2021, 10 to 0.1 hPa) can. Does a 12 h table built from them remove the 12 h swing that a ground wind radiometer sees?

Rule (set before the run): remove at least 20 % of the radiometer's steady 12 h part at both sites; kill if under 10 % at either site. The rule does not name a wind part; the check was made for v, and u is shown beside it.

| change of the steady 12 h part, 40-66 km | 21 S (Apr-Jun) | 69 N (Sep-Nov) |
|---|---|---|
| v, sun-following table | -8 % | +3 % |
| v, table by place | -5 % | -1 % |
| u, sun-following table | -7 % | +6 % |
| u, table by place | -4 % | +7 % |

Under the kill line in all eight cells. The rocket half of the rule was not run, because the kill line was already met.

- The daily (24 h) swing from 8 hours a day is no better than the one from 00/12 UTC: v -43 / -44 % against -44 / -46 %, u -24 / -53 % against -19 / -57 %. The daily tide table in use stays valid.
- The MERRA-2 12 h tide is small below 60 km: about 0.5-2 m/s in the year mean, 4 m/s at 60 N and 64 km.
- The radiometer's own 12 h part agrees only partly between alternate 12-day blocks: v .44 and .37, u .23 at 21 S. The exception is u at 69 N (.86, 4.6 m/s): that one repeats, and MERRA-2 does not have it.
- Limits: two sites, one season each.

Scripts and logs: `scripts_halfday_tide/` (`build.py` makes the table, `wira.py` scores it).
