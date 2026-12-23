"""Single-level spikes in the DEV balloons at any height (2022-23, look only): a level that stands off BOTH neighbours in the same direction by more than 15 m/s, and winds outside every run by more than 20 m/s."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
z = np.load(f"data/kit/rebuild/{sys.argv[1]}.npz"); x = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); T = np.asarray(d["time_utc"]) if "d" in globals() else np.asarray((c[dev] if len(c) != len(Y) else c)["time_utc"])
a, b = Y[:, 1:-1] - Y[:, :-2], Y[:, 1:-1] - Y[:, 2:]; s = np.where(a * b > 0, np.minimum(abs(a), abs(b)), 0); s = np.nan_to_num(s).max(-1)
for i, j in zip(*np.where(s > 15)): print("spike", st[i], T[i], f"{H[j + 1]:.0f} m", np.round(Y[i, j:j + 3], 1).tolist())
o = np.maximum(Y - x.max(1), x.min(1) - Y); o = np.nan_to_num(o).max(-1)
for i in np.unique(np.where(o > 20)[0]): print("far outside", st[i], T[i], "levels", H[o[i] > 20][:6].tolist(), "by", round(float(o[i].max()), 1))
print("cases", len(Y))
