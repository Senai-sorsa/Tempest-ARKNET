"""REBUILD T16 (MASTER_PLAN §7): pool the members of independently trained seed runs into one ensemble .pt.
  python scripts/global/merge_members.py OUT.pt A.pt B.pt [...]
Sampler (tempest/generator/sample.py) splits samples evenly over members, each with its own norm, so the merged file
is benched like any other (rebuild_bench.py model --pt OUT.pt --raw). Refuses to overwrite OUT."""
import os, sys
import torch


def merge(out, paths):
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; never overwritten")
    cks = [torch.load(p, map_location="cpu", weights_only=True) for p in paths]
    members = [m for ck in cks for m in ck.get("members", [ck])]
    names = {tuple(m.get("cond_names", ())) for m in members} if all("cond_names" in m for m in members) else None
    if names is not None and len(names) != 1:
        raise SystemExit("the runs have different inputs; refusing to pool them")
    base = {k: v for k, v in cks[0].items() if k != "members"} if "members" in cks[0] else {}
    torch.save(dict(base, members=members), out)
    return len(members)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    print(f"wrote {sys.argv[1]}: {merge(sys.argv[1], sys.argv[2:])} members", flush=True)
