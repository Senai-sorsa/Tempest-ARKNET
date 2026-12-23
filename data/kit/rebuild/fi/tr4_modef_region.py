"""TR4 (final investigation, 2026-12-12): does the Mode F block C pick hold in each region? Read-only, CPU, memory-light.
Rows: DEV 2022 of the real Mode F rows (HRES store, ERA5 truth), memory-mapped (members stored uncompressed), scored in chunks.
Nets (Gaussian, moment-matched 2-seed ensembles as in mf_seed_ens.py: mu = mean mu_i, sd^2 = mean sd_i^2 + var mu_i):
  REC  = mf2r_rec_s0 + s1 (the block C pick, 0nt)        on mfg_rows_p300_fixrh
  PLN  = mf2g_plain_s0 + s1 (retrained plain net)        on mfg_rows_p300_fixrh
  SHIP = v4p300_do01 (shipped, single net)               on mfg_rows_p300 (legacy RH: u, v, T compared only)
Comparisons: A = REC vs PLN (u, v, T, RH); B = REC vs SHIP (u, v, T).
Regions: |lat| <= 23.5 trop, 23.5-60 Nmid / Smid, > 60 polar; plus 'high' = orography > 1000 m (overlaps the others).
Cell = lead band x var x height band (as mfr_judge.py); e = CRPS % change, 95 % day-block CI (1000 draws) within the region.
RULE (set before running): a region TRANSFERS for a comparison if no cell is > 0.5 % worse with CI > 0 and its mean e over all
cells is <= 0. TR4 PASS if every region transfers in A and in B. A region is flagged LOCAL-COST if its mean e > 0 while the
pooled mean e < 0, or it has >= 3 cells worse with CI > 0.
  python tr4_modef_region.py [selfcheck]"""
import sys, zipfile
import numpy as np
sys.path.insert(0, ".")
import torch
from tempest.forecast import modeF_global as mg
from tempest.profiles.to_heights import HEIGHTS, PROFILE

DEV, CH = 2022, 60_000
M = "results/MF_global/"
FIX, LEG = "data/train/mfg_rows_p300_fixrh.npz", "data/train/mfg_rows_p300.npz"
LEADS = {"0-2 d": (0, 48), "2-5 d": (49, 120), "5-8 d": (121, 192), "8-10 d": (193, 240)}
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)
CELLS = [(v, b) for v in PROFILE for b in BANDS]   # per-row band means, one column each


def mm(path, name):
    """Memory-map one uncompressed .npy member of an .npz."""
    info = zipfile.ZipFile(path).getinfo(name + ".npy")
    assert info.compress_type == 0, f"{name} is compressed"
    with open(path, "rb") as f:
        f.seek(info.header_offset); h = f.read(30)
        f.seek(info.header_offset + 30 + int.from_bytes(h[26:28], "little") + int.from_bytes(h[28:30], "little"))
        ver = np.lib.format.read_magic(f)
        shape, fo, dt = (np.lib.format.read_array_header_1_0 if ver == (1, 0) else np.lib.format.read_array_header_2_0)(f)
        off = f.tell()
    return np.memmap(path, dt, "r", off, shape, "F" if fo else "C")


