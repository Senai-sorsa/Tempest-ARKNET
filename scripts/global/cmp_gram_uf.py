"""CMP (from scratchpad rk2_gram.py, RK2): the same run with --source (merra2|ncep), so both Earth-GRAM modes get a UseForecast arm.
RK2 GRAM side: Earth-GRAM 2026 (EARTHGRAM_SUITE=2.2.0) with UseForecast = GFS mean, on the 2023 DEV cases whose valid time has a D3 GFS file.
For each 2023 GFS file (lead 24/120/240 h): convert to one reused .bin (no deletion allowed), run every matching case, EG.M members.
-> data/kit/rebuild/rk2/gram26_uf.npz: idx (case row), lead, u/v/T (n, M, 44). Never overwritten. 2023 only (2024 must not be re-scored).
CMP: --year 2024 (opt-in, after the DEV run; locked-year scoring allowed post-freeze) -> gram26{m|n}_uf_2024.npz; default 2023 as before.
  python scripts/global/cmp_gram_uf.py ROOT --source ncep [--limit N]  -> data/kit/cmp/gram26{m|n}_uf.npz"""
import os, re, subprocess, sys
R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [os.path.join(R, "scripts", "global"), os.path.join(R, "new_plan_kit"), R]
os.environ["EARTHGRAM_SUITE"] = "2.2.0"
import numpy as np, pandas as pd
import earthgram2024 as E
import earthgram_global as EG
assert E.SUITE == "2.2.0"
SRC = sys.argv[sys.argv.index("--source") + 1]
YEAR = int(sys.argv[sys.argv.index("--year") + 1]) if "--year" in sys.argv else 2023
assert YEAR in (2023, 2024), YEAR
assert SRC in ("merra2", "ncep"), SRC
LIM = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
OUT = f"data/kit/cmp/gram26{SRC[0]}_uf{'' if YEAR == 2023 else f'_{YEAR}'}{'_smoke' if LIM else ''}.npz"
if os.path.exists(OUT):
    raise SystemExit(f"{OUT} exists: never overwritten")
BINS = [os.path.abspath(f"data/kit/cmp/ufbin_{SRC[0]}{YEAR}_{k}.bin") for k in "ab"]   # alternate: Windows may still hold the last one (WinError 5 at 14:54)
import time
c = pd.read_csv("data/kit/rebuild/dev_cases.csv"); H = EG.heights()
t = pd.to_datetime(c.time_utc).dt.strftime("%Y%m%d%H").to_numpy()
pat = re.compile(r"^gfs_(\d{10})_f(\d{3})_valid(\d{10})\.grib2$")
files = sorted(f for f in os.listdir("data/raw/dl_gfs_gram_d3") if pat.match(f))
jobs = []
for f in files:
    init, lead, valid = pat.match(f).groups()
    if not valid.startswith(str(YEAR)):
        continue                                         # 2023 DEV only
    idx = np.flatnonzero((t == valid) & (c.year.to_numpy() == YEAR))
    if len(idx):
        jobs.append((f, int(lead), idx))
print(len(jobs), "files,", sum(len(j[2]) for j in jobs), "case-leads", flush=True)
if LIM:
    jobs = jobs[:LIM]
work = os.path.abspath(f"data/earthgram/runs/cmp_uf26{SRC[0]}{YEAR}"); os.makedirs(work, exist_ok=True)
ii, ll, res = [], [], {v: [] for v in ("u", "v", "T")}
for k, (f, lead, idx) in enumerate(jobs):
    BIN = BINS[k % 2]
    for tries in range(5):
        if subprocess.run([sys.executable, "-P", "scripts/gfs_to_gram_bin.py", os.path.join("data/raw/dl_gfs_gram_d3", f), BIN],
                          stdout=subprocess.DEVNULL).returncode == 0:
            break
        print(f"convert {f} failed (try {tries + 1}), retrying", flush=True); time.sleep(15)
    else:
        raise RuntimeError(f"convert {f} failed 5 times")
    for i in idx:
        row = c.iloc[i]
        try:
            d = E.run_case24(int(i), row, row.elev + H, SRC, EG.M, os.path.join(work, f"L{lead:03d}"), forecast=BIN)
        except Exception as e:                           # one bad case -> NaN rows, not a dead run
            print(f"case {i} lead {lead} failed: {str(e)[:300]}", flush=True)
            d = {v: np.full((EG.M, len(H)), np.nan) for v in res}
        ii.append(i); ll.append(lead)
        for v in res:
            res[v].append(np.asarray(d[v], np.float32))
    print(f"{k + 1}/{len(jobs)} {f}: {len(idx)} cases", flush=True)
ii, ll = np.array(ii), np.array(ll)
assert (c.year.to_numpy()[ii] == YEAR).all()
np.savez(OUT + ".tmp.npz", idx=ii, lead=ll, case=c.case.to_numpy()[ii].astype(str), **{v: np.stack(a) for v, a in res.items()})
os.replace(OUT + ".tmp.npz", OUT)
print("wrote", OUT, len(ii), "rows", flush=True)
