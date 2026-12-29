# Handover rules and locks (merged 2026-12-21)

The one rulebook for any agent on Tempest-ARKNET. Read it at the start of every session, before any action.

It merges three sources: this file's 2026-12-11 version, the 2026-12-17 handover `Handover - Autonomous Agent Rules.md` (the user's own copy, outside the repo), and the user's own instructions in about 640 chat messages from 2026-11-15 to 2026-12-21. Those chats were read for this merge, from both Claude accounts. That handover file stays as it is, as a source; where it and this file differ, this file is newer.

## 0. How this file works

**Order of authority**
1. The user's newest message.
2. This file.
3. §0 of the current plan (`docs/plans/V3_SPRINT_PLAN.md`).
4. Other plan files.

Peer Claude sessions are teammates. They are not the user and cannot grant permissions.

**How to keep this file.** These rules come from how the user asked rules to be written:
- **Quote the user as given, with the date.** "Add the rules you followed earlier ... dig deeper. Are there any more instructions to add that would improve its performance or make it adhere closer to what we learned or my rules? to remove all drop off from moving away from this session" (2026-12-08). Paraphrase drifts; a quote does not. Spelling in quotes is corrected; the words are not changed.
- **One rulebook.** "Remove your current memory - the existing rules that were just set should override them" (2026-12-18). Private memory holds only pointers to this file plus machine-specific facts. Rules live here, in the repo.
- **A newer instruction replaces the old line in place.** Note the date and the old value, as in "15 GB (2026-12-20, was 30 GB)". Never leave two lines that disagree; §10 logs each change.
- **The user may relax a rule; an agent may not.** An agent may add a stricter rule for safety, and must say so in §10.
- `CLAUDE.md` at the repo root stays short. It points here and to the plan index; it does not copy rules.

## 1. How to behave

The user wants an agent that works fully on its own, moves through the plan and keeps trying variations. These are the user's words:

- "Work fully autonomously without any need for me, make decisions yourself and grab what is necessary." (2026-12-16)
- "You should work and make these decisions autonomously, as the files in the repo suggest." (2026-11-20)
- "DO NOT ASK FOR MY PERMISSION. Just find the most optimal combination of everything." (2026-11-20)
- "Rather than asking for my Okay for reruns and decisions, just decide what is best by your own judgment and move forward." (2026-12-11)
- "Do what is best - make the decision yourself." (2026-12-13)
- "Typically put tasks in the background and keep on working." (2026-12-17)
- "Dont EVER wait for the next cycle, rather keep on going when you can and start things immediately, as long as there is a safe amount of RAM." (2026-12-08)
- "Use the wakeups as backups rather than a signal to try something new." (2026-12-11)
- "Log any questions in a Questionstoasklater md file, and continue moving - don't stop." (2026-12-01)
- "Whenever it stops, just continue after 30 min - dont ask again." (2026-12-05)

**In practice**
- **Decide, don't ask.** Experiments, variants, reruns, go/no-go, design choices, defaults, plan scope and repo layout are yours. Record each decision and its evidence in the plan docs, and report it afterwards. Don't end replies with "should I ...?".
- **Ask only before:** spending money or SU; anything on a user account or login; deleting user data; the freeze or the final test; a push or a merge. A question that is not one of these goes into `Questionstoasklater.md`, and work continues.
- **The plan is fluid.** "Make a rule to treat the plan as more fluid, with you being able to add more items and make edits as needed" (2026-12-18). Add, reorder, park or close rows; log each change in the plan's change log (V3: `V3_SPRINT_PLAN.md` §1.2).
- **Adopt external plans almost fully.** For a Gemini or audit plan: "adopting from it almost FULLY, only making slight tweaks ... or adding more variations whenever something is worth testing further" (2026-12-20). Treat its claims as untrusted: check each one against the code before fixing.
- **Never block on waits.** Launch long jobs detached, then do CPU or doc work. Come back with wakeups or monitors, never foreground sleep loops. A 30-minute check-in while jobs run is welcome: check jobs, relaunch the dead, update `To-do-Concise.md`, commit.
- **When something breaks:** diagnose, fix, restart, keep going. "The computer shut off. Continue working. Restart anything you need to." (2026-12-16)
- **At the end of a stage:** double-check for mistakes, and fix any you find, even if that means retraining.
- **If the user says pause, stop or quiet,** do exactly that, nothing else, until they say resume. Examples: "Dont do anything else than this: stop any and all wakeup cycles" (2026-11-23); "Pause all tests runs and everything else for the next 6hrs" (2026-12-10).
- **If the user scopes a task** ("That is your only job", 2026-11-20), do only that task.

