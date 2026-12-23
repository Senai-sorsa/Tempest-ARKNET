"""Is 80 patterns the edge of the grid? ERA5 2019-21 and b5 (2019-21) only, no DEV look. Usage: python more_patterns.py <scratch>"""
from flow import *
w_ = np.nan_to_num(window(anom(), 5, 9)); x = sel_fields(w_, FN[:3]); U, _ = eof(x, 200); y = target(); _, _, E0, _ = fit_maps(y, [])
for k in (80, 120, 160, 200):
    z = std_(x @ U[:, :k]); P, _, E, L = fit_maps(y, [z]); st, g = pick_strength(P, z)
    print(k, "ERA5 rule cells %+.3f" % np.mean([100 * (E[[vi * 7 + i for i in LYR[l]]].sum() / E0[[vi * 7 + i for i in LYR[l]]].sum() - 1) for vi in (0, 2) for l in ("400-200", "100")]), "b5 gain", {f"{a} {b}": round(float(q), 2) for (a, b), q in g.items()}, flush=True)
