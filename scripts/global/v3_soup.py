"""V3 s1.93c: intra-run checkpoint soup. Averages the weights of snapshots from one training run
(train.py snapshot_steps -> <stem>_step<N>.pt, plus the final .pt) member by member, keeps the first file's
metadata (cfg, norm, ...), and writes a new checkpoint. Never overwrites.

usage: v3_soup.py OUT.pt IN1.pt IN2.pt [...]      |   v3_soup.py --selftest
"""
import os
import sys

import torch


def _avg(states):
    out = {}
    for k, v in states[0].items():
        if torch.is_floating_point(v):
            out[k] = sum(s[k].double() for s in states).div(len(states)).to(v.dtype)
        else:   # integer buffers (step counters etc.): keep the first
            out[k] = v
    return out


def soup(cks):
    first = cks[0]
    if "members" in first:
        assert all(len(c["members"]) == len(first["members"]) for c in cks), "member counts differ"
        return dict(first, members=[dict(m, state=_avg([c["members"][i]["state"] for c in cks]), soup_of=len(cks))
                                    for i, m in enumerate(first["members"])])
    return dict(first, state=_avg([c["state"] for c in cks]), soup_of=len(cks))


def _selftest():
    a = {"w": torch.tensor([1.0, 2.0]), "n": torch.tensor(3)}
    b = {"w": torch.tensor([3.0, 6.0]), "n": torch.tensor(5)}
    s = soup([dict(members=[dict(state=a, cfg=1)]), dict(members=[dict(state=b, cfg=2)])])
    assert torch.equal(s["members"][0]["state"]["w"], torch.tensor([2.0, 4.0])) and int(s["members"][0]["state"]["n"]) == 3
    assert s["members"][0]["cfg"] == 1
    one = soup([dict(state=a)])
    assert torch.equal(one["state"]["w"], a["w"])
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
        sys.exit()
    out, ins = sys.argv[1], sys.argv[2:]
    assert len(ins) >= 2, "need at least two checkpoints"
    if os.path.exists(out):
        raise FileExistsError(f"{out} exists; never overwritten")
    torch.save(soup([torch.load(f, map_location="cpu", weights_only=False) for f in ins]), out)
    print(f"soup of {len(ins)} -> {out}")