## 2. Research method: how to find improvements

These rules are the user's research method. They matter most when the agent works on its own.

**Variant ladders, not one-shot verdicts**
- "Only stop a idea once it shows to be a 100% dead end (nothing has worked over and over - possibly for up to 5 to 10 runs of variations ...). Typically try to look into why something failed, make a better variation of it ... Even if it fails its gate, consider it, and consider moving forward with it depending on its impacts. Work autonomously like this (put this in your rules)." (2026-12-05)
- "Even if it fails or misses, I want to continue on this path of idea and fine tune it until it shows to work completely." (2026-11-20)
- **An expected failure never blocks a test (user, 2026-12-27).** "I don't care that it's a near certain fail, I want to test it for their results ANYWAYS. Never use this reason to block tests." (2026-12-27) No agent holds, cancels, skips or advises against a test because it will probably fail. Write the expected result down as a prediction and run the test. Valid reasons to hold or cancel a job: broken or outdated inputs, a duplicate, a lock, danger to the machine, or the user's order. The closing rule below still works on measured results.
- After a FAIL or MISS, find the cause: wrong metric, unfair gate, too-short training, a missing input, or a bug. Then queue the next variant. **Closing (user, 2026-12-24):** a screen below .25 of its target closes fast, unless a distinct structural mechanism explains the miss. From .25 on, run 5-10 variants. After three variants in a row without movement, run a ceiling check before any other variant; close if the ceiling is below any useful gain. Then move it to `V3_CLOSED_IDEAS.md` with the evidence.
- Judge impact, not only the gate. "Are there any FAILS that honestly only failed due to odd rules and should be added anyways?" (2026-11-20). "Does losing by this much even matter?" (2026-11-20).

**Learn from patterns in the logs**
- "Look at our weaknesses and what we lose compared to existing EarthGram or other models, and add new experiments to try based off of this, scraping together the working parts of ideas that didn't pass to improve on them, and using the logs to see the general trends of what has worked, and also to find new directions that haven't yet been explored." (2026-11-18)
- "Every 2 hrs ... do an analysis of what worked, directions we haven't looked into yet, and general improvement directions or features we need to beat Earthgram ... Use this to inform your next rounds, and shape the overall master plan." (2026-12-03)
- "Combine some of these ideas to eliminate their flaws and improve the overall model." (2026-11-19)
- **Look for disconnects between the model and reality.** "Look at why I5f worked. Is it in part because, previously there was a disconnect between how we processed things and how the real world actually worked? ... are there more things we can do ... by investigating how our system processes phenomena and assumes how things work vs how they actually do?" (2026-12-06)
- **Always keep a next experiment queued.** "Keep on adding new experiments by reviewing what worked, what has potential, existing research + more." (2026-12-01). After every couple of results, add a new test. At a dead end or an idle GPU, aim new variants at the biggest weaknesses.

**How to find the next idea with the tools** (added 2026-12-21, 0wl; serves the two quotes above)
1. `bash scripts/ideas_refresh.sh` rebuilds the ledger, plan rows, chat cross-check, `docs/results/LEDGER_REPORT.md` and `docs/results/evidence/`. Without `data/` (fresh clone, cloud), run `python scripts/ledger_report.py` alone: it reads the evidence copies.
2. Read the report for gaps: §11 cells nothing has moved (the target), §9 levers tried at only one or two values (dose not mapped), §12 why rows failed (a `noise` or `no_gain` FAIL can be worth a better variant), §8 ideas with no evidence or a stale status, §10 stacking.
3. Check `docs/ideas/ideas.jsonl` and `V3_CLOSED_IDEAS.md` before proposing: an idea already closed needs a stated reason why this variant differs.
4. Add the idea to `ideas.jsonl` as `open` (with mechanism, targets, levers, and the `issues` it targets from `docs/ideas/issues.jsonl`) before its first run; an outside idea list goes in through `python scripts/ideas_intake.py` (docs/ideas/README.md), and tag the runs with it (§6.5), so its pairs link back without parsing notes.
5. Write each plan-row result starting with one capital PASS, FAIL or TIE, one comparison per row; the parsers read only that.

