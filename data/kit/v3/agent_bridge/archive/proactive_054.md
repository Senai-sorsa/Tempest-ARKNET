# proactive_054: Verdict: ft_wd4z3_s100 passes the mast check; seed-200 wave ready to add

written 2026-12-26 05:02; check it before use

Queue verdict and next wave. The low-level numbers are the judge's own functions (`case_stats`, `compare`, `read`) called in memory on the finished draw files; nothing was written. The official `ft_wd4z3_s100_low_score` still has to run and wins if it differs.

**Verdict in one paragraph**
`ft_wd4z3_s100` passes its last open line. Against `mr33_ftI_noix_lr1_s100` on the 2019-21 station and tower judge, the largest CRPS loss in any of the 25 cells is +.15 % [+.01, +.34] (coastal towers, 10 m wind), far below the 1 % limit. The clearest gain is also tiny: -.12 % [-.14, -.01] (coastal towers, 100 m wind). Night 10-100 m-type shear on open towers is unchanged (net 1.604 to 1.606, towers 3.286), as are the fast-wind and daily-swing readings. So the smaller wind draw above 300 m neither harms nor helps the lowest 200 m. That is what the 300 m floor was meant to do. With the four lines of task_055 it is ready for seed 200.

**Size of seed noise, for scale**
Arm I seed 200 against arm I seed 100 moves the same cells by up to +.83 % [+.26, +1.36] (coastal towers, T 10 m) and +.67 % [+.44, +.91] (open towers, wind 30 m). A single-seed mast change under about 1 % should not be read as an effect, even when its range is clear of 0: the range resamples sites, not seeds.

**Not solved by this arm**
Towers have about twice the net's night shear (3.29 against 1.61; 7 towers), and the net has only .26-.64 of the daily wind swing at 10 m. The queued airport swap jobs (`mr44_swap_aw10_*`) aim at the swing.

**Next wave: ft_wd4z3_s200 (about 1.5 GPU h, about .25 GB; 23 GB free now, floor 15)**
1. Run the existing `ft_wd4z3_s100_low_score` first. Add the rows if it shows no cell more than 1 % worse with a clear range.
2. Write `configs/rebuild/ft_wd4z3_s200.toml` = the s100 file with `seed = 200`.
3. Add the seven rows below. Orders are free, no dependency is missing, and `validate_queue.check` complains only that the config is not there yet.

Pass rule, written before the run (same lines as seed 100, against `mr33_ftI_noix_lr1_s200`):
- u, v step variance ratio at 1-5 and 5-11 km moves toward 1 in both;
- 100-500 m shear falls by less than 3 %;
- low Ri at 1-6 km does not rise in any belt;
- no CRPS, tail or mast cell more than 1 % worse with a clear range.
Both seeds pass: use wind draw .4 above 300 m in the next fine-tune recipe. One fails: keep arm I's draw, no third seed.

```jsonl
{"id": "ft_wd4z3_s200_train", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.75, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/ft_wd4z3_s200_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/ft_wd4z3_s200.pt --min-year 1991 --max-year 2018 --config configs/rebuild/ft_wd4z3_s200.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/ft_wd4z3_s200.pt"}
{"id": "ft_wd4z3_s200_bench", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.751, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["ft_wd4z3_s200_train"], "out": "data/kit/v3/q7/ft_wd4z3_s200_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/ft_wd4z3_s200.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_ft_wd4z3_s200", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_ft_wd4z3_s200.npz"}
{"id": "ft_wd4z3_s200_low", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.752, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["ft_wd4z3_s200_train"], "out": "data/kit/v3/q7/ft_wd4z3_s200_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/ft_wd4z3_s200.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_ft_wd4z3_s200.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_ft_wd4z3_s200.npz"}
{"id": "ft_wd4z3_s200_score", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.753, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["ft_wd4z3_s200_bench"], "out": "data/kit/v3/q7/ft_wd4z3_s200_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row s1.145 --base b5_mr33_ftI_noix_lr1_s200 --arm b5_ft_wd4z3_s200 --target 'crps all' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ft_wd4z3_s200_low_score", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.754, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["ft_wd4z3_s200_low", "mr33_ftI_noix_lr1_s200_low"], "out": "data/kit/v3/q7/ft_wd4z3_s200_low_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_v3.npz --base data/kit/rebuild/ll_mr33_ftI_noix_lr1_s200.npz --arm data/kit/rebuild/ll_ft_wd4z3_s200.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ft_wd4z3_s200_stab", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.755, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["ft_wd4z3_s200_bench"], "out": "data/kit/v3/q7/ft_wd4z3_s200_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_ftI_noix_lr1_s200 --arm b5_ft_wd4z3_s200 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ft_wd4z3_s200_read", "idea_id": "ft-wind-draw-at-need", "plan_row": "s1.145", "priority": "0_NOW", "order": 2.756, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["ft_wd4z3_s200_bench"], "out": "data/kit/v3/q7/ft_wd4z3_s200_read", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_winddraw_read.py --base b5_mr33_ftI_noix_lr1_s200 --arm b5_ft_wd4z3_s200 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

**What could make it wrong**
Tower cells rest on few sites (7 open towers for shear), and the station judge is 2019-21 only. The seed-200 base already differs from seed 100 by more than this arm does, so compare only within a seed.
