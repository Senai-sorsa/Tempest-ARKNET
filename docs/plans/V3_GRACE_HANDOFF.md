# V3 Grace handoff (2026-12-17; rows s1.60-s1.65 done; s1.48 done 2026-12-18: training recipe unchanged, the s1.40 lapse map is applied after copy-back, so the s1.64 freeze stays valid)

This file covers the one manual Grace run between Sprint 1 and Sprint 2. The user runs every command here. The assistant
prepares and checks the files locally and never logs in.

Placeholders, which you fill in at run time and never write into the repo:
- `$TEMPEST_ACCOUNT`: the allocation, passed as `sbatch -A`.
- `<user>`: your Grace user name.

## 1. Grace facts used here (from the kit's Grace spec; confirm with `sinfo -s` and the HPRC pages)

- GPU nodes: A100 40 GB (sm_80), 48 cores, 384 GB RAM, partition `gpu`, `--gres=gpu:a100:1`.
- CPU partitions: `short` (2 h or less), `medium` (1 day or less), `long` (7 days or less). There is no `cpu` partition: H-B1.
- `$HOME` is 10 GB and backed up. `$SCRATCH` is 1 TB and not backed up. Put the venv, caches and payload in `$SCRATCH/tempest`.
- Transfers go through the data-transfer nodes (`grace-dtn1` / `grace-dtn2`) or Globus.
- SU charge (as stated in the kit; confirm with HPRC): CPU SU per hour = max(cores, mem_GB / 7.5); an A100 adds 72 SU per hour.

## 2. Payload (years up to 2023 only)

Built by `scripts/global/v3_grace_payload.sh --dry-run` (row s1.62). The script must refuse:
- any npz whose `year` field goes above 2023;
- any path matching `*2024*`, `*2025*`, `*2026*`, `locked_*` or `nexrad_nvw_t3`;
- `data/raw/gruan_cookie.txt`, `*token*`, `.cdsapirc`, `.earthdata_token`;
- `data/raw/dl_gruan/`, `.git/`, `.venv/`, `archive/`.

Expected contents (sizes are measured by the dry-run, not assumed). The s1.62 dry-run on the pre-s1.48 GX22le pair plus the F1a fp16 cache
is in `V3_GRACE_PAYLOAD_DRYRUN_s1_62.txt`: 37 files, 1.65 GB. The builder also adds each overlay's base npz and every
`data/` or `models/` path a config names (`depart_bank`, `init`). Overlays store their base as the absolute local path;
`train._base_path` falls back to the same file name next to the overlay, so keep them in one folder on Grace.

Frozen (s1.64): `V3_GRACE_FREEZE_s1_64.json` (copy of `data/kit/v3/payload_s1_64/payload.json`, commit e39d3c9): 37 file hashes, the two
sbatch templates with their defaults, config seeds (s100: 100-103, s200: 200-203, 3000 steps), expected outputs and the s1.63
parity numbers. **The user reviews it before upload.** If s1.48 picks a different recipe, rebuild with `--out` to a new folder. The s1.64 `code.tar.gz` itself must not be uploaded: it was archived with Windows CRLF line ends, which sbatch refuses. Since s1.65 the builder archives with LF and refuses a tarball with CRLF scripts, so the rebuild in section 3 step 0 is required in any case.

| item | source | note |
| --- | --- | --- |
| code at the frozen commit | `git archive <commit>` | a clean tree, not the working copy |
| GX22le training npz plus overlays (fit years only, plus DEV 2022-23 for validation) | `data/train/...` (from s1.48) | hash in the frozen json |
| ERA5 L137 F1a cache (fp16) | s1.30 / s1.31 | no GRIBs |
| frozen config json | s1.64 | commit, hashes, flags, seeds |
| parity reference | s1.63 | 10k-row smoke losses |

## 3. Commands for the user (s1.65: exact; run them in order)

Placeholders only: `<user>` (Grace user name), `$TEMPEST_ACCOUNT` (set in your shell, never written down), `<date>` (e.g.
20270105), `<smoke_jobid>`. `PAY` is the payload folder; `--out` refuses a folder that exists, so each rebuild gets a new name.