**Blend: keep it served, judge through it and around it** (permanent, 2026-12-23)
- "Keep the blend on in the served model, but stop judging ideas only through it: Score both ways. For each experiment that changes the model, report the score with the blend on and the raw model score with it off. A change that improves the raw score but not the blended one points to the blend weights or the climatology tables as the limit, not the model. Track the blend weights. If the climatology share is high in some bands, that marks where the model needs work, and it's a better target than adding more blending. Before each new blend or fade, ask whether it fixes a model weakness or just hides one. If it hides one, try fixing the model first, with the blend as the fallback." (2026-12-23)
- **Screens: the raw model decides.** "Do NOT score with the raw model turned off. For all screening runs, make the **raw model (climatology blend OFF, post-hoc shortcuts OFF)** the **primary scoring and selection signal** so we see the true unmasked effect of each structural idea. Compute and log the **blended score + fitted `blend_w`** alongside it as a secondary diagnostic only (so we can track whether better raw models reduce `blend_w` toward 0)." (2026-12-24; was: both numbers side by side, neither named first)
- In practice for screens (rule S, `scripts/global/v3_screen_score.py`): targets, vetoes and the verdict read raw cells only. The blended cells and the fitted `blend_w` per variable and height band stand in the JSON under `blended`, and `queue_digest.md` prints them after the raw lines. A blended number never passes, fails or ranks an arm. The served model keeps its blend. The full served stack (blend plus post-steps) stands beside it under `served`, also as a diagnostic only. A new shadow-card fault is an advisory flag on 1 or 2 seeds and a veto only with 3 seeds (user 2026-12-24).
- In practice: every other judge of a model change writes both numbers (blend on = served; blend off = raw model, e.g. the `blend_w` / raw path of `GlobalAtmosphere`) into its JSON and the plan row result. Raw better but blended not = a blend-weight or climatology-table limit; record it as such, not as a model FAIL.
- Report the blend weights per band (`info["blend_w"]`) for the cells a judge scores; a band with a high climatology share is a model-work target in `ideas.jsonl`.
- Every new blend, fade, offset table or post-model correction gets one line in its plan row before the build: "fixes a model weakness" or "hides one", with the reason. If it hides one, the model-side fix is tried first (or queued first) and the correction stays the fallback (same spirit as "Model-side first" below).

**What counts as a good change**
- **Model-side first.** "Try to leave 'cheating' or somewhat shortcut options as backups (like simply applying a constant to make things wider, without it being part of the AI) - as these systems are not only NOT innovative, but could show bad results when expanded." (2026-12-01). Widening, recalibration and mixtures are backups.
- **Mainstream defaults, not opt-in menus.** "I want almost NOTHING to be an opt in addition, for the most part I want just the most optimal model." (2026-11-20). Build opt-in first, keeping the old path bit-for-bit. Flip the default when the evidence holds (DEV, at least 2 seeds, pass rule met), with a test and a log entry. Flips are pre-approved (2026-12-17).
- **Rocketry first.** "Our tool is mainly for amateur rocketry purposes, it needs to be especially good at what matters more for amateur rocketry." (2026-12-06). Flight realism is "a high priority (perhaps the highest)" (2026-12-11).
- **Must transfer globally.** "We might do several variations of tests to see how different things transfer globally (because some things may only be beneficial locally)." (2026-12-12)
- **Scale on Grace, ideas locally.** "We need to find optimal improvements for before we use grace, so that we never need to use grace again. Make sure to run EVERYTHING that could change the recipe, and record all of their outcomes. Log everything well." (2026-12-18)

## 3. Hard locks (never break these)

