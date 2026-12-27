"""V3 s1.191: copy of the post-stack runtime (v3_post_stack.make) with extra opt-in steps `snap` (tempest.output.member_snap, s1.191),
`lim` (tempest.output.soft_cap, s1.206) and `pair` (tempest.output.turb_pair, s1.207: wind columns re-paired plus `lim` with a Ri limit) and `inv` (tempest.output.inversion_stretch, s1.208,
after `pair`) and `site` (tempest.output.site_blend, s1.209, balloon past, after `inv`; `site1` = the same with the kept v1 weights, 0x20), meant to run after `cap`. Without `snap`, `lim`, `pair`, `inv` or `site` in the step list the output is that of v3_post_stack.make, bit for bit
(the other steps call the same functions). v3_post_stack.py itself is unchanged.

  python scripts/global/v3_post_stack_snap.py make R STEPS IN OUT [BANK]   e.g. make a snap lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap <out tag>
"""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd
import v3_post_stack as PS

B = PS.B


def make(r, steps, src, out_tag, bank=None):
    import rebuild_exp as RE
    from v3_base_blend import blend
    from tempest.output import member_snap as MS
    out = B + out_tag + ".npz"
    assert not os.path.exists(out), f"{out} exists (never overwrite; use a new tag)"
    h = PS._H(); case, x = PS._members(src); cd = pd.read_csv(B + "dev_cases.csv"); assert cd.case.astype(str).tolist() == list(case)
    info = {}
    for s in steps:
        if s == "a16":
            x = PS.aloft16(x, PS._members(f"lr4nf4k_msw3{r}", case)[1], PS._members(f"lr4nf4kb16_msw3{r}", case)[1], h)
        elif s == "bl":
            b = PS._members("i5e_base", case)[1]; x = {v: blend(x[v], b[v], h) for v in RE.V}
        elif s == "ro":
            cf = pd.read_csv(B + "b5_cases.csv"); k = (cf.year <= 2021).to_numpy(); t = np.load(B + "b5_truth.npz")
            cb, xf = PS._members(f"b5_lr4nf4k_msw3{r}"); assert list(cb) == cf.case.astype(str).tolist() == list(t["case"])
            x = {**x, "T": PS.reorder_T(x["T"], cd.lat.to_numpy(), cd.station.to_numpy(), xf["T"][k], t["T"][k].astype(float),
                                        cf.lat.to_numpy()[k], cf.station.to_numpy()[k], h, PS._G())}
        elif s == "cap":
            x = {**x, "T": PS.cap_T(x["T"], h)}
        elif s == "snap":
            Bk = MS.load_bank(bank or MS.BANK); tm = pd.to_datetime(cd.time_utc)
            lst = ((tm.dt.hour + cd.lon / 15) % 24).to_numpy(); doy = tm.dt.day_of_year.to_numpy()
            T, done = MS.snap(x["T"], x["u"], x["v"], cd.lat.to_numpy(), cd.lon.to_numpy(), doy, lst, h, Bk, lim=2021)
            x = {**x, "T": T}; info["snapped"] = int(done.sum())
            print("snap rows", int(done.sum()), "of", len(done), "bank", len(Bk["lat"]), flush=True)
        elif s == "lim":
            from tempest.output import soft_cap as SC
            x = {**x, "T": SC.apply(x["T"], cd.lat.to_numpy(), h, MS.load_bank(bank or SC.BANK), lim=2021)}
            print("lim rows", len(x["T"]), flush=True)
        elif s == "pair":
            from tempest.output import soft_cap as SC, turb_pair as TP
            assert "lim" not in steps, "pair contains lim (s1.206); list only one of them"
            Q = TP.apply(np.stack([x[v] for v in "uvT"], 2), cd.lat.to_numpy(), h, MS.load_bank(bank or SC.BANK), lim=2021)
            x = {**x, "u": Q[:, :, 0], "v": Q[:, :, 1], "T": Q[:, :, 2]}
            print("pair rows", len(Q), flush=True)
        elif s == "inv":
            from tempest.output import inversion_stretch as IS
            assert "pair" in steps[:steps.index("inv")], "inv comes after pair (s1.208 was fitted on paired members)"
            x = {**x, "T": IS.apply(x["T"], cd.lat.to_numpy(), h, *IS.load())}
            print("inv rows", len(x["T"]), flush=True)
        elif s in ("site", "site1"):
            from tempest.output import site_blend as SB
            assert "inv" in steps[:steps.index(s)], "site comes after inv (s1.209 was judged with pair and inv on)"
            last = min(2021, int(pd.to_datetime(cd.time_utc).dt.year.min()) - 1)
            P = SB.balloon_past(cd.station.to_numpy(), cd.time_utc, last, h, x["T"].shape[1])
            Q = SB.apply(np.stack([x[v] for v in "uvT"], 2), P, SB.load(SB.WEIGHTS_V1 if s == "site1" else SB.WEIGHTS))
            x = {**x, "u": Q[:, :, 0], "v": Q[:, :, 1], "T": Q[:, :, 2]}
            print("site rows", len(x["T"]), "balloon past up to", last, flush=True)
        else:
            raise SystemExit(f"unknown step {s}")
        print("step", s, "done", flush=True)
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, case=case, **{v: x[v].astype(np.float32) for v in RE.V}); os.replace(tmp, out)
    print("wrote", out, "r", r, "steps", ",".join(steps), "from", src, info)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"] and len(a) >= 5:
        make(a[1], a[2].split(","), a[3], a[4], a[5] if len(a) > 5 else None)
    else:
        raise SystemExit(__doc__)
