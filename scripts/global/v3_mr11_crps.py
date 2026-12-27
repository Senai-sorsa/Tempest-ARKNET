"""mr.11: random numbers keyed by seed, place and time (api.KEYED_RANDOM) against the plain ones, 2019-21 balloons.
Rule (V3_SPRINT_PLAN.md 2.12.10): no CRPS cell moves by more than the spread between three plain random seeds.
How it is read, fixed before any run: change = mean of the keyed seeds minus mean of the plain seeds. Spread = 3.31 x the noise of one seed
(the 95 % range of three equal seeds), the noise taken from the seed-to-seed variance of all cases. The range of just the three plain means
is printed beside it: it is often tiny by luck, so it does not decide.
usage: python scripts/global/v3_mr11_crps.py --years 2019 2021 --seeds 100 200 300 --out <new.json> [--smoke]"""
import argparse, time

import numpy as np

import v3_served as S


def compare(plain, keyed):
    """two lists of {cell: per-case CRPS}, one entry per seed -> {cell: dict}"""
    out = {}
    for m in plain[0]:
        a, b = (np.stack([q[m] for q in s]) for s in (plain, keyed)); k = np.isfinite(a.sum(0) + b.sum(0)); a, b = a[:, k], b[:, k]
        base = a.mean(); one = np.sqrt((a.var(0, ddof=1) + b.var(0, ddof=1)).sum() / 2) / k.sum()      # noise of one seed's mean score
        ma = a.mean(1); d = b.mean() - base
        out[m] = dict(change_pct=100 * d / base, spread_pct=100 * 3.31 * one / base, three_seed_range_pct=100 * (ma.max() - ma.min()) / base, ok=bool(abs(d) <= 3.31 * one))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--seeds", type=int, nargs="+", default=[100, 200, 300])
    ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    if len(set(a.seeds)) != len(a.seeds) or len(a.seeds) < 3:
        raise SystemExit("--seeds needs three or more different seeds")
    from tempest.output.global_atmosphere import GlobalAtmosphere
    c, y, H = S.b5(.03 if a.smoke else 1, a.years); ga = GlobalAtmosphere(); got = ([], [])
    for s in a.seeds:
        for k in (0, 1):   # plain seeds lie 10,000 apart, so no two cases share one
            got[k].append(S.cells(S.draw(ga, c, seed=10_000 * s, keyed=bool(k)), y, H))
        print(f"  seed {s} done ({time.time() - t0:.0f} s)", flush=True)
    r = compare(*got); bad = [m for m, q in r.items() if not q["ok"]]
    for m, q in r.items():
        print(f"  {m:16s} change {q['change_pct']:+.3f} %  spread {q['spread_pct']:.3f} %  range of the three plain seeds {q['three_seed_range_pct']:.3f} %")
    S.finish(a.out, "mr.11", not bad, f"{len(r) - len(bad)} of {len(r)} CRPS cells move less than the seed spread" + (f"; over it: {', '.join(bad)}" if bad else ""),
             {f"crps {m} (range = seed noise)": [q["change_pct"], q["change_pct"] - q["spread_pct"], q["change_pct"] + q["spread_pct"]] for m, q in r.items()}, a.smoke, t0, detail=r, cases=len(c), seeds=a.seeds,
             outside_plain_range=[m for m, q in r.items() if abs(q["change_pct"]) > q["three_seed_range_pct"]])


if __name__ == "__main__":
    main()