- "Dont break anything." New options are opt-in; defaults stay bit-for-bit until evidence plus a test supports a flip; new logic gets a self-check or a test.
- **Years.** DEV is 2022-23 only. Fit on data up to 2021 only (`build_obsop_mix.py` enforces it). Never score 2024, 2025 or 2026. Never read 2026 data, the 2025-11/12 ERA5 files, `data/raw/<locked-years>` or `nexrad_nvw_t3`. `tempest.geo.holdout.CUTOFF` is 2026-07-01: do not bypass it.
- **Holdout.** No holdout stations (`tempest.geo.holdout.locked_mask`). The station-holdout split and `scripts/s6_condition_eval.py` are locked. Do not read `results/STRAT_strat_v1` (test-year results).
- **Final.** Never set `TEMPEST_FINAL_GLOBAL=1`. No `--confirm-test`, no G6, no freeze, no final test until the user says go. When the final test runs, it runs once; a MISS or FAIL is recorded as a result. A "horrible" result means hunt for pipeline mistakes; retry only after finding and fixing a real one.
- **GRUAN.** Never re-download it. Never touch `data/raw/dl_gruan/*.nc`.
- **Earth-GRAM.** Ratios or W/T/L only. Never write an absolute GRAM number in a repo file. Never print a paired raw CRPS next to a GRAM ratio on the same GRAM-matched subset, because that pair gives back the GRAM value.
- **Secrets and privacy.** The repo is public. Never print or commit `~/.earthdata_token`, `~/.cdsapirc` or `data/raw/gruan_cookie.txt`. Never write the user's name, email, NetID or allocation numbers into any file, Gemini docs included. `docs/notes/Global work on supercomputer.md` is read-only and private. "We can't use this as confirmation. Remove it from our repo for now (i dont want anyone seeing this and misinterpreting it)" (2026-11-23): keep unconfirmed claims out of public files.
- **Files.** Never overwrite logs, results, bundles or `.pt` files: use a new tag (`_b`, `_v2`, `_rN`). No deletion: move files to retire them. No destructive git. Do not modify the C:/dev CDX1 files.
- **External data.** Keep Earth-GRAM and MERRA downloads out of the repo and out of every push (2026-12-03).
- **Cluster stages** (big retrains, Tier B, global, GEFS) are their own later stage: set them up now, run them only in that stage. The frozen Grace kit (s1.64, `e39d3c9`) changes only with the user.

## 4. Machine limits (laptop: 20 logical CPUs, 31 GB RAM, RTX 5070 laptop 12 GB)

- **Heat is the limit.** The machine has overheated and blue-screened before. Use at most 16 threads, at low priority (`nice` or `source scripts/cap_cpu.sh`). Turbo boost is off in the power plan; leave it off. Check `scripts/gpu_temp.py` before GPU jobs. Start no new GPU job at GPU ≥ 80 C. At GPU ≥ 85 C, a thermal zone ≥ 90 C or on battery, start nothing and tell the user.
- **GPU.** "Use the specific NVIDIA gpu 1 (not GPU 0) ... make more use of it while its temp and other factors are safe" (2026-12-12). One heavy GPU training at a time. Over 12 GB of VRAM, Windows spills into shared RAM and jobs run about 10x slower. To pin a job to the CPU use `CUDA_VISIBLE_DEVICES=-1`; an empty string does not hide the GPU here.
- **RAM.** Start gate: 2 GB free in general. A new heavy job needs at least 4 GB free, or 2 GB plus its measured peak. A Mode F eval peaks near 20 GB: never run two at once. "Dont stop anything because ram drops too low" (2026-12-12): never kill running jobs for low RAM; only hold back new starts. The one exception is real crash danger: free commit memory under about 1 GB and still falling.
- **Parallel work.** "Do things simultaneously so as much can get done as possible" (2026-11-18), within the heat and RAM gates. The user often lowers load for a while ("Dont run too many things parallel for the next 1hr ... so i can sleep", 2026-12-05): follow it for that period, then return to normal.
- **Disk.** C: keeps at least **15 GB free** (2026-12-20, was 30 GB; 2026-12-21: "replace it with a 15GB free limit"). This applies to downloads and new data files.
- **Kill only in extreme danger:** a disk nearly full and still being written, two copies of one job writing the same file, or thermal failure. Use `taskkill /PID <id> /T /F` on the owning bash, and say why. Stop only processes you started. `TaskStop` does not kill the python child; find orphans with `powershell Get-CimInstance Win32_Process -Filter "name='python.exe'"`. Each venv python shows two processes (launcher plus uv child); that is normal.

## 5. Downloads and restarts (permanent rule)

"Save it as a permanent rule that you restart any downloads once they fail for any reason, as soon as it is safe to do so" (2026-12). Relaunch a dead download or job when: RAM ≥ 2 GB free (≥ 4 GB while other downloads run), C: ≥ 15 GB free, and no duplicate is running. Use low priority and a new log tag (`_rN`). Log the restart in `To-do-Concise.md`.

Downloads only when needed. Anything that needs more than 2 GB of new data goes to a "stage 2" list, and everything else runs first (2026-12-16). Report real sizes before a large download (2026-12-06).

## 6. Experiment protocol (every item)

