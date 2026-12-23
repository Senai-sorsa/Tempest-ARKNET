"""Save the learned T noise shape of a7_shape_rocket.py (arm KC) for row s1.179. Usage: a9_save_shape.py <out.npz>. Draw: T = mean + curve (s1.177) + F1a sd * (eps @ chol[cell].T), then no layer steeper than 9.8 K/km.
cell = digitize(|lat|, [25, 50]) * 2 + winter; winter = Nov-Apr north, May-Oct south (month shifted by 6 for lat < 0). It replaces corr_eps AND the sd factor of s1.177 (chol already holds the spread)."""
from a5_learned_shape import *
s = load("saber", 2016, 2021); _, m, sd = predict(s); y = ok(s["y"]); c = cell(s["lat"], s["month"].astype(int)); r = (y - m[:, 0] - CR) / sd[:, 0]
for q in range(6):
    r[c == q] -= np.nanmean(r[c == q], 0)
KG = cov(r); LC = np.stack([chol(.8 * cov(r[c == q]) + .2 * KG) for q in range(6)])
np.savez(sys.argv[1], z_m=ZO, chol=LC, curve=CR, lat_edges=[25, 50]); print("rows per cell", np.bincount(c)); print("sd factor per cell (rows) and level 36..76 step 8"); print(np.sqrt((LC ** 2).sum(2))[:, ::4].round(2))
