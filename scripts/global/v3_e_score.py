"""V3 E-series bench scorer (V3_FINAL_PLAN §4): candidate arms vs a mini baseline (default e0_mini), DEV 2022-23, station-block bootstrap.
Usage (repo root): python scripts/global/v3_e_score.py BASE ARM [ARM ...]
Generic rule (each E row may add its own, stated in its config before the run): FAIL if any CRPS cell is > 0.5 % worse with CI > 0;
PASS if additionally some target metric (default vario u / vario v) is better with CI < 0; TIE if nothing is better or worse.
E_WORSE_ALL=1 (opt-in): any metric (vario, derived, bwind too) > 0.5 % worse with CI > 0 FAILs.
E_RNG_PER_ARM=1 (opt-in, 0wl, review N14): reseed the bootstrap for each arm, so every arm gets the same station resamples
and its CI no longer depends on which arms share the call or their order. Default (unset) keeps the old shared stream.
Shadow lines (mr.01, on by default, never a verdict): after the DONE lines, `SHADOW frozen <version> <arm> <verdict>` gives the same rule with
the tail thresholds frozen from 2019-21 balloons (tempest/scoring/tail_thresholds.py). E_SHADOW=0 turns them off. The seed-mean verdict
beside the single-seed veto needs all seed pairs at once: scripts/global/v3_verdicts.py (lib.sh `dual`).
CARD lines (mr.02, also off with E_SHADOW=0): the unseen-metric card of the base and each arm, data/kit/v3/cards/ (v3_shadow_card.py).
E_TAIL_THR=2019-21_v1 (opt-in): the frozen thresholds decide the verdict too (logged in the gate field); unset = the old rule."""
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
thr = None
if os.environ.get("E_TAIL_THR"):
    from tempest.scoring import tail_thresholds as TT
    _t = TT.load()
    if os.environ["E_TAIL_THR"] != _t["version"]:
        raise SystemExit(f"E_TAIL_THR={os.environ['E_TAIL_THR']}: the only frozen version is {_t['version']}")
    thr = _t["thresholds"]; gate_mode += f",thr={_t['version']}:{_t['sha256'][:12]}"
with runinfo.record("score", None, base=base, arms=arms, gate=gate_mode, targets=targets) as _res:
    c, y, m, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()
    mods = {k: RB.load_model(k, c) for k in [base] + arms}
    title = f"V3 E: {', '.join(arms)} vs {base} - DEV 2022-23"
    RE.report(title, mods, y, dev, st, base=base, tw=True)
    sc = {k: {**RE.scores(e, y, dev), **RE.tails(e, y, dev, st, thr=thr)} for k, e in mods.items()}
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
    if thr is None and os.environ.get("E_SHADOW") != "0":
        try:                                                       # a report line must never cost a verdict that is already printed
            import v3_verdicts as VV
            VV.shadow(sc, mods, y, dev, st, base, arms, gated, targets, title)
        except Exception as ex:
            print(f"SHADOW not available: {type(ex).__name__}: {ex}")
if os.environ.get("E_SHADOW") != "0":
    try:                                                           # mr.02: the diagnostic card of the base and each arm (seconds each, cached)
        import v3_shadow_card as SC
        SC.run_arms([base] + arms)
    except Exception as ex:
        print(f"CARD not available: {type(ex).__name__}: {ex}")
