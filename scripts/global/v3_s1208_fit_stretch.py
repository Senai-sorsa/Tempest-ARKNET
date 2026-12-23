"""V3 s1.208 fit: one c and g0 for both belts poleward of 23.5 deg, on ALL 2019-21 cases (b5), with the members after the
s1.207 pairing as x10 builds them, grid and score as x15_inversion_stretch.py with ONE=1 (CRPS of the 10-300 m rise).
  python scripts/global/v3_s1208_fit_stretch.py OUT.json      (never overwrites; 2022-23 is not read: x15 asserts b5)
Inputs (copies of the peer's x10 inputs): data/kit/v3/s1208/bank3.npz, data/kit/v3/s1208/b5_recipe.npz."""
import os, sys, io, json, contextlib
out = sys.argv[1]; assert not os.path.exists(out), f"{out} exists (never overwrite)"
D = os.path.join(os.getcwd(), "docs", "ideas", "upper_levels_2026-12-22", "scripts_flight"); W = "data/kit/v3/s1208/"
src = open(os.path.join(D, "x15_inversion_stretch.py"), encoding="utf8").read()
cut = src.index("T2 = Tm.copy()"); loop = "for h_ in (0, 1):"; assert src.count(loop) == 1 and src.count("print(\"form\", FORM)") == 1
src = src[:cut].replace(loop, "for h_ in (-1,):")   # half is 0 or 1, so half != -1 = every case: one fit on all 2019-21
os.environ["ONE"] = "1"
sys.argv = [os.path.join(D, "x15_inversion_stretch.py"), "b5", W + "bank3.npz", W + "b5_recipe.npz", "k15f", ".25", ".75", "0"]
g = {"__file__": sys.argv[0], "__name__": "__x15__"}
exec(compile(src, sys.argv[0], "exec"), g)
res = dict(id="s1.208", c=round(float(g["c_"]), 3), g0=round(float(g["g0"]), 3), fit_gain_pct=round(float(100 * (g["s_"] / g["crps"](g["gm"][g["fit"]], g["gy"][g["fit"]]).mean() - 1)), 3),
           cases=int(g["fit"].sum()), data="b5 2019-21, members after the s1.207 pairing (x10, form B)")
print("s1.208 fit:", json.dumps(res), flush=True)
with open(out + ".tmp", "w", encoding="utf8") as f:
    json.dump(res, f, indent=1)
os.replace(out + ".tmp", out)