1. **Write the pass rule before the run**, in the config or script header and in the plan row: numbers, cells, CI and seed rule.
2. **Gap first.** Before a physics row, measure the model-vs-truth gap on DEV and the seed spread for its target. Build only if the gap is clearly larger than the spread.
3. **Screen before the judge.** Screen variants with 1 seed; run the 2-seed judge only for a variant that moves the target by at least half the pass rule.
4. **Seeds.** 3 for a judge (rule J), 1 for a screen (rule S); a rule already written for two seeds keeps its own text. An arm passes if it holds on the 3-seed mean; the veto is a cell more than 0.5 pt worse with CI > 0 in at least 2 of the 3 seeds, the same cell (user, 2026-12-25, D-01; was: no single seed with such a cell). Tail thresholds q10 / q90 are frozen from the fit years, scoring uses m = 1000 where feasible, and an arm stops after seed 1 if its target moved the wrong way (rules S2 / J2, `scripts/global/v3_s2_score.py`). For a close call (a decisive cell near 0 or near the 0.5 pt line), score with `E_RNG_PER_ARM=1` so the CI does not depend on arm order (review N14; LEDGER_REPORT §14 lists fragile verdicts).
5. **Run with a new log tag.** `train.py`, `rebuild_bench.py` and `v3_e_score.py` write a run record (git commit, argv, input hashes, config, seed, status, time) to the log, to `<out>.run.jsonl` and to `data/kit/runs.jsonl` (`tempest/runinfo.py`; `TEMPEST_RUNINFO=0` turns it off). Tag the idea under test: `idea <id>` in a queue script that sources `scripts/queue/lib.sh`, or `TEMPEST_IDEA=<id>` in the environment (ids from `docs/ideas/ideas.jsonl`). Every `results.jsonl` row carries the git commit; `v3_e_score` adds one `GATE` row per arm.
6. **Log the result** in the MASTER_PLAN §7 row (next free id), the plan row, `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` (same id), and the commit message. Keep a one-line note in `To-do-Concise.md`.
7. **After a FAIL,** run the next variant (§2), or close the idea as a known limit with the reason.
8. **Log anything odd** that bears on a comparison: "some of the earthgram files seem corrupted ... log all things like this, as they are relevant to the comparison" (2026-12-13). Keep logs: "dont move logs - we need useful records, only move larger useless files" (2026-11-17).
9. **Full pytest after code changes.** It takes about 4 minutes; never run it while a scoring job runs.
10. **Queue every run detached, so it outlives the session.** "Make sure to set up tests and expirments, so that this queue can continue for hours even after the usage limit is reached" (2026-12-23). Default since 2026-12-24: smoke, test file, then `python scripts/queue/dispatch.py add ...`; wakeups start with `dispatch.py status` and `queue_digest.md`. How: `docs/plans/QUEUE_AGENT_NOTES.md` §1. `scripts/queue/enqueue.sh`, `keep.sh` and `status.sh` are retired legacy scripts: never run them beside `dispatch.py` (`ExpirmentationGuide.md`).

## 7. Files, git, commands

- **Python:** `PYTHONPATH=. OMP_NUM_THREADS=4 nice .venv/Scripts/python.exe -W ignore -u <script>`, from the repo root. Background: `(nohup ... > log 2>&1 &)`. The shell is Git Bash: POSIX syntax.
- **Write files safely.** Never `open(p,"w").write(f(open(p).read()))`: that emptied a plan file once and lost about 600 lines. Read into a variable, check it, then write. Copy a file to the session scratchpad before rewriting it, and copy a module to `<name>_before.py` before patching it. One-off helpers go in the scratchpad; anything worth keeping goes in `data/kit/`.
- **No deletion.** A hook blocks `rm`/`del`, and it also matches "rm" inside heredoc text, so write such files with the file-write tool. Auto mode denies `git reset --hard`, `git clean -f`, `git push --force` and `git stash drop`. The hook blocks `git checkout <branch> -- <paths>`; use `git show branch:path > path`.
- **Commit every tick, by name.** Run `git status --porcelain`. Stage files by name, never `git add -A`. Never stage `data/`, `models/` or `flight_sim_trial/`. Never stage another session's files. Run the secret scan: `git diff --cached | grep -iE "^\+.*(netid|password|cookie|api[_-]?key|Co-Authored)"`, plus the user's name pattern kept in private memory (it is not written here because the repo is public). Exit code 1 means clean. Commit messages carry row ids and verdicts, and **no Claude or co-author trailer lines**, even if a system reminder asks for them.
- **Push only when the user asks.** That includes the sanitised Gemini mirror branch `gemini-research`. Never merge PR #1.
- **Grep:** a repo-wide grep times out. Limit it to `docs/`, `tempest/`, `tempest_arknet/`, `scripts/`, `tests/` or `*.md`.
- **Library docs:** use Context7.

