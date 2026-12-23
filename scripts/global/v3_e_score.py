"""V3 E-series bench scorer (V3_FINAL_PLAN §4): candidate arms vs a mini baseline (default e0_mini), DEV 2022-23, station-block bootstrap.
Usage (repo root): python scripts/global/v3_e_score.py BASE ARM [ARM ...]
Generic rule (each E row may add its own, stated in its config before the run): FAIL if any CRPS cell is > 0.5 % worse with CI > 0;
PASS if additionally some target metric (default vario u / vario v) is better with CI < 0; TIE if nothing is better or worse.
E_WORSE_ALL=1 (opt-in): any metric (vario, derived, bwind too) > 0.5 % worse with CI > 0 FAILs.
E_RNG_PER_ARM=1 (opt-in, 0wl, review N14): reseed the bootstrap for each arm, so every arm gets the same station resamples
and its CI no longer depends on which arms share the call or their order. Default (unset) keeps the old shared stream."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import rebuild_bench as RB, rebuild_exp as RE, earthgram_global as EG
base, arms = sys.argv[1], sys.argv[2:]
targets = [t for t in os.environ.get("E_TARGETS", "vario u,vario v").split(",") if t]
# opt-in (review 2026-12-20): every metric can FAIL, not only crps/tw; vario/derived/bwind could count as "better" but never as "worse"
gated = None if os.environ.get("E_WORSE_ALL") == "1" else ("crps", "tw")
from tempest import runinfo     # V3 0wi: run record + one GATE row per arm in results.jsonl (stdout unchanged but for RUN lines)
gate_mode = "all" if gated is None else "crps,tw"
with runinfo.record("score", None, base=base, arms=arms, gate=gate_mode, targets=targets) as _res:
    c, y, m, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()
    mods = {k: RB.load_model(k, c) for k in [base] + arms}
    title = f"V3 E: {', '.join(arms)} vs {base} - DEV 2022-23"
    RE.report(title, mods, y, dev, st, base=base, tw=True)
    sc = {k: {**RE.scores(e, y, dev), **RE.tails(e, y, dev, st)} for k, e in mods.items()}
    rng = np.random.default_rng(3)
    gates = []
    per_arm = os.environ.get("E_RNG_PER_ARM") == "1"
    for a in arms:
        if per_arm:
            rng = np.random.default_rng(3)
        worse, better = [], []
        for met in sc[base]:
            mu, lo, hi = EG.boot(sc[a][met] - sc[base][met], st[dev], rng)
            rel = mu / np.nanmean(sc[base][met])
            if (gated is None or met.startswith(gated)) and lo > 0 and rel > 0.005:
                worse.append(f"{met} {rel:+.1%}")
            if met in targets and hi < 0:
                better.append(f"{met} {rel:+.1%}")
        verdict = "FAIL" if worse else "PASS" if better else "TIE"
        print(f"RESULT {a}: worse {worse}, target better {better}")
        print(f"DONE {a} {verdict}")
        gates.append(dict(metric="GATE", variant=a, verdict=verdict, worse=worse, better=better, gate=gate_mode, targets=targets))
    RE.paper_log(title, base, int(dev.sum()), gates)
    _res["verdicts"] = {g["variant"]: g["verdict"] for g in gates}
