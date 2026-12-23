"""Variance components of the V3 gate from ledger summaries only (no bench is read). Run from the repo root."""
import json, collections, re
import numpy as np
L = [json.loads(l) for l in open("docs/results/evidence/ledger.jsonl", encoding="utf8")]
CELLS = [c for c in next(r for r in L if r["variant"] == "gxs_lr4nf4kwu_s100")["cells"]]
GATED = [i for i, c in enumerate(CELLS) if c.startswith(("crps", "tw "))]
TARGETS = [i for i, c in enumerate(CELLS) if c.startswith(("crps", "vario"))]   # the wide target list of rule 2.6

def key(n):
    m = re.search(r"_s(\d+)(?=$|_)", n)
    return re.sub(r"_s\d+(?=$|_)", "", n), m.group(1) if m else None

def arr(r):
    """-> rel (C,), bootstrap se (C,), both in %"""
    a = [r["cells"].get(c, [np.nan] * 3) for c in CELLS]
    return np.array([100 * x[0] for x in a], float), np.array([100 * (x[2] - x[1]) / 3.92 for x in a], float)

def families(kinds):
    """{(arm, base): {seed: row}} for same-seed pairs run at >= 2 seeds."""
    D = collections.defaultdict(dict)
    for r in L:
        if r["kind"] in kinds:
            (a, s), (b, t) = key(r["variant"]), key(r["base"])
            if s and s == t and a != b:
                D[a, b][s] = r
    return {k: v for k, v in D.items() if len(v) > 1}

V3 = lambda r: "gx" in r["base"]
seed_rows = [r for r in L if r["kind"] == "seed" and r["base"].startswith(("gx22le", "gxs_"))]
train = {k: v for k, v in families(("training", "arch", "multi")).items() if k[1].startswith(("gx22le", "gxs_"))}

if __name__ == "__main__":
    d = np.array([arr(r)[0] for r in seed_rows]); se = np.array([arr(r)[1] for r in seed_rows])
    # unpaired: rms seed difference; its expectation is 2*sigma_seed^2 (+ no case noise: the cases are the same DEV set)
    S0 = np.sqrt(np.nanmean(d ** 2, 0))
    num, den, ses, fam = 0, 0, [], []
    for k, v in train.items():
        x = np.array([arr(r)[0] for r in v.values()]); num = num + ((x - x.mean(0)) ** 2).sum(0); den += len(x) - 1
        ses += [arr(r)[1] for r in v.values()]
    S1 = np.sqrt(num / den); B = np.sqrt(np.nanmean(np.array(ses) ** 2, 0))
    print(f"seed-swap pairs {len(d)}; paired families {len(train)}, df {den}")
    print(f"{'cell':22s} {'swap sd':>8s} {'paired sd':>9s} {'boot se swap':>12s} {'boot se arm':>11s}")
    for i, c in enumerate(CELLS):
        print(f"{c:22s} {S0[i]:8.2f} {S1[i]:9.2f} {np.sqrt(np.nanmean(se[:, i]**2)):12.2f} {B[i]:11.2f}")
    print("median ratio paired sd / swap sd", np.nanmedian(S1 / S0), " paired sd / boot se", np.nanmedian(S1 / B))
    for k, v in train.items():
        x = np.array([arr(r)[0] for r in v.values()]); sd = x.std(0, ddof=1)
        print(f"{k[0]:16s} vs {k[1]:14s} n={len(x)} median sd {np.nanmedian(sd):.2f} mean|eff| {np.nanmean(abs(x.mean(0))):.2f}  crpsT12-18 {x[:, CELLS.index('crps T 12-18 km')].round(2)}")
