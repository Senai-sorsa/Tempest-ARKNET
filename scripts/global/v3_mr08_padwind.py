"""mr.08 (B10): wind follows the pad height (api.PAD_WIND_SHIFT) against today's wind, on balloon sites far off the grid's ground height and on
flat sites, 2019-21, same random numbers.
Rule (V3_SPRINT_PLAN.md 2.12.10, approved by the user 2026-12-24): sites 500 m or more off: wind-speed CRPS 1.5-5 km better, 95 % range clear
of 0; flat sites (within 50 m) at most 1 % worse in any cell (0-1.5 and 1.5-5 km).
Note: the shift is zero up to 1.5 km by design, so the 0-1.5 km cell is shown but cannot decide. The b5 set has one site 500 m off, so the sites are drawn from
data/igra_heights (locked places left out). usage: python scripts/global/v3_mr08_padwind.py --years 2019 2021 --out <new.json> [--smoke]"""
import argparse, time

import numpy as np
import pandas as pd

import v3_served as S

WB = {"0-1.5 km": (0, 1500), "1.5-5 km": (1500.01, 5000)}


def sites(H, y0, y1, k_off, k_flat, per):
    """-> cases with the group ('off' or 'flat') and the truth {u, v: (n, 44)}"""
    from tempest.geo.statics import statics
    got = {"off": 0, "flat": 0}; want = {"off": k_off, "flat": k_flat}; rows, Y = [], {"u": [], "v": []}; rng = np.random.default_rng(8)
    for sid, la, lo, el, z in S.balloon_files():
        dz = el - float(statics([la], [lo])["oro_m"][0]); g = "off" if abs(dz) >= 500 else "flat" if abs(dz) <= 50 else None
        if g is None or got[g] >= want[g]:
            continue
        t = z["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; j = [int(np.argmin(np.abs(z["heights"] - h))) for h in H]; k = np.flatnonzero((yr >= y0) & (yr <= y1))
        if np.abs(z["heights"][j] - H).max() > 1:
            raise SystemExit(f"{sid}: balloon heights are not the model's")
        if len(k) < per:
            continue
        w = {v: np.where(z[v][k][:, j] < -9000, np.nan, z[v][k][:, j] / 10.) for v in "uv"}; full = np.flatnonzero(np.isfinite(w["u"][:, H <= 5000] + w["v"][:, H <= 5000]).mean(1) > .8)
        if len(full) < per:
            continue
        p = np.sort(rng.choice(full, per, replace=False)); got[g] += 1
        rows += [dict(station=sid, group=g, dz=dz, lat=la, lon=lo, elev=el, time_utc=str(pd.Timestamp(q))) for q in t[k][p]]
        for v in "uv":
            Y[v].append(w[v][p])
        if got == want:
            break
    return pd.DataFrame(rows), {v: np.concatenate(q) for v, q in Y.items()}, got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    import earthgram_global as EG
    import tempest_arknet.api as A
    from tempest.output.global_atmosphere import GlobalAtmosphere
    H = np.asarray(EG.heights(), float); c, y, got = sites(H, *a.years, *((3, 3, 8) if a.smoke else (40, 40, 36)))
    if min(got.values()) < (2 if a.smoke else 10):
        raise SystemExit(f"too few sites: {got}")
    print(f"sites {got}, {len(c)} balloons ({time.time() - t0:.0f} s)", flush=True); ga = GlobalAtmosphere(); model_dz = []

    def note(x, info):
        model_dz.append(info.get("dz_m") or 0.); return x
    x0 = S.draw(ga, c, change=note); x1 = S.draw(ga, c, change=lambda x, info: A._pad_wind(x, info.get("dz_m")))
    dz = np.array(model_dz); off = (np.abs(dz) >= 500) & (c.group == "off").to_numpy(); flat = (np.abs(dz) <= 50) & (c.group == "flat").to_numpy()
    if min(off.sum(), flat.sum()) == 0:
        raise SystemExit("the model's own ground height gives no site in one of the groups")
    s0, s1 = ({q: v for q, v in S.cells({k: x[k] for k in "uv"}, y, H, WB).items()} for x in (x0, x1)); st = c.station.to_numpy(str)
    r = {f"{g}: {m}": S.change(s0[m][k], s1[m][k], st[k]) for g, k in (("off", off), ("flat", flat)) for m in s0}
    for m, q in r.items():
        print(f"  {m:24s} {q[0]:+.3f} % ({q[1]:+.3f} .. {q[2]:+.3f})")
    b, up = r["off: speed 0-1.5 km"], r["off: speed 1.5-5 km"]; far = max(q[0] for m, q in r.items() if m.startswith("flat")); ok = up[2] < 0 and far <= 1
    S.finish(a.out, "mr.08", ok, f"sites 500 m off: wind speed 1.5-5 km {up[0]:+.2f} % ({up[1]:+.2f} .. {up[2]:+.2f}), 0-1.5 km {b[0]:+.2f} % (no shift there by design); "
             f"worst flat cell {far:+.3f} % (limit +1)", {f"crps {m}": q for m, q in r.items()}, a.smoke, t0, sites=dict(off=int(len(set(st[off]))), flat=int(len(set(st[flat])))), cases=len(c))


if __name__ == "__main__":
    main()
