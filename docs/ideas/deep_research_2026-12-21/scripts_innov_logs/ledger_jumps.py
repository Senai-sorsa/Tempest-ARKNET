"""Record scan of data/kit/rebuild/results.jsonl: which logged comparisons moved a CRPS cell by more than 2 %, and by how much per cell.
Only DEV 2022-23 tables; every row naming GRAM or 2024+ is skipped, base_mean is never printed. Comparisons are paired by case, but
variant and base may differ in several settings (one-lever pairs are in LEDGER_REPORT.md). Run from the repo root."""
import json, re, collections, sys
import numpy as np
bad = re.compile(r"gram|2024|2025|2026|y24|y25", re.I)
R = {}; skip = 0
for l in open("data/kit/rebuild/results.jsonl", encoding="utf8"):
    try: d = json.loads(l)
    except ValueError: continue
    if d.get("metric") == "GATE" or d.get("rel") is None: continue
    if bad.search(f"{d.get('table')} {d.get('base')} {d.get('variant')}"): skip += 1; continue
    if d.get("n") != 1056: continue                                     # full DEV set only (no terrain / zone subsets)
    R.setdefault((d["base"], d["variant"]), {})[d["metric"]] = (d["rel"], d["rel_lo"], d["rel_hi"], str(d["time"])[:10])
print("pairs", len(R), "rows skipped", skip)
CR = [f"crps {v} {b} km" for v in "uvT" for b in ("0-1", "1-5", "5-12", "12-18")]
full = {k: m for k, m in R.items() if sum(c in m for c in CR) == 12}
print("pairs with all 12 CRPS cells", len(full))
print("\ncell | best-ever rel % (CI) base -> variant | n better >2 % | n better CI<0 | n worse CI>0")
for c in CR:
    q = [(m[c][0], k, m[c]) for k, m in full.items()]; b = min(q)
    print(c, "| %.1f [%.1f, %.1f] %s -> %s | %d | %d | %d" % (100 * b[2][0], 100 * b[2][1], 100 * b[2][2], *b[1], sum(x[0] < -.02 and x[2][2] < 0 for x in q),
          sum(x[2][2] < 0 for x in q), sum(x[2][1] > 0 for x in q)))
print("\nbases ranked by number of variants; mean over 12 cells")
J = sorted(((np.mean([m[c][0] for c in CR]), sum(m[c][0] < -.02 and m[c][2] < 0 for c in CR), sum(m[c][0] > .005 and m[c][1] > 0 for c in CR), k, m[CR[0]][3]) for k, m in full.items()))
print("mean12 % | cells < -2 % | cells worse | date | base -> variant")
for a in [j for j in J if j[1] >= 1][:int(sys.argv[1]) if len(sys.argv) > 1 else 90]: print("%.2f | %d | %d | %s | %s -> %s" % (100 * a[0], a[1], a[2], a[4], *a[3]))
