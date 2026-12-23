"""C8b (row 0ok follow-up, 2026-12-12): fine-tune base table = the le-frame T1kdb table with only the u_* / v_* targets
taken from the c8 (lat-aware heights) table. 0ok showed the c8 table costs T skill aloft while winds tie; this tests whether
the c8 frame helps when T targets stay as before. Never overwrites; self-check: rows aligned, only u/v columns differ.
usage: build_c8b.py OLD.npz C8.npz OUT.npz"""
import os, sys
import numpy as np

old_p, c8_p, out = sys.argv[1:4]
assert not os.path.exists(out), f"{out} exists, not overwritten"
old, c8 = np.load(old_p, allow_pickle=True), np.load(c8_p, allow_pickle=True)
assert old.files == c8.files, (old.files, c8.files)
for k in ("row_point", "row_time", "year", "target_names", "cond_names"):
    assert np.array_equal(old[k], c8[k]), f"{k} differs: rows not aligned"
names = [str(n) for n in old["target_names"]]
uv = np.array([n.startswith(("u_", "v_")) for n in names])
assert uv.sum() > 0
tgt = old["target"].copy()
tgt[:, uv] = c8["target"][:, uv]
data = {k: old[k] for k in old.files}
data["target"] = tgt
with open(out, "xb") as fh:
    np.savez(fh, **data)
# self-check on what was written
chk = np.load(out, allow_pickle=True)
t = chk["target"]
assert np.array_equal(t[:, ~uv], old["target"][:, ~uv], equal_nan=True)
assert np.array_equal(t[:, uv], c8["target"][:, uv], equal_nan=True)
for k in old.files:
    if k != "target":
        assert np.array_equal(chk[k], old[k]), k
moved = [n for n, m in zip(names, uv) if m and not np.array_equal(old["target"][:, names.index(n)], c8["target"][:, names.index(n)], equal_nan=True)]
print(f"rows {len(tgt):,}; u/v columns {uv.sum()} (changed vs old {len(moved)}); other columns from old; self-check ok")
print(f"wrote {out}")
