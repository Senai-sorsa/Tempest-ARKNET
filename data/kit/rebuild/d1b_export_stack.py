"""D1b (2026-12-10): export the final stack's post-step parameters for the opt-in runtime (tempest/output/stack_atmosphere.py).
RV1 V3 k per height for u and v, and the CM1c joint weight w, fit exactly as cm1c_profile.arm / fit_w do (B5 2021 cases only,
<= 2021). Check: the exported k reproduce cm1c_profile.arm's DEV ensemble bit for bit. Writes models/global/bundle_v3_gx22k/stack.json
(never overwritten). Read-only on data, CPU.   PYTHONPATH=. python -u data/kit/rebuild/d1b_export_stack.py [model [bundle_dir [ztrop.npz]]]"""
import hashlib, json, os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rv1_vshrink as R1
import cm1c_profile as CP
from tempest.profiles.to_heights import HEIGHTS

MODEL = sys.argv[1] if len(sys.argv) > 1 else "gx22k_tfade3_s100"
PT = f"models/rebuild/{MODEL}.pt"
BUNDLE = sys.argv[2] if len(sys.argv) > 2 else "bundle_v3_gx22k"   # opt-in (0oh): bundle dir name under models/global
ZTROP = sys.argv[3] if len(sys.argv) > 3 else None                   # opt-in (0oh): ztrop table the model was trained / benched with
DST = os.path.join(ROOT, "models", "global", BUNDLE, "stack.json")


def main():
    if os.path.exists(DST):
        raise SystemExit(f"{DST} exists: never overwritten")
    K = CP.K
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy(); assert fr.any() and (cb.year[fr] <= 2021).all()
    zb, zc = np.load(K + f"b5_{MODEL}.npz"), np.load(K + "b5_clim.npz")
    kp = {}
    for v in "uv":   # as cm1c_profile.arm
        Xb, Cb, yb = zb[v][fr].astype(float), zc[v][fr].astype(float), np.load(K + "b5_truth.npz")[v][fr].astype(float)
        cmb = np.nanmean(Cb, 1); cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1))
        kp[v] = np.ones(len(HEIGHTS))
        for b in R1.BANDS:
            cols = R1.band_mask(b); kp[v][cols] = R1.fit_k(Xb, cmb, yb, cols)
    c, _, _, cl = RB.load()
    X, tB, nfit = CP.arm(MODEL, c, cl)
    w = CP.fit_w(tB, True)
    assert len({w[v] for v in CP.V}) == 1, w
    m = RB.load_model(MODEL, c)
    for v in "uv":   # the exported k must give arm()'s DEV ensemble exactly
        Xd = m[v].astype(float); cmd = np.nanmean(cl[v], 1); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
        assert np.array_equal(R1.shrink(Xd, cmd, kp[v]), X[v], equal_nan=True), v
    sha = hashlib.sha256(open(PT, "rb").read()).hexdigest()[:16]
    if ZTROP:
        assert os.path.exists(os.path.join(ROOT, ZTROP)), ZTROP
    cfg = dict(note=f"D1b final stack: {MODEL} generator (raw, no spread cal / clim blend) + RV1 V3 + CM1c; fit on B5 2021 cases",
               base_bundle="models/global/bundle_v3", pt=PT, pt_sha256_16=sha, ix_fill0=True, members=int(m["u"].shape[1]),
               n_draw=199, k={v: kp[v].round(4).tolist() for v in "uv"}, w=float(w["u"]), min_launches=10, fit_cases=nfit,
               heights_m=np.asarray(HEIGHTS, float).tolist())
    if ZTROP:
        cfg["ztrop"] = ZTROP
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    json.dump(cfg, open(DST, "w"), indent=1)
    print(f"wrote {DST}: w {cfg['w']:.2f}, k_u bands {sorted(set(cfg['k']['u']))}, k_v bands {sorted(set(cfg['k']['v']))}, pt {sha}")


if __name__ == "__main__":
    main()