```bash
# 0. local (Git Bash, repo root, clean tree at the commit to run). After s1.48 the recipe may change: rebuild, never reuse.
git status --short                                   # only results/G5/run.log may show; it is not in the payload
PAY=data/kit/v3/payload_g04_<date>
bash scripts/global/v3_grace_payload.sh --dry-run    # list, sizes, refusals; writes nothing
bash scripts/global/v3_grace_payload.sh --out $PAY   # files.txt, payload.json (hashes + freeze), code.tar.gz (git archive HEAD)
.venv/Scripts/python scripts/global/v3_check_payload.py check $PAY/payload.json   # must print "payload ok"
# review $PAY/payload.json (commit, files, sbatch defaults, seeds, expected outputs) before uploading

# 1. upload through the data-transfer node (campus network or VPN). --files-from paths are repo-relative.
ssh <user>@grace-dtn1.hprc.tamu.edu 'mkdir -p /scratch/user/<user>/tempest/logs'
rsync -avP --partial --checksum --files-from=$PAY/files.txt ./ <user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/
rsync -avP $PAY/code.tar.gz $PAY/payload.json <user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/

# 2. Grace login node (grace.hprc.tamu.edu): code, venv, checks. Everything lives in $SCRATCH/tempest.
cd $SCRATCH/tempest
tar xzf code.tar.gz                                  # the committed tree; does not touch the uploaded data/ files
module spider Python                                 # pick Python >= 3.12 (3.14 matches the local reference), then:
module load <the Python module from spider>          # CUDA comes with the torch wheel; no CUDA module needed
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-grace.txt --extra-index-url https://download.pytorch.org/whl/cu128
PYTHONPATH=. python scripts/global/v3_check_payload.py check payload.json        # "payload ok: 37 files ..." (count from payload.json)
PYTHONPATH=. python -m tempest.generator.train --help >/dev/null && echo flags-ok
PYTHONPATH=. python scripts/global/v3_check_payload.py --test                   # selftest, no data touched
mkdir -p logs                                        # Slurm writes --output=logs/... and does not create the folder

# 3. jobs: submit from $SCRATCH/tempest (the --output paths are relative to it). Smoke first, g.04 only on PARITY PASS.
sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_smoke.slurm               # ~10 min; 2 runs of 50 steps
tail -n 8 logs/v3-smoke-<smoke_jobid>.out                                       # "PARITY PASS" or "PARITY FAIL: ..."
sacct -j <smoke_jobid> --format=JobID,Elapsed,AllocTRES%60,State                # write the SU into section 6
sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_gx22le.slurm              # g.04: 2 seeds (array 0-1)
#   only if the smoke said bf16 and fp32 differ:  AMP=--no-amp sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_gx22le.slurm
#   hit the 12 h limit? the job saved a .resume file: resubmit the same line, it continues (a finished .pt is never overwritten)
sbatch -A "$TEMPEST_ACCOUNT" scripts/global/v3_grace_f1a.slurm                 # g.05, CPU 'medium'; independent of g.04
#   with the s1.46 recipe instead of the default: FLAGS="<flags from payload.json>" sbatch -A "$TEMPEST_ACCOUNT" ...
squeue -u <user>

# 4. copy back, local Git Bash, into new folders (rsync never deletes; the folder names are new)
D=models/v3_grace_<date>
rsync -avP <user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/runs/v3_grace/ $D/
rsync -avP <user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/logs/ $D/logs/
rsync -avP '<user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/data/kit/v3/f1a/f1a_grace_*' $D/f1a/
rsync -avP '<user>@grace-dtn1.hprc.tamu.edu:/scratch/user/<user>/tempest/models/global/f1a/f1a_grace_*' $D/f1a/
ssh <user>@grace.hprc.tamu.edu 'sacct -u <user> -S <date> --format=JobID,JobName,Elapsed,AllocTRES%60,State' > $D/sacct.txt
```

Expected on Grace after step 3: `runs/v3_grace/gx22le_s100.pt` and `gx22le_s200.pt` (from the array), `smoke_<jobid>_{fp32,bf16}.pt`,
`data/kit/v3/f1a/f1a_grace_<jobid>.json` plus `models/global/f1a/f1a_grace_<jobid>.pt`, and one `logs/*.out` per job.
After copy-back the assistant scores the models locally on DEV 2022-23 only (Sprint 2); nothing is scored on Grace.

