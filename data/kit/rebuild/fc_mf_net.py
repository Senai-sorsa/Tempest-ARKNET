"""Final combination test (FINAL_VARIANT_TEST_PLAN §5 block C/D, 2026-12-11): run any Gaussian Mode F checkpoint on the RK2 2023
DEV case-leads, same GFS inputs as Mode F v1 (rk2/modef_v1_gfs.npz fc; no grib re-read; lag delta 0 / has_lag False as rk2d),
and write an npz with the keys stack_modef.py reads (idx, lead, fc, mu, sd). Nothing fitted; read-only on data; new file only.
Self-check (run first, every time): the shipped net results/MF_global/v4p300_do01.pt must reproduce the stored v1 mu / sd
(max abs diff < 1e-3), else the inputs are not the ones v1 saw and the script stops.
  python -E fc_mf_net.py ROOT <ckpt.pt> <out.npz>      (out must not exist: logs/results are never overwritten)"""
import os, sys
R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R)
import numpy as np, pandas as pd, torch
from tempest.forecast import modeF_global as mf
from tempest.geo.statics import statics
K = "data/kit/rebuild/"
SHIPPED = "results/MF_global/v4p300_do01.pt"


def run(ckp, s):
    ck = torch.load(ckp, map_location="cpu", weights_only=False)
    assert not ck.get("clim") and not ck.get("lag") and not ck.get("engression"), "plain / conv Gaussian nets only"
    ck = {k: v for k, v in ck.items() if k not in ("rep_sd", "inflate")}   # stack_modef adds rep_sd itself
    m, sd = mf.predict(ck, mf.lag_inputs(s, False, None, ck.get("lead_basis", ())))
    return m.astype(np.float32), sd.astype(np.float32)


def main(ckp, out):
    assert not os.path.exists(out), f"{out} exists (never overwritten)"
    fg = np.load(K + "rk2/modef_v1_gfs.npz"); c = pd.read_csv(K + "dev_cases.csv")
    ii = fg["idx"].astype(int); assert (c.year.to_numpy()[ii] == 2023).all()
    lat, lon = c.lat.to_numpy()[ii], c.lon.to_numpy()[ii]; fc = fg["fc"].astype(np.float32)
    s = dict(fc=fc, fc_lag=fc.copy(), has_lag=np.zeros(len(ii), bool), lat=lat, lon=lon, oro=statics(lat, lon)["oro_m"].astype(float),
             valid=pd.to_datetime(c.time_utc.to_numpy()[ii]).to_numpy().astype("datetime64[h]"), lead_h=fg["lead"].astype(float))
    m0, s0 = run(SHIPPED, s)
    dm, ds = np.nanmax(np.abs(m0 - fg["mu"])), np.nanmax(np.abs(s0 - fg["sd"]))
    print(f"selfcheck shipped vs stored v1: max |d mu| {dm:.2e}, max |d sd| {ds:.2e}")
    assert dm < 1e-3 and ds < 1e-3, "inputs do not reproduce v1: stop"
    m, sd = run(ckp, s); assert np.isfinite(m).all() and np.isfinite(sd).all() and (sd > 0).all()
    np.savez(out + ".tmp.npz", idx=fg["idx"], lead=fg["lead"], fc=fg["fc"], mu=m, sd=sd, ckpt=np.array(ckp))
    os.replace(out + ".tmp.npz", out); print(f"wrote {out} ({ckp}, n {len(ii)})")


if __name__ == "__main__":
    main(sys.argv[2], sys.argv[3])
