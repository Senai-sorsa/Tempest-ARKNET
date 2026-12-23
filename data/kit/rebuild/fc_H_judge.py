"""Block H judge (0n4): card pair R5 adjust x R7 gauss vs each single, group 'all', 2021 card set.

Rule (set before, run_final_combo.sh header): the pair stays only if, on both seeds,
  - superadiab_* / Ri<0.25_* cells: |log(pair ratio) - log(adjust-single ratio)| <= 0.05,
  - lag4km_* cells: |pair diff - gauss-single diff| <= 0.02,
  - energy_score and variogram_score not worse than the better single by > 0.5 %.
Usage: python -E -P data/kit/rebuild/fc_H_judge.py [pair_dir_pattern with {s}]   (self-check: a card judged against itself as both singles passes)
"""
import csv, math, os, sys

R = "results/realism"
SINGLES = {0: ("fr0_full_adj_a1c90z1t12_s0", "fr0_full_gd12t36", "fr0_full_fc_adjgd_w1_s0"),
           1: ("fr0_full_adj_a1c90z1t12_s1", "fr0_full_gd12t36_s1", "fr0_full_fc_adjgd_w1_s1")}


def load(d):
    with open(os.path.join(R, d, "card.csv")) as f:
        return {(r["metric"], r["band"]): float(r["value"]) for r in csv.DictReader(f) if r["group"] == "all"}


def judge(adj, gau, pair):
    ok, lines = True, []
    for k, v in pair.items():
        m = k[0]
        if m.startswith(("superadiab_", "Ri<0.25_")):
            a = adj[k]
            if a > 0 and v > 0:
                d = abs(math.log(v) - math.log(a))
                bad = d > 0.05
            else:
                d, bad = float("nan"), (a > 0) != (v > 0)
            lines.append(f"  {m:16s} {k[1]:8s} adj {a:.3f} pair {v:.3f} |dlog| {d:.3f}{'  OUT' if bad else ''}")
        elif m.startswith("lag4km_"):
            d = abs(v - gau[k]); bad = d > 0.02
            lines.append(f"  {m:16s} {k[1]:8s} gauss {gau[k]:+.3f} pair {v:+.3f} |d| {d:.3f}{'  OUT' if bad else ''}")
        elif m in ("energy_score", "variogram_score"):
            best = min(adj[k], gau[k]); d = v / best - 1; bad = d > 0.005
            lines.append(f"  {m:16s} adj {adj[k]:.3f} gauss {gau[k]:.3f} pair {v:.3f} vs best {100 * d:+.2f} %{'  OUT' if bad else ''}")
        else:
            continue
        ok &= not bad
    return ok, lines


def band_count(d):
    with open(os.path.join(R, d, "card.csv")) as f:
        rows = [r for r in csv.DictReader(f) if r["group"] == "all" and r["inside"] in ("True", "False")]
    return sum(r["inside"] == "True" for r in rows), len(rows)


if __name__ == "__main__":
    c = load(SINGLES[0][0])
    assert judge(c, c, c)[0], "self-check failed"
    print("self-check ok")
    allok = True
    fmt = sys.argv[1] if len(sys.argv) > 1 else None          # optional pair dir pattern, e.g. fr0_full_fc_h3a_s{s}
    for s, (a, g, p) in SINGLES.items():
        p = fmt.format(s=s) if fmt else p
        if not os.path.exists(os.path.join(R, p, "card.csv")):
            print(f"seed {s}: {p} missing"); allok = False; continue
        ok, lines = judge(load(a), load(g), load(p))
        print(f"seed {s}: in band adj {band_count(a)} gauss {band_count(g)} pair {band_count(p)}")
        print("\n".join(lines))
        print(f"seed {s}: {'keeps both gains' if ok else 'loses a gain'}")
        allok &= ok
    print("RULE PASS" if allok else "RULE FAIL")
