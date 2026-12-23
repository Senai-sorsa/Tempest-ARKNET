"""0i9 (2026-12-09): combined bench stack gate (0h2 rule) for S2 + RV1 V3 + CM1c (joint whole-launch clim mixture), DEV 2022-23,
against the ra78h_tz1k base. RV1 V3 k and CM1c w are refit on B5 2021 for every arm (cm1c_profile.arm / fit_w).
Arms: base = ra78h_tz1k raw; full = S2 + V3 + CM1c; leave-one-out: -CM1c (S2 + V3), -V3 (S2 + CM1c), -S2 (ra78h + V3 + CM1c).
Rule (0h2, set before): full vs base: no reported cell worse with CI > 0; u/v/T 0-1 km each >= 1 pt better and >= 2 of them CI < 0;
miss5-95 u/v/T within 0.02 of base. Leave-one-out keeps a layer only if removing it costs >= 0.2 pt (of base) in some cell. Read-only, CPU."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import cm1c_profile as CP
V = CP.V


def with_cm1c(model, c, cl, v3=True):
    X, tB, _ = CP.arm(model, c, cl, v3)
    w = CP.fit_w(tB, True); print(f"  {model} V3={v3}: CM1c joint w {w['u']:.2f}")
    return CP.build(X, cl, w)


def main():
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    G = sys.argv[1] if len(sys.argv) > 1 else "s2_gx19b_i17c"  # 0k4, opt-in: generator for the full / -CM1c / -V3 arms (default = the 0i9 run)
    cands = {"base": RB.load_model("ra78h_tz1k", c),
             "full": with_cm1c(G, c, cl),
             "-CM1c": CP.arm(G, c, cl)[0],
             "-V3": with_cm1c(G, c, cl, v3=False),
             "-S2": with_cm1c("ra78h_tz1k", c, cl)}
    RE.report(f"0i9 stack gate {G} + RV1 V3 + CM1c vs ra78h_tz1k, DEV 2022-23", cands, y, dev, st, base="base")
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(e, y, dev) for k, e in cands.items()}
    cov = {k: RE.coverage(e, y, dev) for k, e in cands.items()}
    bad, n01, ci01, rel = [], 0, 0, {}
    for met in sc["base"]:
        b0 = np.nanmean(sc["base"][met])
        m, lo, hi = EG.boot(sc["full"][met] - sc["base"][met], st[dev], rng); rel[met] = m / b0
        if lo > 0:
            bad.append(f"{met} {m / b0:+.1%}")
        if met in ("crps u 0-1 km", "crps v 0-1 km", "crps T 0-1 km"):
            n01 += m / b0 <= -0.01; ci01 += hi < 0
    dc = max(abs(cov["full"][f"miss5-95 {v}"] - cov["base"][f"miss5-95 {v}"]) for v in V)
    ok = not bad and n01 == 3 and ci01 >= 2 and dc <= 0.02
    print(f"\nfull vs base: worse cells {bad or 'none'}; 0-1 km >= 1 pt better {n01}/3, CI < 0 {ci01}/3; max |d miss5-95| {dc:.3f}  RULE {'PASS' if ok else 'FAIL'}")
    for k in ("-CM1c", "-V3", "-S2"):
        cost = {met: (np.nanmean(sc[k][met]) - np.nanmean(sc["full"][met])) / np.nanmean(sc["base"][met]) for met in sc["base"]}
        worst = max(cost, key=cost.get)
        print(f"leave-one-out {k}: largest cost {cost[worst]:+.2%} ({worst}) -> layer {'KEPT' if cost[worst] >= 0.002 else 'DROP'}")


if __name__ == "__main__":
    main()
