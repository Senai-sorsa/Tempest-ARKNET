"""0kw (2026-12-10): shipped-default bit-for-bit check of the regional API (tempest_arknet.monte_carlo) between a reference code tree
and the working tree. Read-only; run from the repo root (model/asset paths). Two steps:
  dump:    PYTHONPATH=<tree> python c4_default_bitcheck.py dump out.npz
  compare: python c4_default_bitcheck.py compare new.npz ref.npz
The reference tree = `git archive <commit>` extracted elsewhere, with tempest_weather/assets* copied in (untracked data).
PASS = every (run, alt_m) row and column of the reference output is bit-identical in the new output; new rows/columns
(e.g. the 30 km default top, w_sd) are reported as additions."""
import sys
import numpy as np
import pandas as pd

SITES = [("westtx", 31.024, -103.6616, 900.0), ("denver", 39.0, -104.8, 1650.0)]
WHEN = ("2021-07-15 12:00", "2022-01-20 00:00")                        # DEV/fit years only, no 2024-26


def dump(path):
    from tempest_arknet import api
    out = {}
    for nm, la, lo, el in SITES:
        for w in WHEN:
            r = api.monte_carlo(api.LaunchSite(nm, la, lo, el), pd.Timestamp(w, tz="UTC"), n=32, seed=3)
            num = r.runs.select_dtypes("number")
            out[f"{nm}_{w[:4]}"] = num.to_numpy(float)
            out[f"{nm}_{w[:4]}_cols"] = np.frombuffer(",".join(num.columns).encode(), np.uint8)
    np.savez(path, **out)
    print("code from", api.__file__, "saved", len(out) // 2, "outputs")


def compare(new, ref):
    a, b = np.load(new), np.load(ref)
    bad = 0
    for k in sorted(f for f in b.files if not f.endswith("_cols")):
        A = pd.DataFrame(a[k], columns=bytes(a[k + "_cols"]).decode().split(","))
        B = pd.DataFrame(b[k], columns=bytes(b[k + "_cols"]).decode().split(","))
        m = B.merge(A, on=["run", "alt_m"], suffixes=("_o", "_n"))
        cols = [c for c in B.columns if c not in ("run", "alt_m")]
        miss = [c for c in cols if c not in A.columns]
        diff = [c for c in cols if c in A.columns and not np.array_equal(m[c + "_o"], m[c + "_n"], equal_nan=True)]
        ok = len(m) == len(B) and not miss and not diff
        bad += not ok
        print(f"{k}: ref rows {len(B)} matched {len(m)}; differing cols {diff or 'none'}; missing {miss or 'none'}; "
              f"added cols {[c for c in A.columns if c not in B.columns] or 'none'}; rows {len(B)} -> {len(A)}  {'OK' if ok else 'DIFF'}")
    print("PASS" if bad == 0 else f"FAIL ({bad} outputs differ)")


def selfcheck():
    df = pd.DataFrame(dict(run=[0, 0], alt_m=[0.0, 250.0], u=[1.0, np.nan]))
    m = df.merge(df.assign(u=[1.0, np.nan]), on=["run", "alt_m"], suffixes=("_o", "_n"))
    assert np.array_equal(m.u_o, m.u_n, equal_nan=True)


if __name__ == "__main__":
    selfcheck()
    {"dump": lambda: dump(sys.argv[2]), "compare": lambda: compare(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
