"""CPU, prints only. Does the T re-ordering create unstable layers? Share of member layers steeper than 9.8 and 12 K/km, stack vs re-ordered,
Truth included. Usage: python reorder_stability.py a"""
import sys, io, contextlib
src = open(__file__.replace("reorder_stability", "seesaw_reorder"), encoding="utf-8").read()
exec(src[:src.index("crps = lambda")])
dz = np.diff(H)
for nm, t in {"stack": X["T"], "reorder": arms["reorder"]["T"], "blend+reorder": arms["blend+reorder"]["T"], "truth": Y["T"][:, None]}.items():
    g = -1000 * np.diff(t, axis=-1) / dz
    for a, b in ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)):
        q = g[..., (H[:-1] >= a) & (H[1:] <= b)]; q = q[np.isfinite(q)]
        print(f"{nm:14s} {a/1000:4.0f}-{b/1000:.0f} km  >9.8 K/km {100*(q>9.8).mean():6.3f} %   >12 K/km {100*(q>12).mean():6.3f} %   sd {q.std():.2f}")
