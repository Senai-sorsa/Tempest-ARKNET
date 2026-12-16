"""0ot (2026-12-15): models/global/modeF_v2_full = modeF_v2_rep (copied, untouched) + the 0if Mode F layer tables, as evaluated
(data/kit/rebuild/stack_modef.py, CMP arm V2; check data/kit/v3/mf_layer_port_check_0ot.log):
  s150            u, v <= 150 m speed ratio median(|obs|) / median(|ERA5|), balloon_pairs 2016-2021 (1 above 150 m)
  t10e_c, t10e_d  BR10e form A T-only (rk2/br10e_params.npz A_Tonly_c / _d)
  manifest gx1    {"a_day": 8, "b_day": 14}: GX1 router to station launches, served only with sample(clim=...)
Never overwrites: refuses if the target exists. python -I scripts/global/build_modeF_v2_full.py ROOT"""
import json, os, shutil, sys
R = sys.argv[1]; os.chdir(R)
sys.path[:0] = [R]
import numpy as np
from tempest.profiles.to_heights import HEIGHTS, PROFILE

SRC, DST = "models/global/modeF_v2_rep", "models/global/modeF_v2_full"
H = np.asarray(HEIGHTS, float); nh = len(H)


def s150():   # as data/kit/rebuild/stack_modef.s150
    z = np.load("data/train/balloon_pairs.npz"); yr = z["time"].astype("datetime64[Y]").astype(int) + 1970
    i = np.flatnonzero((yr >= 2016) & (yr <= 2021)); iu, iv = PROFILE.index("u"), PROFILE.index("v")
    so = np.hypot(z["obs"][i, iu], z["obs"][i, iv]); se = np.hypot(z["era"][i, iu], z["era"][i, iv]); ok = np.isfinite(so) & np.isfinite(se)
    s = np.array([np.median(so[ok[:, k], k]) / np.median(se[ok[:, k], k]) for k in range(nh)])
    return np.where(H <= 150, s, 1.0)


def main():
    if os.path.exists(DST):
        raise SystemExit(f"{DST} exists: never overwritten")
    pz = np.load("data/kit/rebuild/rk2/br10e_params.npz"); assert np.allclose(pz["heights"], H)
    s = s150(); assert np.isfinite(s).all() and (s[H > 150] == 1).all()
    shutil.copytree(SRC, DST)
    with np.load(os.path.join(SRC, "tables.npz")) as t:
        tab = {k: t[k] for k in t.files}
    assert "rep_bias" in tab and "rep_sd" in tab
    tab.update(s150=s, t10e_c=np.asarray(pz["A_Tonly_c"], float), t10e_d=np.asarray(pz["A_Tonly_d"], float))
    np.savez(os.path.join(DST, "tables.npz"), **tab)
    m = json.load(open(os.path.join(SRC, "manifest.json")))
    m["version"] = "modeF_v2_full"
    m["gx1"] = {"a_day": 8, "b_day": 14}
    m["layers"] = ("0ot 2026-12-15: s150 (balloon_pairs 2016-2021) + T10e (br10e_params A_Tonly, fit D28 2021) on mu / sd as "
                   "stack_modef.build; GX1 router to station launches with sample(clim=...) only (8-14 d ramp). DEV 2023: "
                   "s150 + T10e vs modeF_v2_rep no cell worse (CI), full stack T 240 h -3.5 %* (mf_layer_port_check_0ot.log)")
    json.dump(m, open(os.path.join(DST, "manifest.json"), "w"), indent=1)
    print(f"wrote {DST}: tables {sorted(tab)}; s150 at <= 150 m {np.round(s[H <= 150], 4).tolist()}")


if __name__ == "__main__":
    main()
