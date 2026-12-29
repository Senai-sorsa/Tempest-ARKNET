# Colab GPU runs for GPT/Codex

How to run GPU jobs on Google Colab from this machine. Project rules still come first: read `docs/plans/HANDOVER_RULES_AND_LOCKS.md`.

## Hard guardrails

1. **GPU: always write `--gpu L4`.** Never use `A100` or `H100` unless the user has explicitly approved it for that job. Ignore the A100 examples in `colab skill`.
2. **If L4 is rejected,** no VM was created. You may use `--gpu T4` instead; say so in your report. Never move up to a bigger GPU.
3. **Always stop sessions.** Run `colab stop -s NAME` immediately after downloading logs and checkpoints, and also when a step fails. Do not use `--keep`. End every job with `colab sessions`, which must not list any session you started. Stop only your own sessions; do not use `colab stop --all`.
4. **Never upload locked or judge-only evaluation data,** in any form: raw files, derived files, bundles, or values pasted into a script. That covers:
   - `data/raw/<locked-years>/`, `nexrad_nvw_t3`, and anything from 2024, 2025 or 2026
   - DEV years 2022-23 (judge-only)
   - holdout stations (`tempest.geo.holdout.locked_mask`)
   - `results/STRAT_strat_v1`, `data/raw/dl_gruan/`, and Earth-GRAM files or values

   Upload only the named files a job needs, never the whole repo or `data/`. If you can't tell whether a file is clean, don't upload it; ask.
5. **Never upload secrets:** `.env*`, `~/.earthdata_token`, `~/.cdsapirc`, `data/raw/gruan_cookie.txt`.
6. **Do not run** `colab pay`, `colab logout`, `colab auth`, `colab drivemount`, or a bare `colab ssh` (it can create a billable VM).

## Calling `colab`

It is installed natively on Windows (no WSL2, no wrapper), is on PATH, and is already logged in. Set UTF-8 first in every new shell, or the CLI crashes when a script prints characters such as `✓` or tqdm bars.

PowerShell:

```powershell
$env:PYTHONUTF8 = "1"
colab usage
```

Git Bash (the second line stops `/content/...` being rewritten as a Windows path; give local files as relative or `C:/...` paths):

```bash
export PYTHONUTF8=1
export MSYS_NO_PATHCONV=1
colab usage
```

If a command asks for an authorization code, stop and ask the user to log in again.

## One-shot script

```
colab run --gpu L4 --timeout 0 script.py --arg value
colab sessions
```

- `run` creates a VM, runs the script, and deletes the VM **with all its files**. Use it only when printed output is all you need.
- `--timeout` is seconds without output, not total run time. The default of 30 kills quiet training jobs; `0` means no limit, so print progress regularly and watch for hangs.
- Put `colab` options before the script name; anything after it goes to the script.
- Only the script itself is sent. Local imports such as `tempest` are not available unless you upload them.
- If your shell kills the command, the VM may survive: check `colab sessions`.

## Multi-step session (when you need files back)

```
colab new -s NAME --gpu L4
colab install -s NAME PACKAGE
colab upload -s NAME local.npz /content/local.npz
colab exec -s NAME --timeout 0 -f train.py
colab download -s NAME /content/model.pt model_colab_TAG.pt
colab stop -s NAME
colab sessions
```

- `exec` does not pass script arguments. Use `--env KEY=VALUE` or constants in the script.
- Variables and imports persist between `exec` calls in one session.
- Write outputs under `/content`. Download to a new file name; never overwrite existing logs, results or `.pt` files.
- If a step fails, download any logs you need, then stop the session.

## Units

Run `colab usage` before and after each job and report both balances. More help: `colab skill`, `colab COMMAND --help`.
