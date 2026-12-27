"""mr.54 judge with averaged draws: joint wind form v5 at kernel width 1.5, all rules of v3_s1194_joint_v5_judge.py, only the
estimator of rule (c) is changed.

SEEN BEFORE: the widths 1, 1.5, 2 and 3 and these 9,000 rocket flights were all looked at before this rule was written
(0x50, 0x51, 0x55). 0x55 read +.37 % for v and +.26 % for u (upper ends, streams 0-3) at width 1.5, so the outcome of (c) is
largely known. A PASS here means "meets the limits once draw luck is averaged out", not a fresh confirmation on new flights.

RULE (V3_SPRINT_PLAN 2.12.10, written before the run). PASS needs all of:
  every rule of the s1.194 judge except its one-stream (c), at width 1.5 (s1.182 part, s1.192 part, (a), (b); limits unchanged)
  (c') u and v 36-70 km CRPS, averaged over the 8 random streams 4-11 (never used before; the old judge used 0, 0x55 used 0-3),
       against the served v3 draw (width 1) on the same streams: upper end of the 95 % station range at most +.5 %
The old one-stream (c) is printed beside it and is not judged. FAIL = v3 draw stays, and no further estimator change is tried on
these rockets. PASS = v5 at width 1.5 becomes an opt-in candidate; the default does not change here.
Usage: v3_mr54_avg_judge.py <rocket.npz> <rocket_served2.npz> <spread dir> <tide_v.npz> <joint_wind_v4.npz> <out.json>
       (env S1182_NFL for a smoke)"""
import argparse, importlib.util, json, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WIDTH, STREAMS, HI = 1.5, tuple(range(4, 12)), 0.5
OLD_C = "c_crps_u_v_36_70_upper_ci_le_0p5"
BANDS = (("36_70", 36, 70), ("40_64", 40, 64), ("64_76", 64, 76))


def main(rk, rs, spread_dir, tide, bundle4, out):
    t0 = time.time(); os.environ["UPPER_WIND_KERNEL_X"] = str(WIDTH); sys.path[:0] = [ROOT]
    from tempest.output import upper_wind_joint as uwj
    assert uwj.KERNEL_WIDTH == WIDTH
    spec = importlib.util.spec_from_file_location("j194", os.path.join(ROOT, "scripts", "global", "v3_s1194_joint_v5_judge.py"))
    j194 = importlib.util.module_from_spec(spec); spec.loader.exec_module(j194)
    load0, DR, KEEP = j194._load, {}, {}
    arms = (("v3", 1.0), ("v5", WIDTH))

    def load_rec(name):
        """the s1.182 judge with extra draws recorded beside each flight's own; every other judge untouched."""
        m = load0(name)
        if name != "v3_s1182_joint_wind_judge":
            return m
        main0 = m.main

        def main_rec(*a, **k):
            served1, w0, cache = uwj.served, uwj.weights, {}

            def weights_c(lat, doy, width=None):
                q = (np.asarray(lat).tobytes(), np.asarray(doy).tobytes(), uwj.KERNEL_WIDTH if width is None else float(width))
                if q not in cache:
                    if len(cache) > 64: cache.clear()
                    cache[q] = w0(lat, doy, width)
                return cache[q]

            def served_more(u0, v0, u1, v1, h, lat, doy, seed, b, form=None):
                up = np.asarray(h) >= 36e3; R = np.empty((2, len(STREAMS), 2, np.shape(u0)[0], int(up.sum())), "f4")
                try:
                    for i, (fm, wd) in enumerate(arms):
                        uwj.KERNEL_WIDTH = wd
                        for s, st in enumerate(STREAMS):
                            R[i, s] = np.stack(KEEP["served"](u0, v0, u1, v1, h, lat, doy, int(seed) + st * 1_000_003, b, form=fm))[..., up]
                finally:
                    uwj.KERNEL_WIDTH = WIDTH
                DR[int(seed)] = R
                return served1(u0, v0, u1, v1, h, lat, doy, seed, b, form=form)
            uwj.served, uwj.weights = served_more, weights_c
            try:
                r, X = main0(*a, **k)
            finally:
                uwj.served, uwj.weights = served1, w0
            KEEP["X"] = {q: X[q] for q in ("yk", "h", "blk", "wB")}; KEEP["n"] = X["ARM"]["joint"].shape[2]
            return r, X
        m.main = main_rec
        return m
    KEEP["served"] = uwj.served; j194._load = load_rec
    j194.main(rk, rs, spread_dir, tide, bundle4, out + ".s1194.json")
    with open(out + ".s1194.json") as fh: old = json.load(fh)

    X, n = KEEP["X"], KEEP["n"]; yk, h, blk, wB = X["yk"], X["h"], X["blk"], X["wB"]; N = len(blk); hu = h[h >= 36e3]; nb = blk.max() + 1
    assert sorted(DR) == list(range(N)), "not every flight was drawn once"
    y = yk[..., h >= 36e3]; w = 2 * np.arange(1, n + 1) - n - 1; S = np.empty((2, len(STREAMS), N, 2, hu.size), "f4")
    for j in range(N):
        x = np.sort(DR.pop(j).astype(float), 3)
        S[:, :, j] = np.abs(x - y[j][None, None, :, None]).mean(3) - (x * w[None, None, None, :, None]).sum(3) / (n * (n - 1))

    def ratio(a, b):
        q = np.isfinite(a) & np.isfinite(b); sm = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb)
        A, B = sm(a), sm(b); t = (wB @ A) / (wB @ B) - 1
        return [round(float(100 * v), 3) for v in (A.sum() / B.sum() - 1, np.quantile(t, .025), np.quantile(t, .975))]
    res = {"width": WIDTH, "streams": list(STREAMS), "flights": N, "widths_and_rockets_seen_before": True, "c_mean": {}, "c_each_stream": {}}
    for nm, z0, z1 in BANDS:
        g = (hu >= z0 * 1e3) & (hu <= z1 * 1e3)
        for q, c in enumerate("uv"):
            P = S[:, :, :, q][..., g]; res["c_mean"][f"{nm}_{c}"] = ratio(P[1].mean(0), P[0].mean(0))
            res["c_each_stream"][f"{nm}_{c}"] = [ratio(P[1, s], P[0, s])[0] for s in range(len(STREAMS))]
    res["old_one_stream_c_not_judged"] = old["c"]; res["b_member"] = old["b_member"]
    assert OLD_C in old["rules"]
    rules = {k: bool(v) for k, v in old["rules"].items() if k != OLD_C}
    rules["c_mean_of_8_streams_u_v_36_70_upper_end_le_0p5"] = all(res["c_mean"][f"36_70_{c}"][2] <= HI for c in "uv")
    res["rules"] = rules; res["verdict"] = "PASS" if all(rules.values()) else "FAIL"; res["secs"] = round(time.time() - t0)
    print("(c') averaged:", res["c_mean"], "\nfailed rules:", [k for k, v in rules.items() if not v], "\nVERDICT mr54 averaged", res["verdict"], res["secs"], "s", flush=True)
    with open(out + ".tmp", "w") as fh: json.dump(res, fh, indent=1)
    os.replace(out + ".tmp", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("rocket", "rocket_served", "spread_dir", "tide", "bundle4", "out"): ap.add_argument(a)
    a = ap.parse_args(); main(a.rocket, a.rocket_served, a.spread_dir, a.tide, a.bundle4, a.out)
