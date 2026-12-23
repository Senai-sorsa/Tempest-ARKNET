"""MF retrain judge (FINAL_VARIANT_TEST_PLAN §4, 2026-12-11): checkpoint NEW vs BASE on DEV 2022 rows of the real Mode F
(HRES store, ERA5 truth). Gaussian CRPS % per lead band x var x height band, 95 % day-block CI (1000 draws). Read-only, CPU.
House rule (set before, = the DP6 judge): PASS if >= 8/16 cells at 8-10 d better with CI < 0, no lead x cell > 0.5 % worse
with CI > 0, and RH 12-18 km at 0-2 d <= +0.3 %.
Each net is scored on its own rows file. With two row files (e.g. the shipped legacy-RH net vs a fix_rh net) the rows must be the
same records (u, v, T fc and obs equal); RH is then not comparable (another truth) and the rule is read on u, v, T only (12 cells,
>= 6/12 at 8-10 d).
  python mfr_judge.py <base.pt> <base rows.npz> <new.pt> <new rows.npz>"""
import sys
import numpy as np
sys.path.insert(0, ".")
import torch
from tempest.forecast import modeF_global as mg
from tempest.profiles.to_heights import HEIGHTS, PROFILE

DEV = 2022
LEADS = {"0-2 d": (0, 48), "2-5 d": (49, 120), "5-8 d": (121, 192), "8-10 d": (193, 240)}
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)


def load(path):
    z = np.load(path); k = z["year"] == DEV
    assert not np.isin(z["year"][k], [2024, 2025, 2026]).any()
    return {q: z[q][k] for q in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro", "year")}


def crps(ckp, r):
    ck = torch.load(ckp, map_location="cpu", weights_only=False)
    assert not ck.get("clim") and not ck.get("lag") and not ck.get("engression"), "plain / conv Gaussian nets only"
    X = mg.lag_inputs(r, False, None, ck.get("lead_basis", ()))
    m, sd = mg.predict(ck, X)
    return mg.crps_gauss(m, sd, (r["obs"] - r["fc"]).astype(np.float64))


def main(bp, br, nb, nr):
    rb = load(br); rn = rb if nr == br else load(nr)
    same = nr == br
    if not same:   # same records: u, v, T columns equal (fix_rh changes RH only)
        c = slice(0, 3 * NH)
        assert len(rb["fc"]) == len(rn["fc"]) and np.array_equal(rb["valid"], rn["valid"]) and np.allclose(rb["fc"][:, c], rn["fc"][:, c]) \
            and np.allclose(rb["obs"][:, c], rn["obs"][:, c]), "row files are not the same records"
    cb, cn = crps(bp, rb), crps(nb, rn)
    day = rb["valid"].astype("datetime64[D]").astype(np.int64); ud, inv = np.unique(day, return_inverse=True)
    B = np.random.default_rng(0).integers(0, len(ud), (1000, len(ud)))
    vars_ = PROFILE if same else [v for v in PROFILE if v != "RH"]
    win, bad, rh = 0, 0, 0.0
    for L, (lo, hi) in LEADS.items():
        j = (rb["lead_h"] >= lo) & (rb["lead_h"] <= hi); row = []
        for v in vars_:
            vi = PROFILE.index(v)
            for b, (zl, zh) in BANDS.items():
                cc = vi * NH + np.where((H >= zl) & (H < zh))[0]
                a, g = cn[j][:, cc].mean(1), cb[j][:, cc].mean(1)
                sa, sg = np.bincount(inv[j], a, len(ud)), np.bincount(inv[j], g, len(ud))
                bs = 100 * (sa[B].sum(1) / sg[B].sum(1) - 1); lo_, hi_ = np.percentile(bs, [2.5, 97.5]); e = 100 * (a.sum() / g.sum() - 1)
                win += L == "8-10 d" and hi_ < 0; bad += e > 0.5 and lo_ > 0
                if L == "0-2 d" and v == "RH" and b == "12-18":
                    rh = e
                row.append(f"{v}{b} {e:+.1f}[{lo_:+.1f},{hi_:+.1f}]")
        print(f"{L:6s} new vs base CRPS %: " + "  ".join(row), flush=True)
    need = 8 if same else 6
    ok = win >= need and bad == 0 and rh <= 0.3
    print(f"n rows {len(cb):,} (DEV {DEV}); 8-10 d better (CI < 0): {win}/{4 * len(vars_)}; > 0.5 % worse (CI > 0): {bad}; "
          f"RH12-18 0-2 d {rh:+.2f} %{'' if same else ' (RH not compared)'}  RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main(*sys.argv[1:5])   # self-check: base = new (same .pt and rows) must print +0.0 in every cell, 0 wins, 0 bad
