"""0oi fix: copy a checkpoint and add the GX19 ple_edges its training table should have carried (rebase_overlay dropped them before the fix).
The weights are untouched; the edges come from the overlay the cond columns were copied from. Never overwrites.
    python add_ple_edges.py SRC.pt TABLE.npz DST.pt"""
import os, sys
import numpy as np, torch
src, table, dst = sys.argv[1:4]
assert not os.path.exists(dst), f"{dst} exists"
c = torch.load(src, map_location="cpu", weights_only=True)
d = np.load(table)
edges = str(np.asarray(d["ple_edges"]))
names = [str(x) for x in d["cond_names"]]
for m in c.get("members", [c]):
    assert "ple_edges" not in m and list(m["cond_names"]) == names, "cond names differ from the table"
    m["ple_edges"] = edges
torch.save(c, dst)
c2, c0 = torch.load(dst, map_location="cpu", weights_only=True), torch.load(src, map_location="cpu", weights_only=True)
for a, b in zip(c2["members"], c0["members"]):
    assert all(torch.equal(a["state"][k], b["state"][k]) for k in b["state"]) and a["ple_edges"] == edges
print(f"wrote {dst}: {len(c2['members'])} members, weights equal, ple_edges = table's")
