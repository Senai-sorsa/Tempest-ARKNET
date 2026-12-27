"""mr.54 draw-noise control (diagnostic, gives no PASS): how much of "joint form v5 is worse than the v3 draw" in rule (c) of
v3_s1194_joint_v5_judge.py is luck of the one random stream per flight?

Same flights, members and station-fold bundles as the judge (its s1.182 part is run once). For every flight the v3 draw and the
v5 draw at widths 1, 1.5, 2, 3 are repeated with KS independent streams. Printed per arm, 36-70 km (and 40-64, 64-76), u and v:
  null   v3 with one stream against v3 with another: spread of the pairs = the noise of a one-stream comparison
  mean   CRPS averaged over the KS streams, v5 against v3, station bootstrap of the judge
READING (written before the run): the 0x50 / 0x51 FAILs stand whatever comes out. If the averaged v difference still has an upper
end above +.5 % at every width, the cost is real and width is the wrong lever. If a width is at or below +.5 % for u and v, a new
judge with averaged streams (same limits, all other rules) may be written, and it says that widths and rockets were seen before.
Usage: v3_mr54_noise.py <rocket.npz> <rocket_served2.npz> <spread bundle dir> <out.json>   (env KS=4, S1182_NFL for a smoke)"""
import argparse, importlib.util, json, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WIDTHS, KS = (1.0, 1.5, 2.0, 3.0), int(os.environ.get("KS", "4"))
BANDS = (("36_70", 36, 70), ("40_64", 40, 64), ("64_76", 64, 76))


def main(rk, rs, spread_dir, out):
    t0 = time.time(); sys.path[:0] = [ROOT]
    from tempest.output import upper_wind_joint as uwj
    spec = importlib.util.spec_from_file_location("j182", os.path.join(ROOT, "scripts", "global", "v3_s1182_joint_wind_judge.py"))
    j182 = importlib.util.module_from_spec(spec); spec.loader.exec_module(j182)
    served0, DR = uwj.served, {}
    arms = [("v3", 1.0)] + [("v5", w) for w in WIDTHS]
    wcache, w0 = {}, uwj.weights

    def weights_c(lat, doy, width=None):                 # 81 kernel points per call: keep the last flight's answer
        k = (np.asarray(lat).tobytes(), np.asarray(doy).tobytes(), uwj.KERNEL_WIDTH if width is None else float(width))
        if k not in wcache:
            if len(wcache) > 64: wcache.clear()
            wcache[k] = w0(lat, doy, width)
        return wcache[k]

    def served_rec(u0, v0, u1, v1, h, lat, doy, seed, b, form=None):
        up = np.asarray(h) >= 36e3; R = np.empty((len(arms), KS, 2, np.shape(u0)[0], int(up.sum())), "f4")
        for i, (fm, wd) in enumerate(arms):
            uwj.KERNEL_WIDTH = wd
            for s in range(KS):                          # stream 0 is the judge's own
                R[i, s] = np.stack(served0(u0, v0, u1, v1, h, lat, doy, int(seed) + s * 1_000_003, b, form=fm))[..., up]
        uwj.KERNEL_WIDTH = 1.0
        DR[int(seed)] = R
        return served0(u0, v0, u1, v1, h, lat, doy, seed, b, form="v3")
    keep = uwj.KERNEL_WIDTH; uwj.served, uwj.weights = served_rec, weights_c; os.environ["S1182_TOP"] = "77"
    try:
        _, X = j182.main(rk, rs, spread_dir, out + ".s1182_ref.json")
    finally:
        uwj.served, uwj.weights, uwj.KERNEL_WIDTH = served0, w0, keep
    yk, h, blk, wB = X["yk"], X["h"], X["blk"], X["wB"]; N, _, n, _ = X["ARM"]["joint"].shape; hu = h[h >= 36e3]; nb = blk.max() + 1
    assert sorted(DR) == list(range(N)), "not every flight was drawn once"
    y = yk[..., h >= 36e3]; w = 2 * np.arange(1, n + 1) - n - 1
    S = np.empty((len(arms), KS, N, 2, hu.size), "f4")   # CRPS per arm, stream, flight, wind part, height
    for j in range(N):
        x = np.sort(DR.pop(j).astype(float), 3)
        S[:, :, j] = np.abs(x - y[j][None, None, :, None]).mean(3) - (x * w[None, None, None, :, None]).sum(3) / (n * (n - 1))

    def ratio(a, b):
        q = np.isfinite(a) & np.isfinite(b); sm = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb)
        A, B = sm(a), sm(b); t = (wB @ A) / (wB @ B) - 1
        return [round(float(100 * v), 3) for v in (A.sum() / B.sum() - 1, np.quantile(t, .025), np.quantile(t, .975))]
    res = {"streams": KS, "flights": N, "null_v3_pairs": {}, "one_stream": {}, "mean": {}}
    for nm, z0, z1 in BANDS:
        g = (hu >= z0 * 1e3) & (hu <= z1 * 1e3)
        for q, c in enumerate("uv"):
            P = S[:, :, :, q][..., g]; k = f"{nm}_{c}"
            res["null_v3_pairs"][k] = [ratio(P[0, a], P[0, b]) for a in range(KS) for b in range(a + 1, KS)]
            for i, wd in enumerate(WIDTHS, 1):
                res["one_stream"][f"{k}_w{wd}"] = [ratio(P[i, s], P[0, s]) for s in range(KS)]
                res["mean"][f"{k}_w{wd}"] = ratio(P[i].mean(0), P[0].mean(0))
            print(k, "null pairs", [p[0] for p in res["null_v3_pairs"][k]], "| mean", {wd: res["mean"][f"{k}_w{wd}"] for wd in WIDTHS},
                  "| one stream", {wd: [p[0] for p in res["one_stream"][f"{k}_w{wd}"]] for wd in WIDTHS}, flush=True)
    res["real_cost_at_every_width"] = all(max(res["mean"][f"36_70_{c}_w{wd}"][2] for c in "uv") > .5 for wd in WIDTHS); res["secs"] = round(time.time() - t0)
    print("real_cost_at_every_width", res["real_cost_at_every_width"], res["secs"], "s", flush=True)
    with open(out + ".tmp", "w") as fh: json.dump(res, fh, indent=1)
    os.replace(out + ".tmp", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()        # the queue validator stops here; without it the check runs the whole job
    for a in ("rocket", "rocket_served", "spread_dir", "out"): ap.add_argument(a)
    a = ap.parse_args(); main(a.rocket, a.rocket_served, a.spread_dir, a.out)
