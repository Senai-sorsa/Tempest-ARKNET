"""Rare winds at 36-64 km against rockets, same members as w9_fair.py (noisy inputs). For each of 9 cells (belt x season) the drawn 99 % and 99.8 % level of wind speed, 1 km shear and 5 km shear (all members and flights of the cell),
and how often a rocket goes beyond it (right: 1.0 / .2 %); cells pooled, by height band. Then per flight: largest speed and largest 1 km shear of the column, drawn / seen at 50, 90, 99 %. Diagnosis.
Usage as w9_fair.py."""
import os
HW = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(HW, "w9_fair.py"), encoding="utf8").read(); s = s[:s.index("def crps(x, y)")]; s = s[s.index("import sys"):]; exec(compile(s, "w9", "exec"))
arms = {"served": served, "five": five, "joint": joint}
import collections
def sp(x, dz): d_ = x[..., dz:] - x[..., :x.shape[-1] - dz] if dz else x; return np.hypot(d_[:, 0], d_[:, 1])
for lab, dz in (("speed", 0), ("shear 1 km", 1), ("shear 5 km", 5)):
    y = sp(yh, dz); H_ = hi[:nh - dz]
    for nm, x_ in arms.items():
        x = sp(x_, dz); o = collections.defaultdict(lambda: [0, 0, 0])
        for c in range(9):
            t = np.where(ce == c)[0]
            if len(t) < 100: continue
            q = np.quantile(x[t].reshape(-1, len(H_)), [.99, .998], 0)
            for zb, (a0, a1) in enumerate(((36, 40), (40, 52), (52, 65))):
                g_ = (H_ >= a0) & (H_ < a1); v = y[t][:, g_]; f_ = np.isfinite(v)
                for kk in ((zb, "all"), (zb, "%s" % ("<25", "25-50", ">50")[c // 3])): o[kk][0] += f_.sum(); o[kk][1] += (v > q[0][g_]).sum(); o[kk][2] += (v > q[1][g_]).sum()
        print(f"{lab:10s} {nm:6s} beyond drawn 99 / 99.8 %: " + " | ".join(f"{('36-40','40-52','52-64')[k_[0]]} {k_[1]} {100*v[1]/v[0]:.1f}/{100*v[2]/v[0]:.2f}" for k_, v in sorted(o.items(), key=lambda q_: (q_[0][0], q_[0][1] != "all", q_[0][1]))))
full = np.isfinite(yh).all(1)[:, :20].all(1); print("flights complete 36-55 km", full.sum())
for lab, dz in (("largest speed", 0), ("largest 1 km shear", 1)):
    y = sp(yh[full][..., :20], dz).max(-1)
    for nm, x_ in arms.items():
        x = sp(x_[full][..., :20], dz).max(-1); print(f"{lab} 36-55 km {nm}: drawn/seen 50/90/99 % " + " ".join(f"{np.quantile(x, q)/np.quantile(y, q):.2f}" for q in (.5, .9, .99)))
