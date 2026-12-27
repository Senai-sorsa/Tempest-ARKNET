# Queue digest 12-26 23:53

dispatcher runs, last pass 12-26 23:53 | GPU 34 C | thermal zone 34 C | RAM free 10.7 GB | C: free 108 GB | AC power
- gpu 0/1: idle | queued 0
- cpu_heavy 0/1: idle | queued 0
- cpu_light 0/2: idle | queued 0
- pytest_barrier 0/1: idle | queued 0
- served tool card served_bundle_v3: day cycle wind 0.01 (want 1), day cycle T 0.66 (want 1), 2/10 m wind 1.00, 30/10 m wind 1.17, join 18 km T 0.79 (want 1), join 34 km T 0.81 (want 1), join 76 km u 0.81 (want 1)

## Finished since the last ack: 2 (2 done, 0 skipped, 0 crashed, 0 timed_out, 0 cancelled)

### pytest_d34: DONE  pytest_barrier 99_BACKLOG row fc.10 idea fc-rougher-members, 20 min, 12-26 23:43
- verdict PASS

### mr50_sized_s51: DONE  cpu_heavy 0_NOW row mr.50 idea launch-update-sized-leftover, 79 min, 12-26 23:22
- verdict FAIL
- LOOK AGAIN: no cell clearly worse by more than 0.5 %: the FAIL comes from another rule, read why
- cells: 22 better, 0 worse, 2 tie
- top improved: cells / 12 h lowest 3 km, served T -11.4% [-13.1, -9.6]; cells / 24 h lowest 3 km, served T -10.0% [-11.7, -8.1]; cells / 24 h lowest 3 km, served largest wind change 0-5 km -9.4% [-12.9, -6.2]
- top regressed: none
