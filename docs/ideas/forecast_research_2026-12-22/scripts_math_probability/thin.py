"""thin.py a_martingale|b_stein: the same test on a thinned sample, so that the loaded data stay under 200 MB (no RAM lock needed).
Levels: every 4th (11 of 44). a_martingale: every 2nd place, all leads. b_stein: all places, leads 1, 2, 3, 5, 10 (day groups 1-3, 5, 10).
Kill rules are those in the header of the script itself; nothing else is changed except smoothing widths, which are in levels."""
import sys, os, numpy as np, fclib as F
name = sys.argv[1]; N = len(F.HEIGHTS); OFF = int(os.environ.get("OFF", 0)); lev = np.arange(2 * OFF, N, 4); n = len(lev); col = np.concatenate([lev + N * i for i in range(4)])
H = F.HEIGHTS[lev]; F.HEIGHTS = H; F.VAR = {v: slice(n * i, n * (i + 1)) for i, v in enumerate(F.VAR)}
P = slice(OFF, None, 2) if name[0] == "a" else slice(None); L = np.arange(10) if name[0] == "a" else np.array([0, 1, 2, 4, 9])


def load(year, months=range(1, 13)):
    o = {k: [] for k in ("err", "mu", "sd", "obs", "valid")}
    for m in months:
        with np.load(f"{os.environ['FC']}/cube_{year}{m:02d}.npz") as z:
            c = len(z["valid"]); o["valid"].append(z["valid"]); o["obs"].append(z["obs"][:, P][..., col].astype("f4"))
            for k in ("err", "mu", "sd"): a = z[k]; o[k].append(a.reshape(c, 10, *a.shape[1:])[:, L][:, :, P][..., col].astype("f4"))
            st = {k: z[k][P] for k in ("lat", "lon", "oro")}
    return {**{k: np.concatenate(v) for k, v in o.items()}, **st}


F.load = load; print("THINNED", name, "heights", np.round(H).astype(int), flush=True)
s = open(f"{os.path.dirname(os.path.abspath(__file__))}/{name}.py", encoding="utf-8").read()
R = ([("176", str(4 * n)), ("np.arange(44)", f"np.arange({n})"), ("/ 4) ** 2)", "/ 1) ** 2)"), ("np.arange(0, 36, 5)[:8]", "np.flatnonzero(F.HEIGHTS < 12500)")] if name[0] == "a" else
     [('np.convolve(np.pad(b[i, s], 2, "edge"), np.ones(5) / 5, "valid")', 'np.convolve(np.pad(b[i, s], 1, "edge"), [.25, .5, .25], "valid")'),
      ("(slice(3, 6), \"d4-6 \"), (slice(6, 10), \"d7-10\")", "(slice(3, 4), \"d5   \"), (slice(4, 5), \"d10  \")"), ("(0, 2, 4, 9): print(\"  day\", i + 1", "(0, 2, 3, 4): print(\"  day\", (1, 2, 3, 5, 10)[i]")])
for a, b in R:
    assert a in s, a
    s = s.replace(a, b)
exec(compile(s, name, "exec"), {"__name__": "__main__"})
try:
    import psutil; print("peak MB", psutil.Process().memory_info().peak_wset // 2**20)
except ImportError: pass