def rows(path):
    y = mm(path, "year"); k = np.where(np.asarray(y) == DEV)[0]
    assert len(k) and not np.isin(np.asarray(y)[k], [2024, 2025, 2026]).any()
    sl = slice(k[0], k[-1] + 1); assert len(k) == k[-1] - k[0] + 1, "DEV rows not contiguous"
    return {q: mm(path, q)[sl] for q in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro")}


def ck(name):
    c = torch.load(M + name + ".pt", map_location="cpu", weights_only=False)
    assert not c.get("clim") and not c.get("lag") and not c.get("engression"), "plain / conv Gaussian nets only"
    return c


def band_crps(cks, r):
    """(n, len(CELLS)) per-row band-mean CRPS of the moment-matched ensemble of cks, chunked."""
    n = len(r["lat"]); out = np.empty((n, len(CELLS)), np.float64)
    cols = [PROFILE.index(v) * NH + np.where((H >= BANDS[b][0]) & (H < BANDS[b][1]))[0] for v, b in CELLS]
    for i in range(0, n, CH):
        s = slice(i, min(i + CH, n)); rc = {q: np.asarray(r[q][s]) for q in r}
        X = mg.lag_inputs(rc, False, None, cks[0].get("lead_basis") or ())
        ms, ss = zip(*(mg.predict(c, X) for c in cks)); ms, ss = np.stack(ms), np.stack(ss)
        mu, sd = ms.mean(0), np.sqrt((ss.astype(np.float64) ** 2).mean(0) + ms.var(0))
        c = mg.crps_gauss(mu.astype(np.float64), sd, (rc["obs"] - rc["fc"]).astype(np.float64))
        out[s] = np.stack([c[:, cc].mean(1) for cc in cols], 1)
    return out


def regions(r):
    lat, oro = np.asarray(r["lat"]), np.asarray(r["oro"]); a = np.abs(lat)
    return {"trop": a <= 23.5, "Nmid": (a > 23.5) & (a <= 60) & (lat > 0), "Smid": (a > 23.5) & (a <= 60) & (lat < 0),
            "polar": a > 60, "high": oro > 1000, "ALL": np.ones(len(lat), bool)}


def compare(tag, cn, cb, r, vars_):
    lead, day = np.asarray(r["lead_h"]), np.asarray(r["valid"]).astype("datetime64[D]").astype(np.int64)
    ud, inv = np.unique(day, return_inverse=True); B = np.random.default_rng(0).integers(0, len(ud), (1000, len(ud)))
    res, pooled = {}, None
    for R, m in regions(r).items():
        es, bad, lines = [], 0, []
        for L, (lo, hi) in LEADS.items():
            j = m & (lead >= lo) & (lead <= hi); row = []
            for ci, (v, b) in enumerate(CELLS):
                if v not in vars_:
                    continue
                sa, sg = np.bincount(inv[j], cn[j, ci], len(ud)), np.bincount(inv[j], cb[j, ci], len(ud))
                bs = 100 * (sa[B].sum(1) / sg[B].sum(1) - 1); lo_, hi_ = np.percentile(bs, [2.5, 97.5])
                e = 100 * (sa.sum() / sg.sum() - 1); es.append(e); bad += e > 0.5 and lo_ > 0
                row.append(f"{v}{b} {e:+.1f}[{lo_:+.1f},{hi_:+.1f}]")
            lines.append(f"    {L:6s} " + "  ".join(row))
        me = float(np.mean(es)); res[R] = (me, bad)
        pooled = me if R == "ALL" else pooled
        print(f"[{tag}] {R:5s} n={int(m.sum()):,}  mean e {me:+.2f} %  cells > 0.5 % worse (CI > 0): {bad}", flush=True)
        print("\n".join(lines), flush=True)
    ok = all(me <= 0 and bad == 0 for R, (me, bad) in res.items() if R != "ALL")
    loc = [R for R, (me, bad) in res.items() if R != "ALL" and ((me > 0 and pooled < 0) or bad >= 3)]
    print(f"[{tag}] TRANSFER {'PASS' if ok else 'FAIL'}; LOCAL-COST regions: {loc or 'none'}", flush=True)
    return ok


def selfcheck():
    r = rows(FIX); r = {q: r[q][:2000] for q in r}
    z = np.load(FIX); k = np.where(z["year"] == DEV)[0][:2000]
    assert np.array_equal(np.asarray(r["fc"]), z["fc"][k]) and np.array_equal(np.asarray(r["valid"]), z["valid"][k]), "mmap != np.load"
    c0 = ck("mf2r_rec_s0"); one = band_crps([c0], r)
    X = mg.lag_inputs({q: np.asarray(r[q]) for q in r}, False, None, ()); m, sd = mg.predict(c0, X)
    ref = mg.crps_gauss(m, sd, (np.asarray(r["obs"]) - np.asarray(r["fc"])).astype(np.float64))
    assert np.allclose(one[:, 0], ref[:, np.where(H < 1000)[0]].mean(1)), "chunked band CRPS != judge CRPS"
    two = band_crps([c0, c0], r); assert np.allclose(one, two), "ensemble of one net twice != the net"
    print("selfcheck ok", flush=True)


def main():
    selfcheck()
    if sys.argv[1:2] == ["selfcheck"]:
        return
    rf, rl = rows(FIX), rows(LEG)
    c = slice(0, 3 * NH)
    assert len(rf["fc"]) == len(rl["fc"]) and np.array_equal(np.asarray(rf["valid"]), np.asarray(rl["valid"]))
    for i in range(0, len(rf["fc"]), CH):   # same records: u, v, T equal
        s = slice(i, i + CH); assert np.allclose(rf["fc"][s, c], rl["fc"][s, c]) and np.allclose(rf["obs"][s, c], rl["obs"][s, c])
    rec = band_crps([ck("mf2r_rec_s0"), ck("mf2r_rec_s1")], rf); print("REC scored", flush=True)
    pln = band_crps([ck("mf2g_plain_s0"), ck("mf2g_plain_s1")], rf); print("PLN scored", flush=True)
    shp = band_crps([ck("v4p300_do01")], rl); print("SHIP scored", flush=True)
    a = compare("A REC vs PLN", rec, pln, rf, PROFILE)
    b = compare("B REC vs SHIP", rec, shp, rf, [v for v in PROFILE if v != "RH"])
    print(f"TR4 {'PASS' if a and b else 'FAIL'} (A {'PASS' if a else 'FAIL'}, B {'PASS' if b else 'FAIL'}); DEV {DEV} rows only")


if __name__ == "__main__":
    main()