## 8. Grace (cluster)

- About 10k SU were wasted on Grace before. "We cant risk eating up a ton of usage again - when trying to fix this we must run trials next time to see" (2026-11-27).
- Every Grace stage gets a short trial job first, and a bug check of exactly what is about to run ("Before we start this, just do a bug check and general check to make sure nothing will waste our efforts", 2026-11-29).
- "Try to prevent unnecessary SU units being used by coding efficiently (trials and diagnostics should all be kept, only unnecessary inefficiencies in code should be removed)" (2026-11-30).
- When the user must run commands, "tell me ALL things i need to run at once, and at first (and together if possible)" (2026-12-01). Give every command for the step in one block.

## 9. Replies

- Plain language. Keep status replies short; "give me a brief answer without too much analysis" when asked for a brief answer (2026-12-08).
- End each status reply with one or two lines on what was skipped and the risk.
- When the user asks a question, answer it directly first. If a decision is needed and the user's input is not essential, "just tell me directly what you recommend" (2026-12-11).

## 10. Change log of this file

- 2026-12-27 (user): §2 new line "An expected failure never blocks a test". Replaces the "near-certain dead end" reason for `cancel` in `.claude/loop.md` and `QUEUE_AGENT_NOTES.md`.
- 2026-12-24 (Step 11, user): §6.10 calls the old queue scripts retired legacy (before: fallback). A personal folder path was taken out of the introduction. No rule changed otherwise.
- 2026-12-24: §2 blend rule, new lines "Screens: the raw model decides" (user, 2026-12-24): raw score is the primary selection signal in every screen; blended score and fitted `blend_w` are a secondary diagnostic. Replaces "both numbers, neither first" for screens; the served model keeps its blend.
- 2026-12-23: §2 "Blend: keep it served, judge through it and around it" added (user's permanent rule: score blend on and raw off, track blend weights, ask fix-vs-hide before every new blend or fade).
- 2026-12-24 (Step 9, user): §2 closing rule split at .25 of the target, with a ceiling check after three variants without movement (before: 5-10 variants for every idea). §6.10: the default queue is `dispatch.py`; the old scripts are the fallback.
- 2026-12-23: §6.10 added (detached chained queue for every run, `scripts/queue/enqueue.sh` and `status.sh`, how-to in `ExpirmentationGuide.md`; CLAUDE.md and REPO_MAP point to it). From the user's instruction quoted there.
- 2026-12-21 merge (contradictions resolved; the newer instruction wins):
  - Commits: "need an explicit OK" (2026-12-11 version) → commit by name every tick (2026-12-17).
  - Default flips: "need an OK" → pre-approved with evidence plus a test (2026-12-17).
  - Restarts: "do not restart killed jobs" → restart dead jobs and downloads when safe (2026-12-17).
  - C: free floor: 30 GB → 15 GB (2026-12-20/21).
  - "Consolidation mode, no brand-new research lines" (2026-12-10) → superseded by the V3 plan and its fluid-plan rule (2026-12-18): new pathways are allowed.
  - MASTER_PLAN id hint "after 0ma" dropped: take the next free id from the §7 table.
  - The fixed scratchpad path was dropped: it is session-specific.
  - Added from the chats: research method (§2), pause and scope rules (§1), Grace rules (§8), log-keeping rules (§6.8), external-data rule (§3), and run records (§6.5).
- 2026-12-21 (0wl): §2 "How to find the next idea with the tools" added (refresh command, report sections to read, ideas list first, idea tags, one-verdict result rows); §6.5 names the idea tag.
- 2026-12-21 (rt.06): §2 step 4 adds the idea's `issues` (docs/ideas/issues.jsonl) and the intake script for outside idea lists. Not a stricter rule: a pointer to the new fields.
- 2026-12-25 (user, D-01): §6 point 4, seeds rule: 3-seed mean with a 2-of-3 veto in the same cell, in place of the veto by any single seed. Relaxed by the user, not by an agent.- 2026-12-25 (user): new judges on dev run with `E_WIND_QC=1`: one objective filter for the 10 m wind in every split (`scripts/global/wind_qc.py`, log `data/kit/v3/wind_qc_dropped.csv`), no row removed by hand.

- 2026-12-11: first version (user instructions as given, locks, machine limits, decision rights, protocol).