## 4. Rules for every sbatch template (checked in s1.61)

- No `--account` line. The account comes from `sbatch -A` at submit time.
- `--partition=gpu --gres=gpu:a100:1` for GPU work; `short` or `medium` for CPU work.
- `--signal=USR1@300` and `--resume auto --ckpt-every N` on every training job, so a time limit costs at most N steps.
- Offline and cache exports: `PIP_NO_INDEX=1`, `HF_HUB_OFFLINE=1`, `MPLCONFIGDIR=$SCRATCH/.cache/mpl`,
  `XDG_CACHE_HOME=$SCRATCH/.cache`, `PYTHONHASHSEED=0`.
- Thread caps: `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `NUMEXPR_NUM_THREADS` all set to `$SLURM_CPUS_PER_TASK`.
- Numerics: `NVIDIA_TF32_OVERRIDE=0` and `CUBLAS_WORKSPACE_CONFIG=:4096:8` when comparing with the local run.
- `--output=logs/%x-%j.out`. A job never writes into a path that already exists (new tag per job id).
- `bash -n` passes on every file, and the flags parse locally with `--help`.

## 5. RTX 5070 (sm_120) vs A100 (sm_80) parity check

1. Same commit, same npz hashes, same seed.
2. 10k rows, 50 steps (`--max-rows 10000 --steps 50 --eval-every 1`), `--no-amp`: the 4-member mean val loss at step 50 within 1 % of 1.1291 and train within 1 % of 1.4496 (local RTX 5070 reference, `V3_GRACE_PARITY_s1_63.txt`). Step-1 numbers are reported only: they differ ~1 % between devices (RNG streams).
3. Default bf16 (no `--no-amp`): within 1e-3 of the Grace fp32 run (locally <= 1e-4). If not, train fp32 on Grace and note the cost.
4. Only then submit g.04.

## 6. SU estimate (to replace with sacct numbers after the run)

Rates per the formula in §1. A GPU job with 16 cores, 64 GB and 1 A100 costs about 16 + 72 = 88 SU per hour.
s1.66: the 2026-11 FASTER run was charged about 144-146 SU per A100 hour, not 88. Until `myproject` / sacct on Grace
shows the real charge, set every cap from 146 SU per GPU hour. The caps below use that rate.

| job | request | expected | cap |
| --- | --- | --- | --- |
| smoke | 1 A100, 16 c, 64 GB, 30 min limit (about 10 min used) | about 15-25 SU | 73 SU |
| GX22le capped trial (s1.66) | `--array=0 --time=01:00:00`, saves a .resume; the full run continues from it | about 146 SU | 146 SU |
| GX22le, 2 seeds | 2 x (1 A100, 16 c, 64 GB) | measure from the smoke step rate | set the walltime from the smoke result plus 50 % |
| F1a (CPU) | 16 c, 64 GB, `medium` | 16 SU per hour | set from the local s1.46 run time |
| kNNDM folds (optional) | array of 5 | only if s1.45 passed | |

The kit's 673-1025 SU total assumed a 10-fold array, a C4 seal job and a CUDA port. Here the expected total is set after the
smoke job and written into this file before g.04 is submitted.

## 7. Lessons from the 2026-11 cluster run (s1.66; FASTER, about 10.4k SU used, much of it wasted)

What went wrong last time, and what the V3 setup does about each problem. Read this before the first sbatch.

| # | what happened | V3 guard |
| --- | --- | --- |
| 1 | One run took 39 h and read 213 GB from disk for 25 GB of data. About 25 h was IO wait: scattered `np.memmap` row reads on GPFS. | `TEMPEST_LOAD_RAM=1` in the GPU templates reads the npz into RAM once (same values, test_v3_s1_66). After the smoke, `sacct -j <id> --format=JobID,Elapsed,MaxDiskRead,TotalCPU`: MaxDiskRead should be about the npz size, not many times it. |
| 2 | A failed job reported exit 0, because its last line was an `echo`. | Every template ends `rc=$?; ...; exit $rc` (and the smoke checks PIPESTATUS). |
| 3 | `SEEDS="0 100"` lost its quotes through sbatch, so only seed 0 ran. | Seeds are array tasks (`--array=0-1`, CFG0/CFG1), never a quoted list. |
| 4 | `--export=ALL,FOLDS="1 2 3"` broke ("Unable to open file 2"). A variable that never reached the job gave a 3 s no-op run. | Overrides go in front: `AMP=--no-amp sbatch ...`. Never `--export=`. Every job prints its effective values on its first line: check them. |
| 5 | sbatch copies the login shell's environment, so leftover variables (ONLY=, BUILD_ONLY=...) cut full runs short. | Start each submit from a fresh login shell, or run `env \| grep -E '^(DATA\|CFG\|CFG0\|CFG1\|AMP\|CKPT\|FLAGS\|CACHE\|TAG)='` first: it must print nothing unless you meant it. The job's first log line shows what it used. |
| 6 | Jobs without `--nodes=1 --ntasks=1` or the GPU gres were refused or mis-placed. | All in the templates (checked by v3_check_payload). |
| 7 | A job whose hold (time x rate) is larger than the balance is refused. The A100 rate was about 145 SU/h, not the formula's figure. | Run `myproject` before each submit. Caps in §6 use 146 SU/h. |
| 8 | A `sed` edit on the cluster silently did not apply, so a trial ran old code and timed out (146 SU). | Never edit code on the cluster. Upload code.tar.gz and check it with `v3_check_payload check` (sha256 per file). |
| 9 | Data problems crashed GPU jobs late: an eval file with 0 held-out rows, and an empty station file after 39 h. | `v3_check_payload check` plus the CPU dry run below, before any GPU job. |
| 10 | uv picked Python 3.15, which has no torch wheels. The home quota (10 GB / 10k files) filled up. | Use `module spider Python` and pick 3.12-3.14 (venv in $SCRATCH). With uv: `uv python pin 3.14`, with UV_CACHE_DIR and UV_PYTHON_INSTALL_DIR under $SCRATCH. |
| 11 | SSH broke with "Corrupted MAC on input". A tar ran out of space halfway, and a truncated tar cannot resume. | `ssh -o MACs=hmac-sha2-256 -o ServerAliveInterval=60 -o ServerAliveCountMax=5`. Upload with rsync (it can resume), never one big tar. Globus paths use the NetID, not the UIN. |
| 12 | sbatch said "Socket timed out", then a resubmit made a duplicate job. One job was also cancelled by accident. | Run `squeue -u $USER` before every resubmit. Cancel by exact job id only. |
| 13 | Prose pasted into the shell ran as commands. | Paste one command at a time from §3. Lines starting with `#` are notes. |
| 14 | Jobs waited with ReqNodeNotAvail (maintenance reservation). | `sinfo -T` shows reservations. Wait, or shorten `--time` so the job ends before one starts. |
| 15 | Long jobs were the first real test. | Order: check, CPU dry run, smoke (30 min), capped 1 h trial of task 0, then the full array. The full run continues the trial's .resume, so the trial costs nothing extra. |

CPU dry run (login node, about 1 min locally, no SU; 10000 rows is the minimum that spans enough years for the validation split; catches data, Python and flag problems before any GPU job):

```bash
TEMPEST_LOAD_RAM=1 CUDA_VISIBLE_DEVICES= PYTHONPATH=. python -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz --out runs/v3_grace/dryrun_cpu.pt --config configs/rebuild/gx22le_s100.toml --max-year 2021 --min-year 1991 --max-rows 10000 --steps 2 --eval-every 1 --no-amp
```

Capped trial of the real recipe (after PARITY PASS; it saves a .resume at the limit, and the full submit continues from it):

```bash
sbatch -A "$TEMPEST_ACCOUNT" --array=0 --time=01:00:00 scripts/global/v3_grace_gx22le.slurm
```

From the trial's log, steps per hour x the total steps x 1.5 gives the walltime for the full array. If it is over 12 h, change `--time` on the submit line.
