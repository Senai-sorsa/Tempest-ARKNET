"""T46/T46b: near-surface wind departures x1 (T46) or faded out (T46b) on T43a vs T43a (and vs GRAM, tails on) - DEV 2022-23."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB, rebuild_exp as RE
c, y, m, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy()
arms = [a for a in sys.argv[1:]]
mods = {k: RB.load_model(k, c) for k in ["dev_gram", "t43_am_daily"] + arms}
RE.report("T46: low-level wind departures on T43a vs T43a - DEV 2022-23", {k: mods[k] for k in ["t43_am_daily"] + arms}, y, dev, c.station.to_numpy(), base="t43_am_daily", tw=True)
RE.report("T46 vs Earth-GRAM 2016 (tails) - DEV 2022-23", mods, y, dev, c.station.to_numpy(), base="dev_gram", tw=True)
