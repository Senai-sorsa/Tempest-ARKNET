"""V3 E-series bench scorer (V3_FINAL_PLAN §4): candidate arms vs a mini baseline (default e0_mini), DEV 2022-23, station-block bootstrap.
Usage (repo root): python scripts/global/v3_e_score.py BASE ARM [ARM ...]
Generic rule (each E row may add its own, stated in its config before the run): FAIL if any CRPS cell is > 0.5 % worse with CI > 0;
PASS if additionally some target metric (default vario u / vario v) is better with CI < 0; TIE if nothing is better or worse."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import rebuild_bench as RB, rebuild_exp as RE, earthgram_global as EG
base, arms = sys.argv[1], sys.argv[2:]
targets = [t for t in os.environ.get("E_TARGETS", "vario u,vario v").split(",") if t]
c, y, m, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()
mods = {k: RB.load_model(k, c) for k in [base] + arms}
RE.report(f"V3 E: {', '.join(arms)} vs {base} - DEV 2022-23", mods, y, dev, st, base=base, tw=True)
sc = {k: {**RE.scores(e, y, dev), **RE.tails(e, y, dev, st)} for k, e in mods.items()}
rng = np.random.default_rng(3)
for a in arms:
    worse, better = [], []
    for met in sc[base]:
        mu, lo, hi = EG.boot(sc[a][met] - sc[base][met], st[dev], rng)
        rel = mu / np.nanmean(sc[base][met])
        if met.startswith(("crps", "tw")) and lo > 0 and rel > 0.005:
            worse.append(f"{met} {rel:+.1%}")
        if met in targets and hi < 0:
            better.append(f"{met} {rel:+.1%}")
    verdict = "FAIL" if worse else "PASS" if better else "TIE"
    print(f"RESULT {a}: worse {worse}, target better {better}")
    print(f"DONE {a} {verdict}")
