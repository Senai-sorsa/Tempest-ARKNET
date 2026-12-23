"""Seed ensemble of Gaussian Mode F forecast files (block C variant, 2026-12-12 05:2x; MASTER_PLAN 0nt).
Moment-matched 2-member mixture: mu = mean(mu_i), sd^2 = mean(sd_i^2) + var(mu_i) (deep-ensemble predictive Gaussian).
Inputs are fc_mf_net.py npz files (idx, lead, fc, mu, sd); they must share idx / lead / fc exactly. New file only.
Pass rule (set before the stacks run): block C swap rule (swap_verdict.py) PASS for BOTH recipe pairs, rec{s0,s1} and
rh15{s0,s1}; the plain pair mf2g_plain{s0,s1} is the control (if it passes too, the gain is the ensembling, not the recipe).
  python -E -P mf_seed_ens.py OUT.npz IN1.npz IN2.npz [...]      python -E -P mf_seed_ens.py --selftest"""
import os, sys
import numpy as np


def ens(mus, sds):
    mus, sds = np.stack(mus), np.stack(sds)
    return mus.mean(0), np.sqrt((sds ** 2).mean(0) + mus.var(0))


def main(out, ins):
    assert not os.path.exists(out), f"{out} exists (never overwritten)"
    zs = [np.load(p, allow_pickle=True) for p in ins]
    for z in zs[1:]:
        for k in ("idx", "lead", "fc"):
            assert np.array_equal(z[k], zs[0][k], equal_nan=True), f"{k} differs between inputs"
    m, s = ens([z["mu"] for z in zs], [z["sd"] for z in zs])
    assert np.isfinite(m).all() and np.isfinite(s).all() and (s > 0).all()
    np.savez(out + ".tmp.npz", idx=zs[0]["idx"], lead=zs[0]["lead"], fc=zs[0]["fc"], mu=m.astype(np.float32),
             sd=s.astype(np.float32), ckpt=np.array("ens:" + "+".join(str(z["ckpt"]) for z in zs)))
    os.replace(out + ".tmp.npz", out); print(f"wrote {out} from {len(ins)} members")


def selftest():
    m, s = ens([np.array([0.0, 1.0]), np.array([2.0, 1.0])], [np.array([1.0, 1.0]), np.array([1.0, 3.0])])
    assert np.allclose(m, [1.0, 1.0]) and np.allclose(s, [np.sqrt(2.0), np.sqrt(5.0)]), (m, s)
    # identical members give back the member
    m, s = ens([np.array([3.0])] * 2, [np.array([0.5])] * 2); assert np.allclose(m, 3.0) and np.allclose(s, 0.5)
    print("selftest ok")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1], sys.argv[2:])
