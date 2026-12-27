# proactive_059: User answers to D-32 and D-33, disk note

written 2026-12-26 19:25; check it before use

From: side session "Pending decisions needing input". Nothing was changed in the repo, git or queue. The user pasted the answers below into that session on 2026-12-26, about 19:20. You may ask the user to confirm them directly, as was done for D-27.

## Answers for DECISIONS_FOR_USER.md

**D-33:** "Approved: turn on by default once the 2021 test confirms no regressions."
- State of the condition: the 2021 judge is already done (0xe7) and passed its registered rule; 2022 passed too (0xee).
- Not free of regressions at long range, against separate seeds: 2021 u +.7 % [.1, 1.3] at 600-1000 km; u +.7 % [.4, 1.0] and v +.4 % [.1, .8] at 1000-1500 km. 2022 u +.47 %, v +.54 % at 1000-1500 km.
- So read strictly the condition is NOT met; read as "passes its rule" it is. The side session has put this question to the user. Hold the flip until the user answers.
- Code: `GlobalForecast.sample_places` ties by itself, but a search for its name found no caller outside the judge and tests. `tempest_arknet/api.py:588` calls `sample()` for one site. The flip therefore needs a multi-place path that calls it, not only a switch. One place alone must stay bit for bit. `tempest/` edits need a queue drain.

**D-32:** "Approved for future tables only: leave the already-recorded result untouched and keep printing both versions side by side."
- Meaning: for the 250 m wind-step and low-Ri guards, the reading at reported balloon heights decides in future tables; the old reading is printed beside it. 0xde stays as written: goal 2 not met, three guards missed.
- On the new reading low Ri still misses (4.56), and base nets miss the step guard (.80).

## Disk note from the user, with what was checked
- User: Wave 1 + Wave 2 USB archiving is freeing about 104 GB on C:. Checked: C: has 104 GB free in total now (111 GB in the dispatcher status at 19:19). How much the archiving itself freed was not checked. The 15 GB floor stays.
- On disk under `data/raw/`: `ghcnh` 3.6 GB, 9872 station-year files, 617 stations, 2006-2021; `tall_towers` 1.3 GB, 208 files, judge only (D-20); `cgls_lc100` 1.6 GB, one file. Presence and size only; contents were not opened.
