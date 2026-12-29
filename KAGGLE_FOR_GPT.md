# Kaggle GPU runs for GPT/Codex

How to run private GPU jobs on Kaggle from this machine. Project rules still come first: read `docs/plans/HANDOVER_RULES_AND_LOCKS.md`.

## Hard guardrails

1. **Everything stays private.** Every `kernel-metadata.json` must contain `"is_private": true`. Never pass `-u` or `--public` to `kaggle datasets create`. Never change a kernel or dataset to public.
2. **Never upload locked or judge-only evaluation data,** private or not, in any form: raw files, derived files, bundles, or values pasted into a script. That covers:
   - `data/raw/<locked-years>/`, `nexrad_nvw_t3`, and anything from 2024, 2025 or 2026
   - DEV years 2022-23 (judge-only)
   - holdout stations (`tempest.geo.holdout.locked_mask`)
   - `results/STRAT_strat_v1`, `data/raw/dl_gruan/`, and Earth-GRAM files or values

   Upload only the named files a job needs, never the whole repo or `data/`. If you can't tell whether a file is clean, don't upload it; ask.
3. **Never upload secrets:** `.env*`, `~/.kaggle/`, `~/.earthdata_token`, `~/.cdsapirc`, `data/raw/gruan_cookie.txt`.
4. **Protect the weekly GPU hours.** Run `kaggle quota` before and after each job and report both. Test the script locally first, set a time limit (`-t`) on every push, and don't push again while the same job is still queued or running.
5. **Do not touch other work on the account.** Use new kernel names; never push to, change or delete a kernel or dataset you didn't create.
6. **Keep the Kaggle username out of this repo.** It is public. Build job folders outside the repo.

## Calling `kaggle`

It is installed natively on Windows, is on PATH, and is already logged in. Set UTF-8 first in every new shell:

```powershell
$env:PYTHONUTF8 = "1"    # Git Bash: export PYTHONUTF8=1
kaggle quota
kaggle config view       # shows the username to use below
```

If login fails, stop and ask the user to run `kaggle auth login`. Never print or share access tokens.

## Job folder

Put two files in a folder outside the repo: the script and `kernel-metadata.json`.

```json
{
  "id": "KAGGLE_USERNAME/my-job-name",
  "title": "my job name",
  "code_file": "train.py",
  "language": "python",
  "kernel_type": "script",
  "is_private": true,
  "enable_gpu": true,
  "machine_shape": "NvidiaTeslaT4",
  "enable_internet": false,
  "dataset_sources": [],
  "competition_sources": [],
  "kernel_sources": [],
  "model_sources": []
}
```

- **`machine_shape` must be in the file on every push.** `NvidiaTeslaT4` means two T4 GPUs. Without it, you may get a different GPU.
- The title must match the name in `id`: lowercase, with spaces turned into dashes.
- Only `code_file` is sent. Other files in the folder, and local imports such as `tempest`, are not; put them in a private dataset.
- With internet off, `pip install` and downloads fail. Use the preinstalled packages.
- A script uses only one GPU unless its code uses both (for example DDP).

## Run a job

```
kaggle quota
kaggle kernels push -p JOB_FOLDER -t 3600
kaggle kernels status KAGGLE_USERNAME/my-job-name
kaggle kernels logs KAGGLE_USERNAME/my-job-name
kaggle kernels output KAGGLE_USERNAME/my-job-name -p NEW_OUTPUT_FOLDER
kaggle quota
```

- `-t` is the run limit in seconds. Always set it.
- Check status about every 30-60 seconds until it shows `COMPLETE`, `ERROR` or `CANCEL_ACKNOWLEDGED`. `QUEUED` can last several minutes; do not push again.
- `push` runs the job at once and each push makes a new version. The CLI has no cancel command: to stop a job, ask the user to cancel it on kaggle.com.
- Write results to the working directory (`/kaggle/working`). `output` downloads them plus a log file. It fetches 20 files per page; add `--page-size 200` for more, or save one zip.
- Always download to a new folder; never overwrite existing logs, results or `.pt` files.
- At the start of the script, check the GPUs, so a wrong machine fails fast:

```python
import torch
assert torch.cuda.device_count() == 2, torch.cuda.device_count()
print([torch.cuda.get_device_name(i) for i in range(2)])
```

## Ready-made data: Track 5B development subset

A private, audited dataset (about 1.1 GB) for Track 5B screening. Attach it with this exact entry in `kernel-metadata.json`:

```json
"dataset_sources": ["KAGGLE_USERNAME/tempest-track5b-dev-subset"]
```

It is mounted read-only at `/kaggle/input/datasets/KAGGLE_USERNAME/tempest-track5b-dev-subset/` (checked in a real run on 2026-12-27; the shorter `/kaggle/input/tempest-track5b-dev-subset/` did not exist there). Do not hard-code it. Find it like this:

```python
from pathlib import Path
data_dir = next(Path("/kaggle/input").rglob("tempest-track5b-dev-subset/MANIFEST.json")).parent
```

| File | Use | Contents |
|---|---|---|
| `train_1991_2018.npz` | train | 847,882 ERA5 rows, 1991-2018, 86 inputs, 179 targets |
| `depart_bank_le2018_siteT10.npz` | train | 163,490 balloon-minus-ERA5 profiles, 720 sites, 1991-2018 (the config's `depart_bank`) |
| `val_2019_2021.npz` | validation only | 88,355 ERA5 rows, 2019-01 to 2021-11, same columns |
| `b5_cases.csv`, `b5_truth.npz` | validation only | 1,538 IGRA balloon cases, 44 stations, 2019-2021 |
| `MANIFEST.json` | read first | see below |

`MANIFEST.json` holds, for each file, its split, row or profile count, year range, size and SHA-256 (`files`); the result of every audit check (`audit`); what was left out (`excluded`); and known limits (`notes`). The audit found no 2022-26 rows, holdout places, `tall_towers`, GRUAN or Earth-GRAM data.

Rules and limits:

- **Never train on the validation files,** and never add 2022 or later data to a job that uses this dataset.
- **It contains no code.** The kernel also needs the `tempest` package and the config, in a separate private dataset. In that config, change `depart_bank` to the mounted path.
- Train with `--data .../train_1991_2018.npz --max-year 2018 --raw-mode raw1`. `raw1` refuses climate inputs fitted on years after `--max-year`.
- **The `clim_*` and `ztrop_clim` inputs differ from the local training file.** They were recomputed from 1991-2018 tables because the local `clim_*` ones include 2022-23. Do not compare a run on this data directly with a local run on the old file.
- **Final scoring stays local.** Download the `.pt`, then run `scripts/global/rebuild_bench.py model` with `--clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz --ztrop data/kit/v3/q7/tropo_clim_le2018.npz`.
- Known trace: the shapes used to compress the `clim_*` inputs, and the climate classes used to balance sampling, were fitted on 1991-2023.

## Attach other training data as a private dataset

1. Put only the approved files in a folder outside the repo and add `dataset-metadata.json` (title and dataset name: 6-50 characters each):

```json
{
  "title": "my train data",
  "id": "KAGGLE_USERNAME/my-train-data",
  "licenses": [{"name": "other"}]
}
```

2. Create it, then wait until its status is `ready`. Datasets are private by default:

```
kaggle datasets create -p DATA_FOLDER -t -r zip
kaggle datasets status KAGGLE_USERNAME/my-train-data
```

   `-t` stops Kaggle converting tables to CSV; `-r zip` includes subfolders. To update the data later: `kaggle datasets version -p DATA_FOLDER -m "what changed" -t -r zip`.

3. Attach it in `kernel-metadata.json`, then push:

```json
"dataset_sources": ["KAGGLE_USERNAME/my-train-data"]
```

4. The files are read-only under `/kaggle/input`. Find them by name instead of hard-coding the folder:

```python
from pathlib import Path
data = next(Path("/kaggle/input").rglob("train.npz"))
```

More help: `kaggle kernels --help`, `kaggle datasets --help`.
