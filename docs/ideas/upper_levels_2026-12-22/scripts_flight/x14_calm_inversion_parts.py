"""Why do members promise 'calm and strong inversion' too seldom even after x10? Single parts by belt, and by how likely the members call the inversion. 2019-21, look only, no rule. Arguments as x10."""
import sys, os, io, contextlib
F_ = os.path.dirname(os.path.abspath(__file__)); assert sys.argv[1] == "b5"
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(F_, "x10_ground_link_pairing.py"), encoding="utf8").read())
wy_, ty_ = gfeats(Y); wm, tm = gfeats(X0); wz, tz = gfeats(Z); ok_ = np.isfinite(wy_[:, 0]) & np.isfinite(ty_[:, 0]); ye = np.isfinite(Y[:, 0, 0])
f3 = lambda *a: " / ".join(f"{x:.3f}" for x in a)
for b in range(3):
    m = ok_ & (bel == b); print(f"belt {b} cases {m.sum()}")
    for t in (1, 2, 3): print(f"  10 m speed < {t}: balloons / members", f3((wy_[m, 0] < t).mean(), (wm[m, :, 0] < t).mean()))
    for t in (0, 2, 4, 6): print(f"  T rise 10-300 > {t}: balloons / before / after", f3((ty_[m, 0] > t).mean(), (tm[m, :, 0] > t).mean(), (tz[m, :, 0] > t).mean()))
    print("  both (<2, >2): balloons / before / after / most a pairing could give", f3(((wy_[m, 0] < 2) & (ty_[m, 0] > 2)).mean(), ((wm[m, :, 0] < 2) & (tm[m, :, 0] > 2)).mean(), ((wz[m, :, 0] < 2) & (tz[m, :, 0] > 2)).mean(), np.minimum((wm[m, :, 0] < 2).mean(1), (tm[m, :, 0] > 2).mean(1)).mean()))
pm, pw = (tm[..., 0] > 2).mean(1), (wm[..., 0] < 2).mean(1)
for lo_, hi_q in ((0, .05), (.05, .3), (.3, .7), (.7, 1.01)):
    m = ok_ & (pm >= lo_) & (pm < hi_q); print(f"members' chance of rise > 2 K {lo_}-{hi_q}: cases {m.sum()} promised {pm[m].mean():.3f} seen {(ty_[m, 0] > 2).mean():.3f}")
for lo_, hi_q in ((0, .05), (.05, .15), (.15, .3), (.3, 1.01)):
    m = ok_ & (pw >= lo_) & (pw < hi_q); print(f"members' chance of calm {lo_}-{hi_q}: cases {m.sum()} promised {pw[m].mean():.3f} seen {(wy_[m, 0] < 2).mean():.3f}")
sp_ = np.hypot(Y[:, 0, 0].astype(float), Y[:, 1, 0].astype(float))[ok_]; print("balloon 10 m speed exactly 0:", f"{(sp_ < .05).mean():.3f}", "speed quantiles 5/10/25/50", np.round(np.quantile(sp_, [.05, .1, .25, .5]), 2), "members", np.round(np.quantile(wm[ok_][..., 0], [.05, .1, .25, .5]), 2))
