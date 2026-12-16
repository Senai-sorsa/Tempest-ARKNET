"""Offline site-elevation variants on the full-179 model run (handover HANDOVER_2026-12-01_site_elevation.md §5).

    python scripts/global/site_elev_variants.py run V1 --years 2024     # shift, score into data/kit/site_elev/scores/V1_2024, summary
    python scripts/global/site_elev_variants.py summary V1_2024         # summary of an existing scoring (vs baseline_2024)

Variants are applied to data/kit/site_elev/global_model_full179.npz (first 100 of 199 draws, seed = case row, as cmd_model)
with dz = station elevation - grid ground per case. The shift is deterministic post-processing, so this equals the runtime
with elevation=station elev (checked in the closed loop). The baseline V0 is the run unshifted.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
WORK = os.path.join(ROOT, "data", "kit", "site_elev")
FULL = os.path.join(WORK, "global_model_full179.npz")
BIG = {"SPM00060018": "Tenerife", "REM00061980": "Reunion", "SFM00068592": "Durban", "USM00091285": "Hilo", "ASM00094610": "Perth", "AYM00089062": "Rothera"}

VARIANTS = {                                                      # name -> (method, kwargs) for tempest.output.site_shift
    "V0": None,
    "V1": ("fade1500", {}),
    "V2c": ("core", dict(shift_mode="const")),
    "V2p": ("core", dict(shift_mode="pbl")),
    "V3": ("reindex_all", dict(t_below="std", wind_below="hold")),
    "V3own": ("reindex_all", dict(t_below="own", wind_below="hold")),
    "V3log": ("reindex_all", dict(t_below="std", wind_below="log")),
    "V4": ("reindex", {}),                                         # hybrid: T / RH re-indexed, winds untouched
}


def shifted(name):
    """-> {u, v, T: (704, 100, 44)}, case ids, the full (704, 100, 179) after the variant."""
    from tempest.output import site_shift as ss
    z = np.load(FULL)
    x = z["x"].astype(np.float64)
    c = pd.read_csv(os.path.join(ROOT, "data", "kit", "global_cases.csv"))
    info = pd.read_csv(os.path.join(WORK, "global_model_full179_info.csv"))
    assert list(z["case"]) == c.case.tolist() == info.case.tolist()
    dz = (c.elev - info.ground_m).to_numpy()
    spec = VARIANTS[name]
    if spec is not None:
        meth, kw = spec
        for i in range(len(x)):
            if meth == "core":                                    # the regional const / pbl options (scoring only, never imported by tempest/)
                from tempest_weather import _core
                _core.site_shift(x[i], dz[i], **kw)
            else:
                ss.apply(x[i], dz[i], meth, **kw)
    assert np.isfinite(x).all(), f"{name}: non-finite values"
    names = [str(s) for s in z["names"]]
    H = [int(s[2:]) for s in names if s.startswith("u_")]
    out = {v: x[:, :, [names.index(f"{v}_{h}") for h in H]].astype(np.float32) for v in ("u", "v", "T")}
    return out, z["case"], x


def score(name, years):
    tag = f"{name}_{'_'.join(map(str, years)) if years else 'all'}"
    out, case, _ = shifted(name)
    f = os.path.join(WORK, "variants", f"{name}.npz")
    os.makedirs(os.path.dirname(f), exist_ok=True)
    np.savez_compressed(f, case=case, **out)
    od = os.path.join(WORK, "scores", tag)
    cmd = [sys.executable, "-W", "ignore", os.path.join(ROOT, "scripts", "global", "earthgram_global.py"), "score",
           "--model-file", f, "--outdir", od, "--percase"] + (["--years", *map(str, years)] if years else [])
    with open(od + ".log", "w") as fh:
        subprocess.run(cmd, check=True, stdout=fh, stderr=subprocess.STDOUT, cwd=ROOT)
    return tag


def summary(tag, base_tag=None):
    """Fixed-format block: variant - baseline per band (station-block bootstrap), big-dz stations, |dz| < 150 group, dz correlation, cov90."""
    from earthgram_global import boot
    years = tag.split("_", 1)[1]
    base_tag = base_tag or f"V0_{years}"
    S = os.path.join(WORK, "scores")
    pc, pb = (pd.read_csv(os.path.join(S, t, "percase.csv")) for t in (tag, base_tag))
    cs = pd.read_csv(os.path.join(S, tag, "cases.csv"))
    sc = pd.read_csv(os.path.join(S, tag, "scores.csv"))
    sb = pd.read_csv(os.path.join(S, base_tag, "scores.csv"))
    dzs = cs.groupby("station").dz_ground.median()
    m = pc[pc.source == "model"].merge(pb[pb.source == "model"], on=["case", "station", "var", "band"], suffixes=("", "_b"))
    rng = np.random.default_rng(2)
    lines = [f"### {tag} vs {base_tag}", "", "| var | band | Δ CRPS vs baseline [95 %] | verdict | Δ bias | cov90 (base→new) |", "|---|---|---|---|---|---|"]
    worse = []
    for (v, b), g in m.groupby(["var", "band"], sort=False):
        d, lo, hi = boot(g.crps - g.crps_b, g.station, rng)
        verdict = "better" if hi < 0 else "worse" if lo > 0 else "tie"
        if verdict == "worse":
            worse.append(f"{v} {b}")
        cn = sc[(sc["var"] == v) & (sc.band == b) & (sc.source == "model")].cov90.iloc[0]
        cb_ = sb[(sb["var"] == v) & (sb.band == b) & (sb.source == "model")].cov90.iloc[0]
        lines.append(f"| {v} | {b} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | {verdict} | {np.nanmean(g.bias - g.bias_b):+.2f} | {cb_:.3f}→{cn:.3f} |")
    lines.append(f"\nsignificantly worse cells: {worse or 'none'}")
    sm = lambda p, src: p[p.source == src].groupby("station").crps.mean()  # noqa: E731
    st = pd.DataFrame(dict(new=sm(pc, "model"), base=sm(pb, "model"), gram=sm(pc, "gram"), clim=sm(pc, "clim"), dz=dzs))
    lines += ["", "| station | dz_ground | base | new | GRAM | clim | T 0-1 bias base→new |", "|---|---|---|---|---|---|---|"]
    for s, nm in BIG.items():
        if s in st.index:
            r = st.loc[s]
            tb = lambda p: p[(p.station == s) & (p["var"] == "T") & (p.band == "0-1 km") & (p.source == "model")].bias.mean()  # noqa: E731
            lines.append(f"| {nm} | {r.dz:+.0f} | {r.base:.3f} | {r.new:.3f} | {r.gram:.3f} | {r.clim:.3f} | {tb(pb):+.2f}→{tb(pc):+.2f} |")
    small = st[st.dz.abs() < 150]
    lines.append(f"\n|dz| < 150 m group ({len(small)} stations): mean Δ = {(small.new - small.base).mean():+.4f}, max |Δ| = {(small.new - small.base).abs().max():.4f}")
    r0, r1 = np.corrcoef(st.dz, st.base - st.clim)[0, 1], np.corrcoef(st.dz, st.new - st.clim)[0, 1]
    lines.append(f"dz correlation of station-mean (model - clim): {r0:.2f} → {r1:.2f}")
    ov = lambda p: p[p.source == "model"].crps.mean()  # noqa: E731
    lines.append(f"overall model CRPS (mean over var x band x case): {ov(pb):.4f} → {ov(pc):.4f}; GRAM {pc[pc.source == 'gram'].crps.mean():.4f}; clim {pc[pc.source == 'clim'].crps.mean():.4f}")
    lines.append(f"stations beating GRAM: {(st.base < st.gram).sum()}→{(st.new < st.gram).sum()} of {len(st)}; beating clim: {(st.base < st.clim).sum()}→{(st.new < st.clim).sum()}")
    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(S, tag + "_summary.md"), "w", encoding="utf-8") as fh:
        fh.write(txt + "\n")
    return txt


def main():
    sys.stdout.reconfigure(encoding="utf-8")                      # the summary has Δ / →; the Windows console is cp1252
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "summary"))
    ap.add_argument("name")
    ap.add_argument("--years", type=int, nargs="*", default=None)
    a = ap.parse_args()
    if a.cmd == "run":
        if a.name != "V0" and not os.path.isdir(os.path.join(WORK, "scores", f"V0_{'_'.join(map(str, a.years)) if a.years else 'all'}")):
            score("V0", a.years)
        tag = score(a.name, a.years)
        if a.name != "V0":
            summary(tag)
    else:
        summary(a.name)


if __name__ == "__main__":
    main()
