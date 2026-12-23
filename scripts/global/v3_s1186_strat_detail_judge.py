"""V3 s1.186: local shear and stability every 50 m at 18-34 km above ground in flight mode (opt-in api.STRAT_DETAIL, with subgrid on).

RULE (plan s1.186, set 2026-12-23 before any served run):
  R1 flag off bit for bit (api.STRAT_DETAIL None by default; a fixed monte_carlo is unchanged after the judge) and
     tests/test_v3_s1186_strat_detail.py green;
  R2 served heights (18..30 km each km, 32, 34 km above ground) unchanged within 1e-6 (u, v, T) between off and on;
  served members (api.monte_carlo, extension balloon_msis, subgrid "raw", step 50 m, top elev + 34 km, n 8) at the place (IGRA list) and
  month (15th, 12 UTC) of every 2017-19 raw balloon with all served heights reached, compared on the balloon's own reached cells:
    R3 step size inside the served layers (departure from the straight line between served heights, so the generator's own error at the
       served heights does not enter): drawn / seen mean squared step at 100, 300, 500 m within .9-1.1, wind (u and v together) and T,
       in each band 18-24, 24-30, 30-34 km, pooled over the three years;
    R4 rare 100 m steps (same departure): share beyond the balloons' .999 point of |step| per band and variable, over .001, within .5-2;
    R5 no 50 m cell steeper than g/cp unless the served layer it sits in already is;
    R6 pressure at 34 km above ground (hydrostatic from 18 km, the same p at 18 km) changes by < .3 % rms;
  kill: wind ratio outside .8-1.2 in any band and step. Also reported, no rule: total-step ratios (served heights' error included),
  share of cells with Ri < .25 (on, off, balloons), peaks (mean and 95 % of the largest wind, |T| and cooling change
  per flight over 100, 250, 300, 500 m, 18-34 km, balloons / on / off).
Usage: PYTHONPATH=. python -W ignore scripts/global/v3_s1186_strat_detail_judge.py --out FILE.json [--max-balloons N] [--no-pytest]"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]
from tempest.output import strat_detail as SD  # noqa: E402

TAB = "docs/ideas/upper_levels_2026-12-22/scripts_short_waves/detail_grad.npz"
BAL = "data/kit/v3/s1186/bal_t"
IGRA = "data/raw/igra_list/igra2-station-list.txt"
Z = np.arange(18000, 34001, 50)
BANDS = ((18000, 24000), (24000, 30000), (30000, 34000))
DZS = (100, 300, 500)
GAM = 9.80665 / 1004.
N_MEM = 8


def stations():
    out = {}
    with open(IGRA, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                out[ln[:11]] = (float(ln[12:20]), float(ln[21:30]), float(ln[31:37]))
            except ValueError:
                pass
    return out


def lin_dep(x, H):
    """departure from the straight line through x at the served heights; x (..., len(Z))."""
    iH = ((H - Z[0]) // 50).astype(int)
    out = np.empty_like(x)
    xh = x[..., iH]
    for j in range(len(H) - 1):
        a, b = iH[j], iH[j + 1]
        w = (Z[a:b + 1] - H[j]) / (H[j + 1] - H[j])
        out[..., a:b + 1] = x[..., a:b + 1] - (xh[..., j:j + 1] * (1 - w) + xh[..., j + 1:j + 2] * w)
    return out


def steps(x, dz):
    k = dz // 50
    return x[..., k:] - x[..., :-k]          # step ending at Z[k:]; band by the step's lower end


def band_mask(dz, b):
    k = dz // 50
    lo = Z[:-k]
    return (lo >= BANDS[b][0]) & (lo + dz <= BANDS[b][1])


def served(api, site, t, seed, on):
    api.STRAT_DETAIL = TAB if on else None
    try:
        mc = api.monte_carlo(site, t, tz="UTC", n=N_MEM, seed=seed, top_m=site.elev_m + 34000, step_m=50,
                             extension="balloon_msis", subgrid="raw")
    finally:
        api.STRAT_DETAIL = None
    zq = mc.mean["alt_m"].to_numpy(float) - site.elev_m
    i = np.searchsorted(zq, Z - 1e-6)
    if not np.allclose(zq[i], Z, atol=1e-3):
        raise RuntimeError("served grid not on the 50 m above-ground grid")
    return {k: mc.values(c)[:, i] for k, c in (("u", "u"), ("v", "v"), ("T", "temp"), ("p", "p"))}, mc


def ri_share(u, v, T, m):
    du, dv, dT = (np.diff(x, axis=-1) / 50. for x in (u, v, T))
    Tm = .5 * (T[..., 1:] + T[..., :-1])
    n2 = 9.80665 / Tm * (dT + GAM)
    ri = n2 / np.maximum(du ** 2 + dv ** 2, 1e-12)
    mm = m[..., 1:] & m[..., :-1]
    return float(np.mean((ri < .25)[np.broadcast_to(mm, ri.shape)]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-balloons", type=int, default=0)
    ap.add_argument("--no-pytest", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    from tempest_arknet import api
    res = {"row": "s1.186", "rule": __doc__.split("RULE")[1].split("Usage")[0].strip()}

    # R1 off bit for bit
    chk_site = api.LaunchSite("chk", 40.0, -100.0, 300.0)
    chk_t = pd.Timestamp(2019, 3, 1, 12, tz="UTC")

    def chk():
        return api.monte_carlo(chk_site, chk_t, tz="UTC", n=8, seed=3, top_m=36000, step_m=100, extension="balloon_msis",
                               subgrid="raw").runs
    r0 = chk()
    default_none = api.STRAT_DETAIL is None

    b = SD.load(TAB)
    H = b["served"].astype(float)
    P = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(os.path.join(BAL, "*.npz")))]
    X = np.concatenate([p["X"] for p in P]).astype("f8")[:, :, 200::5]
    sid = np.concatenate([p["sid"] for p in P]).astype(str)
    yr = np.concatenate([p["year"] for p in P]).astype(int)
    mo = np.concatenate([p["month"] for p in P]).astype(int)
    iH = ((H - Z[0]) // 50).astype(int)
    st = stations()
    keep = np.isfinite(X[:, :, iH]).all((1, 2)) & np.isin(yr, (2017, 2018, 2019)) & np.array([s in st for s in sid])
    idx = np.flatnonzero(keep)
    if a.max_balloons:
        idx = idx[np.linspace(0, len(idx) - 1, min(a.max_balloons, len(idx))).astype(int)]
    print("balloons with all served heights: %d of %d (used %d)" % (keep.sum(), len(X), len(idx)), flush=True)

    OB, ON, OF, MK, LAT = [], [], [], [], []
    r2 = 0.
    p_rel = []
    steep_bad = steep_n = 0
    for j, i in enumerate(idx):
        la, lo, el = st[sid[i]]
        site = api.LaunchSite(sid[i], la, lo, max(el, 0.))
        t = pd.Timestamp(int(yr[i]), int(mo[i]), 15, 12, tz="UTC")
        seed = 1186_000 + j
        off, _ = served(api, site, t, seed, False)
        on, mc = served(api, site, t, seed, True)
        if SD.FLAG not in mc.info["quality"]:
            raise RuntimeError("flag not applied at %s" % sid[i])
        r2 = max(r2, max(float(np.abs(on[k][:, iH] - off[k][:, iH]).max()) for k in ("u", "v", "T")))
        # R5: cells steeper than g/cp where the served layer is not
        g = np.diff(on["T"], axis=-1) / 50.
        seg = np.searchsorted(H, Z[:-1], side="right") - 1
        gl = (np.diff(off["T"][:, iH], axis=-1) / np.diff(H))[:, seg]
        bad = (g < -GAM - 1e-9) & ~(gl < -GAM + 1e-9)
        steep_bad += int(bad.sum())
        steep_n += bad.size
        # R6 hydrostatic pressure at 34 km from the same p at 18 km
        p18 = off["p"][:, 0]
        p_off = SD.pressure(Z.astype(float), off["T"], p18)[:, -1]
        p_on = SD.pressure(Z.astype(float), on["T"], p18)[:, -1]
        p_rel.append(p_on / p_off - 1)
        OB.append(X[i])
        ON.append(np.stack([on["u"], on["v"], on["T"]], 1))
        OF.append(np.stack([off["u"], off["v"], off["T"]], 1))
        MK.append(np.isfinite(X[i]).all(0))
        LAT.append(la)
        if j % 100 == 0:
            print("  %d/%d  %.0f s" % (j, len(idx), time.time() - t0), flush=True)
    OB, ON, OF, MK = np.array(OB), np.array(ON), np.array(OF), np.array(MK)   # (B,3,Z) (B,n,3,Z) (B,n,3,Z) (B,Z)

    dep_b, dep_on = lin_dep(OB, H), lin_dep(ON, H)
    R3, R4, TOT, kill = {}, {}, {}, False
    r3_ok = r4_ok = True
    for bnd in range(3):
        for var, ch in (("wind", (0, 1)), ("T", (2,))):
            for dz in DZS:
                k = dz // 50
                m = (MK[:, k:] & MK[:, :-k])[:, band_mask(dz, bnd)]
                sb = steps(dep_b[:, ch], dz)[..., band_mask(dz, bnd)]
                so = steps(dep_on[:, :, ch], dz)[..., band_mask(dz, bnd)]
                Db = np.mean(sb[np.broadcast_to(m[:, None], sb.shape)] ** 2)
                Do = np.mean(so[np.broadcast_to(m[:, None, None], so.shape)] ** 2)
                rr = Do / Db
                R3["%s %d-%d km %d m" % (var, BANDS[bnd][0] // 1000, BANDS[bnd][1] // 1000, dz)] = round(float(rr), 3)
                r3_ok &= .9 <= rr <= 1.1
                if var == "wind" and not .8 <= rr <= 1.2:
                    kill = True
                # totals (served heights' error included), no rule
                tb = steps(OB[:, ch], dz)[..., band_mask(dz, bnd)]
                to = steps(ON[:, :, ch], dz)[..., band_mask(dz, bnd)]
                tf = steps(OF[:, :, ch], dz)[..., band_mask(dz, bnd)]
                Tb = np.mean(tb[np.broadcast_to(m[:, None], tb.shape)] ** 2)
                TOT["%s %d-%d km %d m" % (var, BANDS[bnd][0] // 1000, BANDS[bnd][1] // 1000, dz)] = [
                    round(float(np.mean(to[np.broadcast_to(m[:, None, None], to.shape)] ** 2) / Tb), 3),
                    round(float(np.mean(tf[np.broadcast_to(m[:, None, None], tf.shape)] ** 2) / Tb), 3)]
                if dz == 100:
                    ab = np.abs(sb[np.broadcast_to(m[:, None], sb.shape)])
                    q = np.quantile(ab, .999)
                    ao = np.abs(so[np.broadcast_to(m[:, None, None], so.shape)])
                    rate = float(np.mean(ao > q) / .001)
                    R4["%s %d-%d km" % (var, BANDS[bnd][0] // 1000, BANDS[bnd][1] // 1000)] = round(rate, 2)
                    r4_ok &= .5 <= rate <= 2
    m3 = MK[:, None, :]
    # peaks, no rule (peer ask 2026-12-23): largest change per flight 18-34 km, total steps on reached cells; mean and 95 %
    PK = {}
    for dz in (100, 250, 300, 500):
        k = dz // 50
        mm = MK[:, k:] & MK[:, :-k]
        for var in ("wind", "T", "T cooling"):
            row = []
            for A, mem in ((OB, False), (ON, True), (OF, True)):
                if var == "wind":
                    x = np.hypot(steps(A[..., 0, :], dz), steps(A[..., 1, :], dz))
                elif var == "T":
                    x = np.abs(steps(A[..., 2, :], dz))
                else:
                    x = -steps(A[..., 2, :], dz)
                mk = mm[:, None, :] if mem else mm
                pk = np.max(np.where(np.broadcast_to(mk, x.shape), x, -np.inf), axis=-1).ravel()
                pk = pk[np.isfinite(pk)]
                row.append([round(float(pk.mean()), 3), round(float(np.quantile(pk, .95)), 3)])
            PK["%s %d m" % (var, dz)] = {"balloons": row[0], "on": row[1], "off": row[2],
                                          "on/balloons": [round(row[1][0] / row[0][0], 3), round(row[1][1] / row[0][1], 3)]}
    ri = {"balloons": round(ri_share(OB[:, 0], OB[:, 1], OB[:, 2], MK), 4),
          "on": round(ri_share(ON[:, :, 0], ON[:, :, 1], ON[:, :, 2], m3), 4),
          "off": round(ri_share(OF[:, :, 0], OF[:, :, 1], OF[:, :, 2], m3), 4)}
    p_rms = float(np.sqrt(np.mean(np.concatenate(p_rel) ** 2)))
    r1 = default_none and chk().equals(r0)
    pt_rc = None
    if not a.no_pytest:
        pt_rc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                "tests/test_v3_s1186_strat_detail.py"], cwd=ROOT).returncode
        r1 &= pt_rc == 0
    ok = {"R1": bool(r1), "R2": bool(r2 < 1e-6), "R3": bool(r3_ok), "R4": bool(r4_ok),
          "R5": bool(steep_bad == 0), "R6": bool(p_rms < .003), "kill": bool(kill)}
    res.update(n_balloons=int(len(idx)), n_members=N_MEM, R2_max=r2, R3=R3, R4=R4, total_steps_on_off=TOT, peaks_mean_p95=PK, ri_share=ri,
               R5_bad_cells=steep_bad, R5_cells=steep_n, R6_p34_rms=p_rms, pytest_rc=pt_rc, ok=ok,
               seconds=round(time.time() - t0))
    verdict = "PASS" if all(v for k, v in ok.items() if k != "kill") and not kill else "FAIL"
    res["verdict"] = verdict
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    os.replace(tmp, a.out)
    print(json.dumps({k: res[k] for k in ("R3", "R4", "peaks_mean_p95", "ri_share", "R2_max", "R5_bad_cells", "R6_p34_rms", "ok")}, indent=1))
    print("VERDICT s1186 %s" % verdict)


if __name__ == "__main__":
    main()
